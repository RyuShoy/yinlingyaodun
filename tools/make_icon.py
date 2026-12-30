"""保留原命令入口，统一调用前端品牌资源导出脚本。"""
import subprocess
from pathlib import Path


def main():
    frontend = Path(__file__).resolve().parents[1] / "frontend"
    subprocess.run(["node", "export-brand.cjs"], cwd=frontend, check=True)


if __name__ == "__main__":
    main()
