# -*- coding: utf-8 -*-
"""
把批处理文件从 UTF-8 转成 GBK(cp936) + CRLF。

原因：cmd.exe 按系统 ANSI 代码页（中文 Windows 为 936/GBK）读取 .bat 文件。
      若文件是 UTF-8，中文会乱码，且部分多字节序列会吞掉后面的 ASCII 字符，
      导致命令行被截断、报「不是内部或外部命令」。

用法（在工作区根目录执行，路径用纯 ASCII 相对路径）：
  python tools\to_gbk.py tools/start_all.bat tools/build_frontend.bat
"""

import sys

ENCODINGS_TO_TRY = ["utf-8-sig", "utf-8"]


def convert(path: str) -> None:
    raw = open(path, "rb").read()

    text = None
    for enc in ENCODINGS_TO_TRY:
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        raise SystemExit(f"{path}: 无法按 UTF-8 解码，可能是已经是 GBK，跳过")

    # 统一换行，再以 CRLF 写出
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    with open(path, "w", encoding="gbk", newline="\r\n") as f:
        f.write(normalized)

    # 回读校验
    check = open(path, "rb").read().decode("gbk")
    ok = "\ufffd" not in check and "\n" not in check.replace("\r\n", "")
    print(f"  已转换 {path}  ->  GBK + CRLF  ({len(raw)} -> {len(open(path,'rb').read())} 字节)  校验: {'OK' if ok else '有异常'}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        raise SystemExit(1)
    for p in sys.argv[1:]:
        convert(p)
