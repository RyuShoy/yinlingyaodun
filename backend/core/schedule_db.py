"""
服药计划与打卡记录 - SQLite
"""

import random
import sqlite3
import uuid
from datetime import datetime, date
from typing import List, Dict, Any, Optional

from core.config import settings

_SCHEMA = """
CREATE TABLE IF NOT EXISTS plans (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL DEFAULT 'elder_001',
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
    user_id TEXT NOT NULL DEFAULT 'elder_001',
    dose_date TEXT NOT NULL,
    time_point TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'taken',
    checked_at TEXT
);
CREATE TABLE IF NOT EXISTS users (
    user_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    family_code TEXT UNIQUE NOT NULL,
    created_at TEXT
);
"""


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(str(settings.DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    conn.executescript(_SCHEMA)
    cur = conn.execute("SELECT COUNT(*) FROM users WHERE user_id='elder_001'")
    if cur.fetchone()[0] == 0:
        conn.execute(
            "INSERT INTO users (user_id, name, family_code, created_at) VALUES (?, ?, ?, ?)",
            ("elder_001", "张爷爷", "668866", datetime.now().isoformat()),
        )
    conn.commit()
    conn.close()


def _gen_unique_code(conn: sqlite3.Connection) -> str:
    """生成不重复的 6 位绑定码"""
    for _ in range(200):
        code = str(random.randint(100000, 999999))
        if not conn.execute("SELECT 1 FROM users WHERE family_code=?", (code,)).fetchone():
            return code
    raise RuntimeError("绑定码生成失败，请重试")


def create_elder(name: str) -> Dict:
    """新建老人档案，自动分配唯一绑定码"""
    name = (name or "").strip()
    if not name:
        raise ValueError("老人姓名不能为空")
    if len(name) > 20:
        raise ValueError("老人姓名过长（不超过 20 字）")

    conn = get_conn()
    user_id = "elder_" + uuid.uuid4().hex[:8]
    code = _gen_unique_code(conn)
    conn.execute(
        "INSERT INTO users (user_id, name, family_code, created_at) VALUES (?,?,?,?)",
        (user_id, name, code, datetime.now().isoformat()),
    )
    conn.commit()
    row = conn.execute("SELECT * FROM users WHERE user_id=?", (user_id,)).fetchone()
    conn.close()
    return dict(row)


def list_elders() -> List[Dict]:
    """列出全部老人档案，附带各自的在用计划数"""
    conn = get_conn()
    rows = []
    for r in conn.execute("SELECT * FROM users ORDER BY created_at").fetchall():
        d = dict(r)
        d["plan_count"] = conn.execute(
            "SELECT COUNT(*) FROM plans WHERE user_id=? AND active=1", (d["user_id"],)
        ).fetchone()[0]
        rows.append(d)
    conn.close()
    return rows


def add_plan(user_id: str, drug_id: str, drug_name: str, dose: str, time_points: List[str], note: str = "") -> Dict:
    conn = get_conn()
    plan_id = uuid.uuid4().hex[:12]
    conn.execute(
        "INSERT INTO plans (id, user_id, drug_id, drug_name, dose, time_points, note, active, created_at) VALUES (?,?,?,?,?,?,?,?,?)",
        (plan_id, user_id, drug_id, drug_name, dose, ",".join(time_points), note, 1, datetime.now().isoformat()),
    )
    conn.commit()
    row = conn.execute("SELECT * FROM plans WHERE id=?", (plan_id,)).fetchone()
    conn.close()
    return dict(row)


def list_plans(user_id: str = "elder_001", active_only: bool = True) -> List[Dict]:
    conn = get_conn()
    q = ("SELECT * FROM plans WHERE user_id=?"
         + (" AND active=1" if active_only else "")
         + " ORDER BY created_at")
    rows = [dict(r) for r in conn.execute(q, (user_id,)).fetchall()]
    conn.close()
    for r in rows:
        r["time_points"] = r["time_points"].split(",")
    return rows


def delete_plan(plan_id: str, user_id: str = "elder_001") -> bool:
    conn = get_conn()
    cur = conn.execute("UPDATE plans SET active=0 WHERE id=? AND user_id=?", (plan_id, user_id))
    conn.commit()
    deleted = cur.rowcount > 0
    conn.close()
    return deleted


def today_schedule(user_id: str = "elder_001") -> Dict[str, Any]:
    today = date.today().isoformat()
    conn = get_conn()
    plans = [dict(r) for r in conn.execute(
        "SELECT * FROM plans WHERE user_id=? AND active=1 ORDER BY created_at", (user_id,)
    ).fetchall()]
    done_records = {r["plan_id"] + "|" + r["time_point"] for r in conn.execute(
        "SELECT plan_id, time_point FROM records WHERE user_id=? AND dose_date=? AND status='taken'",
        (user_id, today),
    ).fetchall()}
    conn.close()
    timeline = []
    for p in plans:
        for tp in p["time_points"].split(","):
            timeline.append({
                "plan_id": p["id"],
                "drug_id": p["drug_id"],
                "drug_name": p["drug_name"],
                "dose": p["dose"],
                "note": p["note"],
                "time_point": tp,
                "taken": (p["id"] + "|" + tp) in done_records,
            })
    timeline.sort(key=lambda x: x["time_point"])
    total = len(timeline)
    taken = sum(1 for t in timeline if t["taken"])
    now_hm = datetime.now().strftime("%H:%M")
    for t in timeline:
        t["state"] = "taken" if t["taken"] else ("due" if t["time_point"] <= now_hm else "upcoming")
    return {"date": today, "timeline": timeline, "total": total, "taken": taken, "adherence": round(taken / total * 100, 1) if total else 100.0}


def checkin(plan_id: str, time_point: str, user_id: str = "elder_001") -> Dict:
    today = date.today().isoformat()
    conn = get_conn()
    # 确认该计划确实属于这位老人，避免跨老人打卡
    owned = conn.execute(
        "SELECT 1 FROM plans WHERE id=? AND user_id=? AND active=1", (plan_id, user_id)
    ).fetchone()
    if not owned:
        conn.close()
        return {"success": False, "message": "计划不存在，或不属于当前老人"}
    existing = conn.execute(
        "SELECT id FROM records WHERE plan_id=? AND time_point=? AND dose_date=? AND status='taken'",
        (plan_id, time_point, today),
    ).fetchone()
    if existing:
        conn.close()
        return {"success": False, "message": "该时段已打卡"}
    conn.execute(
        "INSERT INTO records (id, plan_id, user_id, dose_date, time_point, status, checked_at) VALUES (?,?,?,?,?,?,?)",
        (uuid.uuid4().hex[:12], plan_id, user_id, today, time_point, "taken", datetime.now().isoformat()),
    )
    conn.commit()
    conn.close()
    return {"success": True, "message": "打卡成功"}


def family_summary(family_code: str) -> Optional[Dict]:
    conn = get_conn()
    user = conn.execute("SELECT * FROM users WHERE family_code=?", (family_code,)).fetchone()
    if not user:
        conn.close()
        return None
    user_id = user["user_id"]
    conn.close()
    sched = today_schedule(user_id)
    missed = [t for t in sched["timeline"] if t["state"] == "due"]
    alerts = []
    for m in missed:
        alerts.append(f"【漏服提醒】{m['time_point']} 的 {m['drug_name']} 已超时未服用，请提醒老人补服")
    return {
        "elder_name": user["name"],
        "date": sched["date"],
        "adherence": sched["adherence"],
        "total": sched["total"],
        "taken": sched["taken"],
        "timeline": sched["timeline"],
        "alerts": alerts,
    }
