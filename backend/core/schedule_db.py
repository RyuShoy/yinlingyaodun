"""本地用药档案。按老人隔离，所有计划写入及风险重检在同一事务内。"""
import json
import re
import secrets
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from functools import lru_cache

from core.config import settings
from models.interaction_checker import InteractionChecker

_SCHEMA = """
CREATE TABLE IF NOT EXISTS plans (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    drug_id TEXT NOT NULL,
    drug_name TEXT NOT NULL,
    dose TEXT DEFAULT '',
    time_points TEXT NOT NULL,
    note TEXT DEFAULT '',
    active INTEGER DEFAULT 1,
    created_at TEXT
);
CREATE TABLE IF NOT EXISTS records (
    id TEXT PRIMARY KEY,
    plan_id TEXT NOT NULL,
    user_id TEXT NOT NULL,
    dose_date TEXT NOT NULL,
    time_point TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'taken',
    checked_at TEXT
);
CREATE TABLE IF NOT EXISTS accounts (
    account_id TEXT PRIMARY KEY,
    username TEXT NOT NULL UNIQUE COLLATE NOCASE,
    salt BLOB NOT NULL, password_hash BLOB NOT NULL,
    current_uid TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS users (
    user_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    family_code TEXT UNIQUE NOT NULL,
    created_at TEXT
);
CREATE TABLE IF NOT EXISTS boxes (
 user_id TEXT NOT NULL, drug_id TEXT NOT NULL, expiry TEXT DEFAULT '', stock INTEGER,
 PRIMARY KEY(user_id,drug_id)
);
CREATE TABLE IF NOT EXISTS samples (
 user_id TEXT, drug_id TEXT, features BLOB, barcode TEXT, PRIMARY KEY(user_id,drug_id)
);
CREATE TABLE IF NOT EXISTS profiles (user_id TEXT PRIMARY KEY, data TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS nudges (user_id TEXT PRIMARY KEY, sent TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS records_day ON records(user_id,dose_date,plan_id,time_point);
"""


@contextmanager
def connection(write=False):
    db = sqlite3.connect(str(settings.DB_PATH), timeout=8)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    try:
        db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        yield db
        db.commit()
    finally:
        db.close()


def init_db():
    with connection(True) as db:
        db.executescript(_SCHEMA)
        db.execute("BEGIN IMMEDIATE")
        fields = {r["name"] for r in db.execute("PRAGMA table_info(plans)")}
        for key in ("spec", "verified_at"):
            if key not in fields:
                db.execute(f"ALTER TABLE plans ADD COLUMN {key} TEXT DEFAULT ''")
        # 旧档案尚未核实归属。保留原有 ID 和关联记录，不自动分配给新账号。
        if "account_id" not in {r["name"] for r in db.execute("PRAGMA table_info(users)")}:
            db.execute("ALTER TABLE users ADD COLUMN account_id TEXT REFERENCES accounts(account_id)")
        db.execute("CREATE INDEX IF NOT EXISTS users_by_account ON users(account_id)")


@lru_cache(maxsize=1)
def engine():
    return InteractionChecker()


@lru_cache(maxsize=1)
def catalog():
    return {d["id"]: d for d in engine().matcher.drugs}


def require_user(db, uid):
    r = db.execute("SELECT name FROM users WHERE user_id=?", (uid,)).fetchone()
    if not r:
        raise ValueError("找不到老人档案，请重新选择")
    return r["name"]


def insert_elder(db, name, account_id, uid):
    name = name.strip()
    if not 1 <= len(name) <= 20:
        raise ValueError("姓名需为 1 到 20 个字")
    db.execute("""INSERT INTO users(user_id,name,family_code,created_at,account_id)
               VALUES (?,?,?,?,?)""", (uid, name, secrets.token_hex(16), datetime.now().isoformat(), account_id))
    return {"user_id": uid, "name": name}


def create_elder(name, account_id):
    with connection(True) as db:
        return insert_elder(db, name, account_id, "elder_" + uuid.uuid4().hex)


def list_elders(account_id):
    with connection() as db:
        return [dict(r) for r in db.execute("""
            SELECT u.user_id, u.name, COUNT(p.id) plan_count FROM users u
            LEFT JOIN plans p ON u.user_id=p.user_id AND p.active=1
            WHERE u.account_id=? GROUP BY u.user_id ORDER BY u.created_at""", (account_id,))]


def _profile(db, uid):
    row = db.execute("SELECT data FROM profiles WHERE user_id=?", (uid,)).fetchone()
    return json.loads(row[0]) if row else {"allergies": [], "conditions": [], "foods": []}


def update_profile(uid, data):
    with connection(True) as db:
        require_user(db, uid)
        db.execute("INSERT OR REPLACE INTO profiles VALUES (?,?)", (uid, json.dumps(data, ensure_ascii=False)))
        return _box(db, uid)


