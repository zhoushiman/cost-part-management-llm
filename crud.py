# crud.py
from database import Session, Currency, Unit, Region, MaterialType
from sqlalchemy.orm import joinedload
import datetime
from sqlalchemy import or_

# ==================== 货币（完整 CRUD） ====================
def create_currency(code, name, symbol, description=''):
    with Session() as sess:
        curr = Currency(code=code, name=name, symbol=symbol, description=description)
        sess.add(curr)
        sess.commit()
        sess.refresh(curr)
        return curr

def get_all_currencies():
    with Session() as sess:
        return sess.query(Currency).all()

def get_currency_by_id(curr_id):
    with Session() as sess:
        return sess.query(Currency).filter_by(id=curr_id).first()

def update_currency(curr_id, code=None, name=None, symbol=None, description=None):
    with Session() as sess:
        curr = sess.query(Currency).filter_by(id=curr_id).first()
        if curr:
            if code is not None: curr.code = code
            if name is not None: curr.name = name
            if symbol is not None: curr.symbol = symbol
            if description is not None: curr.description = description
            sess.commit()
            sess.refresh(curr)
        return curr

def delete_currency(curr_id):
    with Session() as sess:
        curr = sess.query(Currency).filter_by(id=curr_id).first()
        if curr:
            if sess.query(Part.id).filter_by(currency_id=curr_id).first() or sess.query(CostItem.id).filter_by(currency_id=curr_id).first():
                return False
            sess.delete(curr)
            sess.commit()
            return True
        return False

# ==================== 单位（完整 CRUD） ====================
def create_unit(code, name, description=''):
    with Session() as sess:
        u = Unit(code=code, name=name, description=description)
        sess.add(u)
        sess.commit()
        sess.refresh(u)
        return u

def get_all_units():
    with Session() as sess:
        return sess.query(Unit).all()

def get_unit_by_id(unit_id):
    with Session() as sess:
        return sess.query(Unit).filter_by(id=unit_id).first()

def update_unit(unit_id, code=None, name=None, description=None):
    with Session() as sess:
        u = sess.query(Unit).filter_by(id=unit_id).first()
        if u:
            if code is not None: u.code = code
            if name is not None: u.name = name
            if description is not None: u.description = description
            sess.commit()
            sess.refresh(u)
        return u

def delete_unit(unit_id):
    with Session() as sess:
        u = sess.query(Unit).filter_by(id=unit_id).first()
        if u:
            if sess.query(Part.id).filter_by(unit_id=unit_id).first():
                return False
            sess.delete(u)
            sess.commit()
            return True
        return False


# ==================== 物料类型（完整 CRUD） ====================
def create_material_type(code, name, description=''):
    with Session() as sess:
        mt = MaterialType(code=code, name=name, description=description)
        sess.add(mt)
        sess.commit()
        sess.refresh(mt)
        return mt

def get_all_material_types():
    with Session() as sess:
        return sess.query(MaterialType).all()

def get_material_type_by_id(mt_id):
    with Session() as sess:
        return sess.query(MaterialType).filter_by(id=mt_id).first()

def update_material_type(mt_id, code=None, name=None, description=None):
    with Session() as sess:
        mt = sess.query(MaterialType).filter_by(id=mt_id).first()
        if mt:
            if code is not None: mt.code = code
            if name is not None: mt.name = name
            if description is not None: mt.description = description
            sess.commit()
            sess.refresh(mt)
        return mt

def delete_material_type(mt_id):
    with Session() as sess:
        mt = sess.query(MaterialType).filter_by(id=mt_id).first()
        if mt:
            if sess.query(Part.id).filter_by(material_type_id=mt_id).first():
                return False
            sess.delete(mt)
            sess.commit()
            return True
        return False

def get_material_type_by_id(mt_id):
    with Session() as sess:
        return sess.query(MaterialType).filter_by(id=mt_id).first()

# ==================== 区域 ====================
def create_region(code, name, description=''):
    with Session() as sess:
        r = Region(code=code, name=name, description=description)
        sess.add(r)
        sess.commit()
        sess.refresh(r)
        return r

def get_all_regions():
    with Session() as sess:
        return sess.query(Region).all()

def get_region_by_id(region_id):
    with Session() as sess:
        return sess.query(Region).filter_by(id=region_id).first()

def update_region(region_id, code=None, name=None, description=None):
    with Session() as sess:
        r = sess.query(Region).filter_by(id=region_id).first()
        if r:
            if code is not None: r.code = code
            if name is not None: r.name = name
            if description is not None: r.description = description
            sess.commit()
            sess.refresh(r)
        return r

def delete_region(region_id):
    with Session() as sess:
        r = sess.query(Region).filter_by(id=region_id).first()
        if r:
            sess.delete(r)
            sess.commit()
            return True
        return False
    
    
# ==================== 零件主数据（完整 CRUD + 搜索 + 分页） ====================
from database import Part

