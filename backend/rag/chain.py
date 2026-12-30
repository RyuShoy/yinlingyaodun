"""
RAG问答链
问题 → 向量检索 → DeepSeek生成（离线时模板降级）→ 带来源回答
"""

import json
import re
import urllib.request
from typing import List, Dict, Any

from core.config import settings, MEDICAL_DISCLAIMER
from rag import store


SYSTEM_PROMPT = """你是"银龄药盾"平台的老年用药安全助手，服务对象是中国老年人及其家属。回答要求：
1. 用通俗、温和的中文，像社区药师跟老人聊天，避免专业术语（必须用时括号解释）
2. 结构简短清晰，先给结论再讲原因
3. 涉及具体药物操作（剂量调整、停药、换药）必须提醒"请咨询医生或药师"
4. 只依据提供的参考资料回答，资料没有的内容如实说明"资料里没有提到，建议咨询医生"
5. 涉及急救情况（胸痛不缓解、严重出血、意识不清）提醒立即拨打120"""


class RAGChain:

    def ask(self, question: str, history: List[Dict[str, str]] = None) -> Dict[str, Any]:
        if re.search(r"过量|误服|误食|中毒|意识不清|呼吸困难|昏迷|严重出血",question):
            return self._format("如果发生误服、过量或紧急不适，请立即联系当地急救服务，勿等待应用答复。", [], "safety")
        if re.search(r"漏服|漏吃|忘.{0,5}(服|吃)|补服|补吃|多吃|吃多|吃错|加量|减量|剂量|停药|换药|几片|几粒|吃多少|一起吃|同时服", question):
            return self._format("仅凭提问无法判断个人用药方案。请先核实药品、规格、医嘱和上次服用时间，联系医生或药师确认。请勿根据打卡或问答自行补服、停药或调整剂量。", [], "safety")
        hits = store.query(question)
        if not hits or hits[0]["distance"] > 0.85:
            return self._format("资料匹配度不足，暂时无法回答。请核实药名并咨询医生或药师。", [], "unmatched")
        if settings.LLM_API_KEY:
            answer = self._llm_answer(question, hits, history)
            if answer:
                return self._format(answer, hits, "rag+llm")
        answer = self._offline_answer(question, hits)
        return self._format(answer, hits[:1], "rag+local")

    def _llm_answer(self, question: str, hits, history) -> str:
        try:
            context = "\n\n".join(
                f"【资料{i+1}】来源：{h['source']} - {h['title']}\n{h['text']}" for i, h in enumerate(hits)
            )
            messages = [{"role": "system", "content": SYSTEM_PROMPT}]
            if history:
                for h in history[-4:]:
                    messages.append({"role": h.get("role", "user"), "content": h.get("content", "")})
            messages.append({
                "role": "user",
                "content": f"参考资料：\n{context}\n\n老人/家属的问题：{question}",
            })
            payload = {
                "model": settings.LLM_MODEL,
                "messages": messages,
                "temperature": 0.3,
                "max_tokens": 800,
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
            with urllib.request.urlopen(req, timeout=settings.LLM_TIMEOUT + 15) as resp:
                data = json.loads(resp.read().decode())
            return data["choices"][0]["message"]["content"].strip()
        except Exception as e:
            print(f"[RAG] LLM调用失败: {e}")
            return ""

    def _offline_answer(self, question: str, hits) -> str:
        if not hits:
            return f"很抱歉，知识库中暂时没有找到与「{question}」相关的内容。建议咨询医生或药师。\n\n{MEDICAL_DISCLAIMER}"
        best = hits[0]
        text = best["text"].strip()
        sentences = re.split(r"(?<=[。！？\n])", text)
        selected = "".join(s for s in sentences[:6] if not re.search(r"补服|补吃|停药|停用|加量|减量|剂量|用法用量|[0-9]\s*(?:片|粒|mg|毫克)",s))[:600]
        if not selected.strip():
            return "当前资料不足以回答，请向医生或药师核对。"
        return (
            f"根据知识库【{best['source']}】的内容：\n\n{selected}\n\n"
            f"如需更详细的解答，建议咨询医生或药师。\n\n{MEDICAL_DISCLAIMER}"
        )

    def _format(self, answer: str, hits, mode: str) -> Dict[str, Any]:
        return {
            "answer": answer,
            "sources": [
                {"source": h["source"], "title": h["title"], "score": round(1 - h["distance"], 3)}
                for h in hits
            ],
            "mode": mode,
            "disclaimer": MEDICAL_DISCLAIMER,
        }
