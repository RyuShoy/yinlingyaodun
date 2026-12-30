# -*- coding: utf-8 -*-
"""后端全链路冒烟测试：OCR识药 → 说明书解析 → 冲突检测 → RAG问答 → 日历"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import tempfile
from core.config import settings
sandbox = tempfile.TemporaryDirectory()
settings.DB_PATH = Path(sandbox.name) / "smoke.db"
settings.CHROMA_PERSIST_DIR = Path(sandbox.name) / "vectors"
settings.LLM_API_KEY = ""
import cv2
import numpy as np

PASS = 0
FAIL = 0


def check(name, cond, detail=""):
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"  [PASS] {name}")
    else:
        FAIL += 1
        print(f"  [FAIL] {name} {detail}")


def load(path):
    data = (Path(__file__).parent / "test_images" / path).read_bytes()
    return cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)


print("=" * 56)
print("银龄药盾 后端冒烟测试")
print("=" * 56)

# ---- 1. OCR识药 ----
print("\n[1] OCR识药")
from models.recognizer import DrugRecognizer

rec = DrugRecognizer()
t0 = time.time()
r1 = rec.recognize(load("box_luohuaxi.jpg"))
lat1 = time.time() - t0
check("络活喜药盒-识别成功", r1["success"], f"best={r1['best']}")
check("络活喜药盒-OCR提取到文字", r1["ocr"]["count"] > 0)
if r1["best"]:
    check("络活喜-匹配到氨氯地平", r1["best"]["drug_id"] == "amlodipine", f"got={r1['best']['drug_id']}")
    check("络活喜-返回药品详情", r1["drug"] and r1["drug"]["brand"] == "络活喜")
print(f"  耗时 {lat1:.2f}s, OCR {r1['ocr']['latency_ms']}ms, 文本行 {r1['ocr']['count']}")

r2 = rec.recognize(load("box_ganmaoling.jpg"))
check("感冒灵药盒-识别成功", r2["success"], f"best={r2['best']}")
if r2["best"]:
    check("感冒灵-匹配到感冒灵颗粒", r2["best"]["drug_id"] == "ganmaoling", f"got={r2['best']['drug_id']}")

# ---- 2. 说明书解析 ----
print("\n[2] 说明书解析（离线正则模式）")
from models.instruction_parser import InstructionParser

parser = InstructionParser()
ocr_r = rec.extract_text(load("instruction_warfarin.jpg"))
parsed = parser.parse(ocr_r["text"])
check("华法林说明书-识别出药名", "华法林" in parsed["drug_name"], f"got={parsed['drug_name']}")
check("华法林说明书-用法用量非空", len(parsed["usage"]) > 0, f"got={parsed['usage']}")
check("华法林说明书-禁忌提取", len(parsed["contraindications"]) > 0, f"got={parsed['contraindications']}")
check("华法林说明书-适老摘要生成", len(parsed["elderly_summary"]) > 20)
print(f"  模式: {parsed['source']}")
print(f"  摘要: {parsed['elderly_summary'][:80]}...")

# ---- 3. 冲突检测 ----
print("\n[3] 用药冲突检测")
from models.interaction_checker import InteractionChecker

checker = InteractionChecker()
c1 = checker.check(["warfarin", "aspirin", "ganmaoling"])
check("华法林+阿司匹林-检出severe", any(
    c["rule_id"] == "warfarin_aspirin" and c["severity"] == "severe" for c in c1["conflicts"]
))
check("三药组合-整体等级为severe", c1["safety_level"] in ("severe", "contraindicated"), f"got={c1['safety_level']}")
check("通俗摘要生成", len(c1["plain_summary"]) > 20)
print(f"  {len(c1['conflicts'])}条冲突: {[c['rule_id'] for c in c1['conflicts']]}")

c2 = checker.check(["paracetamol", "ganmaoling"])
check("必理通+感冒灵-检出对乙酰氨基酚重复", any(
    c["type"] == "duplicate_ingredient" and c["ingredient"] == "对乙酰氨基酚" for c in c2["conflicts"]
))

c3 = checker.check(["cefixime", "huoxiang"])
check("头孢+藿香正气水-检出禁忌", any(
    c["severity"] == "contraindicated" for c in c3["conflicts"]
))
print(f"  头孢+藿香: {[c['severity'] for c in c3['conflicts']]}")

c4 = checker.check(["amlodipine", "metformin"])
check("氨氯地平+二甲双胍-安全", c4["safety_level"] == "safe" and c4["conflict_count"] == 0)

c5 = checker.check(["valsartan", "potassium_chloride"])
check("沙坦+氯化钾-检出高钾血症severe", any(
    c["rule_id"] == "arb_potassium" for c in c5["conflicts"]
))

c6 = checker.check(["levothyroxine", "calcium_d3"])
check("优甲乐+钙尔奇-检出间隔提示", any(
    c["rule_id"] == "levothyroxine_calcium" for c in c6["conflicts"]
))

# ---- 4. RAG知识库 ----
print("\n[4] RAG知识库")
from rag import store

import chromadb
store._COLLECTION = chromadb.EphemeralClient().get_or_create_collection("drug_knowledge")
count = store.initialize()
check("知识库构建", count > 90, f"count={count}")
hits = store.query("降压药什么时候吃比较好")
check("检索-降压药命中", any("降压" in h["source"] for h in hits))
hits2 = store.query("漏服了药怎么办")
check("检索-漏服命中", any("漏服" in h["source"] for h in hits2))
hits3 = store.query("感冒灵能和退烧药一起吃吗")
check("检索-感冒药重复成分命中", any("感冒" in h["source"] for h in hits3))

from rag.chain import RAGChain
chain = RAGChain()
ans = chain.ask("我漏服了降压药怎么办？")
check("问答-有回答", len(ans["answer"]) > 30)
check("漏服问题不生成个人指令", ans["mode"] == "safety")
check("问答-带来源", bool(chain.ask("吃华法林要注意什么？")["sources"]))
print(f"  模式: {ans['mode']}")
print(f"  回答片段: {ans['answer'][:70]}...")

# ---- 5. 服药日历 ----
print("\n[5] 服药日历")
from core import schedule_db

schedule_db.init_db()
from core import accounts
import secrets
account = accounts.register("smoke", secrets.token_urlsafe(16))
uid = accounts.identity(account)["elder"]["user_id"]
from datetime import datetime
tp = datetime.now().strftime("%H:%M")
plan = schedule_db.add_plan(uid,"amlodipine","测试剂量",[tp],"测试规格",True,[])
check("创建服药计划", len(plan["id"]) == 12)
sched = schedule_db.today_schedule(uid)
check("今日时间轴生成", sched["total"] == 1)
checkin = schedule_db.checkin(plan["id"], tp,uid,"taken",sched["date"])
check("打卡成功", checkin["success"])
summary = schedule_db.family_summary(uid)
check("家属端汇总", summary["taken"] == 1 and summary["adherence"]==100)
check("家属端时间轴",len(summary["timeline"])==1)
print("\n" + "=" * 56)
print(f"结果: {PASS} 通过, {FAIL} 失败")
print("=" * 56)
sys.exit(1 if FAIL else 0)
