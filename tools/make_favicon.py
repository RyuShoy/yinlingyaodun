# -*- coding: utf-8 -*-
"""
把 logo 盾牌内嵌为网页 favicon（data URI），让应用窗口/任务栏图标
与桌面快捷方式保持一致。

用法: backend\.venv\Scripts\python.exe 项目资料\tools\make_favicon.py
"""

import base64
import io
import re
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent.parent
LOGO = ROOT / "applogo.png"
INDEX = ROOT / "frontend" / "index.html"
ICON_SIZE = 64
SHIELD_BOX = (55, 188, 250, 427)     # logo 里盾牌的精确范围


def main() -> int:
    if not LOGO.is_file():
        print(f"找不到 logo: {LOGO}")
        return 1

    im = Image.open(LOGO).convert("RGBA").crop(SHIELD_BOX)

    # 白底转透明
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if r >= 240 and g >= 240 and b >= 240:
                px[x, y] = (r, g, b, 0)

    # 居中放进正方形并缩到 64x64
    side = max(im.width, im.height)
    canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    canvas.paste(im, ((side - im.width) // 2, (side - im.height) // 2), im)
    canvas = canvas.resize((ICON_SIZE, ICON_SIZE), Image.LANCZOS)

    buf = io.BytesIO()
    canvas.save(buf, format="PNG", optimize=True)
    b64 = base64.b64encode(buf.getvalue()).decode()

    html = INDEX.read_text(encoding="utf-8")
    new_link = f'<link rel="icon" type="image/png" href="data:image/png;base64,{b64}" />'
    # 注意：原标签是内联 SVG，内容里含 ">"，必须用非贪婪 + DOTALL
    html2, n = re.subn(r'<link\s+rel="icon".*?/>', new_link, html, count=1, flags=re.S)

    if n == 0:
        print("未找到 <link rel=\"icon\"> 标签，未修改")
        return 1

    INDEX.write_text(html2, encoding="utf-8")
    print(f"已内嵌 favicon 到: {INDEX}")
    print(f"  PNG 大小: {len(buf.getvalue())} 字节, base64 {len(b64)} 字符")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
