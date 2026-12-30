# -*- coding: utf-8 -*-
"""把答辩PPT的页面截图合成为一份PDF（16:9横版）"""
import os
from reportlab.platypus import BaseDocTemplate, Frame, PageTemplate, Image, PageBreak

WS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SHOTS = os.path.join(WS, "docs", "方案书", "答辩PPT", "qa-shots")
OUT = os.path.join(WS, "银龄药盾-答辩PPT.pdf")

files = sorted(os.listdir(SHOTS), key=lambda f: int(f.split("-")[1].split(".")[0]))

doc = BaseDocTemplate(OUT, pagesize=(960, 540),
                      leftMargin=0, rightMargin=0, topMargin=0, bottomMargin=0,
                      title="银龄药盾——AI适老用药守护平台 答辩PPT",
                      author="银龄药盾团队")
frame = Frame(0, 0, 960, 540, leftPadding=0, rightPadding=0,
              topPadding=0, bottomPadding=0, id="full")
doc.addPageTemplates([PageTemplate(id="page", frames=[frame])])
story = []
for i, f in enumerate(files):
    story.append(Image(os.path.join(SHOTS, f), width=960, height=540))
    if i != len(files) - 1:
        story.append(PageBreak())
doc.build(story)
print("PDF written:", OUT)
print("size: %.2f MB" % (os.path.getsize(OUT) / 1024 / 1024))
