"""只在临时数据库检查游客、会话、账号归属和旧库升级。"""
from pathlib import Path
import secrets
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from api.routes import auth
from core import accounts
from core import schedule_db as db
from core.config import settings
from main import app, mobile
from migrate_legacy import attach, unassigned


class AccountTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.enterContext(patch.object(settings, "DB_PATH", Path(folder.name) / "test.db"))
        self.enterContext(patch.object(auth, "_sessions", {}))
        self.enterContext(patch.object(auth, "_attempts", auth.deque()))
        db.init_db()
        self.a = self.client()
        self.b = self.client()
        self.creds = {"username":"青松", "password":secrets.token_urlsafe(15)}

    def client(self, server=app):
        client = TestClient(server, headers={"X-Yinling":"ui"})
        self.addCleanup(client.close)
        return client

    def register(self, client, username="青松"):
        r = client.post("/api/auth/register",json={**self.creds,"username":username,"nickname":"测试称呼"})
        self.assertEqual(r.status_code,200)
        self.assertNotIn(self.creds["password"],r.text)
        self.assertIn("httponly",r.headers["set-cookie"].lower())
        self.assertIn("samesite=strict",r.headers["set-cookie"].lower())
        return r.json()["elder"]["user_id"]

    def test_guest(self):
        self.assertIsNone(self.a.get("/api/auth/session").json())
        self.assertEqual(unassigned(),[])
        for url in ["/elders","/elders/elder_001/box","/schedule/today?elder_id=elder_001","/reminders"]:
            self.assertEqual(self.a.get("/api"+url).status_code,401)
        self.assertEqual(self.a.post("/api/elders",json={"name":"无效"}).status_code,401)
        self.assertEqual(self.client(mobile).get("/api/auth/session").status_code,404)

    def test_registration(self):
        self.register(self.a)
        self.register(self.b,"QingSong")
        self.assertEqual(self.b.post("/api/auth/register",json={**self.creds,"username":"qingsong"}).status_code,400)
        self.assertEqual(self.b.post("/api/auth/register",json={"username":"新账号","password":"123"}).status_code,400)
        with db.connection() as conn:
            rows=conn.execute("SELECT salt,password_hash FROM accounts").fetchall()
        self.assertNotEqual(rows[0][0],rows[1][0])
        self.assertNotEqual(rows[0][1],rows[1][1])
        self.assertNotIn(self.creds["password"].encode(),settings.DB_PATH.read_bytes())
        bad=self.b.post("/api/auth/login",json={"password":self.creds["password"]})
        self.assertEqual(bad.status_code,422)
        self.assertNotIn(self.creds["password"],bad.text)

    def test_logout_expiry_and_restart(self):
        uid = self.register(self.a)
        old = self.a.cookies.get(auth.COOKIE)
        self.a.post("/api/auth/logout").raise_for_status()
        self.assertNotIn(old, auth._sessions)
        self.assertEqual(self.a.get("/api/elders").status_code,401)
        wrong = self.b.post("/api/auth/login",json={**self.creds,"password":"some-other-value"})
        self.assertEqual(wrong.status_code,401)
        db.init_db()
        result=self.b.post("/api/auth/login",json=self.creds).json()
        self.assertEqual(result["elder"],{"user_id":uid,"name":"测试称呼"})
        with patch.object(auth.time,"monotonic",return_value=auth.time.monotonic()+auth.LIFETIME+5):
            self.assertEqual(self.b.get("/api/reminders").status_code,401)
        self.assertIsNone(self.b.get("/api/auth/session").json())

    def test_ownership(self):
        one = self.register(self.a)
        two = self.register(self.b,"第二户")
        self.assertEqual([e["user_id"] for e in self.b.get("/api/elders").json()["elders"]],[two])
        self.a.post(f"/api/elders/{one}/box",json={"drug_id":"aspirin","action":"add"}).raise_for_status()
        self.assertEqual(self.b.get(f"/api/elders/{two}/box").json()["drugs"],[])
        root=f"/api/elders/{one}"
        for url in [root+"/box","/api/schedule/today?elder_id="+one,"/api/schedule/plans?elder_id="+one]:
            self.assertEqual(self.b.get(url).status_code,404)
        for method, url, data in [
            ("PUT",root+"/profile",dict(conditions=[],allergies=[],foods=[])),
            ("POST",root+"/box",dict(drug_id="aspirin",action="remove")),
            ("POST",root+"/invite",{}),("DELETE",root+"/invite",{}),
            ("DELETE",root+"/samples",{}),("DELETE",root+"/draft/ref",{}),
            ("PUT","/api/auth/current",dict(user_id=one)),
            ("POST","/api/schedule/plans",dict(elder_id=one,drug_id="aspirin",spec="测试",
                                            dose="测试",time_points=["08:20"],confirmed=True,reviewed=[])),
            ("POST","/api/schedule/checkin",dict(elder_id=one,plan_id="plan",dose_date="2026-01-02",
                                              time_point="08:20",status="taken")),
            ("DELETE","/api/schedule/plans/no?elder_id="+one,{})
        ]:
            self.assertEqual(self.b.request(method,url,json=data).status_code,404,url)
        for url in [root+"/samples/aspirin","/api/drug/recognize?elder_id="+one]:
            self.assertEqual(self.b.post(url,files={"file":("sample.jpg",b"invalid")}).status_code,404)
        self.assertEqual(self.a.get(root+"/box").json()["drugs"][0]["id"],"aspirin")

    def test_current_and_reminders(self):
        self.register(self.a)
        self.register(self.b,"另一位")
        uid = self.a.post("/api/elders",json={"name":"新档案"}).json()["elder"]["user_id"]
        self.a.put("/api/auth/current",json={"user_id":uid}).raise_for_status()
        self.assertEqual(self.a.get("/api/auth/session").json()["elder"]["user_id"],uid)
        with patch.object(db,"_today",return_value={"date":"2026-10-10","nudge":"","timeline":[
                {"plan_id":"p","time_point":"10:00","last_event":"","state":"due"}]}):
            a=self.a.get("/api/reminders").json()["events"]
            b=self.b.get("/api/reminders").json()["events"]
        self.assertEqual(len(a),2)
        self.assertEqual(len(b),1)
        self.assertFalse({e["user_id"] for e in a} & {e["user_id"] for e in b})

    def test_legacy_never_auto_claimed(self):
        with db.connection(True) as conn:
            conn.execute("INSERT INTO users(user_id,name,family_code) VALUES ('legacy','旧档案','unused')")
        db.init_db()
        self.register(self.a)
        self.assertEqual(len(self.a.get("/api/elders").json()["elders"]),1)
        self.assertEqual(self.a.get("/api/elders/legacy/box").status_code,404)
        aid=accounts.authenticate(**self.creds)
        attach(aid,"legacy")
        self.assertEqual(unassigned(),[])
        self.assertEqual(len(self.a.get("/api/elders").json()["elders"]),2)
        with self.assertRaises(ValueError):
            attach(aid,"legacy")
