"""
药品匹配引擎
将OCR提取的文本匹配到药库中的具体药品
"""

import re
import unicodedata
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from difflib import SequenceMatcher
import json
from pathlib import Path

from core.config import settings


@dataclass
class DrugMatch:
    drug_id: str
    drug_name: str
    brand: str
    category: str
    score: int
    matched_alias: str
    ocr_snippet: str


class DrugMatcher:
    def __init__(self, drugs_path: Optional[str] = None):
        if drugs_path is None:
            drugs_path = str(settings.DATA_DIR / "drugs.json")
        with open(drugs_path, encoding="utf-8") as f:
            self.drugs = json.load(f)["drugs"]
        self._build_index()

    def _build_index(self):
        self.alias_map: List[Tuple[str, str, str]] = []
        for d in self.drugs:
            self.alias_map.append((d["name"], d["id"], d["name"]))
            for alias in d.get("aliases", []):
                self.alias_map.append((alias, d["id"], alias))
            if d.get("brand"):
                self.alias_map.append((d["brand"], d["id"], d["brand"]))
            for ing in d.get("ingredients", []):
                self.alias_map.append((ing, d["id"], ing))
        self.alias_map.sort(key=lambda x: len(x[0]), reverse=True)

    @staticmethod
    def _normalize(text: str) -> str:
        text = unicodedata.normalize("NFKC", text)
        text = re.sub(r"\s+", "", text)
        return text.lower()

    @staticmethod
    def accepted(matches):
        # 同分、近分都交给用户核对，不能通过药库顺序断定药名。
        return bool(matches and matches[0].score >= settings.MATCH_SCORE_THRESHOLD and
                    (len(matches) == 1 or matches[0].score - matches[1].score >= 5))

    def match(self, ocr_text: str, confidence_map: Optional[List[Tuple[str, float]]] = None) -> List[DrugMatch]:
        norm_text = self._normalize(ocr_text)
        results: Dict[str, DrugMatch] = {}
        for alias_text, drug_id, alias_name in self.alias_map:
            norm_alias = self._normalize(alias_text)
            if not norm_alias:
                continue
            if norm_alias in norm_text:
                drug = next(d for d in self.drugs if d["id"] == drug_id)
                score = 100
            else:
                ratios = [
                    SequenceMatcher(None, norm_alias, norm_text[i:i + len(norm_alias)]).ratio()
                    for i in range(0, max(0, len(norm_text) - len(norm_alias) + 1))
                ]
                best = max(ratios) if ratios else 0
                if best < 0.55:
                    continue
                drug = next(d for d in self.drugs if d["id"] == drug_id)
                score = int(best * 80)
            if drug_id in results:
                if score > results[drug_id].score:
                    results[drug_id].score = score
                    results[drug_id].matched_alias = alias_name
            else:
                idx = norm_text.find(self._normalize(alias_text))
                snippet = ocr_text[max(0, idx - 10):idx + len(alias_text) + 20] if idx >= 0 else alias_text
                results[drug_id] = DrugMatch(
                    drug_id=drug_id,
                    drug_name=drug["name"],
                    brand=drug.get("brand", ""),
                    category=drug["category"],
                    score=score,
                    matched_alias=alias_name,
                    ocr_snippet=snippet,
                )
        return sorted(results.values(), key=lambda m: m.score, reverse=True)
