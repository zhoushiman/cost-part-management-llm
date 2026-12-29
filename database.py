# database.py
import os
from sqlalchemy import create_engine, Column, Integer, String, Float, ForeignKey, Text, UniqueConstraint, DateTime, event
from sqlalchemy.orm import declarative_base
from sqlalchemy.orm import relationship, sessionmaker, joinedload
from datetime import datetime

Base = declarative_base()

# ---------- 基础配置表（增强：含创建时间） ----------
class Currency(Base):
    __tablename__ = 'currencies'
    id = Column(Integer, primary_key=True)
    code = Column(String(3), unique=True, nullable=False)
    name = Column(String(50))
    symbol = Column(String(10))
    description = Column(String(200))
    created_at = Column(DateTime, default=datetime.now)  # 新增

class Unit(Base):
    __tablename__ = 'units'
    id = Column(Integer, primary_key=True)
    code = Column(String(10), unique=True, nullable=False)
    name = Column(String(50))
    description = Column(String(200))
    created_at = Column(DateTime, default=datetime.now)

class Region(Base):
    __tablename__ = 'regions'
    id = Column(Integer, primary_key=True)
    code = Column(String(10), unique=True, nullable=False)
    name = Column(String(50))
    description = Column(String(200))
    created_at = Column(DateTime, default=datetime.now)

class MaterialType(Base):
    __tablename__ = 'material_types'
    id = Column(Integer, primary_key=True)
    code = Column(String(20), unique=True, nullable=False)
    name = Column(String(50))
    description = Column(String(200))
    created_at = Column(DateTime, default=datetime.now)

# ---------- 主数据：零件 ----------
class Part(Base):
    __tablename__ = 'parts'
    id = Column(Integer, primary_key=True)
    part_code = Column(String(50), unique=True, nullable=False)
    name = Column(String(100))
    description = Column(Text)
    material_type_id = Column(Integer, ForeignKey('material_types.id'))
    weight = Column(Float)
    unit_id = Column(Integer, ForeignKey('units.id'))
    currency_id = Column(Integer, ForeignKey('currencies.id'))
    # 零件类型：True=自制件，False=外购件
    is_self_made = Column(Integer, default=1)  # 1=自制，0=外购
    # 零件类型：成品/半成品/零件
    part_type = Column(String(20), default='PART')  # PRODUCT=成品, SEMI=半成品, PART=零件
    # 外购件成本字段
    procurement_price = Column(Float, default=0.0)      # 采购价
    shipping_fee = Column(Float, default=0.0)           # 运输费
    unit_loss_rate = Column(Float, default=0.0)         # 损耗率
    min_order_qty = Column(Integer, default=1)         # 最低采购量
    # 备注
    remark = Column(Text)
    # 兼容旧字段
    default_cost = Column(Float)
    created_at = Column(DateTime, default=datetime.now)

    material_type = relationship('MaterialType')
    unit = relationship('Unit')
    currency = relationship('Currency')

# ---------- 事务数据：BOM ----------
class BOM(Base):
    __tablename__ = 'boms'
    id = Column(Integer, primary_key=True)
    parent_part_id = Column(Integer, ForeignKey('parts.id'), nullable=False)
    child_part_id = Column(Integer, ForeignKey('parts.id'), nullable=False)
    quantity = Column(Float, nullable=False)
    loss_rate = Column(Float, default=0.0)  # 损耗率 (如 0.05 表示5%)
    version = Column(String(20), default='1.0')
    effective_date = Column(String(20))
    created_at = Column(DateTime, default=datetime.now)

    parent = relationship('Part', foreign_keys=[parent_part_id])
    child = relationship('Part', foreign_keys=[child_part_id])

    __table_args__ = (UniqueConstraint('parent_part_id', 'child_part_id', 'version', name='unique_bom'),)

# ---------- 报告数据：成本项 ----------
class CostItem(Base):
    __tablename__ = 'cost_items'
    id = Column(Integer, primary_key=True)
    part_id = Column(Integer, ForeignKey('parts.id'), nullable=False)
    currency_id = Column(Integer, ForeignKey('currencies.id'))
    # 外购件成本
    procurement_price = Column(Float, default=0.0)     # 采购价
    shipping_fee = Column(Float, default=0.0)         # 运输费
    unit_loss_rate = Column(Float, default=0.0)       # 损耗率
    # 整机成本项
    labor_cost = Column(Float, default=0.0)            # 人工（工人工资等）
    manufacturing_cost = Column(Float, default=0.0)  # 制造费用（设备维护等）
    other_cost = Column(Float, default=0.0)           # 其他费用
    other_remark = Column(Text)                        # 其他费用备注
    # 汇总
    material_cost = Column(Float, default=0.0)         # 物料成本
    total_cost = Column(Float, default=0.0)            # 总成本
    calculated_date = Column(String(20))
    created_at = Column(DateTime, default=datetime.now)

    part = relationship('Part')
    currency = relationship('Currency')

# ---------- 数据库引擎与会话 ----------
# 可用 COST_DATABASE_URL 指向其他 SQLAlchemy 数据库；默认即仓库根目录的演示 SQLite。
DATABASE_URL = os.getenv("COST_DATABASE_URL", "sqlite:///cost_management.db")
_connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, echo=False, connect_args=_connect_args)

if DATABASE_URL.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

Base.metadata.create_all(engine)
Session = sessionmaker(bind=engine, expire_on_commit=False)  # 防止对象脱离
