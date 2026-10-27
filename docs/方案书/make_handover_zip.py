# -*- coding: utf-8 -*-
"""打包项目为移交压缩包：只读复制，不改动任何本地原件。
排除项均为可重建内容：backend/.venv（pip install -r requirements.txt）、
frontend/node_modules（npm install）、__pycache__/缓存、Word 临时锁文件。"""
import os
import zipfile

WS = r"C:\Users\16021\Desktop\顾及\方向2-银龄药盾"
OUT = os.path.join(WS, "银龄药盾-项目移交包.zip")

EXCLUDE_DIRS = {"node_modules", ".venv", "__pycache__", ".pytest_cache",
                ".mypy_cache", ".idea", ".vscode"}
EXCLUDE_FILE_PREFIXES = ("~$",)

def should_skip_dir(name):
    return name in EXCLUDE_DIRS

def should_skip_file(name):
    return any(name.startswith(p) for p in EXCLUDE_FILE_PREFIXES)

count = 0
total = 0
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
    for root, dirs, files in os.walk(WS):
        rel_root = os.path.relpath(root, WS)
        # 跳过排除目录与压缩包自身所在路径
        dirs[:] = [d for d in dirs
                   if not should_skip_dir(d)
                   and not (rel_root == "." and d == os.path.basename(OUT).replace(".zip", ""))]
        for f in files:
            if f == os.path.basename(OUT):
                continue
            if should_skip_file(f):
                continue
            full = os.path.join(root, f)
            arc = os.path.join("方向2-银龄药盾", rel_root, f) if rel_root != "." else os.path.join("方向2-银龄药盾", f)
            zf.write(full, arc)
            count += 1
            total += os.path.getsize(full)

print("files:", count)
print("uncompressed size: %.1f MB" % (total / 1024 / 1024))
print("zip size: %.1f MB" % (os.path.getsize(OUT) / 1024 / 1024))
print("output:", OUT)
