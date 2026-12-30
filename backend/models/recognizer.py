"""
识药引擎
拍照 → RapidOCR提取文本 → 药库智能匹配 → 药品信息卡片
"""

import re
import time
from typing import List, Dict, Any, Optional
from dataclasses import dataclass

import cv2
import numpy as np

from core.config import settings
from core.drug_matcher import DrugMatcher, DrugMatch


class DrugRecognizer:
    def __init__(self):
        self.matcher = DrugMatcher()
        self._ocr = None

    @property
    def ocr(self):
        if self._ocr is None:
            from rapidocr_onnxruntime import RapidOCR
            self._ocr = RapidOCR()
        return self._ocr

    def _preprocess(self, image: np.ndarray) -> np.ndarray:
        if len(image.shape) == 2:
            gray = image
        else:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        if gray.shape[0] > 2000:
            scale = 2000 / gray.shape[0]
            gray = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        gray = clahe.apply(gray)
        return gray

    def extract_text(self, image: np.ndarray) -> Dict[str, Any]:
        t0 = time.time()
        gray = self._preprocess(image)
        result, _ = self.ocr(gray)
        if result is None:
            return {"text": "", "items": [], "count": 0, "latency_ms": int((time.time() - t0) * 1000)}
        items = [{"text": line[1], "conf": round(float(line[2]), 3), "box": [int(v) for v in line[0][0]]} for line in result]
        items = [i for i in items if i["conf"] >= settings.OCR_CONF_THRESHOLD]
        full_text = " ".join(i["text"] for i in items)
        return {
            "text": full_text,
            "items": items,
            "count": len(items),
            "latency_ms": int((time.time() - t0) * 1000),
        }

    def recognize(self, image: np.ndarray) -> Dict[str, Any]:
        ocr_result = self.extract_text(image)
        if not ocr_result["text"]:
            return {
                "success": False,
                "message": "未能识别图片文字，请对准药品名称拍摄，光线充足、避免反光",
                "ocr": ocr_result,
                "candidates": [],
                "best": None,
                "is_instruction": False,
            }
        matches: List[DrugMatch] = self.matcher.match(ocr_result["text"][:500])
        candidates = [m.__dict__ for m in matches[:5]]
        best = None
        drug_detail = None
        if self.matcher.accepted(matches):
            best = candidates[0]
            drug_detail = self.get_drug(matches[0].drug_id)
        is_instruction = ocr_result["count"] > 25 or len(ocr_result["text"]) > 200
        if is_instruction:
            best = drug_detail = None
        return {
            "success": best is not None,
            "message": "候选药品，请核对原盒" if best else "匹配分数不足或有相近候选，请重拍药盒正面或手动搜索",
            "ocr": ocr_result,
            "candidates": candidates,
            "best": best,
            "drug": drug_detail,
            "is_instruction": is_instruction,
        }

    def get_drug(self, drug_id: str) -> Optional[Dict[str, Any]]:
        for d in self.matcher.drugs:
            if d["id"] == drug_id:
                return d
        return None

    def search(self, query: str) -> List[Dict[str, Any]]:
        if not query.strip():
            return self.matcher.drugs
        norm_query = self.matcher._normalize(query)
        scored = []
        for d in self.matcher.drugs:
            name = self.matcher._normalize(d["name"])
            if name == norm_query:
                s = 100
            elif norm_query in name:
                s = 90
            else:
                s = int(SequenceMatcherLike(d, norm_query) * 60)
            if s >= 30:
                scored.append((s, d))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [d for _, d in scored[:10]]


def SequenceMatcherLike(d: Dict, norm_query: str) -> float:
    from difflib import SequenceMatcher
    fields = [d["name"]] + d.get("aliases", []) + ([d["brand"]] if d.get("brand") else [])
    best = 0.0
    for f in fields:
        r = SequenceMatcher(None, norm_query, DrugMatcher._normalize(f)).ratio()
        best = max(best, r)
    return best
