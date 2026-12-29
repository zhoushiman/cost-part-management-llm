"""用 Streamlit AppTest 加载七个页面；不点击写入按钮、不调用外部模型。"""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from streamlit.testing.v1 import AppTest  # noqa: E402


def main() -> int:
    pages = ["home", "config", "parts", "bom", "cost", "metadata", "llm"]
    failed = False
    for page in pages:
        at = AppTest.from_file("app.py", default_timeout=30)
        at.session_state["current_page"] = page
        try:
            at.run()
            errors = [str(exc.value) for exc in at.exception]
        except Exception as exc:  # pragma: no cover - diagnostic path
            errors = [f"{type(exc).__name__}: {exc}"]
        print(f"{page:10} {'OK' if not errors else 'ERROR'} {errors[:2]}")
        failed = failed or bool(errors)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
