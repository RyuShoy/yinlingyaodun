# -*- coding: utf-8 -*-
"""
下载 bge-small-zh-v1.5 嵌入模型到项目内缓存（backend/models/huggingface）。

背景：backend/rag/store.py 的 _find_local_model() 先查本地 HF 缓存，查不到就
      联网访问 huggingface.co —— 本机不通，导致 /api/chat/ask 在
      embedder.encode() 处永久卡死（实测 >90s 无响应）。

本机 huggingface.co 不可达，hf-mirror.com 镜像可达，故经镜像下载。

放到项目内而非用户目录 (~/.cache/huggingface) 的原因：
  1. 随项目拷贝即自带模型，换机器不用重下；
  2. 用户目录在工作区之外，受限环境下写入会被拒绝。

下载后由 store.py 的本地缓存探测逻辑直接命中，RAG 即可完全离线运行。

用法: backend\.venv\Scripts\python.exe tools\fetch_bge_model.py
"""

import os
import sys
import time
from pathlib import Path

REPO = "BAAI/bge-small-zh-v1.5"
MIRROR = "https://hf-mirror.com"

ROOT = Path(__file__).resolve().parent.parent.parent
HF_HOME = ROOT / "backend" / "models" / "huggingface"

# huggingface_hub 在 import 时读取这些变量，必须先设
os.environ["HF_ENDPOINT"] = MIRROR
os.environ["HF_HOME"] = str(HF_HOME)
# 新版 huggingface_hub 默认走 Xet 存储后端，镜像的 cas-server 返回 401，
# 大文件（权重）会失败。关掉 Xet，回退到传统的 resolve 下载路径。
os.environ["HF_HUB_DISABLE_XET"] = "1"
# 本机不支持符号链接，用真实文件副本，避免缓存布局告警
os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
os.environ.pop("HF_HUB_OFFLINE", None)
os.environ.pop("TRANSFORMERS_OFFLINE", None)

PATTERNS = [
    "config.json",
    "config_sentence_transformers.json",
    "modules.json",
    "sentence_bert_config.json",
    "model.safetensors",
    "tokenizer.json",
    "tokenizer_config.json",
    "special_tokens_map.json",
    "vocab.txt",
    "1_Pooling/*",
]


def main() -> int:
    print("=" * 62)
    print("  下载 bge-small-zh-v1.5 嵌入模型（项目内缓存）")
    print("=" * 62)
    print(f"  镜像端点: {MIRROR}")
    print(f"  缓存根目录: {HF_HOME}")

    HF_HOME.mkdir(parents=True, exist_ok=True)

    from huggingface_hub import snapshot_download

    t0 = time.time()
    try:
        path = snapshot_download(
            repo_id=REPO,
            endpoint=MIRROR,
            allow_patterns=PATTERNS,
            max_workers=4,
        )
    except Exception as e:
        print(f"\n[失败] {type(e).__name__}: {e}")
        return 1

    snap = Path(path)
    print(f"\n[完成] 耗时 {time.time() - t0:.1f}s")
    print(f"  快照路径: {snap}")

    total = 0
    print("\n  文件清单:")
    for f in sorted(snap.rglob("*")):
        if f.is_file():
            size = f.stat().st_size
            total += size
            print(f"    {size:>12,}  {f.relative_to(snap)}")
    print(f"\n  合计 {total:,} 字节 ({total / 1024 / 1024:.1f} MB)")

    if not (snap / "config.json").exists():
        print("\n[失败] 缺少 config.json")
        return 1

    print("\n[OK] 模型已就位。下一步验证离线可用性：")
    print(f"  set HF_HOME={HF_HOME}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
