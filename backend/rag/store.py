"""
RAG知识库 - 向量存储
药品知识与老年用药安全文档 → bge-small-zh嵌入 → ChromaDB
"""

import re
from pathlib import Path
from typing import List, Dict, Any

from core.config import settings

_EMBEDDER = None
_COLLECTION = None
_LOADED = False


def _candidate_caches():
    """按优先级列出可能的 HF 缓存根目录。

    1. 项目内缓存 backend/models/huggingface —— 随项目拷贝即自带模型
    2. 环境变量 HF_HOME 指定的位置
    3. 用户目录默认位置 ~/.cache/huggingface
    """
    import os

    bases = [
        settings.BASE_DIR / "models" / "huggingface",
        Path(os.environ["HF_HOME"]) if os.environ.get("HF_HOME") else None,
        Path.home() / ".cache" / "huggingface",
    ]
    seen = []
    for b in bases:
        if b is not None and b not in seen:
            seen.append(b)
    return seen


def _find_local_model(model_name: str) -> str:
    """优先使用本地缓存的模型，避免联网；都找不到才返回仓库名交给上层处理"""
    pattern = "models--" + model_name.replace("/", "--")
    for base in _candidate_caches():
        snapshots_dir = base / "hub" / pattern / "snapshots"
        if not snapshots_dir.exists():
            continue
        for snap in sorted(snapshots_dir.iterdir()):
            if (snap / "config.json").exists():
                return str(snap)
    return model_name


class EmbedderUnavailable(RuntimeError):
    """嵌入模型不可用（本地缓存缺失且无法联网下载）"""


def _get_embedder():
    global _EMBEDDER
    if _EMBEDDER is not None:
        return _EMBEDDER

    import os

    from sentence_transformers import SentenceTransformer

    model_path = _find_local_model(settings.EMBEDDING_MODEL)
    is_local_dir = Path(model_path).is_dir()

    if is_local_dir:
        _EMBEDDER = SentenceTransformer(model_path)
        return _EMBEDDER

    # 本地缓存没有模型，只能联网；下载不下来就明确报错，
    # 而不是让调用方无限期卡在下载上
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
    try:
        _EMBEDDER = SentenceTransformer(settings.EMBEDDING_MODEL)
    except Exception as e:
        raise EmbedderUnavailable(
            f"嵌入模型 {settings.EMBEDDING_MODEL} 本地缓存缺失且无法下载（{type(e).__name__}）。"
            f"请运行 tools/fetch_bge_model.py 获取模型，或把已下载的模型放到 "
            f"{settings.BASE_DIR / 'models' / 'huggingface' / 'hub'} 下。"
        ) from e
    return _EMBEDDER


def _get_store():
    global _COLLECTION
    if _COLLECTION is None:
        import chromadb
        client = chromadb.PersistentClient(path=str(settings.CHROMA_PERSIST_DIR))
        _COLLECTION = client.get_or_create_collection("drug_knowledge")
    return _COLLECTION


def _load_knowledge_docs() -> List[Dict[str, str]]:
    docs = []
    for f in sorted(settings.KNOWLEDGE_DIR.glob("*.md")):
        content = f.read_text(encoding="utf-8")
        docs.append({"source": f.name, "content": content})
    import json
    drugs_file = settings.DATA_DIR / "drugs.json"
    if drugs_file.exists():
        drugs = json.loads(drugs_file.read_text(encoding="utf-8"))["drugs"]
        for d in drugs:
            lines = [
                f"## {d['name']}" + (f"（{d['brand']}）" if d.get("brand") else ""),
                f"类别：{d['category']}（{d.get('class_name','')}）",
                f"成分：{'、'.join(d['ingredients'])}",
                f"用法用量：{d['usage']}",
                f"服用时机：{d['timing']}",
                f"老年用药注意：{d['elderly_notes']}",
                f"常见不良反应：{d['common_effects']}",
                f"漏服处理：{d['missed_dose']}",
            ]
            docs.append({"source": d["name"], "content": "\n".join(lines)})
    return docs


def _split_segments(content: str, source: str) -> List[Dict[str, str]]:
    segments = []
    blocks = re.split(r"\n(?=#{1,3}\s)", content)
    for block in blocks:
        block = block.strip()
        if not block:
            continue
        title = block.split("\n")[0].lstrip("# ").strip()
        chunks = [block[i:i + 500] for i in range(0, len(block), 500)]
        for j, chunk in enumerate(chunks):
            if len(chunk.strip()) < 20:
                continue
            segments.append({
                "id": f"{source}::{title}::{j}",
                "text": chunk,
                "source": source,
                "title": title,
            })
    return segments


def initialize(force: bool = False) -> int:
    global _LOADED
    store = _get_store()
    if _LOADED and not force and store.count() > 0:
        return store.count()
    docs = _load_knowledge_docs()
    segments = []
    for doc in docs:
        segments.extend(_split_segments(doc["content"], doc["source"]))
    existing = set()
    if store.count() > 0:
        existing = set(store.get()["ids"])
    new_segments = [s for s in segments if s["id"] not in existing]
    if new_segments:
        try:
            embedder = _get_embedder()
        except EmbedderUnavailable as e:
            # 模型缺失时不阻断服务启动：已入库的向量仍可检索
            print(f"[RAG] {e}")
            print(f"[RAG] 跳过 {len(new_segments)} 个新知识段的向量化，沿用已入库数据")
            _LOADED = True
            return store.count()
        batch = 64
        for i in range(0, len(new_segments), batch):
            part = new_segments[i:i + batch]
            vectors = embedder.encode([p["text"] for p in part], normalize_embeddings=True).tolist()
            store.add(
                ids=[p["id"] for p in part],
                documents=[p["text"] for p in part],
                metadatas=[{"source": p["source"], "title": p["title"]} for p in part],
                embeddings=vectors,
            )
    _LOADED = True
    return store.count()


def query(question: str, top_k: int = None) -> List[Dict[str, Any]]:
    store = _get_store()
    if store.count() == 0:
        initialize()
    try:
        embedder = _get_embedder()
    except EmbedderUnavailable as e:
        # 无法把问题向量化 → 返回空命中，由上层降级为模板回答，
        # 而不是让请求无限期挂起
        print(f"[RAG] 检索不可用: {e}")
        return []
    vector = embedder.encode([question], normalize_embeddings=True).tolist()[0]
    results = store.query(query_embeddings=[vector], n_results=top_k or settings.RAG_TOP_K)
    hits = []
    for i in range(len(results["ids"][0])):
        hits.append({
            "id": results["ids"][0][i],
            "text": results["documents"][0][i],
            "source": results["metadatas"][0][i].get("source", ""),
            "title": results["metadatas"][0][i].get("title", ""),
            "distance": results["distances"][0][i],
        })
    return hits
