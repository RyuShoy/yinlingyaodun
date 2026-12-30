"""隔离的安全回归测试。使用固定时间和临时数据库，不接触实际档案。"""
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

import cv2
import numpy as np
from fastapi.testclient import TestClient
from core import schedule_db as db
from core import accounts
from api.routes import auth
import secrets
from core.config import settings
from main import app, mobile
from models import packaging

UID = "elder_001"
HEADERS = {"X-Yinling":"ui"}


class Clock(datetime):
    minute_now = 10

    @classmethod
    def now(cls):
        return cls(2026, 10, 10, 12, cls.minute_now)


class Safety(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for obj, key, val in [(settings,"DB_PATH",Path(tmp.name)/"test.db"),(db,"datetime",Clock)]:
            target=patch.object(obj,key,val)
            target.start()
            self.addCleanup(target.stop)
        Clock.minute_now=10
        db.init_db()
        self.local = TestClient(app, headers=HEADERS)
        # 计划用例直接创建一份已登录的测试会话，登录接口另有完整测试。
        with db.connection(True) as conn:
            conn.execute("INSERT INTO accounts VALUES (?,?,?,?,?,?)", ("test", "test", b"", b"", UID, ""))
            db.insert_elder(conn, "测试档案", "test", UID)
        self.other = db.create_elder("模拟用户","test")["user_id"]
        token = secrets.token_urlsafe()
        auth._sessions[token] = ("test", auth.time.monotonic()+3600)
        self.addCleanup(auth._sessions.pop, token, None)
        self.local.cookies.set(auth.COOKIE, token)
        self.phone = TestClient(mobile, headers=HEADERS)
        self.addCleanup(self.local.close)
        self.addCleanup(self.phone.close)

    def plan(self, **kw):
        payload=dict(elder_id=UID,drug_id="amlodipine",spec="测试规格",dose="测试剂量",
                     time_points=["12:10","18:00"],confirmed=True,reviewed=[])
        return self.local.post("/api/schedule/plans",json={**payload,**kw})

    def record(self, pid, **kw):
        args=dict(plan_id=pid,user_id=UID,time_point="12:10",status="taken",dose_date="2026-10-10")
        return db.checkin(**{**args,**kw})

    def test_empty(self):
        s=db.family_summary(UID)
        self.assertIsNone(s["adherence"])
        self.assertFalse(s["alerts"])
        self.assertEqual(len(s["week"]),7)

    def test_legacy(self):
        with db.connection(True) as conn:
            conn.execute("INSERT INTO plans(id,user_id,drug_id,drug_name,time_points,dose) VALUES ('old',?,'amlodipine','旧药','08:00','旧用法')",(UID,))
        db.init_db()
        data=db.today_schedule(UID)
        self.assertEqual(data["timeline"][0]["state"],"review")
        self.assertFalse(data["timeline"][0]["dose"])
        self.assertEqual(self.plan(replace_id="old").status_code,200)
        self.assertEqual(len(db.list_plans(UID)),1)

    def test_invalid_plans(self):
        for bad in [[],["08:90"],["8:30"],["24:00"],["12:25","12:25"]]:
            self.assertGreaterEqual(self.plan(time_points=bad).status_code,400)
        for bad in [dict(spec=""),dict(dose=" "),dict(confirmed=False),dict(drug_id="missing"),dict(elder_id="missing")]:
            self.assertGreaterEqual(self.plan(**bad).status_code,400)

    def test_overlap(self):
        self.assertEqual(self.plan().status_code,200)
        self.assertEqual(self.plan(time_points=["10:30","18:00"]).status_code,400)
        self.assertEqual(self.plan(elder_id=self.other).status_code,200)

    def test_start_today(self):
        self.plan(time_points=["08:00","12:10","22:00"])
        s = db.family_summary(UID)
        self.assertEqual(s["total"],2)
        self.assertEqual([t["state"] for t in s["timeline"]],["tomorrow","due","upcoming"])
        self.assertNotIn("补服",str(s["alerts"]))
        self.assertNotIn("漏服",str(s["alerts"]))

    def test_bad_checkins(self):
        pid=self.plan().json()["plan"]["id"]
        for kw in [dict(time_point="18:00"),dict(time_point="01:10"),dict(user_id=self.other),
                   dict(status="fake"),dict(dose_date="2026-10-09")]:
            with self.assertRaises(ValueError):
                self.record(pid,**kw)
        self.record(pid)
        with self.assertRaises(ValueError):
            self.record(pid)
        self.assertEqual(db.family_summary(UID)["week"][-1]["taken"],1)

    def test_snooze(self):
        pid=self.plan().json()["plan"]["id"]
        self.record(pid,status="later")
        Clock.minute_now=19
        self.assertFalse(db.family_summary(UID)["alerts"])
        Clock.minute_now=20
        self.assertTrue(db.family_summary(UID)["alerts"])
        self.record(pid,status="missed")
        self.assertEqual(db.family_summary(UID)["week"][-1]["missed"],1)
        self.assertEqual(db.family_summary(UID)["taken"],0)

    def test_separate_box(self):
        pid=self.plan().json()["plan"]["id"]
        self.assertFalse(db.get_box(self.other)["drugs"])
        self.assertEqual(len(db.get_box(UID)["drugs"]),1)
        with self.assertRaises(ValueError):
            db.change_box(UID,"amlodipine","remove")
        self.assertFalse(db.delete_plan(pid,self.other))
        self.assertTrue(db.delete_plan(pid,UID))
        self.assertFalse(db.change_box(UID,"amlodipine","remove")["drugs"])

    def test_profile_review(self):
        db.update_profile(UID,{"allergies":["氨氯地平"],"conditions":["二氢吡啶"],"foods":["维生素K"]})
        preview=db.get_box(UID,"amlodipine")["check"]
        self.assertEqual(len(preview["personal"]),2)
        self.assertEqual(self.plan().status_code,400)
        self.assertEqual(self.plan(reviewed=preview["details"]).status_code,200)
        self.assertTrue(db.get_box(UID,"warfarin")["check"]["personal"])
        self.assertFalse(db.get_box(self.other,"amlodipine")["check"]["personal"])

    def test_inventory(self):
        self.assertEqual(len(db.change_box(UID,"aspirin","inventory","2001-01-01",2)["notices"]),2)
        self.assertFalse(db.get_box(self.other)["notices"])

    def test_partial(self):
        for ids in [[],["missing","warfarin"],["aspirin","aspirin"],["unknown","aspirin","warfarin"]]:
            r = db.engine().check(ids)
            self.assertNotEqual(r["safety_level"],"safe")
            self.assertTrue(r["partial"])
            self.assertNotIn("停用",r["summary"])
        self.assertTrue(r["conflicts"])

    def test_ambiguous(self):
        m=db.engine().matcher
        self.assertFalse(m.accepted(m.match("对乙酰氨基酚")))

    def test_sample_isolation(self):
        path=settings.BASE_DIR/"test_images"/"box_luohuaxi.jpg"
        img=cv2.imdecode(np.frombuffer(path.read_bytes(),np.uint8),cv2.IMREAD_COLOR)
        packaging.remember(UID,"amlodipine",img)
        self.assertEqual(packaging.compare(self.other,img,{})["packaging"]["samples"],0)
        self.assertTrue(packaging.compare(UID,img,{"best":{"drug_id":"aspirin"}})["packaging"]["disagree"])

    def test_mobile_scope(self):
        for endpoint in ("/api/elders","/api/reminders","/api/schedule/today","/api/metrics"):
            self.assertEqual(self.phone.get(endpoint).status_code,404)
        self.assertNotIn("family_code",self.local.get("/api/elders").text)
        self.assertEqual(self.local.get("/api/elders",headers={"X-Yinling":""}).status_code,403)
        self.assertGreaterEqual(self.phone.get("/api/family/summary?code=668866").status_code,400)

    def test_session(self):
        self.plan()
        path="/api/elders/"+UID+"/invite"
        invite=self.local.post(path).json()
        token=self.phone.post("/api/family/claim",json=invite).json()
        self.assertEqual(self.phone.post("/api/family/claim",json=invite).status_code,403)
        def summary():return self.phone.post("/api/family/summary",json=token)
        self.assertEqual(summary().json()["total"],2)
        self.assertNotIn("dose",summary().text)
        self.assertEqual(self.phone.post("/api/family/nudge",json=token).status_code,200)
        self.assertEqual(self.phone.post("/api/family/nudge",json=token).status_code,400)
        self.local.delete(path)
        self.assertEqual(summary().status_code,403)

    def test_family_draft(self):
        path="/api/elders/"+UID+"/invite"
        invite=self.local.post(path).json()
        token=self.phone.post("/api/family/claim",json=invite).json()
        body=dict(**token,drug_id="aspirin",time_points=["12:10"])
        self.assertEqual(self.phone.post("/api/family/draft",json=body).status_code,200)
        self.assertEqual(self.phone.post("/api/family/draft",json=body).status_code,400)
        self.assertFalse(db.list_plans(UID))
        def draft(uid):
            return self.local.get("/api/schedule/today",params={"elder_id":uid}).json()["draft"]
        self.assertTrue(draft(UID))
        self.assertIsNone(draft(self.other))
        self.local.delete(path)
        self.assertIsNone(draft(UID))

    def test_expiry(self):
        path="/api/elders/"+UID+"/invite"
        from api.routes import schedule
        with patch.object(schedule,"time") as clock:
            clock.monotonic.return_value=100
            invite=self.local.post(path).json()
            clock.monotonic.return_value=701
            self.assertEqual(self.phone.post("/api/family/claim",json=invite).status_code,403)

    def test_prescription(self):
        from api.routes.drug import prescription_candidates
        rows=prescription_candidates(["络活喜","阿司匹林肠溶片","测试文字","络活喜"])
        self.assertEqual({r["id"] for r in rows},{"amlodipine","aspirin"})
        self.assertEqual(len(rows),2)
        self.assertNotIn("dose",rows[0])

    def test_image_type(self):
        r=self.local.post("/api/drug/recognize?elder_id="+UID,files={"file":("test.jpg",b"invalid","image/jpeg")})
        self.assertEqual(r.status_code,400)


if __name__=="__main__":
    unittest.main()
