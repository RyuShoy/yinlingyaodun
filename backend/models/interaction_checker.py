"""
用药冲突检测引擎
药箱多药 → 成分级相互作用匹配 → 重复成分检测 → 红黄绿分级 + 通俗解释
"""

import json
from typing import List, Dict, Any, Optional
from itertools import combinations

from core.config import settings
from core.drug_matcher import DrugMatcher

SEVERITY_LEVEL = {
    "contraindicated": 0,
    "severe": 1,
    "warning": 2,
    "info": 3,
}
SEVERITY_LABEL = {
    "contraindicated": "高风险",
    "severe": "严重风险",
    "warning": "谨慎联用",
    "info": "使用提示",
}


class InteractionChecker:
    def __init__(self, drugs_path: Optional[str] = None, rules_path: Optional[str] = None):
        self.matcher = DrugMatcher(drugs_path)
        if rules_path is None:
            rules_path = str(settings.DATA_DIR / "interactions.json")
        with open(rules_path, encoding="utf-8") as f:
            rules = json.load(f)
        self.pair_rules = rules["pair_rules"]
        self.duplicate_rules = {r["ingredient"]: r for r in rules["duplicate_ingredient_rules"]}
        self.class_map = rules.get("class_ingredients_map", {})

    def _drug_ingredients(self, drug_id: str) -> List[str]:
        for d in self.matcher.drugs:
            if d["id"] == drug_id:
                ings = list(d.get("ingredients", []))
                for comp_ing, members in self.class_map.items():
                    for m in members:
                        if m in ings and comp_ing not in ings:
                            ings.append(comp_ing)
                return ings
        return []

    def _drug_name(self, drug_id: str) -> str:
        for d in self.matcher.drugs:
            if d["id"] == drug_id:
                name = d["name"]
                if d.get("brand"):
                    name += f"（{d['brand']}）"
                return name
        return drug_id

    def check(self, drug_ids: List[str], profile=None) -> Dict[str, Any]:
        profile = profile or {}
        unknown = [d for d in drug_ids if not self._drug_ingredients(d)]
        drug_ids = [d for d in drug_ids if d not in unknown]
        drug_ids = list(dict.fromkeys(drug_ids))
        conflicts: List[Dict[str, Any]] = []
        seen: set = set()

        if len(drug_ids) >= 2:
            for a_id, b_id in combinations(drug_ids, 2):
                a_ings = set(self._drug_ingredients(a_id))
                b_ings = set(self._drug_ingredients(b_id))
                for rule in self.pair_rules:
                    a_hit = a_ings & set(rule["a"])
                    b_hit = b_ings & set(rule["b"])
                    if a_hit and b_hit:
                        key = (rule["id"], frozenset([a_id, b_id]))
                        if key not in seen:
                            seen.add(key)
                            conflicts.append({
                                "type": "interaction",
                                "rule_id": rule["id"],
                                "severity": rule["severity"],
                                "severity_label": SEVERITY_LABEL[rule["severity"]],
                                "drug_a": self._drug_name(a_id),
                                "drug_b": self._drug_name(b_id),
                                "match_a": sorted(a_hit),
                                "match_b": sorted(b_hit),
                                "mechanism": rule["mechanism"],
                                "advice": rule["advice"],
                            })
                    a_hit2 = b_ings & set(rule["a"])
                    b_hit2 = a_ings & set(rule["b"])
                    if a_hit2 and b_hit2 and rule["a"] != rule["b"]:
                        key = (rule["id"], frozenset([a_id, b_id]))
                        if key not in seen:
                            seen.add(key)
                            conflicts.append({
                                "type": "interaction",
                                "rule_id": rule["id"],
                                "severity": rule["severity"],
                                "severity_label": SEVERITY_LABEL[rule["severity"]],
                                "drug_a": self._drug_name(b_id),
                                "drug_b": self._drug_name(a_id),
                                "match_a": sorted(a_hit2),
                                "match_b": sorted(b_hit2),
                                "mechanism": rule["mechanism"],
                                "advice": rule["advice"],
                            })

        for ing, rule in self.duplicate_rules.items():
            holders = []
            for d_id in drug_ids:
                if ing in self._drug_ingredients(d_id):
                    holders.append(self._drug_name(d_id))
            if len(holders) >= 2:
                key = ("dup", ing)
                if key not in seen:
                    seen.add(key)
                    conflicts.append({
                        "type": "duplicate_ingredient",
                        "rule_id": f"dup_{ing}",
                        "severity": rule["severity"],
                        "severity_label": SEVERITY_LABEL[rule["severity"]],
                        "ingredient": ing,
                        "drug_a": holders[0],
                        "drug_b": holders[1] if len(holders) > 1 else "",
                        "all_drugs": holders,
                        "mechanism": rule["mechanism"],
                        "advice": rule["advice"],
                    })

        conflicts.sort(key=lambda c: SEVERITY_LEVEL[c["severity"]])

        # 只展示规则依据，未审定的操作性建议不进入界面或语音。
        for c in conflicts:
            c["advice"] = "请让医生或药师核对具体药品和医嘱，勿自行调整用药。"
            c["source"] = "本地规则库 · " + c["rule_id"] + " · 待药师审核"
            if c["type"] == "duplicate_ingredient":
                c["same_class"] = c["ingredient"] in self.class_map and len(self.class_map[c["ingredient"]]) > 1
        personal = self._personal(drug_ids, profile)
        findings = conflicts + personal
        worst = min((c["severity"] for c in findings), key=SEVERITY_LEVEL.get, default="safe")
        partial = bool(unknown) or len(drug_ids) < 2
        if partial and not findings:
            worst = "unknown"
        note = "有未收录的药品，无法完整判断。" if unknown else (
            "至少需要两种已收录的药品才能判断药物间相互作用。" if partial else "")
        summary = {
            "contraindicated": "发现高风险组合，请尽快联系医生或药师核对。",
            "severe": "发现严重风险提示，请尽快联系医生或药师核对。",
            "warning": "有需要专业人员核对的用药情况。",
            "info": "有用药注意事项，请查看详情。",
            "safe": "当前规则库未发现已知冲突，仍需遵医嘱。",
            "unknown": "信息不足，无法判断。",
        }[worst] + note
        findings.sort(key=lambda c: SEVERITY_LEVEL[c["severity"]])
        lines = [self.describe(c) for c in findings]
        return {
            "drug_count": len(drug_ids), "drugs": [self._drug_name(d) for d in drug_ids],
            "unknown_ids": unknown, "partial": partial,
            "conflicts": conflicts, "personal": personal, "conflict_count": len(findings),
            "safety_level": worst, "summary": summary, "details": lines,
            "plain_summary": "\n".join(lines[:3]) if lines else "检查范围有限，请核对实际用药清单。",
        }

    @staticmethod
    def describe(c):
        if c["type"] == "profile":
            return f'{c["drug_a"]} · {c["mechanism"]}'
        if c["type"] == "duplicate_ingredient":
            kind = "同类药物" if c["same_class"] else "重复成分"
            return f'{"、".join(c["all_drugs"])} · {kind}（{c["ingredient"]}）'
        return f'{c["drug_a"]}与{c["drug_b"]} · {c["mechanism"]}'

    def _personal(self, ids, profile):
        """档案 → 原文字段 / 既有规则。只做字面匹配，不推断疾病或剂量。"""
        out = []
        for d in self.matcher.drugs:
            if d["id"] not in ids:
                continue
            def add(reason, source, level="warning"):
                out.append(dict(type="profile", severity=level, severity_label=SEVERITY_LABEL[level],
                                drug_a=self._drug_name(d["id"]), mechanism=reason, source=source))
            ingredients = set(self._drug_ingredients(d["id"]))
            for term in profile.get("allergies", []):
                for ing in sorted(ingredients | {d["name"], d.get("brand") or ""}):
                    if term.casefold() in ing.casefold():
                        add(f"过敏记录「{term}」与「{ing}」文字匹配，请核实。", "个人档案 → 药名或成分类别", "severe")
                        break
            for term in profile.get("conditions", []):
                for line in d.get("contraindications", []):
                    if term in line:
                        add(f"病史关键词「{term}」出现在禁忌条目「{line}」", "个人档案 → 药库禁忌原文")
                        break
            for item in profile.get("foods", []):
                for rule in self.pair_rules:
                    if ((item in rule["b"] and ingredients.intersection(rule["a"])) or
                            (item in rule["a"] and ingredients.intersection(rule["b"]))):
                        add(f'饮食记录「{item}」 · {rule["mechanism"]}', "饮食 → " + rule["id"], rule["severity"])
        return out
