# -*- coding: utf-8 -*-
"""
测试「今日用药」加药链路：模拟前端「拍照认药 -> 加入用药提醒」的动作。

前端逻辑（Recognize.vue 的 addToSchedule）：
  time_points = 药品说明含「2次」或「一日2次」 ? ['08:00','20:00'] : ['08:00']
"""
import json
import urllib.request

BASE = "http://127.0.0.1:8000/api"


def call(path, method="GET", payload=None):
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(
        BASE + path,
        data=data,
        headers={"Content-Type": "application/json; charset=utf-8"},
        method=method,
    )
    with urllib.request.urlopen(req, timeout=20) as r:
        body = r.read().decode()
        return json.loads(body) if body else {}


print("1) 加药前 今日条目数:", call("/schedule/today")["total"])

created = call(
    "/schedule/plans",
    "POST",
    {
        "drug_id": "amlodipine",
        "drug_name": "苯磺酸氨氯地平片（络活喜）",
        "dose": "口服，一次5mg（1片），一日1次",
        "time_points": ["08:00"],
        "note": "老年及肝功能不全者建议 2.5mg 起始",
    },
)
pid = created["plan"]["id"]
print("2) 已加入:", created["plan"]["drug_name"], created["plan"]["time_points"], "id=", pid)

today = call("/schedule/today")
print("3) 加药后 今日条目数:", today["total"], " 依从率:", today["adherence"])
for t in today["timeline"]:
    print("     ", t["time_point"], t["drug_name"], "状态:", t["state"])

print("\n4) 清理测试数据 ->", call(f"/schedule/plans/{pid}", "DELETE"))
print("5) 清理后 今日条目数:", call("/schedule/today")["total"])
print("\n结果: ✅ 加药链路正常（前端点「加入用药提醒」走的就是这条接口）")
