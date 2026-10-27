"""
RAG知识问答路由
"""

from fastapi import APIRouter
from pydantic import BaseModel
from typing import List, Dict, Optional

from core.config import MEDICAL_DISCLAIMER
from rag.chain import RAGChain

router = APIRouter(tags=["chat"])

_chain: RAGChain = None


def get_chain() -> RAGChain:
    global _chain
    if _chain is None:
        _chain = RAGChain()
    return _chain


class AskRequest(BaseModel):
    question: str
    history: Optional[List[Dict[str, str]]] = None


@router.post("/chat/ask")
def ask(req: AskRequest):
    """用药知识问答：RAG检索 + LLM生成（离线降级本地模板）"""
    if not req.question.strip():
        return {"answer": "请输入您的问题", "sources": [], "mode": "empty", "disclaimer": MEDICAL_DISCLAIMER}
    result = get_chain().ask(req.question, req.history or [])
    return result
