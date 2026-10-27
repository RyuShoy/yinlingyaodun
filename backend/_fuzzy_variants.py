#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""模糊匹配变体对比实验：找出噪声鲁棒性最优算法。"""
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


def bigram_dice(a, b):
    if len(a) < 2 or len(b) < 2:
        return 1.0 if a == b else (0.5 if (a in b or b in a) else 0.0)
    ga = [a[i:i+2] for i in range(len(a)-1)]
    gb = [b[i:i+2] for i in range(len(b)-1)]
    if not ga or not gb:
        return 0.0
    common = 0
    gbs = list(gb)
    for g in ga:
        if g in gbs:
            common += 1
            gbs.remove(g)
    return 2 * common / (len(ga) + len(gb))


def build_queries(matcher):
    qs = []
    for d in matcher.drugs:
        qs.append((d["name"], d["id"]))
        if d.get("brand"):
            qs.append((d["brand"], d["id"]))
        for a in d.get("aliases", []):
            qs.append((a, d["id"]))
    return qs


def variant_match(matcher, text, threshold, step_mode, sim="seq"):
    norm = matcher._normalize(text)
    results = {}
    for alias, drug_id, alias_name in matcher.alias_map:
        na = matcher._normalize(alias)
        if not na:
            continue
        if na in norm:
            score = 100
        else:
            step = 1 if step_mode == "fine" else max(1, len(na) // 3)
            best = 0.0
            if sim == "seq":
                for i in range(0, max(1, len(norm) - len(na) + 1), step):
                    r = SequenceMatcher(None, na, norm[i:i + len(na)]).ratio()
                    if r > best:
                        best = r
            else:
                for i in range(0, max(1, len(norm) - len(na) + 1), step):
                    r = bigram_dice(na, norm[i:i + len(na)])
                    if r > best:
                        best = r
            if best < threshold:
                continue
            score = int(best * 80)
        if drug_id not in results or score > results[drug_id]:
            results[drug_id] = score
    return sorted(results.items(), key=lambda kv: -kv[1])


def evaluate(matcher, queries, threshold, step_mode, sim):
    rng = random.Random(SEED)
    total = hit = 0
    for alias, did in queries:
        for rate in RATES:
            for _ in range(TRIALS):
                noisy = inject_noise(alias, rate, rng) + CONTEXT
                res = variant_match(matcher, noisy, threshold, step_mode, sim)
                total += 1
                if res and res[0][0] == did:
                    hit += 1
    return hit / total


def main():
    matcher = DrugMatcher()
    queries = build_queries(matcher)
    print(f"查询数: {len(queries)} × {len(RATES)}档 × {TRIALS}次")

    variants = [
        ("当前(阈值0.7, 粗步长, SeqMatcher)", 0.7, "coarse", "seq"),
        ("阈值0.7 + 细步长", 0.7, "fine", "seq"),
        ("阈值0.55 + 细步长", 0.55, "fine", "seq"),
        ("阈值0.55 + 细步长 + BigramDice", 0.55, "fine", "dice"),
        ("阈值0.45 + 细步长 + BigramDice", 0.45, "fine", "dice"),
        ("阈值0.6 + 细步长 + BigramDice", 0.6, "fine", "dice"),
    ]
    for name, th, step, sim in variants:
        acc = evaluate(matcher, queries, th, step, sim)
        print(f"  {name:38s} 噪声Top-1 = {acc:6.1%}")


if __name__ == "__main__":
    main()
