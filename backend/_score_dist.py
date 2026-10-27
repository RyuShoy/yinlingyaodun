#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""分数分布与库外误识别验证：设计两级置信度阈值。"""
import random
from difflib import SequenceMatcher

from core.drug_matcher import DrugMatcher

SEED = 42
RATES = [0.05, 0.10, 0.20]
TRIALS = 3
POOL = "的地得和与及片丸粒胶囊糖浆口服液缓释肠溶分散滴丸0123456789mg×－-"
CONTEXT = " 口服 每日 遮光密封保存 30℃以下"


def inject_noise(s, rate, rng):
    chars = list(s)
    n_ops = max(1, round(len(s) * rate))
    for _ in range(n_ops):
        if not chars:
            break
        op = rng.random()
        i = rng.randrange(len(chars))
        if op < 0.4:
            chars[i] = rng.choice(POOL)
        elif op < 0.7 and len(chars) > 2:
            del chars[i]
        else:
            chars.insert(i, rng.choice(POOL))
    return "".join(chars)


def match_v2(matcher, text, threshold=0.55):
    norm = matcher._normalize(text)
    results = {}
    for alias, drug_id, alias_name in matcher.alias_map:
        na = matcher._normalize(alias)
        if not na:
            continue
        if na in norm:
            score = 100
        else:
            best = 0.0
            for i in range(0, max(1, len(norm) - len(na) + 1)):
                r = SequenceMatcher(None, na, norm[i:i + len(na)]).ratio()
                if r > best:
                    best = r
            if best < threshold:
                continue
            score = int(best * 80)
        if drug_id not in results or score > results[drug_id]:
            results[drug_id] = score
    return sorted(results.items(), key=lambda kv: -kv[1])


def main():
    matcher = DrugMatcher()
    queries = []
    for d in matcher.drugs:
        queries.append((d["name"], d["id"]))
        if d.get("brand"):
            queries.append((d["brand"], d["id"]))
        for a in d.get("aliases", []):
            qs = (a, d["id"])
            queries.append(qs)

    rng = random.Random(SEED)
    correct_scores, wrong_scores = [], []
    for alias, did in queries:
        for rate in RATES:
            for _ in range(TRIALS):
                noisy = inject_noise(alias, rate, rng) + CONTEXT
                res = match_v2(matcher, noisy)
                if res:
                    if res[0][0] == did:
                        correct_scores.append(res[0][1])
                    else:
                        wrong_scores.append(res[0][1])

    def pct(arr, p):
        if not arr:
            return 0
        s = sorted(arr)
        return s[min(len(s) - 1, int(len(s) * p))]

    print(f"正确Top-1: n={len(correct_scores)}  分数 P5={pct(correct_scores,0.05)} P25={pct(correct_scores,0.25)} 中位={pct(correct_scores,0.5)}")
    print(f"错误Top-1: n={len(wrong_scores)}  分数 P50={pct(wrong_scores,0.5)} P75={pct(wrong_scores,0.75)} P95={pct(wrong_scores,0.95)} 最大={max(wrong_scores) if wrong_scores else 0}")

    # 库外查询（不在药库中的真实药品/无关文本）
    known = set()
    for d in matcher.drugs:
        known.add(matcher._normalize(d["name"]))
        for a in d.get("aliases", []):
            known.add(matcher._normalize(a))
        if d.get("brand"):
            known.add(matcher._normalize(d["brand"]))

    outside = ["六味地黄丸", "云南白药胶囊", "风油精", "维生素C泡腾片", "褪黑素片",
               "复合维生素片", "鱼肝油胶囊", "葡萄糖酸锌口服液", "保和丸", "银翘解毒片",
               "益母草颗粒", "乌鸡白凤丸", "板蓝根冲剂", "藿香正气软胶囊", "诺氟沙星胶囊",
               "左氧氟沙星片", "甲硝唑凝胶", "酮康唑乳膏", "氢化可的松软膏", "地塞米松片"]
    print("\n库外查询Top-1匹配（理想：低分或不匹配）：")
    fp_high = 0
    for q in outside:
        if matcher._normalize(q) in known:
            print(f"  [跳过-实际在库] {q}")
            continue
        res = match_v2(matcher, q + CONTEXT)
        top = res[0] if res else ("-", 0)
        flag = ""
        if top[1] >= 57:
            fp_high += 1
            flag = "  <-- 高置信误报!"
        print(f"  {q:12s} -> {top[0]:16s} score={top[1]}{flag}")
    print(f"\n高置信误报(>=57): {fp_high}/{len(outside)}")


if __name__ == "__main__":
    main()