def create_part(part_code, name, description, material_type_id, weight, unit_id, currency_id,
                is_self_made=1, part_type='PART',
                procurement_price=0.0, shipping_fee=0.0,
                unit_loss_rate=0.0, min_order_qty=1, default_cost=0):
    with Session() as sess:
        existing = sess.query(Part).filter_by(part_code=part_code).first()
        if existing:
            raise ValueError(f"零件编码 {part_code} 已存在！")
        part = Part(
            part_code=part_code, name=name, description=description,
            material_type_id=material_type_id, weight=weight,
            unit_id=unit_id, currency_id=currency_id,
            is_self_made=is_self_made,
            part_type=part_type,
            procurement_price=procurement_price,
            shipping_fee=shipping_fee,
            unit_loss_rate=unit_loss_rate,
            min_order_qty=min_order_qty,
            default_cost=default_cost
        )
        sess.add(part)
        sess.commit()
        sess.refresh(part)
        return part

def get_part_by_id(part_id):
    with Session() as sess:
        return sess.query(Part).options(
            joinedload(Part.material_type),
            joinedload(Part.unit),
            joinedload(Part.currency)
        ).filter_by(id=part_id).first()

def get_part_by_code(code):
    with Session() as sess:
        return sess.query(Part).options(
            joinedload(Part.material_type),
            joinedload(Part.unit),
            joinedload(Part.currency)
        ).filter_by(part_code=code).first()

def get_all_parts():
    with Session() as sess:
        return sess.query(Part).options(
            joinedload(Part.material_type),
            joinedload(Part.unit),
            joinedload(Part.currency)
        ).all()

def search_parts(keyword=None, material_type_id=None, page=1, per_page=10):
    """
    搜索零件（支持分页）
    - keyword: 在 part_code 或 name 中模糊匹配
    - material_type_id: 精确筛选物料类型
    - page: 页码（从1开始）
    - per_page: 每页数量
    返回 (items, total_count)
    """
    with Session() as sess:
        query = sess.query(Part).options(
            joinedload(Part.material_type),
            joinedload(Part.unit),
            joinedload(Part.currency)
        )
        # 关键词搜索
        if keyword:
            keyword = f"%{keyword}%"
            query = query.filter(or_(Part.part_code.like(keyword), Part.name.like(keyword)))
        # 物料类型筛选
        if material_type_id:
            query = query.filter(Part.material_type_id == material_type_id)
        
        total = query.count()
        # 分页
        offset = (page - 1) * per_page
        items = query.offset(offset).limit(per_page).all()
        return items, total

def update_part(part_id, **kwargs):
    with Session() as sess:
        part = sess.query(Part).filter_by(id=part_id).first()
        if part:
            for key, value in kwargs.items():
                if hasattr(part, key):
                    setattr(part, key, value)
            sess.commit()
            sess.refresh(part)
        return part

def delete_part(part_id):
    with Session() as sess:
        part = sess.query(Part).filter_by(id=part_id).first()
        if part:
            # 保留引用完整性：被 BOM 或成本快照引用时拒绝删除，避免留下孤立记录。
            used_by_bom = sess.query(BOM.id).filter(
                or_(BOM.parent_part_id == part_id, BOM.child_part_id == part_id)
            ).first()
            has_cost = sess.query(CostItem.id).filter_by(part_id=part_id).first()
            if used_by_bom or has_cost:
                return False
            sess.delete(part)
            sess.commit()
            return True
        return False
    

# ==================== BOM（物料清单）管理 ====================
from database import BOM, Part
from sqlalchemy.orm import joinedload
import datetime

def create_bom(parent_part_id, child_part_id, quantity, version='1.0', loss_rate=0.0):
    with Session() as sess:
        # 同一版本中不能重复同一父子件；不同 BOM 版本允许使用同一对父子件。
        existing = sess.query(BOM).filter_by(
            parent_part_id=parent_part_id,
            child_part_id=child_part_id,
            version=version
        ).first()
        if existing:
            raise ValueError("该BOM关系已存在！")
        # 防止循环引用：检查 child 的子孙中是否包含 parent
        if is_ancestor(child_part_id, parent_part_id, sess):
            raise ValueError("禁止循环引用！子零件不能是父零件的祖先。")
        bom = BOM(
            parent_part_id=parent_part_id,
            child_part_id=child_part_id,
            quantity=quantity,
            loss_rate=loss_rate,
            version=version,
            effective_date=datetime.date.today().isoformat()
        )
        sess.add(bom)
        sess.commit()
        sess.refresh(bom)
        return bom

def get_boms_for_parent(parent_part_id, version=None):
    with Session() as sess:
        query = sess.query(BOM).options(
            joinedload(BOM.child).joinedload(Part.material_type),
            joinedload(BOM.child).joinedload(Part.unit),
            joinedload(BOM.parent)
        ).filter_by(parent_part_id=parent_part_id)
        if version:
            query = query.filter_by(version=version)
        return query.all()

def get_bom_by_id(bom_id):
    """获取单个BOM记录"""
    with Session() as sess:
        return sess.query(BOM).filter_by(id=bom_id).first()

def delete_bom(bom_id):
    with Session() as sess:
        bom = sess.query(BOM).filter_by(id=bom_id).first()
        if bom:
            sess.delete(bom)
            sess.commit()
            return True
        return False

