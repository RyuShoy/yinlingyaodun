"""
说明书智能解析
OCR全文 → LLM结构化提取（离线时正则降级）→ 适老化大字版
"""

import json
import re
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field, asdict

from core.config import settings


@dataclass
class ParsedInstruction:
    drug_name: str = ""
    ingredients: List[str] = field(default_factory=list)
    usage: str = ""
    timing: str = ""
    contraindications: List[str] = field(default_factory=list)
    adverse_effects: str = ""
    elderly_summary: str = ""
    source: str = "regex"
    raw_text_chars: int = 0


SECTION_PATTERNS = [
    ("适应症", r"【?适应症】?"),
    ("用法用量", r"【?用法用量】?|【?用法与用量】?"),
    ("禁忌", r"【?禁忌】?"),
    ("不良反应", r"【?不良反应】?"),
    ("注意事项", r"【?注意事项】?"),
    ("成份", r"【?成份】?|【?成分】?"),
    ("药理毒理", r"【?药理毒理】?"),
]

DOSAGE_PATTERNS = [
    r"一次[0-9.]+\s*(?:片|粒|丸|袋|支|毫升|ml|mg|g|滴)",
    r"一日[0-9]+\s*次",
    r"每日[0-9]+\s*次",
    r"一次[0-9]+\s*[-~－至][0-9]+\s*(?:片|粒|丸|mg)",
]

TIMING_PATTERNS = [
    r"(饭前|餐前|空腹|饭后|餐后|睡前|早餐前|早晨|晚间|餐时|随餐|进食时)[^。]{0,20}(服用|口服|吞服|嚼服|含服)?",
]


class InstructionParser:

    def parse(self, ocr_text: str) -> Dict[str, Any]:
        self.raw_text = ocr_text
        sections = self._split_sections(ocr_text)
        parsed = self._regex_parse(ocr_text, sections)
        if settings.LLM_API_KEY:
            llm_result = self._llm_parse(ocr_text)
            if llm_result:
                parsed = self._merge(parsed, llm_result)
                parsed.source = "llm+regex"
        parsed.elderly_summary = self._build_summary(parsed)
        return asdict(parsed)

    def _split_sections(self, text: str) -> Dict[str, str]:
        positions = []
        for key, pattern in SECTION_PATTERNS:
            for m in re.finditer(pattern, text):
                positions.append((m.start(), m.end(), key))
        positions.sort()
        sections = {}
        for i, (start, end, key) in enumerate(positions):
            next_start = positions[i + 1][0] if i + 1 < len(positions) else len(text)
            sections[key] = text[end:next_start].strip()[:400]
        return sections

    def _regex_parse(self, text: str, sections: Dict[str, str]) -> ParsedInstruction:
        parsed = ParsedInstruction(raw_text_chars=len(text))
        name_match = re.search(r"([\u4e00-\u9fa5A-Za-z]{2,20}(?:片|胶囊|丸|颗粒|口服液|缓释片|肠溶片|分散片|滴丸|注射液))", text)
        if name_match:
            parsed.drug_name = name_match.group(1)
        comp = sections.get("成份", "")
        if comp:
            parts = re.split(r"[、,，;；\s]+", comp[:200])
            parsed.ingredients = [p for p in parts if 2 <= len(p) <= 15 and re.search(r"[\u4e00-\u9fa5]", p)][:8]
        usage_text = sections.get("用法用量", "")
        dosages = []
        for p in DOSAGE_PATTERNS:
            dosages += re.findall(p, usage_text)
        parsed.usage = "、".join(dict.fromkeys(dosages)) if dosages else "请遵医嘱或查看说明书原文"
        timings = []
        for p in TIMING_PATTERNS:
            timings += re.findall(p, usage_text)
        if timings:
            parsed.timing = timings[0][0] if isinstance(timings[0], tuple) else timings[0]
        contra = sections.get("禁忌", "")
        if contra:
            parsed.contraindications = [
                c.strip("。；;，, ")
                for c in re.split(r"[。;；]", contra)
                if 4 <= len(c.strip()) <= 60
            ][:5]
        parsed.adverse_effects = sections.get("不良反应", "")[:200] or "详见说明书原文"
        return parsed

    def _llm_parse(self, ocr_text: str) -> Optional[Dict[str, Any]]:
        try:
            import http.client
            import urllib.request
            payload = {
                "model": settings.LLM_MODEL,
                "messages": [
                    {"role": "system", "content": "你是药品说明书解析助手。从OCR文本中提取结构化信息，输出JSON（不要markdown代码块）。字段：drug_name(药品名), ingredients(成分数组), usage(用法用量原文摘录), timing(服用时机如饭前/饭后/睡前), contraindications(禁忌数组), adverse_effects(不良反应摘录)。OCR文本可能有噪声，无法确定的内容填空字符串/空数组。"},
                    {"role": "user", "content": ocr_text[:3000]},
                ],
                "temperature": 0.1,
            }
            req = urllib.request.Request(
                settings.LLM_API_URL,
                data=json.dumps(payload).encode(),
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {settings.LLM_API_KEY}",
                },
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=settings.LLM_TIMEOUT) as resp:
                data = json.loads(resp.read().decode())
            content = data["choices"][0]["message"]["content"].strip()
            content = re.sub(r"^```(?:json)?|```$", "", content.strip(), flags=re.M).strip()
            result = json.loads(content)
            return result
        except Exception as e:
            print(f"[Parser] LLM解析失败，使用正则结果: {e}")
            return None

    def _merge(self, base: ParsedInstruction, llm: Dict[str, Any]) -> ParsedInstruction:
        if llm.get("drug_name"):
            base.drug_name = llm["drug_name"]
        if llm.get("ingredients"):
            base.ingredients = [str(i) for i in llm["ingredients"] if i][:8]
        if llm.get("usage"):
            base.usage = llm["usage"]
        if llm.get("timing"):
            base.timing = llm["timing"]
        if llm.get("contraindications"):
            base.contraindications = [str(c) for c in llm["contraindications"] if c][:5]
        if llm.get("adverse_effects"):
            base.adverse_effects = llm["adverse_effects"]
        return base

    def _build_summary(self, p: ParsedInstruction) -> str:
        parts = []
        if p.drug_name:
            parts.append(f"识别到的名称为【{p.drug_name}】。")
        if p.usage and p.usage != "请遵医嘱或查看说明书原文":
            parts.append(f"用法用量：{p.usage}。")
        if p.timing:
            parts.append(f"服用时机：{p.timing}。")
        if p.contraindications:
            parts.append(f"禁忌栏摘录：{ '；'.join(p.contraindications[:3]) }。")
        parts.append("请对照原文确认提取结果，按个人医嘱核对剂量。")
        return "".join(parts)
