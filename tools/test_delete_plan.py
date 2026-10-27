# -*- coding: utf-8 -*-
"""端到端测试：创建用药计划 -> 删除 -> 确认删除生效（ASCII 内容，避免编码干扰）"""
import json
import urllib.request

BASE = "http://127.0.0.1:8000/api"


def call(path, method="GET", payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(
        BASE + path,
        data=data,
        headers={"Content-Type": "application/json"},
        method=method,
    )
    with urllib.request.urlopen(req, timeout=20) as r:
        body = r.read().decode()
        return json.loads(body) if body else {}


print("1) 当前计划数:", call("/schedule/plans")["plans"].__len__())

created = call(
    "/schedule/plans",
    "POST",
    {
        "drug_id": "amlodipine",
        "drug_name": "TEST_DRUG_DELETE_ME",
        "dose": "test",
        "time_points": ["09:00", "21:00"],
        "note": "",
    },
)
plan_id = created["plan"]["id"]
print("2) 已创建计划:", plan_id, created["plan"]["time_points"])

today = call("/schedule/today")
print("3) 今日时间轴条目数:", today["total"], "(应为 2，因为两个时段)")

print("4) 删除计划", plan_id, "->", call(f"/schedule/plans/{plan_id}", "DELETE"))

after = call("/schedule/plans")
print("5) 删除后计划数:", len(after["plans"]), "(应为 0)")
print("6) 删除后今日条目数:", call("/schedule/today")["total"], "(应为 0)")

remaining = [p for p in after["plans"] if p["id"] == plan_id]
print("7) 该计划是否残留:", bool(remaining), "(应为 False)")
print("\n结果:", "✅ 删除链路正常" if not remaining and len(after["plans"]) == 0 else "❌ 有问题")
