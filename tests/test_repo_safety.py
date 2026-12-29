from __future__ import annotations

import re
import sqlite3
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class RepoSafetyTests(unittest.TestCase):
    def test_no_hardcoded_model_key_in_python_sources(self):
        patterns = [
            re.compile(r"[0-9a-fA-F]{32}\.[0-9A-Za-z]{10,}"),
            re.compile(r"sk-[A-Za-z0-9_-]{16,}"),
        ]
        for path in list(ROOT.glob("*.py")) + list((ROOT / "pages").glob("*.py")):
            text = path.read_text(encoding="utf-8")
            for pattern in patterns:
                self.assertIsNone(pattern.search(text), f"疑似硬编码密钥：{path.name}")
        llm = (ROOT / "pages" / "llm_assistant.py").read_text(encoding="utf-8")
        self.assertIn('os.getenv("ZHIPU_API_KEY"', llm)
        self.assertNotIn("Bearer <", llm)

    def test_secret_files_are_ignored(self):
        ignored = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
        self.assertIn(".streamlit/secrets.toml", ignored)
        self.assertIn(".env", ignored)

    def test_demo_database_is_synthetic_multi_level_bom(self):
        with sqlite3.connect(ROOT / "cost_management.db") as con:
            self.assertEqual(con.execute("select count(*) from parts").fetchone()[0], 12)
            self.assertEqual(con.execute("select count(*) from boms").fetchone()[0], 12)
            self.assertEqual(con.execute("select count(*) from cost_items").fetchone()[0], 12)
            product = con.execute(
                "select p.part_code, c.total_cost from parts p join cost_items c on c.part_id=p.id "
                "where p.part_code='RD-100'"
            ).fetchone()
            self.assertEqual(product[0], "RD-100")
            self.assertAlmostEqual(product[1], 814.0, places=2)

    def test_runtime_llm_source_has_security_guards(self):
        llm = (ROOT / "pages" / "llm_assistant.py").read_text(encoding="utf-8")
        self.assertIn("BOM.parent_part_id", llm)
        self.assertNotIn("b.parent_id", llm)
        self.assertIn("html.escape", llm)
        self.assertIn("build_request_messages", llm)


if __name__ == "__main__":
    unittest.main()
