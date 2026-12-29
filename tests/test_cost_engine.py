"""成本引擎 15 项黑盒用例。

测试只使用临时目录和全新 SQLite 数据库，不读取演示数据或 API Key。
覆盖外购件单位成本、父子 BOM 汇总、多级递归、版本隔离、重算与批量入口。
"""

import atexit
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
VARIANT = "fixed"
TMP = Path(tempfile.mkdtemp(prefix="cost_engine_test_"))
atexit.register(shutil.rmtree, TMP, ignore_errors=True)
shutil.copy(ROOT / "database.py", TMP / "database.py")
engine_file = ROOT / "cost_calculation.py"
shutil.copy(engine_file, TMP / "cost_calculation.py")
os.chdir(TMP)
sys.path.insert(0, str(TMP))

import database  # noqa: E402
from cost_calculation import (  # noqa: E402
    calculate_all_parts,
    calculate_part_unit_cost,
    calculate_product_cost,
)


class CostEngineTests(unittest.TestCase):
    def setUp(self):
        database.Base.metadata.drop_all(bind=database.engine)
        database.Base.metadata.create_all(bind=database.engine)
        with database.Session() as sess:
            currency = database.Currency(code="CNY", name="人民币", symbol="¥")
            unit = database.Unit(code="PCS", name="件")
            material = database.MaterialType(code="RAW", name="原材料")
            region = database.Region(code="CN", name="中国")
            sess.add_all([currency, unit, material, region])
            sess.commit()
            self.currency_id = currency.id
            self.unit_id = unit.id
            self.material_id = material.id

    def part(
        self,
        code,
        *,
        price=0.0,
        shipping=0.0,
        loss=0.0,
        default_cost=0.0,
        kind="PART",
    ):
        with database.Session() as sess:
            part = database.Part(
                part_code=code,
                name=code,
                currency_id=self.currency_id,
                unit_id=self.unit_id,
                material_type_id=self.material_id,
                is_self_made=0 if kind == "PART" else 1,
                part_type=kind,
                procurement_price=price,
                shipping_fee=shipping,
                unit_loss_rate=loss,
                default_cost=default_cost,
            )
            sess.add(part)
            sess.commit()
            return part.id

    def bom(self, parent, child, quantity, loss=0.0, version="1.0"):
        with database.Session() as sess:
            sess.add(
                database.BOM(
                    parent_part_id=parent,
                    child_part_id=child,
                    quantity=quantity,
                    loss_rate=loss,
                    version=version,
                )
            )
            sess.commit()

    def saved_cost(self, part_id):
        with database.Session() as sess:
            return sess.query(database.CostItem).filter_by(part_id=part_id).first()

    def test_01_bought_part_formula_and_snapshot(self):
        leaf = self.part("B01", price=100, shipping=12, loss=0.05)
        actual = calculate_part_unit_cost(leaf, manufacturing_cost=8)
        self.assertAlmostEqual(actual, 125.0, places=6)
        saved = self.saved_cost(leaf)
        self.assertAlmostEqual(saved.material_cost, 117.0, places=6)
        self.assertAlmostEqual(saved.manufacturing_cost, 8.0, places=6)
        self.assertAlmostEqual(saved.total_cost, 125.0, places=6)

    def test_02_bought_part_zero_cost(self):
        leaf = self.part("B02")
        actual = calculate_part_unit_cost(leaf, manufacturing_cost=0)
        self.assertAlmostEqual(actual, 0.0, places=6)
        self.assertIsNotNone(self.saved_cost(leaf))

    def test_03_bought_part_decimal_formula(self):
        leaf = self.part("B03", price=19.99, shipping=3.5, loss=0.03)
        actual = calculate_part_unit_cost(leaf, manufacturing_cost=4.25)
        self.assertAlmostEqual(actual, 28.3397, places=6)

    def test_04_bought_part_reuses_saved_manufacturing_cost(self):
        leaf = self.part("B04", price=100, shipping=12, loss=0.05)
        self.assertAlmostEqual(calculate_part_unit_cost(leaf, 8), 125.0, places=6)
        self.assertAlmostEqual(calculate_part_unit_cost(leaf), 125.0, places=6)

    def test_05_one_level_product_matches_formula(self):
        leaf = self.part("B05", price=100, shipping=12, loss=0.05)
        product = self.part("P05", kind="PRODUCT")
        calculate_part_unit_cost(leaf, manufacturing_cost=8)
        self.bom(product, leaf, quantity=2, loss=0.1)
        actual = calculate_product_cost(
            product, labor_cost=20, manufacturing_cost=10, other_cost=5
        )
        # 子件 125；125×2×(1+10%) + 20 + 10 + 5 = 310
        self.assertAlmostEqual(actual, 310.0, places=6)

    def test_06_parent_calculation_keeps_child_snapshot(self):
        leaf = self.part("B06", price=100, shipping=12, loss=0.05)
        product = self.part("P06", kind="PRODUCT")
        calculate_part_unit_cost(leaf, manufacturing_cost=8)
        self.bom(product, leaf, quantity=2, loss=0.1)
        calculate_product_cost(product, labor_cost=20, manufacturing_cost=10, other_cost=5)
        saved = self.saved_cost(leaf)
        self.assertAlmostEqual(saved.total_cost, 125.0, places=6)
        self.assertAlmostEqual(saved.manufacturing_cost, 8.0, places=6)
        self.assertAlmostEqual(saved.shipping_fee, 12.0, places=6)

    def test_07_multi_level_product_matches_formula(self):
        leaf = self.part("B07", price=100, shipping=12, loss=0.05)
        sub = self.part("S07", kind="SEMI")
        product = self.part("P07", kind="PRODUCT")
        self.bom(sub, leaf, quantity=2, loss=0.1)
        self.bom(product, sub, quantity=1, loss=0.05)
        calculate_part_unit_cost(leaf, manufacturing_cost=8)
        self.assertAlmostEqual(
            calculate_product_cost(sub, labor_cost=30, manufacturing_cost=20),
            325.0,
            places=6,
        )
        # 子组件 325；325×1×(1+5%) + 10 + 5 = 356.25
        self.assertAlmostEqual(
            calculate_product_cost(product, labor_cost=10, manufacturing_cost=5),
            356.25,
            places=6,
        )

    def test_08_multi_level_keeps_subassembly_cost(self):
        leaf = self.part("B08", price=100, shipping=12, loss=0.05)
        sub = self.part("S08", kind="SEMI")
        product = self.part("P08", kind="PRODUCT")
        self.bom(sub, leaf, quantity=2, loss=0.1)
        self.bom(product, sub, quantity=1, loss=0.05)
        calculate_part_unit_cost(leaf, manufacturing_cost=8)
        calculate_product_cost(sub, labor_cost=30, manufacturing_cost=20)
        calculate_product_cost(product, labor_cost=10, manufacturing_cost=5)
        self.assertAlmostEqual(self.saved_cost(sub).total_cost, 325.0, places=6)
        self.assertAlmostEqual(self.saved_cost(sub).labor_cost, 30.0, places=6)
        self.assertAlmostEqual(self.saved_cost(sub).manufacturing_cost, 20.0, places=6)

    def test_09_two_children_different_loss_rates(self):
        a = self.part("B09A", price=10)
        b = self.part("B09B", price=5, shipping=1, loss=0.2)
        product = self.part("P09", kind="PRODUCT")
        self.bom(product, a, quantity=2, loss=0.1)
        self.bom(product, b, quantity=3, loss=0.05)
        self.assertAlmostEqual(calculate_part_unit_cost(b, manufacturing_cost=2), 9.0, places=6)
        actual = calculate_product_cost(
            product, labor_cost=4, manufacturing_cost=3, other_cost=1
        )
        # 10×2×1.1 + 9×3×1.05 + 4 + 3 + 1 = 58.35
        self.assertAlmostEqual(actual, 58.35, places=6)

    def test_10_bom_version_is_isolated(self):
        leaf = self.part("B10", price=100, shipping=12, loss=0.05)
        product = self.part("P10", kind="PRODUCT")
        calculate_part_unit_cost(leaf, manufacturing_cost=8)
        self.bom(product, leaf, quantity=2, loss=0.1, version="1.0")
        self.bom(product, leaf, quantity=5, loss=0.0, version="2.0")
        self.assertAlmostEqual(
            calculate_product_cost(
                product, version="2.0", labor_cost=20, manufacturing_cost=10, other_cost=5
            ),
            660.0,
            places=6,
        )
        self.assertAlmostEqual(
            calculate_product_cost(
                product, version="1.0", labor_cost=20, manufacturing_cost=10, other_cost=5
            ),
            310.0,
            places=6,
        )

    def test_11_recalculation_updates_same_snapshot(self):
        leaf = self.part("B11", price=100, shipping=12, loss=0.05)
        product = self.part("P11", kind="PRODUCT")
        calculate_part_unit_cost(leaf, manufacturing_cost=8)
        self.bom(product, leaf, quantity=2, loss=0.1)
        calculate_product_cost(product, labor_cost=20, manufacturing_cost=10, other_cost=5)
        self.assertAlmostEqual(
            calculate_product_cost(product, labor_cost=25, manufacturing_cost=10, other_cost=5),
            315.0,
            places=6,
        )
        with database.Session() as sess:
            count = sess.query(database.CostItem).filter_by(part_id=product).count()
        self.assertEqual(count, 1)

    def test_12_missing_part_returns_none(self):
        self.assertIsNone(calculate_part_unit_cost(999999))
        self.assertIsNone(calculate_product_cost(999999))

    def test_13_product_without_bom_returns_zero(self):
        product = self.part("P13", kind="PRODUCT")
        self.assertAlmostEqual(
            calculate_product_cost(product, labor_cost=0, manufacturing_cost=0),
            0.0,
            places=6,
        )

    def test_14_product_without_bom_uses_default_cost(self):
        product = self.part("P14", kind="PRODUCT", default_cost=35)
        actual = calculate_product_cost(
            product, labor_cost=5, manufacturing_cost=2, other_cost=1
        )
        self.assertAlmostEqual(actual, 43.0, places=6)

    def test_15_calculate_all_parts_reuses_saved_values(self):
        leaf = self.part("B15", price=100, shipping=12, loss=0.05)
        product = self.part("P15", kind="PRODUCT")
        calculate_part_unit_cost(leaf, manufacturing_cost=8)
        self.bom(product, leaf, quantity=2, loss=0.1)
        calculate_product_cost(product, labor_cost=20, manufacturing_cost=10, other_cost=5)
        calculate_all_parts()
        self.assertAlmostEqual(self.saved_cost(leaf).total_cost, 125.0, places=6)
        self.assertAlmostEqual(self.saved_cost(product).total_cost, 310.0, places=6)
        self.assertAlmostEqual(self.saved_cost(product).labor_cost, 20.0, places=6)


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(CostEngineTests)
    result = unittest.TextTestRunner(stream=sys.stderr, verbosity=2).run(suite)
    problems = result.failures + result.errors
    details = []
    for test, trace in problems:
        message = trace.strip().splitlines()[-1]
        details.append({"test": test.id().split(".")[-1], "message": message})
    payload = {
        "variant": VARIANT,
        "tests_run": result.testsRun,
        "passed": result.testsRun - len(problems) - len(result.skipped),
        "failed": len(result.failures),
        "errors": len(result.errors),
        "problems": details,
    }
    print(json.dumps(payload, ensure_ascii=False))
    raise SystemExit(0 if result.wasSuccessful() else 1)
