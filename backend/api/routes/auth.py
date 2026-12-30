"""登录会话只存在于本机服务进程中，关闭服务后需要重新登录。"""
from collections import deque
import secrets
from threading import Lock
import time
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field, SecretStr

from core import accounts
from core import schedule_db as db

router = APIRouter(prefix="/auth", tags=["account"])
COOKIE = "yl_session"
LIFETIME = 86400
_sessions = {}
_attempts = deque()
_lock = Lock()


class Login(BaseModel):
    username: str = Field(max_length=64)
    password: SecretStr


class Registration(Login):
    nickname: str = Field(default="", max_length=20)


class Selection(BaseModel):
    user_id: str


def _check_rate():
    # 本入口只开放给回环地址。限制整台设备的登录及注册请求。
    with _lock:
        now = time.monotonic()
        while _attempts and _attempts[0] <= now - 60:
            _attempts.popleft()
        if len(_attempts) >= 12:
            raise HTTPException(429, "操作太频繁，请稍等一分钟再试")
        _attempts.append(now)


def _start(request, response, aid):
    token = secrets.token_urlsafe(32)
    with _lock:
        now = time.monotonic()
        _sessions.pop(request.cookies.get(COOKIE), None)
        for key, (_, expires) in list(_sessions.items()):
            if expires <= now:
                _sessions.pop(key)
        _sessions[token] = (aid, now + LIFETIME)
    response.set_cookie(COOKIE, token, path="/api", httponly=True, samesite="strict",
                        secure=request.url.scheme == "https")
    return accounts.identity(aid)


def current_account(request: Request):
    token = request.cookies.get(COOKIE)
    with _lock:
        aid, expires = _sessions.get(token, (None, 0))
        if time.monotonic() >= expires:
            _sessions.pop(token, None)
            return None
        return aid


def require_account(request: Request):
    aid = current_account(request)
    if not aid:
        raise HTTPException(401, "请先在「我的」登录")
    return aid


Account = Annotated[str, Depends(require_account)]


def check_owner(aid, uid):
    with db.connection() as conn:
        owned = conn.execute("SELECT 1 FROM users WHERE user_id=? AND account_id=?", (uid, aid)).fetchone()
    if not owned:
        raise HTTPException(404, "找不到该档案")
    return uid


def _path_owner(uid: str, aid: Account):
    return check_owner(aid, uid)


def _query_owner(elder_id: str, aid: Account):
    return check_owner(aid, elder_id)


OwnedElder = Annotated[str, Depends(_path_owner)]
SelectedElder = Annotated[str, Depends(_query_owner)]


@router.get("/session")
def session(request: Request):
    aid = current_account(request)
    return accounts.identity(aid) if aid else None


@router.post("/register")
def register(req: Registration, request: Request, response: Response):
    _check_rate()
    try:
        aid = accounts.register(req.username, req.password.get_secret_value(), req.nickname)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    return _start(request, response, aid)


@router.post("/login")
def login(req: Login, request: Request, response: Response):
    _check_rate()
    aid = accounts.authenticate(req.username, req.password.get_secret_value())
    if not aid:
        raise HTTPException(401, "账号或密码不正确，请重新输入")
    return _start(request, response, aid)


@router.post("/logout")
def logout(request: Request, response: Response):
    with _lock:
        _sessions.pop(request.cookies.get(COOKIE), None)
    response.delete_cookie(COOKIE, path="/api", httponly=True, samesite="strict")
    return {"success": True}


@router.put("/current")
def select(req: Selection, aid: Account):
    if not accounts.select_elder(aid, req.user_id):
        raise HTTPException(404, "找不到该档案")
    return accounts.identity(aid)
