"""
算法与资产指标接口（供前端「算法仪表盘」页实时读数）

设计原则：所有数字都从真实数据源现算，不硬编码。
  - 药品库/规则/知识库规模  → 现场读文件与向量库
  - 延迟                    → 现场跑基准，取多次测量的中位数
  - 全量评估结论            → 读 docs/算法量化评估.md 里已跑过的结论，
                              标注为「离线全量评估」并附脚本路径，避免与实时数混淆
"""

import json
import os
import statistics
import time
from pathlib import Path
from typing import Any, Dict, List

from fastapi import APIRouter

from core.config import settings

router = APIRouter(tags=["metrics"])


def _count_drugs() -> int:
    with open(settings.DATA_DIR / "drugs.json", encoding="utf-8") as f:
        return len(json.load(f)["drugs"])


def _load_rules() -> Dict[str, Any]:
    with open(settings.DATA_DIR / "interactions.json", encoding="utf-8") as f:
        return json.load(f)


def _count_knowledge_docs() -> int:
    return len(list(settings.KNOWLEDGE_DIR.glob("*.md")))


def _count_vector_segments() -> int:
    """直接读 ChromaDB 计数，不加载嵌入模型（保证该接口轻量快速）"""
    try:
        import chromadb

        client = chromadb.PersistentClient(path=str(settings.CHROMA_PERSIST_DIR))
        return client.get_collection("drug_knowledge").count()
    except Exception:
        return 0


def _bench(fn, repeat: int = 20) -> float:
    """跑 repeat 次取中位数，单位毫秒"""
    samples: List[float] = []
    for _ in range(repeat):
        t0 = time.perf_counter()
        fn()
        samples.append((time.perf_counter() - t0) * 1000)
    return round(statistics.median(samples), 3)


def _measure_latency() -> Dict[str, Any]:
    """现场基准：药品匹配 / 冲突检测"""
    out: Dict[str, Any] = {"samples": 20}
    try:
        from core.drug_matcher import DrugMatcher
        from models.interaction_checker import InteractionChecker

        matcher = DrugMatcher()
        checker = InteractionChecker()

        out["drug_match_ms"] = _bench(lambda: matcher.match("氨氯地平 苯磺酸氨氯地平片 络活喜"))
        out["interaction_check_ms"] = _bench(lambda: checker.check(["warfarin", "aspirin"]))
        out["drug_count_indexed"] = len(matcher.drugs)
    except Exception as e:
        out["error"] = f"{type(e).__name__}: {e}"
    return out


def _read_eval_report() -> Dict[str, Any]:
    """
    读取 docs/算法量化评估.md 的结论数字（该报告由 backend/ablation_eval.py 生成）。
    只做粗解析，取不到就返回空，前端据此降级展示。
    """
    report = Path(settings.BASE_DIR).parent / "docs" / "算法量化评估.md"
    if not report.exists():
        return {"available": False}

    text = report.read_text(encoding="utf-8")
    result: Dict[str, Any] = {"available": True, "source": str(report.name), "script": "backend/ablation_eval.py"}

    def grab(pattern: str):
        import re

        m = re.search(pattern, text)
        if not m:
            return None
        v = m.group(1).strip()
        # 报告是 Markdown，数值可能被加粗成 **100.0%**；
        # 这里要的是纯数值，必须剥掉强调标记，否则前端会把星号原样显示出来。
        v = v.replace("**", "").replace("__", "").strip()
        return v

    result["pair_recall"] = grab(r"对级召回率\s*\|\s*([^|]+)\|")
    result["rule_recall"] = grab(r"规则级召回率\s*\|\s*([^|]+)\|")
    result["grade_accuracy"] = grab(r"红黄绿分级正确率\s*\|\s*([^|]+)\|")
    result["false_positive_rate"] = grab(r"负样本误报率\s*\|\s*([^|]+)\|")
    result["combos"] = grab(r"组合总数\s*\|\s*([^|（]+)")
    result["noise_gain"] = grab(r"\|\s*20%\s*\|\s*[^|]+\|\s*[^|]+\|\s*(\+[\d.]+ pp)\s*\|")
    result["coverage"] = grab(r"独立规则覆盖 ([0-9/]+)")
    result["accepted"] = grab(r"\| 20% \| [0-9]+ \| [0-9]+ \| [0-9]+ \| ([^|]+)\|")
    return result


@router.get("/metrics")
def metrics() -> Dict[str, Any]:
    """算法仪表盘数据：资产规模 + 实测延迟 + 全量评估结论 + 运行模式"""
    rules = _load_rules()

    llm_online = bool(settings.LLM_API_KEY)
    embedder_ready = False
    try:
        from rag import store

        embedder_ready = Path(store._find_local_model(settings.EMBEDDING_MODEL)).is_dir()
    except Exception:
        pass

    return {
        "assets": {
            "drugs": _count_drugs(),
            "pair_rules": len(rules.get("pair_rules", [])),
            "duplicate_rules": len(rules.get("duplicate_ingredient_rules", [])),
            "class_mappings": len(rules.get("class_ingredients_map", {})),
            "knowledge_docs": _count_knowledge_docs(),
            "vector_segments": _count_vector_segments(),
        },
        "latency": _measure_latency(),
        "offline_eval": _read_eval_report(),
        "runtime": {
            "llm_mode": "deepseek_online" if llm_online else "offline_template",
            "llm_label": "DeepSeek 在线" if llm_online else "离线模板降级",
            "embedding_model": settings.EMBEDDING_MODEL,
            "embedder_ready": embedder_ready,
            "ocr_engine": "RapidOCR (onnxruntime CPU)",
            "all_local": not llm_online,
            "rag_top_k": settings.RAG_TOP_K,
            "ocr_conf_threshold": settings.OCR_CONF_THRESHOLD,
            "match_score_threshold": settings.MATCH_SCORE_THRESHOLD,
        },
        "disclaimer": "延迟为本次请求现场实测（20 次取中位数）；全量评估结论来自离线脚本，见 ablation_eval.py",
    }