def _box(db, uid, candidate=None):
    name = require_user(db, uid)
    items = {r["drug_id"]: dict(r) for r in db.execute(
        "SELECT drug_id,expiry,stock FROM boxes WHERE user_id=?", (uid,))}
    active = {r[0] for r in db.execute("SELECT drug_id FROM plans WHERE user_id=? AND active=1", (uid,))}
    for did in sorted(active):
        items.setdefault(did, {})
    if candidate:
        items.setdefault(candidate, {})
    drugs, notices = [], []
    for did, meta in items.items():
        d = catalog().get(did, {"name": "未收录药品 " + did})
        item = dict(id=did, name=d["name"], brand=d.get("brand"), active=did in active,
                    stock=meta.get("stock"), expiry=meta.get("expiry", ""))
        if item["expiry"]:
            days = (date.fromisoformat(item["expiry"]) - date.today()).days
            if days <= 30:
                notices.append(d["name"] + (" 已过期，请核查药盒" if days < 0 else f" 距有效期截止还有 {days} 天"))
        if item["stock"] is not None and item["stock"] <= 3:
            notices.append(f'{d["name"]} 库存仅余 {item["stock"]} 个单位，请核实')
        drugs.append(item)
    profile = _profile(db, uid)
    result = engine().check(list(items), profile)
    return dict(elder_name=name, drugs=drugs, profile=profile, check=result, notices=notices)


def get_box(uid, candidate=None):
    with connection() as db:
        return _box(db, uid, candidate)


def change_box(uid, did, action, expiry="", stock=None):
    with connection(True) as db:
        require_user(db, uid)
        if action == "remove":
            if db.execute("SELECT 1 FROM plans WHERE user_id=? AND drug_id=? AND active=1", (uid,did)).fetchone():
                raise ValueError("该药仍有提醒计划，请先核对计划")
            db.execute("DELETE FROM boxes WHERE user_id=? AND drug_id=?", (uid,did))
        else:
            if did not in catalog():
                raise ValueError("药品未收录")
            db.execute("INSERT OR IGNORE INTO boxes(user_id,drug_id) VALUES (?,?)", (uid,did))
            if action == "inventory":
                db.execute("UPDATE boxes SET expiry=?, stock=? WHERE user_id=? AND drug_id=?",
                           (date.fromisoformat(expiry).isoformat() if expiry else "", stock, uid, did))
        return _box(db, uid)


