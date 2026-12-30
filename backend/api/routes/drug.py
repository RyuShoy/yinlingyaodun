"""
药品识别与说明书解析路由
"""

import numpy as np
from io import BytesIO
from PIL import Image, UnidentifiedImageError
from starlette.concurrency import run_in_threadpool
from models import packaging
from api.routes.auth import OwnedElder, check_owner, require_account
from core import schedule_db as db
import cv2
from fastapi import Request, APIRouter, UploadFile, File, HTTPException, Query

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
    limit = 10 * 1024**2
    content = await file.read(limit+1)
    if len(content)>limit:
        raise HTTPException(413, "图片需小于 10 MB")
    try:
        with Image.open(BytesIO(content), formats=["JPEG","PNG","WEBP"]) as img:
            if img.width * img.height > 20000000 or max(img.size)>10000:
                raise HTTPException(413,"图片尺寸过大，请缩小后重试")
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError):
        raise HTTPException(400,"请使用有效的 JPG、PNG 或 WebP 图片")
    if not content:
        raise HTTPException(400, "空文件")
    img_array = np.frombuffer(content, np.uint8)
    image = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
    if image is None:
        raise HTTPException(400, "图片解析失败，请上传JPG/PNG格式")
    return image


@router.post("/drug/recognize")
async def recognize_drug(request: Request, elder_id: str | None = None, file: UploadFile = File(...)):
    """拍照识药：药盒/药板照片 → OCR → 药库匹配"""
    if elder_id:
        check_owner(require_account(request), elder_id)
    image = await read_image(file)
    result = await run_in_threadpool(get_recognizer().recognize, image)
    if elder_id:
        await run_in_threadpool(packaging.compare, elder_id, image, result)
    result["disclaimer"] = MEDICAL_DISCLAIMER
    return result


@router.post("/elders/{uid}/samples/{did}")
async def save_sample(uid:OwnedElder, did:str, file:UploadFile = File(...)):
    image = await read_image(file)
    return await run_in_threadpool(packaging.remember, uid, did, image)


@router.delete("/elders/{uid}/samples")
def clear_samples(uid:OwnedElder):
    with db.connection(True) as conn:
        db.require_user(conn,uid)
        conn.execute("DELETE FROM samples WHERE user_id=?", (uid,))
    return {"success":True}


@router.post("/drug/parse-instruction")
async def parse_instruction(file: UploadFile = File(...)):
    """说明书拍照 → OCR全文 → LLM结构化解析 → 适老化大字版"""
    image = await read_image(file)
    ocr_result = await run_in_threadpool(get_recognizer().extract_text, image)
    if not ocr_result["text"] or ocr_result["count"] < 5:
        return {
            "success": False,
            "message": "识别到的文字过少，请对准说明书文字区域重新拍摄",
            "ocr_count": ocr_result["count"],
            "parsed": None,
        }
    parsed = await run_in_threadpool(get_parser().parse, ocr_result["text"])
    match = await run_in_threadpool(get_recognizer().matcher.match, ocr_result["text"][:500])
    drug = None
    if get_recognizer().matcher.accepted(match):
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


def prescription_candidates(lines):
    """只使用完整药名或商品名，不自动填入识别到的剂量或时段。"""
    rec = get_recognizer()
    norm = rec.matcher._normalize
    text = [norm(line) for line in lines]
    candidates = []
    for d in rec.matcher.drugs:
        keys = [norm(key) for key in [d["name"],d.get("brand")] if key and len(key)>=3]
        if any(key in line for line in text for key in keys):
            candidates.append({"id":d["id"],"name":d["name"],"brand":d.get("brand")})
    return candidates


@router.post("/drug/prescription")
async def prescription(file:UploadFile=File(...)):
    image = await read_image(file)
    result = await run_in_threadpool(get_recognizer().extract_text, image)
    return {"drugs":prescription_candidates([i["text"] for i in result["items"]])}
