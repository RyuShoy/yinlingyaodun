"""个人包装参考。仅作交叉核对，不由相似度或条码推断处方。"""
import cv2
import numpy as np
from core import schedule_db as db


def extract(image):
    if max(image.shape[:2]) > 1200:
        scale = 1200 / max(image.shape[:2])
        image = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    _, features = cv2.ORB_create(nfeatures=600).detectAndCompute(gray, None)
    try:
        _, codes, _, _ = cv2.barcode_BarcodeDetector().detectAndDecodeWithType(gray)
        codes = sorted({code for code in codes if code.isdigit() and 8 <= len(code) <= 14})
    except (cv2.error, AttributeError):
        codes = []
    return (features.tobytes() if features is not None else b""), codes


def remember(uid, did, image):
    if did not in db.catalog():
        raise ValueError("未知药品")
    blob, codes = extract(image)
    if len(codes)>1 or (not codes and len(blob)<32*30):
        raise ValueError("请拍摄单个清晰包装")
    code = codes[0] if codes else ""
    with db.connection(True) as conn:
        db.require_user(conn,uid)
        if code and conn.execute("SELECT 1 FROM samples WHERE user_id=? AND barcode=? AND drug_id<>?",
                                 (uid,code,did)).fetchone():
            raise ValueError("条码与已有参考不一致")
        conn.execute("INSERT OR REPLACE INTO samples VALUES (?,?,?,?)",(uid,did,blob,code))
    return {"barcode":code}


def compare(uid, image, result):
    features, codes = extract(image)
    with db.connection() as conn:
        db.require_user(conn,uid)
        refs = conn.execute("SELECT * FROM samples WHERE user_id=?",(uid,)).fetchall()
    matches = []
    barcode_matches = []
    conflict = len(codes)>1
    did = result["best"]["drug_id"] if result.get("best") else None
    for r in refs:
        if r["barcode"] and codes:
            if r["barcode"] in codes:
                barcode_matches.append(r["drug_id"])
            elif did == r["drug_id"]:
                conflict = True
        if not features or len(r["features"]) < 64:
            continue
        a,b = [np.frombuffer(x, dtype=np.uint8).reshape(-1,32) for x in (features,r["features"])]
        pairs = cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(a,b,k=2)
        good = {x.trainIdx for x,y in pairs if x.distance < 0.7*y.distance and x.distance < 48}
        if len(good) >= max(30,0.16*min(len(a),len(b))):
            matches.append(r["drug_id"])
    if did and (set(matches+barcode_matches)-{did}):
        conflict = True
    if conflict:
        result.update(success=False, drug=None, best=None, message="包装参考、条码或文字不一致，请核对原盒，重新拍摄或手动搜索。")
    result["packaging"] = {"codes":codes, "samples":len(refs), "disagree":conflict,
                           "visual":[db.engine()._drug_name(x) for x in matches],
                           "barcode":[db.engine()._drug_name(x) for x in barcode_matches]}
    return result
