"""本机账号、密码验证和当前档案。"""
import hashlib
import hmac
import re
import secrets
import uuid
from datetime import datetime
from threading import Semaphore

from core import schedule_db as db

# 限制同时执行的内存密集型密码运算，避免挤占本机识药模型内存。
_hash_slot = Semaphore(1)


def _derive(password, salt):
    with _hash_slot:
        return hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**17, r=8, p=1,
                              maxmem=192*1024*1024, dklen=32)


def register(username, password, nickname=""):
    username = username.strip()
    if not re.fullmatch(r"[A-Za-z0-9_\u4e00-\u9fff]{2,20}", username):
        raise ValueError("账号需为 2 至 20 个汉字、字母、数字或下划线")
    if not 8 <= len(password) <= 128 or not password.strip():
        raise ValueError("密码需为 8 至 128 个字符，不能全是空格")
    nickname = nickname.strip() or username
    if len(nickname) > 20 or not nickname.isprintable():
        raise ValueError("称呼请填写 1 至 20 个可显示字符")
    aid, uid = uuid.uuid4().hex, "elder_" + uuid.uuid4().hex
    salt = secrets.token_bytes(16)
    digest = _derive(password, salt)
    with db.connection(True) as conn:
        if conn.execute("SELECT 1 FROM accounts WHERE username=?", (username,)).fetchone():
            raise ValueError("此账号已注册，请直接登录或更换账号")
        conn.execute("""INSERT INTO accounts(account_id,username,salt,password_hash,current_uid,created_at)
                        VALUES(?,?,?,?,?,?)""", (aid, username, salt, digest, uid, datetime.now().isoformat()))
        db.insert_elder(conn, nickname, aid, uid)
    return aid


def authenticate(username, password):
    if len(password) > 128 or len(username) > 64:
        return None
    with db.connection() as conn:
        row = conn.execute("SELECT account_id,salt,password_hash FROM accounts WHERE username=?",
                           (username.strip(),)).fetchone()
    salt = row["salt"] if row else secrets.token_bytes(16)
    digest = _derive(password, salt)
    if row and hmac.compare_digest(digest, row["password_hash"]):
        return row["account_id"]
    return None


def identity(aid):
    with db.connection() as conn:
        row = conn.execute("""SELECT a.username, u.user_id, u.name FROM accounts a JOIN users u
             ON u.account_id=a.account_id AND u.user_id=a.current_uid WHERE a.account_id=?""", (aid,)).fetchone()
    if row:
        return {"username": row["username"], "elder": {"user_id": row["user_id"], "name": row["name"]}}


def select_elder(aid, uid):
    with db.connection(True) as conn:
        return bool(conn.execute("""UPDATE accounts SET current_uid=? WHERE account_id=? AND EXISTS
            (SELECT 1 FROM users WHERE account_id=? AND user_id=?)""", (uid, aid, aid, uid)).rowcount)
