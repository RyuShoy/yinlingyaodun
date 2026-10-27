# -*- coding: utf-8 -*-
"""生成测试用药品图片（模拟药盒/说明书照片）用于冒烟测试"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import cv2
import numpy as np

OUT = Path(__file__).parent / "test_images"
OUT.mkdir(exist_ok=True)

FONT = cv2.FONT_HERSHEY_SIMPLEX


def put_chinese(img, text, pos, size, color=(30, 30, 30), thickness=6):
    """用PIL绘制中文文本"""
    from PIL import Image, ImageDraw, ImageFont
    pil = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
    draw = ImageDraw.Draw(pil)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/msyhbd.ttc", size)
    except OSError:
        font = ImageFont.truetype("C:/Windows/Fonts/simhei.ttf", size)
    draw.text(pos, text, font=font, fill=color[::-1] if len(color) == 3 else color)
    return cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR)


def save_img(img, name):
    ok, buf = cv2.imencode(".jpg", img)
    (OUT / name).write_bytes(buf.tobytes())


# 1. 药盒：络活喜
box = np.full((700, 900, 3), 245, dtype=np.uint8)
box = put_chinese(box, "络活喜", (80, 60), 110)
box = put_chinese(box, "苯磺酸氨氯地平片", (80, 220), 72)
box = put_chinese(box, "5mg*7片", (80, 340), 54)
box = put_chinese(box, "口服 一日一次 一次一片", (80, 440), 44)
cv2.rectangle(box, (40, 40), (860, 660), (180, 40, 40), 8)
save_img(box, "box_luohuaxi.jpg")

# 2. 药盒：感冒灵
box2 = np.full((700, 900, 3), 250, dtype=np.uint8)
box2 = put_chinese(box2, "感冒灵颗粒", (120, 80), 96)
box2 = put_chinese(box2, "999", (380, 240), 60, color=(30, 120, 200))
box2 = put_chinese(box2, "每袋10克 9袋装", (120, 360), 48)
box2 = put_chinese(box2, "开水冲服 一次一袋", (120, 460), 44)
cv2.rectangle(box2, (40, 40), (860, 660), (40, 120, 40), 8)
save_img(box2, "box_ganmaoling.jpg")

# 3. 说明书（华法林）
ins = np.full((1100, 850, 3), 252, dtype=np.uint8)
lines = [
    ("华法林钠片说明书", 64),
    ("【成份】本品每片含华法林钠2.5毫克。", 40),
    ("【适应症】预防及治疗深静脉血栓及肺栓塞。", 40),
    ("【用法用量】口服，成人常用量：一日1次，剂量个体化，", 38),
    ("遵医嘱调整。定期监测INR。", 38),
    ("【禁忌】活动性出血、严重高血压未控制者禁用。", 40),
    ("妊娠期妇女禁用。", 40),
    ("【不良反应】出血（牙龈、皮下、消化道、泌尿道），", 38),
    ("恶心、呕吐、皮疹。", 38),
    ("【注意事项】绿叶蔬菜摄入保持稳定。", 40),
]
y = 40
for text, size in lines:
    ins = put_chinese(ins, text, (50, y), size)
    y += size + 30
save_img(ins, "instruction_warfarin.jpg")

print("测试图片已生成:", [f.name for f in OUT.glob("*.jpg")])
