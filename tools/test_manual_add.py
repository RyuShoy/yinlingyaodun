# -*- coding: utf-8 -*-
"""验证「手动加药」弹窗用到的两个接口：药品搜索 + 加入计划"""
import json
import urllib.parse
import urllib.request

BASE = "http://127.0.0.1:8000/api"


def call(path, method="GET", payload=None):
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(
        BASE + path, data=data,
        headers={"Content-Type": "application/json; charset=utf-8"}, method=method,
    )
    with urllib.request.urlopen(req, timeout=20) as r:
        body = r.read().decode()
        return json.loads(body) if body else {}


print("1) 搜索「络活喜」")
q = urllib.parse.quote("络活喜")
res = call(f"/drugs?q={q}")
print(f"   命中 {res['count']} 条")
for d in res["drugs"][:3]:
    print(f"   - {d['name']}（{d.get('brand','')}） 类别={d['category']}")
    print(f"     用法={d['usage'][:30]}...")
    print(f"     时机={d['timing'][:30]}...")

top = res["drugs"][0]
print(f"\n2) 模拟弹窗加药（选中第一条，时段按说明书自动预选）")
text = f"{top.get('timing','')}{top.get('usage','')}"
times = ["08:00", "20:00"] if "2次" in text else ["08:00"]
print(f"   自动预选时段: {times}")

created = call("/schedule/plans", "POST", {
    "drug_id": top["id"],
    "drug_name": top["name"] + (f"（{top['brand']}）" if top.get("brand") else ""),
    "dose": top["usage"],
    "time_points": times,
    "note": top.get("elderly_notes", ""),
})
pid = created["plan"]["id"]
print(f"   已加入: {created['plan']['drug_name']}  {created['plan']['time_points']}")

today = call("/schedule/today")
print(f"\n3) 今日用药现在有 {today['total']} 条:")
for t in today["timeline"]:
    print(f"   {t['time_point']}  {t['drug_name']}  [{t['state']}]")

print(f"\n4) 清理 -> {call(f'/schedule/plans/{pid}', 'DELETE')}")
print(f"   清理后条目数: {call('/schedule/today')['total']}")
print("\n结果: ✅ 手动加药链路正常")
