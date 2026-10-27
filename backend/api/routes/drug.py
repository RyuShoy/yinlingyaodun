"""
药品识别与说明书解析路由
"""

import numpy as np
import cv2
from fastapi import APIRouter, UploadFile, File, HTTPException, Query

from core.config import settings, MEDICAL_DISCLAIMER
from models.recognizer import DrugRecognizer
from models.instruction_parser import InstructionParser

router = APIRouter(tags=["drug"])

_recognizer: DrugRecognizer = None
_parser: InstructionParser = None


def get_recognizer() -> DrugRecognizer:
    global _recognizer
    if _recognizer is None:
        _recognizer = DrugRecognizer()
    return _recognizer


def get_parser() -> InstructionParser:
    global _parser
    if _parser is None:
        _parser = InstructionParser()
    return _parser


async def read_image(file: UploadFile) -> np.ndarray:
    content = await file.read()
    if not content:
        raise HTTPException(400, "空文件")
    img_array = np.frombuffer(content, np.uint8)
    image = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
    if image is None:
        raise HTTPException(400, "图片解析失败，请上传JPG/PNG格式")
    return image


@router.post("/drug/recognize")
async def recognize_drug(file: UploadFile = File(...)):
    """拍照识药：药盒/药板照片 → OCR → 药库匹配"""
    image = await read_image(file)
    result = get_recognizer().recognize(image)
    result["disclaimer"] = MEDICAL_DISCLAIMER
    return result


@router.post("/drug/parse-instruction")
async def parse_instruction(file: UploadFile = File(...)):
    """说明书拍照 → OCR全文 → LLM结构化解析 → 适老化大字版"""
    image = await read_image(file)
    ocr_result = get_recognizer().extract_text(image)
    if not ocr_result["text"] or ocr_result["count"] < 5:
        return {
            "success": False,
            "message": "识别到的文字过少，请对准说明书文字区域重新拍摄",
            "ocr_count": ocr_result["count"],
            "parsed": None,
        }
    parsed = get_parser().parse(ocr_result["text"])
    match = get_recognizer().matcher.match(ocr_result["text"])
    drug = None
    if match and match[0].score >= settings.MATCH_SCORE_THRESHOLD:
        drug = get_recognizer().get_drug(match[0].drug_id)
    return {
        "success": True,
        "ocr_count": ocr_result["count"],
        "latency_ms": ocr_result["latency_ms"],
        "parsed": parsed,
        "drug": drug,
        "disclaimer": MEDICAL_DISCLAIMER,
    }


@router.get("/drugs")
def list_drugs(q: str = Query("", description="搜索关键词")):
    """药品库搜索"""
    results = get_recognizer().search(q)
    return {"count": len(results), "drugs": results, "disclaimer": MEDICAL_DISCLAIMER}


@router.get("/drugs/{drug_id}")
def drug_detail(drug_id: str):
    drug = get_recognizer().get_drug(drug_id)
    if not drug:
        raise HTTPException(404, "药品不存在")
    return {"drug": drug, "disclaimer": MEDICAL_DISCLAIMER}
