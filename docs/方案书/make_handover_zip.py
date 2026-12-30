"""旧入口沿用当前白名单，避免收集本机运行数据。"""
from pathlib import Path
import runpy

if __name__ == "__main__":
    runpy.run_path(str(Path(__file__).resolve().parents[2] / "build_showcase_pkg.py"), run_name="__main__")
