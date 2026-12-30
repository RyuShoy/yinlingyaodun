"""本机档案与用药管理。家属端仅有授权、阅读和催办权限。"""
import secrets
import time
from collections import deque
from threading import Lock
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, StrictBool

from api.routes.auth import Account, OwnedElder, SelectedElder, check_owner
from core import schedule_db as db
from core.config import MEDICAL_DISCLAIMER

router = APIRouter(tags=["schedule"])
family = APIRouter(prefix="/family", tags=["family"])


class PlanCreate(BaseModel):
    elder_id: str
    drug_id: str
    spec: str = Field(min_length=1, max_length=80)
    dose: str = Field(min_length=1, max_length=80)
    time_points: list[str] = Field(min_length=1, max_length=24)
    confirmed: StrictBool
    reviewed: list[str]
    replace_id: str | None = None


class CheckinRequest(BaseModel):
    elder_id: str
    plan_id: str
    dose_date: str
    time_point: str
    status: Literal["taken", "later", "missed"]


class ElderCreate(BaseModel):
    name: str


class Profile(BaseModel):
    allergies: list[str] = Field(max_length=20)
    conditions: list[str] = Field(max_length=20)
    foods: list[Literal["西柚汁","蔗糖","维生素K","乙醇（酒精）"]] = Field(max_length=4)


class BoxChange(BaseModel):
    drug_id: str
    action: Literal["add", "remove", "inventory"]
    stock: int | None = Field(default=None, ge=0, le=100000)
    expiry: str = ""


@router.get("/elders")
def get_elders(aid: Account):
    return {"elders": db.list_elders(aid)}


@router.post("/elders")
def create_elder(req: ElderCreate, aid: Account):
    return {"success": True, "elder": db.create_elder(req.name, aid)}


@router.put("/elders/{uid}/profile")
def profile(uid: OwnedElder, req: Profile):
    data = req.model_dump()
    for key, items in data.items():
        data[key] = list(dict.fromkeys(i.strip() for i in items))
        if any(not 2 <= len(i) <= 40 for i in data[key]):
            raise ValueError("每个档案关键词请填写 2 至 40 个字")
    return db.update_profile(uid, data)


@router.get("/elders/{uid}/box")
def box(uid: OwnedElder, candidate: str | None = None):
    return db.get_box(uid, candidate)


@router.post("/elders/{uid}/box")
def change(uid: OwnedElder, req: BoxChange):
    return db.change_box(uid, req.drug_id, req.action, req.expiry, req.stock)


@router.get("/schedule/plans")
def plans(elder_id: SelectedElder, active_only: bool = True):
    return {"plans": db.list_plans(elder_id, active_only)}


@router.post("/schedule/plans")
def create_plan(req: PlanCreate, aid: Account):
    check_owner(aid, req.elder_id)
    return {"success": True, "plan": db.add_plan(user_id=req.elder_id, **req.model_dump(exclude={"elder_id"}))}


@router.delete("/schedule/plans/{plan_id}")
def remove(plan_id: str, elder_id: SelectedElder):
    if not db.delete_plan(plan_id, elder_id):
        raise HTTPException(404, "计划不存在")
    return {"success": True}


@router.get("/schedule/today")
def today(elder_id: SelectedElder):
    data = db.today_schedule(elder_id)
    with _lock:
        draft = _drafts.get(elder_id)
        if draft and draft["until"] <= time.monotonic():
            _drafts.pop(elder_id)
            draft = None
        data["draft"] = draft
    return data


@router.post("/schedule/checkin")
def checkin(req: CheckinRequest, aid: Account):
    check_owner(aid, req.elder_id)
    return db.checkin(user_id=req.elder_id, **req.model_dump(exclude={"elder_id"}))


# 单进程、内存授权，退出即失效。每位老人仅保留最新授权。
_lock = Lock()
_codes = {}
_sessions = {}
_drafts = {}
_failures = deque()


