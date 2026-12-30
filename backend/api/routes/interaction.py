"""
用药冲突检测路由
"""

from fastapi import APIRouter
from pydantic import BaseModel, Field
from typing import List

from core.config import MEDICAL_DISCLAIMER
from models.interaction_checker import InteractionChecker

router = APIRouter(tags=["interaction"])

_checker: InteractionChecker = None


def get_checker() -> InteractionChecker:
    global _checker
    if _checker is None:
        _checker = InteractionChecker()
    return _checker


class CheckRequest(BaseModel):
    drug_ids: List[str] = Field(max_length=100)


@router.post("/interaction/check")
def check_interactions(req: CheckRequest):
    """药箱多药冲突检测：成分级规则引擎 + 红黄绿分级"""
    result = get_checker().check(req.drug_ids)
    result["disclaimer"] = MEDICAL_DISCLAIMER
    return result