def valid_times(time_points):
    if not time_points or len(set(time_points)) != len(time_points) or any(
            not re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", t) for t in time_points):
        raise ValueError("请填写不重复的有效时间（例如 08:30）")


def add_plan(user_id, drug_id, dose, time_points, spec, confirmed, reviewed, replace_id=None):
    if drug_id not in catalog() or not dose.strip() or not spec.strip() or not confirmed:
        raise ValueError("请核实药品、规格及医嘱剂量")
    valid_times(time_points)
    with connection(True) as db:
        if replace_id:
            changed = db.execute("UPDATE plans SET active=0 WHERE id=? AND user_id=? AND drug_id=? AND active=1",
                                 (replace_id,user_id,drug_id))
            if not changed.rowcount:
                raise ValueError("原计划已变更，请刷新")
        for p in db.execute("SELECT time_points FROM plans WHERE user_id=? AND drug_id=? AND active=1",
                            (user_id, drug_id)):
            if set(time_points).intersection(p[0].split(",")):
                raise ValueError("此药已有相同时间的计划，请勿重复添加")
        snapshot = _box(db, user_id, drug_id)
        risk = snapshot["check"]
        if risk["unknown_ids"]:
            raise ValueError("药箱存在未收录药品，请先核对药箱")
        # 提交时重新匹配，档案或药箱发生变化必须重新阅读提示。
        if reviewed != risk["details"] + snapshot["notices"]:
            raise ValueError("风险或库存提示已变化，请重新核对")
        now = datetime.now().isoformat()
        pid = uuid.uuid4().hex[:12]
        db.execute("""INSERT INTO plans(id,user_id,drug_id,drug_name,dose,time_points,spec,created_at,verified_at)
                      VALUES (?,?,?,?,?,?,?,?,?)""",
                   (pid,user_id,drug_id,engine()._drug_name(drug_id),dose.strip(),
                    ",".join(sorted(time_points)),spec.strip(),now,now))
        db.execute("INSERT OR IGNORE INTO boxes(user_id,drug_id) VALUES (?,?)", (user_id,drug_id))
        return {"id":pid, "drug_id":drug_id, "time_points":sorted(time_points)}


def list_plans(user_id, active_only=True):
    with connection() as db:
        require_user(db, user_id)
        rows = db.execute("SELECT * FROM plans WHERE user_id=? AND (active=1 OR ?=0) ORDER BY created_at",
                          (user_id, int(active_only)))
        return [dict(dict(r), time_points=r["time_points"].split(",")) for r in rows]


def delete_plan(plan_id, user_id):
    with connection(True) as db:
        return bool(db.execute("UPDATE plans SET active=0 WHERE id=? AND user_id=? AND active=1",
                               (plan_id,user_id)).rowcount)


def _state(plan, tp, record, now):
    if record and record["status"] in ("taken", "missed"):
        return record["status"]
    if not plan["verified_at"]:
        return "review"
    if plan["verified_at"][:10] == now.date().isoformat() and tp < plan["verified_at"][11:16]:
        return "tomorrow"
    if tp > now.strftime("%H:%M"):
        return "upcoming"
    if record and record["status"] == "later" and datetime.fromisoformat(record["checked_at"]) + timedelta(minutes=10) > now:
        return "later"
    return "due"


def _today(db, uid, now):
    name = require_user(db, uid)
    today = now.date().isoformat()
    records = {(r["plan_id"], r["time_point"]): r for r in db.execute(
        "SELECT * FROM records WHERE user_id=? AND dose_date=? ORDER BY rowid", (uid, today))}
    timeline = []
    for p in db.execute("SELECT * FROM plans WHERE user_id=? AND active=1 ORDER BY created_at", (uid,)):
        for tp in dict.fromkeys(p["time_points"].split(",")):
            rec = records.get((p["id"],tp))
            state = _state(p, tp, rec, now)
            timeline.append(dict(plan_id=p["id"], drug_id=p["drug_id"], drug_name=p["drug_name"],
                                 spec=p["spec"], dose=p["dose"] if p["verified_at"] else "", time_point=tp,
                                 taken=state=="taken", state=state, last_event=rec["checked_at"] if rec else ""))
    timeline.sort(key=lambda r:r["time_point"])
    total = sum(t["state"] not in ("review","tomorrow") for t in timeline)
    taken = sum(t["taken"] for t in timeline)
    nudge = db.execute("SELECT sent FROM nudges WHERE user_id=?", (uid,)).fetchone()
    return dict(date=today, elder_name=name, timeline=timeline, total=total, taken=taken,
                nudge=nudge[0] if nudge and nudge[0][:10]==today else "",
                adherence=round(taken/total*100,1) if total else None)


def today_schedule(user_id):
    with connection() as db:
        return _today(db, user_id, datetime.now())


def checkin(plan_id, time_point, user_id, status, dose_date):
    with connection(True) as db:
        now = datetime.now()
        if dose_date != now.date().isoformat():
            raise ValueError("日期已变化，请刷新")
        p = db.execute("SELECT * FROM plans WHERE id=? AND user_id=? AND active=1", (plan_id,user_id)).fetchone()
        if not p or time_point not in p["time_points"].split(","):
            raise ValueError("计划或时间点无效")
        args = (plan_id,user_id,dose_date,time_point)
        record = db.execute("""SELECT * FROM records WHERE plan_id=? AND user_id=? AND dose_date=?
                               AND time_point=? ORDER BY rowid DESC LIMIT 1""", args).fetchone()
        state = _state(p, time_point, record, now)
        if state not in ("due","later") or status not in ("taken","later","missed") or state==status:
            raise ValueError("此时段不支持该操作，请刷新核对")
        if status=="later" and (now + timedelta(minutes=10)).date()!=now.date():
            raise ValueError("临近午夜，无法顺延至次日，请核对记录")
        if record:
            db.execute("UPDATE records SET status=?,checked_at=? WHERE id=?", (status, now.isoformat(),record["id"]))
        else:
            db.execute("""INSERT INTO records(id,plan_id,user_id,dose_date,time_point,status,checked_at)
                          VALUES (?,?,?,?,?,?,?)""", (uuid.uuid4().hex,*args,status,now.isoformat()))
        return {"success":True}


def weekly(db, uid, now):
    # 不倒推历史计划，保留已删除计划的真实打卡。
    week = {(now.date()-timedelta(days=i)).isoformat():{"taken":0,"missed":0} for i in reversed(range(7))}
    for r in db.execute("""SELECT dose_date,status,count(*) n FROM records WHERE user_id=? AND dose_date BETWEEN ? AND ?
                           AND status IN ('taken','missed') GROUP BY dose_date,status""", (uid,min(week),max(week))):
        if r[0] in week:
            week[r[0]][r[1]] = r[2]
    return [dict(date=d,**counts) for d,counts in week.items()]


def family_summary(uid):
    with connection() as db:
        now = datetime.now()
        data = _today(db, uid, now)
        data["week"] = weekly(db, uid, now)
        data["alerts"] = []
        for t in data["timeline"]:
            label = {"due":"尚未确认，请先询问本人", "missed":"本人记录漏服，请协助咨询医生或药师",
                     "review":"旧计划待核对"}.get(t["state"])
            if label:
                data["alerts"].append(f'{t["time_point"]} {t["drug_name"]} · {label}')
        data["timeline"] = [{k:t[k] for k in ("drug_name","time_point","state","taken")} for t in data["timeline"]]
        return data


def nudge(uid):
    with connection(True) as db:
        now = datetime.now()
        if not any(t["state"]=="due" for t in _today(db, uid, now)["timeline"]):
            raise ValueError("当前没有到点待确认的记录")
        last = db.execute("SELECT sent FROM nudges WHERE user_id=?", (uid,)).fetchone()
        if last and now-datetime.fromisoformat(last[0]) < timedelta(minutes=10):
            raise ValueError("已发送，请稍后再试")
        db.execute("INSERT OR REPLACE INTO nudges VALUES (?,?)", (uid, now.isoformat()))
        return {"success": True}