def _invalidate(uid):
    _drafts.pop(uid,None)
    for table in (_codes, _sessions):
        for key, (owner, expires) in list(table.items()):
            if owner == uid or expires <= time.monotonic():
                del table[key]


@router.post("/elders/{uid}/invite")
def invite(uid: OwnedElder):
    with _lock:
        _invalidate(uid)
        while True:
            code = str(10000000 + secrets.randbelow(90000000))
            if code not in _codes:
                break
        _codes[code] = (uid, time.monotonic() + 600)
        return {"code":code}


@router.delete("/elders/{uid}/invite")
def revoke(uid: OwnedElder):
    with _lock:
        _invalidate(uid)
    return {"success": True}


class Claim(BaseModel):
    code: str = Field(pattern=r"^[0-9]{8}$")


class Grant(BaseModel):
    token: str = Field(max_length=100)


@family.post("/claim")
def claim(req: Claim):
    with _lock:
        now = time.monotonic()
        while _failures and _failures[0] <= now - 60:
            _failures.popleft()
        if len(_failures) >= 8:
            raise HTTPException(429, "尝试过于频繁，请稍后重试")
        uid, expires = _codes.pop(req.code, (None,0))
        if not uid or now >= expires:
            _failures.append(now)
            raise HTTPException(403, "授权码无效或已失效")
        token = secrets.token_urlsafe(32)
        _sessions[token] = (uid, now + 86400)
        return {"token":token}


def _owner(req):
    with _lock:
        uid, expires = _sessions.get(req.token,(None,0))
        if not uid or expires <= time.monotonic():
            raise HTTPException(403, "授权已失效，请重新获取授权码")
        return uid


@family.post("/summary")
def family_summary(req: Grant):
    return dict(db.family_summary(_owner(req)), disclaimer=MEDICAL_DISCLAIMER,
                catalog=[{"id":d,"name":db.engine()._drug_name(d)} for d in db.catalog()])


@family.post("/nudge")
def nudge(req: Grant):
    return db.nudge(_owner(req))


@router.get("/reminders")
def reminders(aid: Account):
    from datetime import datetime
    now = datetime.now()
    events = []
    with db.connection() as conn:
        for user in conn.execute("SELECT user_id,name FROM users WHERE account_id=?", (aid,)):
            uid = user["user_id"]
            sched = db._today(conn,uid,now)
            for t in sched["timeline"]:
                if t["state"] == "due":
                    key = "|".join([sched["date"],uid,t["plan_id"],t["time_point"],t["last_event"] or "",sched["nudge"]])
                    events.append(dict(id=key, user_id=uid, name=user["name"], time=t["time_point"],
                                       family=sched["nudge"][:16] >= sched["date"]+"T"+t["time_point"]))
    return {"events":events}


class Proposal(Grant):
    drug_id: str
    time_points: list[str] = Field(min_length=1, max_length=12)


@family.post("/draft")
def draft(req: Proposal):
    """仅在会话内传递草稿，家属不能写入剂量、计划或本人记录。"""
    uid = _owner(req)
    if req.drug_id not in db.catalog():
        raise ValueError("请从药库选择")
    db.valid_times(req.time_points)
    with _lock:
        if req.token not in _sessions:
            raise HTTPException(403, "授权已撤销")
        if uid in _drafts and _drafts[uid]["until"] > time.monotonic():
            raise ValueError("已有待核对的建议，请等待本人处理")
        _drafts[uid] = dict(ref=secrets.token_hex(12), drug_id=req.drug_id,
                            name=db.engine()._drug_name(req.drug_id), times=sorted(req.time_points),
                            until=_sessions[req.token][1])
    return {"success":True}


@router.delete("/elders/{uid}/draft/{ref}")
def discard(uid: OwnedElder, ref: str):
    with _lock:
        if _drafts.get(uid,{}).get("ref")==ref:
            _drafts.pop(uid)
    return {"success":True}
