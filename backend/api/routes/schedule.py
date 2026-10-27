"""
服药日历、老人档案与家属守护路由

多老人支持：/schedule/* 均接受 elder_id 参数（默认 elder_001 演示老人）。
"""

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import List, Optional

from core import schedule_db
from core.config import MEDICAL_DISCLAIMER

router = APIRouter(tags=["schedule"])

DEFAULT_ELDER = "elder_001"


class PlanCreate(BaseModel):
    drug_id: str
    drug_name: str
    dose: str = ""
    time_points: List[str]
    note: str = ""
    elder_id: str = DEFAULT_ELDER


class CheckinRequest(BaseModel):
    plan_id: str
    time_point: str
    elder_id: str = DEFAULT_ELDER


class ElderCreate(BaseModel):
    name: str


# ---------------- 老人档案 ----------------

@router.get("/elders")
def get_elders():
    """列出全部老人档案（含各自在用计划数）"""
    return {"elders": schedule_db.list_elders()}


@router.post("/elders")
def create_elder(req: ElderCreate):
    """新建老人档案，自动分配唯一绑定码"""
    try:
        elder = schedule_db.create_elder(req.name)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {"success": True, "elder": elder}


# ---------------- 服药计划 ----------------

@router.get("/schedule/plans")
def get_plans(active_only: bool = True, elder_id: str = Query(DEFAULT_ELDER)):
    return {"plans": schedule_db.list_plans(elder_id, active_only)}


@router.post("/schedule/plans")
def create_plan(req: PlanCreate):
    if not req.time_points:
        raise HTTPException(400, "请选择服药时间点")
    plan = schedule_db.add_plan(
        req.elder_id, req.drug_id, req.drug_name, req.dose, req.time_points, req.note
    )
    plan["time_points"] = plan["time_points"].split(",")
    return {"success": True, "plan": plan}


@router.delete("/schedule/plans/{plan_id}")
def remove_plan(plan_id: str, elder_id: str = Query(DEFAULT_ELDER)):
    ok = schedule_db.delete_plan(plan_id, elder_id)
    if not ok:
        raise HTTPException(404, "计划不存在")
    return {"success": True}


@router.get("/schedule/today")
def today(elder_id: str = Query(DEFAULT_ELDER)):
    return schedule_db.today_schedule(elder_id)


@router.post("/schedule/checkin")
def checkin(req: CheckinRequest):
    return schedule_db.checkin(req.plan_id, req.time_point, req.elder_id)


# ---------------- 家属守护 ----------------

@router.get("/family/summary")
def family_summary(code: str):
    """家属端：输入绑定码查看老人今日服药情况与漏服提醒"""
    summary = schedule_db.family_summary(code)
    if summary is None:
        raise HTTPException(404, "绑定码无效")
    summary["disclaimer"] = MEDICAL_DISCLAIMER
    return summary
