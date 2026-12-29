"""成本引擎：公开整理版。

在原始版本基础上修正计算口径：
1. 外购子件的运费、损耗和制造费用不被父件计算覆盖；
2. 多层 BOM 每次汇总递归刷新子件成本，同时保留子件人工/制造/其他费用；
3. 产品成本按指定 BOM 版本展开；
4. 未显式传入外购件制造费用时，复用已保存值，否则按 0 处理；
5. 禁止未做汇率换算的跨币种 BOM 汇总；发现循环引用或缺失子件时拒绝计算。

验证见 tests/test_cost_engine.py。
"""

import datetime

from database import BOM, CostItem, Part, Session


def _upsert_part_unit_cost(sess, part, manufacturing_cost=None):
    existing = sess.query(CostItem).filter_by(part_id=part.id).first()
    if manufacturing_cost is None:
        manufacturing_cost = (
            existing.manufacturing_cost
            if existing is not None and existing.manufacturing_cost is not None
            else 0.0
        )

    procurement_price = part.procurement_price or 0.0
    shipping_fee = part.shipping_fee or 0.0
    unit_loss_rate = part.unit_loss_rate or 0.0
    material_cost = (
        procurement_price + shipping_fee + procurement_price * unit_loss_rate
    )
    total_cost = material_cost + manufacturing_cost
    currency_id = part.currency_id or 1

    if existing is not None:
        existing.currency_id = currency_id
        existing.procurement_price = procurement_price
        existing.shipping_fee = shipping_fee
        existing.unit_loss_rate = unit_loss_rate
        existing.manufacturing_cost = manufacturing_cost
        existing.material_cost = material_cost
        existing.total_cost = total_cost
        existing.calculated_date = datetime.datetime.now()
    else:
        sess.add(
            CostItem(
                part_id=part.id,
                currency_id=currency_id,
                procurement_price=procurement_price,
                shipping_fee=shipping_fee,
                unit_loss_rate=unit_loss_rate,
                manufacturing_cost=manufacturing_cost,
                material_cost=material_cost,
                total_cost=total_cost,
                calculated_date=datetime.datetime.now(),
            )
        )
    return total_cost


def _upsert_product_cost(
    sess,
    part,
    version,
    labor_cost=0.0,
    manufacturing_cost=0.0,
    other_cost=0.0,
    other_remark="",
    visiting=None,
):
    path = set(visiting or ())
    if part.id in path:
        raise ValueError(f"BOM 存在循环引用：{part.part_code}")
    path.add(part.id)
    boms = (
        sess.query(BOM)
        .filter_by(parent_part_id=part.id, version=version)
        .all()
    )
    material_cost = 0.0

    if boms:
        for bom in boms:
            child = bom.child
            if child is None:
                raise ValueError(f"{part.part_code} 的 BOM 引用了不存在的子件")
            if child.currency_id != part.currency_id:
                raise ValueError(
                    f"不支持跨币种 BOM 汇总：父件 {part.part_code} 与子件 "
                    f"{child.part_code} 币种不同，请统一币种后再计算"
                )

            child_cost = sess.query(CostItem).filter_by(part_id=child.id).first()
            child_has_children = (
                sess.query(BOM.id)
                .filter_by(parent_part_id=child.id, version=version)
                .first()
                is not None
            )
            if child_has_children:
                # 每次汇总都递归刷新下层成本；保留子件已保存的人工、制造、
                # 其他费用与备注，避免把人工/制造成本清零或继续沿用过期成本。
                if child_cost is not None:
                    child_labor = child_cost.labor_cost or 0.0
                    child_manufacturing = child_cost.manufacturing_cost or 0.0
                    child_other = child_cost.other_cost or 0.0
                    child_remark = child_cost.other_remark or ""
                else:
                    child_labor = child_manufacturing = child_other = 0.0
                    child_remark = ""
                unit_cost = _upsert_product_cost(
                    sess,
                    child,
                    version,
                    child_labor,
                    child_manufacturing,
                    child_other,
                    child_remark,
                    visiting=path,
                )
            else:
                # 叶子子件按最新采购价/运费/损耗重算，并复用已保存的制造费。
                unit_cost = _upsert_part_unit_cost(sess, child, None)

            quantity = bom.quantity if bom.quantity is not None else 1.0
            loss_rate = bom.loss_rate or 0.0
            material_cost += unit_cost * quantity * (1 + loss_rate)
    else:
        procurement_price = part.procurement_price or 0.0
        if procurement_price:
            material_cost = procurement_price + (
                procurement_price * (part.unit_loss_rate or 0.0)
            )
        else:
            material_cost = part.default_cost or 0.0

    total_cost = material_cost + labor_cost + manufacturing_cost + other_cost
    existing = sess.query(CostItem).filter_by(part_id=part.id).first()
    currency_id = part.currency_id or 1

    if existing is not None:
        existing.currency_id = currency_id
        existing.labor_cost = labor_cost
        existing.manufacturing_cost = manufacturing_cost
        existing.material_cost = material_cost
        existing.other_cost = other_cost
        existing.other_remark = other_remark
        existing.total_cost = total_cost
        existing.calculated_date = datetime.datetime.now()
    else:
        sess.add(
            CostItem(
                part_id=part.id,
                currency_id=currency_id,
                labor_cost=labor_cost,
                manufacturing_cost=manufacturing_cost,
                material_cost=material_cost,
                other_cost=other_cost,
                other_remark=other_remark,
                total_cost=total_cost,
                calculated_date=datetime.datetime.now(),
            )
        )
    return total_cost


def calculate_part_unit_cost(part_id, manufacturing_cost=None):
    """计算外购件/终端零件单位成本，并保存成本快照。"""
    with Session() as sess:
        part = sess.query(Part).filter_by(id=part_id).first()
        if part is None:
            return None
        total_cost = _upsert_part_unit_cost(sess, part, manufacturing_cost)
        sess.commit()
        return total_cost


def calculate_product_cost(
    part_id,
    version=None,
    labor_cost=0.0,
    manufacturing_cost=0.0,
    other_cost=0.0,
    other_remark="",
    depth=0,
):
    """按 BOM 递归汇总产品成本，并保存本次费用参数与计算快照。"""
    if depth > 10:
        return None

    version = version or "1.0"
    with Session() as sess:
        part = sess.query(Part).filter_by(id=part_id).first()
        if part is None:
            return None
        total_cost = _upsert_product_cost(
            sess,
            part,
            version,
            labor_cost,
            manufacturing_cost,
            other_cost,
            other_remark,
        )
        sess.commit()
        return total_cost


def calculate_all_parts():
    """兼容原界面的批量入口；逐个存在 BOM 的父件按其保存的费用参数重算。"""
    with Session() as sess:
        part_ids = [row[0] for row in sess.query(Part.id).all()]

    for part_id in part_ids:
        with Session() as sess:
            has_children = (
                sess.query(BOM).filter_by(parent_part_id=part_id).first() is not None
            )
            existing = sess.query(CostItem).filter_by(part_id=part_id).first()
            saved = (
                (
                    existing.labor_cost or 0.0,
                    existing.manufacturing_cost or 0.0,
                    existing.other_cost or 0.0,
                    existing.other_remark or "",
                )
                if existing is not None
                else (0.0, 0.0, 0.0, "")
            )
        if has_children:
            calculate_product_cost(
                part_id,
                labor_cost=saved[0],
                manufacturing_cost=saved[1],
                other_cost=saved[2],
                other_remark=saved[3],
            )
        else:
            calculate_part_unit_cost(part_id)
