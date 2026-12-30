"""
银龄药盾 - 全局配置
第八届全球校园人工智能算法精英大赛 算法创新赛：AI+场景创新
"""

import os
os.environ.setdefault("ANONYMIZED_TELEMETRY", "False")
os.environ.setdefault("HF_HUB_OFFLINE", "1")
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

APP_NAME = "银龄药盾 - AI适老用药守护平台"
APP_VERSION = "2.1.0"


class Settings:
    # ---- 应用 ----
    APP_NAME: str = APP_NAME
    APP_VERSION: str = APP_VERSION

    # ---- 目录 ----
    BASE_DIR: Path = BASE_DIR
    DATA_DIR: Path = BASE_DIR / "data"
    KNOWLEDGE_DIR: Path = BASE_DIR / "knowledge"
    UPLOAD_DIR: Path = BASE_DIR / "uploads"
    DB_PATH: Path = BASE_DIR / "medicine_shield.db"
    CHROMA_PERSIST_DIR: Path = BASE_DIR / "chroma_db"

    # ---- LLM（可选，未配置时自动降级离线模式）----
    LLM_API_URL: str = os.getenv(
        "LLM_API_URL", "https://api.deepseek.com/v1/chat/completions"
    )
    LLM_API_KEY: str = os.getenv("LLM_API_KEY", "") if os.getenv("YINLING_ALLOW_ONLINE") == "1" else ""
    LLM_MODEL: str = os.getenv("LLM_MODEL", "deepseek-chat")
    LLM_TIMEOUT: int = 30

    # ---- 嵌入模型（RAG）----
    EMBEDDING_MODEL: str = "BAAI/bge-small-zh-v1.5"
    RAG_TOP_K: int = 4

    # ---- OCR ----
    OCR_CONF_THRESHOLD: float = 0.45
    # 置信识别门槛：精确匹配=100分；模糊匹配最高80分（相似度×80）
    # 57分（≈0.71相似度）以下不作为"识别成功"，仅返回候选列表供用户确认
    MATCH_SCORE_THRESHOLD: int = 57


settings = Settings()

# 数据库连接
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
os.makedirs(settings.DATA_DIR, exist_ok=True)
os.makedirs(settings.KNOWLEDGE_DIR, exist_ok=True)

# 药品免责声明（所有AI输出均附带）
MEDICAL_DISCLAIMER = "以上内容仅供用药提醒参考，不构成医疗建议，具体用药请遵医嘱和药品说明书。"
