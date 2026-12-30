"""Run local, independently labelled photo / interaction test sets. Never include raw photos in release."""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path
import cv2
import numpy as np

from core.schedule_db import engine, catalog
from models.recognizer import DrugRecognizer


def rate(a,b):
    return round(a/b,4) if b else None


def photos(rows, root):
    model = DrugRecognizer()
    result = Counter()
    seen = set()
    for row in rows:
        path=(root/row["photo"]).resolve()
        if not path.is_relative_to(root) or not path.is_file() or path in seen:
            raise ValueError("图片缺失、超出数据集或重复")
        seen.add(path)
        expected=row["drug_id"].strip()
        if expected != "OUT" and expected not in catalog():
            raise ValueError("未识别的标签。库外药请填 OUT")
        img=cv2.imdecode(np.frombuffer(path.read_bytes(),np.uint8),cv2.IMREAD_COLOR)
        if img is None:
            raise ValueError("无法解码图片")
        r=model.recognize(img)
        actual=r["best"]["drug_id"] if r["success"] else None
        if expected=="OUT":
            result["outside"]+=1
            result["false_accept"]+=int(bool(actual))
        else:
            result["inside"]+=1
            result["correct"]+=int(actual==expected)
            result["rejected"]+=int(not actual)
            result["wrong"]+=int(bool(actual) and actual!=expected)
    return dict(counts=dict(result), correct_all_known=rate(result["correct"],result["inside"]),
                correct_accepted_known=rate(result["correct"],result["correct"]+result["wrong"]),
                false_accept_outside=rate(result["false_accept"],result["outside"]))


def pairs(rows):
    counts=Counter()
    seen=set()
    for row in rows:
        ids=(row["drug_a"],row["drug_b"])
        key=frozenset(ids)
        expected=row["level"].strip()
        if len(key)!=2 or key in seen or not key.issubset(catalog()):
            raise ValueError("组合重复或药品编号错误")
        if expected not in ("safe","info","warning","severe","contraindicated") or not all(
                row[k].strip() for k in ("evidence","reviewer","review_date")):
            raise ValueError("需要分级、证据、审核人编号和日期")
        seen.add(key)
        actual=engine().check(ids)["safety_level"]
        k=("t" if (actual=="safe")== (expected=="safe") else "f")+("n" if actual=="safe" else "p")
        counts[k]+=1
        counts["same_level"]+=int(expected==actual)
    return dict(counts=dict(counts), recall=rate(counts["tp"], counts["tp"]+counts["fn"]),
                false_positive_rate=rate(counts["fp"], counts["fp"]+counts["tn"]),
                exact_level=rate(counts["same_level"],len(seen)))


def export_review(path):
    with path.open("x",encoding="utf-8-sig",newline="") as f:
        writer=csv.writer(f)
        writer.writerow(["type","id","content","source","scope","evidence_level","reviewer","review_date","decision"])
        for d in catalog().values():
            writer.writerow(["drug",d["id"],json.dumps(d,ensure_ascii=False),"","","","","","待审核"])
        for r in engine().pair_rules+list(engine().duplicate_rules.values()):
            writer.writerow(["rule",r.get("id") or "dup_"+r["ingredient"],json.dumps(r,ensure_ascii=False),"","","","","","待审核"])


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("mode", choices=["photos","pairs","review"])
    parser.add_argument("csv",type=Path)
    args=parser.parse_args()
    if args.mode=="review":
        export_review(args.csv)
    else:
        with args.csv.open(encoding="utf-8-sig",newline="") as f:
            data=list(csv.DictReader(f))
        if not data:
            parser.error("尚无独立标注样本")
        metrics=photos(data,args.csv.resolve().parent) if args.mode=="photos" else pairs(data)
        print(json.dumps(metrics,ensure_ascii=False,indent=2))
