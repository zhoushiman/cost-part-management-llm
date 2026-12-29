"""重建一个确定性的合成演示库：行星减速器 BOM。

全部企业、物料与价格均为演示造数，不对应真实采购或报价。
运行（在仓库根目录）：python scripts/seed_demo.py
注意：脚本会重建仓库根目录的 cost_management.db；如已有自己的数据请先备份。
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))

import database as db  # noqa: E402
from cost_calculation import calculate_part_unit_cost, calculate_product_cost  # noqa: E402


def add_bom(sess, parent, child, quantity, loss_rate=0.0, version="1.0"):
    sess.add(
        db.BOM(
            parent_part_id=parent.id,
            child_part_id=child.id,
            quantity=quantity,
            loss_rate=loss_rate,
            version=version,
            effective_date="2026-07-01",
        )
    )


def seed():
    db.Base.metadata.drop_all(bind=db.engine)
    db.Base.metadata.create_all(bind=db.engine)
    with db.Session() as s:
        cny = db.Currency(code="CNY", name="人民币", symbol="¥", description="演示结算币种")
        usd = db.Currency(code="USD", name="美元", symbol="$", description="可选外币配置")
        pc = db.Unit(code="PCS", name="件", description="按件计价")
        kg = db.Unit(code="KG", name="千克", description="重量单位")
        mt_gear = db.MaterialType(code="GEAR", name="齿轮/机加工件", description="齿轮、轴类等机械零件")
        mt_std = db.MaterialType(code="STD", name="外购标准件", description="轴承、油封、紧固件")
        mt_asm = db.MaterialType(code="ASSY", name="装配组件", description="自制组件或成品")
        mt_oil = db.MaterialType(code="AUX", name="辅助物料", description="润滑介质等")
        cn = db.Region(code="CN", name="中国", description="演示采购区域")
        s.add_all([cny, usd, pc, kg, mt_gear, mt_std, mt_asm, mt_oil, cn])
        s.commit()

        def part(code, name, desc, mt, unit, price=0.0, shipping=0.0, loss=0.0, mfg=0.0,
                 self_made=0, ptype="PART"):
            p = db.Part(
                part_code=code, name=name, description=desc,
                material_type_id=mt.id, weight=1.0, unit_id=unit.id, currency_id=cny.id,
                is_self_made=self_made, part_type=ptype,
                procurement_price=price, shipping_fee=shipping, unit_loss_rate=loss,
                min_order_qty=1, default_cost=0.0,
            )
            s.add(p)
            s.flush()
            return p

        sun = part("GEAR-SUN-01", "太阳轮", "行星减速器输入侧太阳轮", mt_gear, pc, 68, 6, 0.02, 12)
        planet = part("GEAR-PL-01", "行星轮", "行星架内的行星齿轮", mt_gear, pc, 42, 4, 0.03, 8)
        pin = part("PIN-PL-01", "行星轴", "行星轮支承销轴", mt_gear, pc, 18, 2, 0.01, 2)
        shaft = part("SHAFT-IN-01", "输入轴", "减速器输入轴", mt_gear, pc, 36, 4, 0.02, 6)
        seal = part("SEAL-TC-01", "输入轴油封", "骨架旋转轴唇形密封圈", mt_std, pc, 6, 1, 0.01, 0.5)
        housing = part("HSG-01", "减速器壳体", "铸造壳体外购件", mt_std, pc, 95, 8, 0.02, 6)
        bearing = part("BRG-6205", "深沟球轴承 6205", "标准外购轴承", mt_std, pc, 15, 3, 0.01, 1)
        oil = part("OIL-N46", "N46 抗磨液压油", "装配前润滑介质", mt_oil, kg, 25, 4, 0.02, 0)
        bolt = part("BLT-M6-20", "M6×20 内六角螺栓", "紧固件，按件计价", mt_std, pc, 1.2, 0.4, 0.05, 0.2)

        planetary = part("ASM-PLANET", "行星齿轮组件", "自制裁切的齿轮传动子组件", mt_asm, pc, self_made=1, ptype="SEMI")
        input_shaft = part("ASM-IN-SHAFT", "输入轴组件", "输入轴与油封的子组件", mt_asm, pc, self_made=1, ptype="SEMI")
        reducer = part("RD-100", "RD-100 行星减速器总成", "一级行星减速器成品（合成演示）", mt_asm, pc, self_made=1, ptype="PRODUCT")
        s.commit()

        add_bom(s, planetary, sun, 1.0, 0.0)
        add_bom(s, planetary, planet, 3.0, 0.03)
        add_bom(s, planetary, pin, 3.0, 0.02)
        add_bom(s, input_shaft, shaft, 1.0, 0.02)
        add_bom(s, input_shaft, seal, 2.0, 0.02)
        add_bom(s, reducer, planetary, 1.0, 0.02)
        add_bom(s, reducer, input_shaft, 1.0, 0.01)
        add_bom(s, reducer, housing, 1.0, 0.0)
        add_bom(s, reducer, bearing, 2.0, 0.01)
        add_bom(s, reducer, oil, 0.8, 0.0)
        add_bom(s, reducer, bolt, 8.0, 0.01, version="1.0")
        # 第二版本仅用于在界面展示多版本树；成本引擎按版本隔离。
        add_bom(s, reducer, bolt, 6.0, 0.01, version="1.0-试制")
        s.commit()

        for p, mfg in [(sun, 12), (planet, 8), (pin, 2), (shaft, 6), (seal, 0.5), (housing, 6), (bearing, 1), (oil, 0), (bolt, 0.2)]:
            calculate_part_unit_cost(p.id, manufacturing_cost=mfg)
        asm_planet_cost = calculate_product_cost(planetary.id, labor_cost=45, manufacturing_cost=15, other_cost=5, other_remark="合成演示：装配人工与能耗")
        asm_shaft_cost = calculate_product_cost(input_shaft.id, labor_cost=18, manufacturing_cost=8, other_cost=2, other_remark="合成演示：轴系装配")
        product_cost = calculate_product_cost(reducer.id, labor_cost=80, manufacturing_cost=40, other_cost=15, other_remark="合成演示：总装、检测与包装")
        return {
            "planetary_subassembly": round(asm_planet_cost, 2),
            "input_shaft_subassembly": round(asm_shaft_cost, 2),
            "finished_product": round(product_cost, 2),
        }


if __name__ == "__main__":
    argparse.ArgumentParser(description="重建 RD-100 行星减速器合成演示库").parse_args()
    print(seed())
