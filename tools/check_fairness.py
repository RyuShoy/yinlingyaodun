# -*- coding: utf-8 -*-
"""
公平性红线自查：扫描作品材料里是否出现学校名称/Logo/指导教师等信息。

规则原文（2026AIC 算法创新赛）：
  （五）公平性：作品材料（作品方案、演示视频、答辩PPT等）中均不得出现
  参赛团队所在学校名称及Logo、指导教师等信息。

扫描对象：.docx（解 zip 取 document.xml）、.html、.md、.txt、.vue
用法: backend\.venv\Scripts\python.exe 项目资料\tools\check_fairness.py
"""

import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent

# 学校/教师相关线索（尽量宽，宁可多报）
PATTERNS = [
    r"[\u4e00-\u9fff]{2,10}大学",
    r"[\u4e00-\u9fff]{2,10}学院",
    r"[\u4e00-\u9fff]{2,10}职业技术学院",
    r"[\u4e00-\u9fff]{2,10}中学",
    r"指导教[师师]",
    r"指导老师",
    r"指导教师",
    r"校徽",
    r"校名",
    r"[Uu]niversity",
    r"[Cc]ollege",
    r"[Ss]chool of",
]

TARGETS = []
for ext in ("*.docx", "*.pptx", "*.html", "*.htm", "*.md", "*.txt", "*.vue", "*.js"):
    TARGETS += list(ROOT.glob(f"**/{ext}"))

# 排除依赖与运行时目录
EXCLUDE = (".venv", "node_modules", "dist", "site-packages", "__pycache__",
           "runtime", "app\\WebView2", "项目资料\\work", "项目资料\\work_tpl",
           "项目资料\\骨架版")


def read_docx(p: Path) -> str:
    """docx 与 pptx 都是 zip；分别取 word/ 与 ppt/ 下的 xml"""
    try:
        with zipfile.ZipFile(p) as z:
            names = z.namelist()
            if p.suffix.lower() == ".pptx":
                parts = [n for n in names
                         if n.startswith("ppt/slides/") and n.endswith(".xml")]
            else:
                parts = [n for n in names
                         if n.startswith("word/") and n.endswith(".xml")]
            text = []
            for n in parts:
                raw = z.read(n).decode("utf-8", "ignore")
                raw = re.sub(r"<[^>]+>", " ", raw)
                text.append(raw)
            return "\n".join(text)
    except Exception as e:
        return f"(读取失败: {e})"


def main() -> int:
    hits = 0
    scanned = 0

    for p in sorted(set(TARGETS)):
        sp = str(p)
        if any(x in sp for x in EXCLUDE):
            continue

        if p.suffix.lower() == ".docx":
            text = read_docx(p)
        else:
            try:
                text = p.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue

        scanned += 1
        for pat in PATTERNS:
            for m in re.finditer(pat, text):
                s = max(0, m.start() - 45)
                ctx = text[s:m.end() + 45].replace("\n", " ")
                ctx = re.sub(r"\s+", " ", ctx)
                # 排除明显的"比赛名/机构名"误报
                if re.search(r"计算机设计大赛|挑战杯|大学生计算机", ctx):
                    continue
                hits += 1
                rel = p.relative_to(ROOT)
                print(f"  [命中] {rel}")
                print(f"         …{ctx}…")
                break   # 每个文件每种模式只报一次

    print("=" * 66)
    print(f"  扫描 {scanned} 个文本类文件，命中 {hits} 处")
    if hits == 0:
        print("  ✅ 未发现学校名称/指导教师等违规信息")
    else:
        print("  [注意] 上面每处都要人工确认是否为本团队学校名称")
    print("=" * 66)
    print()
    print("注意：.pdf 与 .pptx 为二进制，需另行检查（本脚本只覆盖可解压/纯文本）。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
