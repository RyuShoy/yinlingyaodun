#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
算法量化评估（消融实验）
========================
A. 识药匹配引擎：四级别名（通用名/商品名/别名/成分）识别率
   + OCR噪声鲁棒性（5%/10%/20% 字符扰动）
   + 消融：仅精确匹配 vs 精确+模糊匹配
B. 冲突检测引擎：全规则召回率 + 负样本误报率 + 分级正确性
C. 延迟实测

输出: ../docs/算法量化评估.md
"""
import json
import random
import time
from pathlib import Path

from core.drug_matcher import DrugMatcher
from models.interaction_checker import InteractionChecker

SEED = 42
NOISE_RATES = [0.05, 0.10, 0.20]
TRIALS = 3
CONFUSION_POOL = "的地得和与及片丸粒胶囊糖浆口服液缓释肠溶分散滴丸0123456789mg×－-"
CONTEXT = " 口服 每日 遮光密封保存 30℃以下"


def inject_noise(s: str, rate: float, rng: random.Random) -> str:
    chars = list(s)
    n_ops = max(1, round(len(s) * rate)) if rate > 0 else 0
    for _ in range(n_ops):
        if not chars:
            break
        op = rng.random()
        i = rng.randrange(len(chars))
        if op < 0.4:
            chars[i] = rng.choice(CONFUSION_POOL)
        elif op < 0.7 and len(chars) > 2:
            del chars[i]
        else:
            chars.insert(i, rng.choice(CONFUSION_POOL))
    return "".join(chars)


def match_exact(matcher: DrugMatcher, text: str) -> list:
    norm = matcher._normalize(text)
    hits = {}
    for alias, drug_id, alias_name in matcher.alias_map:
        na = matcher._normalize(alias)
        if na and na in norm and drug_id not in hits:
            hits[drug_id] = (len(na), alias_name)
    return [d for d, _ in sorted(hits.items(), key=lambda kv: -kv[1][0])]


def main():
    rng = random.Random(SEED)
    matcher = DrugMatcher()
    drugs = {d["id"]: d for d in matcher.drugs}

    # ============ A. 匹配引擎 ============
    levels = {"通用名": [], "商品名": [], "别名": [], "成分": []}
    for d in matcher.drugs:
        levels["通用名"].append((d["name"], d["id"]))
        if d.get("brand"):
            levels["商品名"].append((d["brand"], d["id"]))
        for a in d.get("aliases", []):
            levels["别名"].append((a, d["id"]))
        for ing in d.get("ingredients", []):
            levels["成分"].append((ing, d["id"]))

    lines = []
    print("=" * 64)
    print("A. 识药匹配引擎量化评估")
    print("=" * 64)

    clean_rows = []
    latencies = []
    all_queries = []
    for level, qs in levels.items():
        top1 = top3 = 0
        for alias, did in qs:
            q = alias + CONTEXT
            t0 = time.perf_counter()
            res = matcher.match(q)
            latencies.append(time.perf_counter() - t0)
            all_queries.append((alias, did))
            if res and res[0].drug_id == did:
                top1 += 1
            if any(m.drug_id == did for m in res[:3]):
                top3 += 1
        clean_rows.append((level, len(qs), top1 / len(qs), top3 / len(qs)))
        print(f"  {level:4s} n={len(qs):3d}  top1={top1/len(qs):6.1%}  top3={top3/len(qs):6.1%}")

    # 噪声鲁棒性 + 消融（精确 vs 精确+模糊）
    noise_rows = []
    gates = []
    for rate in NOISE_RATES:
        full_hit = exact_hit = accepted = correct = 0
        total = 0
        for alias, did in all_queries:
            for t in range(TRIALS):
                noisy = inject_noise(alias, rate, rng) + CONTEXT
                total += 1
                res = matcher.match(noisy)
                if res and res[0].drug_id == did:
                    full_hit += 1
                if matcher.accepted(res):
                    accepted += 1
                    correct += res[0].drug_id == did
                if match_exact(matcher, noisy)[:1] == [did]:
                    exact_hit += 1
        gates.append((rate, total, accepted, correct))
        noise_rows.append((rate, exact_hit / total, full_hit / total))
        print(f"  噪声{rate:.0%}: 仅精确 top1={exact_hit/total:6.1%}  精确+模糊 top1={full_hit/total:6.1%}")

    match_ms = sum(latencies) / len(latencies) * 1000

    # ============ B. 冲突检测引擎 ============
    print("=" * 64)
    print("B. 冲突检测引擎量化评估")
    print("=" * 64)
    checker = InteractionChecker()
    ids = [d["id"] for d in matcher.drugs]

    def ground_truth(a, b):
        a_ings = set(checker._drug_ingredients(a))
        b_ings = set(checker._drug_ingredients(b))
        rules = []
        for rule in checker.pair_rules:
            if (a_ings & set(rule["a"]) and b_ings & set(rule["b"])) or (
                b_ings & set(rule["a"]) and a_ings & set(rule["b"])
            ):
                rules.append(rule)
        dups = [ing for ing in checker.duplicate_rules if ing in a_ings and ing in b_ings]
        return rules, dups

    positives, negatives = [], []
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            rules, dups = ground_truth(ids[i], ids[j])
            if rules or dups:
                positives.append((ids[i], ids[j], rules, dups))
            else:
                negatives.append((ids[i], ids[j]))

    triggered = set()
    pair_recall = rule_recall = sev_correct = 0
    total_rules = 0
    sev_dist = {}
    for a, b, rules, dups in positives:
        res = checker.check([a, b])
        got_ids = {c["rule_id"] for c in res["conflicts"]}
        triggered.update(got_ids)
        exp_ids = {r["id"] for r in rules} | {f"dup_{ing}" for ing in dups}
        if exp_ids == got_ids:
            pair_recall += 1
        total_rules += len(exp_ids)
        rule_recall += len(exp_ids & got_ids)
        exp_sev = min(
            [r["severity"] for r in rules] + [checker.duplicate_rules[i]["severity"] for i in dups],
            key=lambda s: {"contraindicated": 0, "severe": 1, "warning": 2, "info": 3}[s],
        )
        if res["safety_level"] == exp_sev:
            sev_correct += 1
        sev_dist[exp_sev] = sev_dist.get(exp_sev, 0) + 1

    fp = 0
    check_lat = []
    for a, b in negatives:
        t0 = time.perf_counter()
        res = checker.check([a, b])
        check_lat.append(time.perf_counter() - t0)
        if res["conflict_count"] > 0:
            fp += 1

    n_pairs = len(positives) + len(negatives)
    print(f"  组合总数 C({len(ids)},2)={n_pairs}: 正样本{len(positives)}对, 负样本{len(negatives)}对")
    print(f"  对级召回 {pair_recall}/{len(positives)} = {pair_recall/len(positives):.1%}")
    print(f"  规则级召回 {rule_recall}/{total_rules} = {rule_recall/total_rules:.1%}")
    print(f"  分级正确 {sev_correct}/{len(positives)} = {sev_correct/len(positives):.1%}")
    print(f"  负样本误报 {fp}/{len(negatives)} = {fp/len(negatives):.1%}")
    print(f"  严重度分布 {sev_dist}")

    check_ms = sum(check_lat) / len(check_lat) * 1000

    all_rules = {r["id"] for r in checker.pair_rules} | {"dup_" + x for x in checker.duplicate_rules}
    # ============ 报告 ============
    lines = [
        "# 算法量化评估报告",
        "",
        "> 评估脚本：`backend/ablation_eval.py`（固定种子 42，可复现）",
        "",
        "## A. 识药匹配引擎",
        "",
        "### A1. 四级别名识别率（无噪声，别名加固定模拟上下文）",
        "",
        "| 别名级别 | 查询数 | Top-1 | Top-3 |",
        "|----------|--------|-------|-------|",
    ]
    for level, n, t1, t3 in clean_rows:
        lines.append(f"| {level} | {n} | {t1:.1%} | {t3:.1%} |")

    lines += [
        "",
        "### A2. OCR噪声鲁棒性消融（对药品名施加字符替换/删除/插入扰动）",
        "",
        "| 噪声率 | 仅精确匹配 Top-1 | 精确+模糊匹配 Top-1 | 模糊匹配贡献 |",
        "|--------|-----------------|---------------------|--------------|",
    ]
    for rate, ex, fu in noise_rows:
        lines.append(f"| {rate:.0%} | {ex:.1%} | {fu:.1%} | {(fu-ex)*100:+.1f} pp |")

    lines += [
        "",
        f"共 {len(all_queries)} 个别名查询 × {TRIALS} 次随机扰动 × {len(NOISE_RATES)} 档噪声。",
        "",
        "### A3. 按实际拒识策略统计（模拟文字，未经过相机、OCR 或条码核验）",
        "",
        "| 噪声率 | 样本数 | 接受 | 拒识 | 正确且接受 / 全部 | 接受中正确率 |",
        "|---|---|---|---|---|---|",
        *[f"| {rate:.0%} | {n} | {a} | {n-a} | {c}/{n} = {c/n:.1%} | {c/max(a,1):.1%} |" for rate,n,a,c in gates],
        "",
        "## B. 冲突检测引擎",
        "",
        "仅检验程序与内置规则的一致性。预期值来自同一规则库，无法代表临床准确率。",
        f"独立规则覆盖 {len(triggered)}/{len(all_rules)}。未触发条目 {'、'.join(sorted(all_rules-triggered))}。",
        "",
        f"对药库全部 {n_pairs} 种两两组合（C({len(ids)},2)）逐一检测：",
        "",
        "| 指标 | 结果 |",
        "|------|------|",
        f"| 组合总数 | {n_pairs}（正样本 {len(positives)} 对 / 负样本 {len(negatives)} 对） |",
        f"| 对级召回率 | {pair_recall}/{len(positives)} = **{pair_recall/len(positives):.1%}** |",
        f"| 规则级召回率 | {rule_recall}/{total_rules} = **{rule_recall/total_rules:.1%}** |",
        f"| 红黄绿分级正确率 | {sev_correct}/{len(positives)} = **{sev_correct/len(positives):.1%}** |",
        f"| 负样本误报率 | {fp}/{len(negatives)} = **{fp/len(negatives):.1%}** |",
        "",
        f"正样本严重度分布：{sev_dist}",
        "",
        "## C. 延迟实测（本机 CPU）",
        "",
        "| 操作 | 平均延迟 |",
        "|------|----------|",
        f"| 药品匹配（单次，含索引扫描） | {match_ms:.2f} ms |",
        f"| 冲突检测（两药组合） | {check_ms:.2f} ms |",
    ]

    out = Path(__file__).resolve().parent.parent / "docs" / "算法量化评估.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\n[完成] 报告已写入: {out}")


if __name__ == "__main__":
    main()
