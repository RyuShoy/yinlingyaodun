# -*- coding: utf-8 -*-
"""
从官方 logo（applogo.png）裁出盾牌标记，生成应用图标 backend/app.ico

要点：
  1. logo 是"盾牌 + 文字"横版，图标必须方形 → 只取盾牌
  2. 白底转透明
  3. **ICO 内部用传统 BMP(DIB) 格式而非 PNG**：Windows 资源管理器
     对 PNG 压缩的 ICO 兼容性差（只规范支持 256x256 用 PNG），
     小尺寸用 PNG 会导致快捷方式显示成"白纸"默认图标。

用法: backend\.venv\Scripts\python.exe 项目资料\tools\make_icon.py
"""

import struct
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent.parent
LOGO = ROOT / "applogo.png"
OUT_ICO = ROOT / "backend" / "app.ico"
OUT_PREVIEW = ROOT / "项目资料" / "app_icon_preview.png"

SHIELD_BOX = (40, 175, 262, 440)      # logo 中盾牌所在范围
WHITE_CUTOFF = 240                    # 高于此值视为白底
MARGIN_RATIO = 0.13                   # 方形画布留白比例
SIZES = [256, 128, 64, 48, 32, 24, 16]


def load_shield() -> Image.Image:
    """裁出盾牌、白底转透明、居中放进正方形画布"""
    im = Image.open(LOGO).convert("RGBA")
    region = im.crop(SHIELD_BOX)

    px = region.load()
    for y in range(region.height):
        for x in range(region.width):
            r, g, b, a = px[x, y]
            if r >= WHITE_CUTOFF and g >= WHITE_CUTOFF and b >= WHITE_CUTOFF:
                px[x, y] = (r, g, b, 0)

    bbox = region.getbbox()
    if bbox:
        region = region.crop(bbox)

    side = int(max(region.size) * (1 + MARGIN_RATIO * 2))
    canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    canvas.paste(region, ((side - region.width) // 2, (side - region.height) // 2), region)
    return canvas


def bmp_entry(img: Image.Image, size: int) -> bytes:
    """把一张图编码成 ICO 内部的 BMP(DIB) 数据：BITMAPINFOHEADER + BGRA + AND掩码"""
    im = img.resize((size, size), Image.LANCZOS).convert("RGBA")
    px = im.load()

    # 像素数据：自下而上、BGRA
    xor = bytearray()
    for y in range(size - 1, -1, -1):
        for x in range(size):
            r, g, b, a = px[x, y]
            xor += bytes((b, g, r, a))

    # AND 掩码：1bpp，每行按 4 字节对齐（有 alpha 时全 0 即可）
    row = ((size + 31) // 32) * 4
    and_mask = bytes(row * size)

    header = struct.pack(
        "<IiiHHIIiiII",
        40,               # biSize
        size,             # biWidth
        size * 2,         # biHeight（XOR + AND 两张，故为两倍）
        1,                # biPlanes
        32,               # biBitCount
        0,                # biCompression = BI_RGB
        len(xor) + len(and_mask),   # biSizeImage
        0, 0, 0, 0,
    )
    return header + bytes(xor) + and_mask


def write_ico(path: Path, img: Image.Image, sizes) -> None:
    """手写 ICO：所有尺寸都用 BMP，最大兼容"""
    entries = [(s, bmp_entry(img, s)) for s in sizes]

    offset = 6 + 16 * len(entries)
    directory = bytearray()
    body = bytearray()
    for s, data in entries:
        w = 0 if s >= 256 else s
        h = 0 if s >= 256 else s
        directory += struct.pack("<BBBBHHII", w, h, 0, 0, 1, 32, len(data), offset)
        body += data
        offset += len(data)

    path.write_bytes(struct.pack("<HHH", 0, 1, len(entries)) + bytes(directory) + bytes(body))


def main() -> int:
    if not LOGO.is_file():
        print(f"找不到 logo: {LOGO}")
        return 1

    shield = load_shield()
    write_ico(OUT_ICO, shield, SIZES)
    shield.resize((256, 256), Image.LANCZOS).save(OUT_PREVIEW)

    # 自检
    raw = OUT_ICO.read_bytes()
    _, _, n = struct.unpack_from("<HHH", raw, 0)
    kinds = []
    for i in range(n):
        _, _, _, _, _, _, _, off = struct.unpack_from("<BBBBHHII", raw, 6 + i * 16)
        kinds.append("PNG" if raw[off:off + 8] == b"\x89PNG\r\n\x1a\n" else "BMP")

    print(f"logo 尺寸   : {Image.open(LOGO).size}")
    print(f"盾牌裁剪后  : {shield.size[0]} x {shield.size[1]}")
    print(f"已生成图标  : {OUT_ICO}  ({OUT_ICO.stat().st_size} 字节)")
    print(f"  内部尺寸  : {SIZES}")
    print(f"  条目格式  : {kinds}   （应全为 BMP）")
    print(f"已生成预览  : {OUT_PREVIEW}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