def update_bom(bom_id, quantity=None, version=None, loss_rate=None):
    with Session() as sess:
        bom = sess.query(BOM).filter_by(id=bom_id).first()
        if bom:
            if quantity is not None:
                bom.quantity = quantity
            if version is not None:
                bom.version = version
            if loss_rate is not None:
                bom.loss_rate = loss_rate
            sess.commit()
            sess.refresh(bom)
        return bom

def get_all_versions_for_parent(parent_part_id):
    """获取父零件的所有BOM版本列表"""
    with Session() as sess:
        versions = sess.query(BOM.version).filter_by(parent_part_id=parent_part_id).distinct().all()
        return [v[0] for v in versions]

def is_ancestor(ancestor_id, descendant_id, sess):
    """沿父→子边遍历：ancestor_id 是否能到达 descendant_id。

    新增 parent -> child 前调用 ``is_ancestor(child, parent)``：
    若从 child 已经能到达 parent，再添加该边会形成环，必须拒绝。
    """
    if ancestor_id == descendant_id:
        return True
    seen = set()
    stack = [ancestor_id]
    while stack:
        current = stack.pop()
        if current in seen:
            continue
        seen.add(current)
        children = sess.query(BOM.child_part_id).filter_by(parent_part_id=current).all()
        for (child_id,) in children:
            if child_id == descendant_id:
                return True
            stack.append(child_id)
    return False

def get_bom_tree(part_id, version=None, depth=0, max_depth=10):
    """递归获取BOM树（用于可视化）"""
    if depth > max_depth:
        return []
    version = version or '1.0'
    with Session() as sess:
        boms = sess.query(BOM).options(
            joinedload(BOM.child).joinedload(Part.material_type),
            joinedload(BOM.child).joinedload(Part.unit)
        ).filter_by(parent_part_id=part_id, version=version).all()
        tree = []
        for bom in boms:
            child = bom.child
            if not child:
                continue
            subtree = get_bom_tree(child.id, version, depth+1, max_depth)
            tree.append({
                "part": child,
                "quantity": bom.quantity,
                "loss_rate": bom.loss_rate if bom.loss_rate else 0.0,
                "version": bom.version,
                "children": subtree
            })
        return tree


def get_bom_tree_with_bom_id(part_id, version=None, depth=0, max_depth=10):
    """递归获取BOM树（包含bom_id，用于编辑删除）"""
    if depth > max_depth:
        return []
    version = version or '1.0'
    with Session() as sess:
        boms = sess.query(BOM).options(
            joinedload(BOM.child).joinedload(Part.material_type),
            joinedload(BOM.child).joinedload(Part.unit)
        ).filter_by(parent_part_id=part_id, version=version).all()
        tree = []
        for bom in boms:
            child = bom.child
            if not child:
                continue
            subtree = get_bom_tree_with_bom_id(child.id, version, depth+1, max_depth)
            tree.append({
                "bom_id": bom.id,
                "part": child,
                "quantity": bom.quantity,
                "loss_rate": bom.loss_rate if bom.loss_rate else 0.0,
                "version": bom.version,
                "children": subtree
            })
        return tree
    
    
# ==================== 成本项管理 ====================
from database import CostItem

def get_cost_by_part(part_id):
    with Session() as sess:
        return sess.query(CostItem).filter_by(part_id=part_id).first()

def get_all_cost_items():
    with Session() as sess:
        return sess.query(CostItem).options(
            joinedload(CostItem.part),
            joinedload(CostItem.currency)
        ).all()

def save_cost_item(part_id, currency_id, material_cost=0.0, manufacturing_cost=0.0,
                   other_cost=0.0, labor_cost=0.0,
                   procurement_price=0.0, shipping_fee=0.0, unit_loss_rate=0.0):
    """保存/更新成本快照；字段与 CostItem 模型保持一致。"""
    with Session() as sess:
        total = material_cost + labor_cost + manufacturing_cost + other_cost

        existing = sess.query(CostItem).filter_by(part_id=part_id).first()
        if existing:
            existing.currency_id = currency_id
            existing.procurement_price = procurement_price
            existing.manufacturing_cost = manufacturing_cost
            existing.shipping_fee = shipping_fee
            existing.unit_loss_rate = unit_loss_rate
            existing.labor_cost = labor_cost
            existing.material_cost = material_cost
            existing.other_cost = other_cost
            existing.total_cost = total
            existing.calculated_date = datetime.date.today().isoformat()
        else:
            cost = CostItem(
                part_id=part_id,
                currency_id=currency_id,
                procurement_price=procurement_price,
                manufacturing_cost=manufacturing_cost,
                shipping_fee=shipping_fee,
                unit_loss_rate=unit_loss_rate,
                labor_cost=labor_cost,
                material_cost=material_cost,
                other_cost=other_cost,
                total_cost=total,
                calculated_date=datetime.date.today().isoformat()
            )
            sess.add(cost)
            existing = cost
        sess.commit()
        sess.refresh(existing)
        return existing

def delete_cost_item(part_id):
    with Session() as sess:
        cost = sess.query(CostItem).filter_by(part_id=part_id).first()
        if cost:
            sess.delete(cost)
            sess.commit()
            return True
        return False
