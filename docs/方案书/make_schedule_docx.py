# -*- coding: utf-8 -*-
"""生成《项目进度安排》Word 表格"""
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn

import os
WS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def set_font(run, size=10.5, bold=False):
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    run.font.size = Pt(size)
    run.font.bold = bold

doc = Document()
# 页边距
for sec in doc.sections:
    sec.top_margin = Cm(2.5)
    sec.bottom_margin = Cm(2.5)
    sec.left_margin = Cm(3.0)
    sec.right_margin = Cm(3.0)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("7. 项目进度安排")
set_font(r, 14, True)
p2 = doc.add_paragraph(
    "（原则上为1年，按项目的执行环节填写起止时间）")
for run in p2.runs:
    set_font(run, 10.5)
p2.paragraph_format.space_after = Pt(6)

rows = [
    ("执行环节", "起止时间", "要点"),
    ("第一阶段：文献查阅与方案完善", "2026.10.8–2027.1.7",
     "① 调研适老用药、OCR识别、相互作用检测与RAG技术现状；② 完成系统架构设计与开题报告；"
     "③ 药库扩至100种以上、规则扩至100条以上并通过药学审核；④ 拍摄20–30张真实药盒照片建测试集"),
    ("第二阶段：系统完善与实验研究", "2027.1.8–2027.4.7",
     "① 调优说明书解析LLM增强模式；② 开发药品追溯码辅助识别通道；③ 组织20名以上老年人开展可用性测试；"
     "④ 完成真实照片识别率实测与数据统计"),
    ("第三阶段：中期检查与数据分析", "2027.4.8–2027.7.7",
     "① 提交中期报告并现场演示系统Demo；② 复核消融实验与3240组合全量检测；③ 在社区养老服务站、药店开展场景试点；"
     "④ 完成数据统计分析，验证创新点有效性"),
    ("第四阶段：检查完善与结题推广", "2027.7.8–2027.10.7",
     "① 完成系统安全加固与适老化细节打磨；② 撰写结题报告并完成结题答辩；③ 在社区养老机构持续试用并参加竞赛展示；"
     "④ 探索与连锁药店、药企的B端合作"),
]

table = doc.add_table(rows=len(rows), cols=3)
table.style = "Table Grid"
table.alignment = WD_TABLE_ALIGNMENT.CENTER
table.autofit = False
widths = [Cm(3.6), Cm(3.2), Cm(8.2)]

for i, (c1, c2, c3) in enumerate(rows):
    for j, text in enumerate((c1, c2, c3)):
        cell = table.cell(i, j)
        cell.width = widths[j]
        para = cell.paragraphs[0]
        run = para.add_run(text)
        set_font(run, 10.5, bold=(i == 0))
        if i == 0:
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER

# 固定列宽
for j, w in enumerate(widths):
    for cell in table.columns[j].cells:
        cell.width = w

out = WS + r"\项目进度安排.docx"
doc.save(out)
print("saved:", out)
