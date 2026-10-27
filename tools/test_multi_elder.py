# -*- coding: utf-8 -*-
"""
多老人支持 —— 端到端测试（打到 8001 测试实例）

验证要点：
  1. 能创建老人档案，自动分配唯一绑定码
  2. 新老人的用药计划与张爷爷完全隔离（关键！）
  3. 家属端用新老人的绑定码能查到他自己 的数据
  4. 跨老人打卡被拒绝
测完自动清理，不留痕迹。
"""
import json
import sqlite3
import sys
import urllib.request
from pathlib import Path

# 默认打前端代理（验证整条链路）；也可传参指定，如 http://127.0.0.1:8000/api
BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:5174/api"
DB = Path(__file__).resolve().parent.parent.parent / "backend" / "medicine_shield.db"


def call(path, method="GET", payload=None):
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(
        BASE + path, data=data,
        headers={"Content-Type": "application/json; charset=utf-8"}, method=method,
    )
    with urllib.request.urlopen(req, timeout=20) as r:
        body = r.read().decode()
        return json.loads(body) if body else {}


print("=" * 62)
print("多老人支持测试")
print("=" * 62)

before = call("/elders")["elders"]
print(f"\n1) 现有老人: {[e['name'] for e in before]}")

elder = call("/elders", "POST", {"name": "测试老人甲"})["elder"]
uid, code = elder["user_id"], elder["family_code"]
print(f"2) 已创建: {elder['name']}  user_id={uid}  绑定码={code}")
assert code.isdigit() and len(code) == 6, "绑定码格式错误"
assert code != "668866", "绑定码与张爷爷重复了"

plan = call("/schedule/plans", "POST", {
    "elder_id": uid,
    "drug_id": "amlodipine",
    "drug_name": "苯磺酸氨氯地平片（络活喜）",
    "dose": "口服，一次5mg（1片），一日1次",
    "time_points": ["08:00", "20:00"],
    "note": "测试用",
})["plan"]
print(f"3) 给「{elder['name']}」加药: {plan['drug_name']} {plan['time_points']}")

mine = call(f"/schedule/today?elder_id={uid}")
zhang = call("/schedule/today?elder_id=elder_001")
print(f"\n4) 「{elder['name']}」今日用药: {mine['total']} 条")
for t in mine["timeline"]:
    print(f"     {t['time_point']} {t['drug_name']}")
print(f"5) 「张爷爷」今日用药: {zhang['total']} 条   ← 关键：必须不受影响")
assert mine["total"] == 2, "新老人应有 2 条"
assert zhang["total"] == 0, "张爷爷被污染了！数据没有隔离"

fam = call(f"/family/summary?code={code}")
print(f"\n6) 家属端用绑定码 {code} 查询 -> 老人: {fam['elder_name']}  用药 {fam['total']} 条  依从率 {fam['adherence']}%")
assert fam["elder_name"] == "测试老人甲", "家属端查到的老人不对"

chk = call("/schedule/checkin", "POST", {
    "plan_id": plan["id"], "time_point": "08:00", "elder_id": "elder_001",
})
print(f"\n7) 用张爷爷的身份给「{elder['name']}」的计划打卡 -> {chk}")
assert chk["success"] is False, "跨老人打卡没被拦住！"

chk2 = call("/schedule/checkin", "POST", {
    "plan_id": plan["id"], "time_point": "08:00", "elder_id": uid,
})
print(f"8) 用本人身份打卡 -> {chk2}")
assert chk2["success"] is True, "本人打卡失败"

# ---- 清理 ----
print("\n9) 清理测试数据 ...")
conn = sqlite3.connect(str(DB))
conn.execute("DELETE FROM plans WHERE user_id=?", (uid,))
conn.execute("DELETE FROM records WHERE user_id=?", (uid,))
conn.execute("DELETE FROM users WHERE user_id=?", (uid,))
conn.commit()
conn.close()

after = call("/elders")["elders"]
print(f"   清理后老人: {[e['name'] for e in after]}")
assert len(after) == len(before), "清理不干净"

print("\n" + "=" * 62)
print("✅ 全部断言通过：老人档案创建、数据隔离、家属端查询、跨老人防护 均正常")
print("=" * 62)
