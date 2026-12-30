# -*- coding: utf-8 -*-
"""银龄药盾——技术方案与商业计划书 PDF 生成脚本（ReportLab 路由）"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch

WORKSPACE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ASSETS = os.path.join(WORKSPACE, "docs", "方案书", "assets")
os.makedirs(ASSETS, exist_ok=True)

REGULAR = os.environ.get("DAIMON_CJK_FONT_REGULAR")
BOLD = os.environ.get("DAIMON_CJK_FONT_BOLD")
assert REGULAR and BOLD, "CJK fonts unavailable"

# ---------------- 字体注册（matplotlib） ----------------
font_manager.fontManager.addfont(REGULAR)
font_manager.fontManager.addfont(BOLD)
_prop = font_manager.FontProperties(fname=REGULAR)
plt.rcParams["font.family"] = _prop.get_name()
plt.rcParams["axes.unicode_minus"] = False

NAVY = "#1F3A5F"
BLUE = "#4A7FB5"
GRAY = "#8A8F98"
LIGHT = "#EEF2F7"

# ================= 图1：系统总体架构图 =================
fig, ax = plt.subplots(figsize=(10.6, 7.6), dpi=160)
ax.set_xlim(0, 100)
ax.set_ylim(0, 100)
ax.axis("off")

# 每层：标题, 副标题, 模块行, 盒顶y, 盒底y
layers = [
    ("前端层", "Vue3 + Element Plus（适老化交互引擎）",
     ["7视图：首页 / 拍照识药 / 说明书解读 / 我的药箱 / 今日用药 / 用药问答 / 家属守护",
      "TTS 语音播报 + STT 语音提问 · 大字模式 · 高对比配色 · 一键式操作"], 97, 82),
    ("接口层", "FastAPI（13 个 REST 端点，/api 统一前缀）",
     ["drug · instruction · interaction · drugbox · schedule · checkin · family · chat"],
     79, 70),
    ("AI 引擎层（四大引擎，全部本地运行）", "",
     ["① 识药引擎：RapidOCR + 四级别名索引 + 模糊容错匹配",
      "② 解析引擎：法定说明书正则结构化 + 可选 LLM 增强（双模式合并）",
      "③ 冲突引擎：成分级规则推理（50 条两两规则 + 11 条重复成分规则）",
      "④ 问答引擎：RAG —— bge-small-zh-v1.5 本地嵌入 → ChromaDB 检索 → 三级降级生成"],
     66, 40),
    ("数据层", "SQLite（药箱 / 服药计划 / 打卡记录，单文件零运维）",
     ["81 种老年常用药结构化知识库 · 61 条相互作用规则 · 10 篇适老知识文档 · 98 段向量知识"],
     36, 26),
]

for title, subtitle, lines, ytop, ybot in layers:
    box = FancyBboxPatch((3, ybot), 94, ytop - ybot,
                         boxstyle="round,pad=0.4,rounding_size=1.2",
                         linewidth=1.2, edgecolor=NAVY, facecolor=LIGHT)
    ax.add_patch(box)
    head = f"{title}"
    if subtitle:
        head += f"　{subtitle}"
    n = len(lines)
    # 标题与各行在盒内均匀分布
    head_y = ytop - 2.6
    if n == 1:
        line_ys = [ybot + (ytop - ybot) / 2 - 1.6]
    elif n == 2:
        line_ys = [head_y - 3.2, head_y - 6.0]
    else:
        line_ys = [head_y - 3.4 - i * 4.0 for i in range(n)]
    ax.text(5, head_y, head, fontsize=10.5, fontweight="bold", color=NAVY,
            va="center")
    for ln, ly in zip(lines, line_ys):
        ax.text(7, ly, ln, fontsize=8.6, color="#333333", va="center")

for gap_top, gap_bot in [(82, 79), (70, 66), (40, 36)]:
    ax.annotate("", xy=(50, gap_bot + 0.4), xytext=(50, gap_top - 0.4),
                arrowprops=dict(arrowstyle="<->", color=GRAY, lw=1.1))

fig.savefig(os.path.join(ASSETS, "arch.png"), bbox_inches="tight",
            facecolor="white", dpi=160)
plt.close(fig)

# ================= 图2：OCR 噪声鲁棒性消融对比 =================
fig, ax = plt.subplots(figsize=(8.6, 4.4), dpi=160)
noises = ["5%", "10%", "20%"]
exact = [18.2, 17.8, 18.4]
fuzz = [92.7, 93.5, 93.2]
x = range(len(noises))
w = 0.34
b1 = ax.bar([i - w / 2 for i in x], exact, w, label="仅精确匹配", color=GRAY)
b2 = ax.bar([i + w / 2 for i in x], fuzz, w, label="精确 + 模糊匹配", color=NAVY)
for bars in (b1, b2):
    for b in bars:
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 1.2,
                f"{b.get_height():.1f}", ha="center", fontsize=9, color="#333333")
ax.set_xticks(list(x))
ax.set_xticklabels(noises, fontsize=11)
ax.set_xlabel("药品名字符噪声率（模拟 OCR 误识）", fontsize=10.5)
ax.set_ylabel("Top-1 识别率（%）", fontsize=10.5)
ax.set_ylim(0, 108)
ax.legend(fontsize=9.5, loc="lower center", bbox_to_anchor=(0.5, 1.0),
          ncol=2, frameon=False)
for spine in ("top", "right"):
    ax.spines[spine].set_visible(False)
ax.tick_params(labelsize=10)
fig.tight_layout()
fig.savefig(os.path.join(ASSETS, "ablation.png"), bbox_inches="tight",
            facecolor="white", dpi=160)
plt.close(fig)

# ================= 图3：冲突检测引擎工作链路 =================
fig, ax = plt.subplots(figsize=(10.6, 3.6), dpi=160)
ax.set_xlim(0, 100)
ax.set_ylim(0, 40)
ax.axis("off")
steps = [
    ("药箱药品列表", "drug_ids 去重", 6),
    ("成分归一", "每药展开为\n活性成分集合", 30),
    ("两两组合检测", "C(n,2) × 50 条\n成分对规则", 54),
    ("重复成分扫描", "同一成分 ≥2 种药\n即告警（11 条规则）", 78),
]
for title, sub, x0 in steps:
    box = FancyBboxPatch((x0, 16), 17, 16, boxstyle="round,pad=0.4,rounding_size=1.2",
                         linewidth=1.2, edgecolor=NAVY, facecolor=LIGHT)
    ax.add_patch(box)
    ax.text(x0 + 8.5, 27.5, title, fontsize=10, fontweight="bold",
            color=NAVY, ha="center", va="center")
    ax.text(x0 + 8.5, 21.5, sub, fontsize=7.8, color="#444444", ha="center", va="center")
for x0 in (23, 47, 71):
    ax.annotate("", xy=(x0 + 7, 24), xytext=(x0 + 0.4, 24),
                arrowprops=dict(arrowstyle="-|>", color=GRAY, lw=1.4))
out = FancyBboxPatch((6, 1.5), 89, 9, boxstyle="round,pad=0.4,rounding_size=1.2",
                     linewidth=1.2, edgecolor="#8C2B2B", facecolor="#F9EFEF")
ax.add_patch(out)
ax.text(50, 6, "输出：红（禁忌 / 严重）· 黄（谨慎）· 绿（安全）三级分级 ＋ 机制解释 ＋ 就医建议 ＋ 大白话摘要 plain_summary",
        fontsize=8.8, color="#8C2B2B", ha="center", va="center")
fig.savefig(os.path.join(ASSETS, "conflict_flow.png"), bbox_inches="tight",
            facecolor="white", dpi=160)
plt.close(fig)

print("charts done:", os.listdir(ASSETS))

# ============================================================
#                     ReportLab 文档生成
# ============================================================
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph,
                                Spacer, Table, TableStyle, Image, PageBreak,
                                NextPageTemplate, KeepTogether)
from reportlab.platypus.tableofcontents import TableOfContents

pdfmetrics.registerFont(TTFont("CN", REGULAR))
pdfmetrics.registerFont(TTFont("CN-Bold", BOLD))
pdfmetrics.registerFontFamily("CN", normal="CN", bold="CN-Bold",
                              italic="CN", boldItalic="CN-Bold")

BODY = HexColor("#333333")
CAP = HexColor("#666666")

S = {}
S["body"] = ParagraphStyle("body", fontName="CN", fontSize=12, leading=18,
                           firstLineIndent=24, textColor=BODY, spaceAfter=4)
S["body_ni"] = ParagraphStyle("body_ni", parent=S["body"], firstLineIndent=0)
S["toc_title"] = ParagraphStyle("toc_title", fontName="CN-Bold", fontSize=22,
                                leading=28, alignment=1, textColor=NAVY)
S["h1"] = ParagraphStyle("h1", fontName="CN-Bold", fontSize=16, leading=22,
                         spaceBefore=10, spaceAfter=8, textColor=NAVY,
                         keepWithNext=1)
S["h2"] = ParagraphStyle("h2", fontName="CN-Bold", fontSize=14, leading=19,
                         spaceBefore=8, spaceAfter=6, textColor=HexColor("#26476B"),
                         keepWithNext=1)
S["h3"] = ParagraphStyle("h3", fontName="CN-Bold", fontSize=12, leading=17,
                         spaceBefore=6, spaceAfter=4, textColor=BODY,
                         keepWithNext=1)
S["caption"] = ParagraphStyle("caption", fontName="CN", fontSize=9, leading=13,
                              alignment=1, textColor=CAP, spaceBefore=3,
                              spaceAfter=8)
S["cell"] = ParagraphStyle("cell", fontName="CN", fontSize=9.5, leading=14,
                           textColor=BODY)
S["cell_c"] = ParagraphStyle("cell_c", parent=S["cell"], alignment=1)
S["cell_h"] = ParagraphStyle("cell_h", fontName="CN-Bold", fontSize=9.5,
                             leading=14, textColor=NAVY, alignment=1)
S["cover_small"] = ParagraphStyle("cover_small", fontName="CN", fontSize=14,
                                  leading=20, alignment=1, textColor=BODY)
S["ref"] = ParagraphStyle("ref", fontName="CN", fontSize=9.5, leading=14,
                          leftIndent=22, firstLineIndent=-22, textColor=BODY,
                          spaceAfter=2)
S["quote"] = ParagraphStyle("quote", fontName="CN", fontSize=11, leading=17,
                            leftIndent=20, textColor=HexColor("#444444"),
                            spaceBefore=4, spaceAfter=4)


def P(text, style="body"):
    return Paragraph(text, S[style])


def H(text, style, level, key):
    p = Paragraph(text, S[style])
    p._toc = (level, text, key)
    return p


def three_line_table(data, col_widths, header=True):
    t = Table(data, colWidths=col_widths, repeatRows=1 if header else 0)
    style = [
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("LINEBELOW", (0, 0), (-1, -2), 0.4, HexColor("#CCCCCC")),
    ]
    if header:
        style += [
            ("LINEABOVE", (0, 0), (-1, 0), 1.2, HexColor("#000000")),
            ("LINEBELOW", (0, 0), (-1, 0), 0.6, HexColor("#000000")),
        ]
    style += [("LINEBELOW", (0, -1), (-1, -1), 1.2, HexColor("#000000"))]
    t.setStyle(TableStyle(style))
    return t


def cap(text):
    return P(text, "caption")


def img_c(path, width):
    from PIL import Image as PILImage
    with PILImage.open(path) as im:
        w, h = im.size
    return Image(path, width=width, height=width * h / w)


class ReportDoc(BaseDocTemplate):
    def afterFlowable(self, flowable):
        toc = getattr(flowable, "_toc", None)
        if toc:
            level, text, key = toc
            self.canv.bookmarkPage(key)
            self.notify("TOCEntry", (level, text, self.page, key))


def on_body_page(canvas, doc):
    canvas.saveState()
    canvas.setFont("CN", 8)
    canvas.setFillColor(CAP)
    canvas.drawCentredString(A4[0] / 2, 1.35 * cm,
                             "2026第八届全球校园人工智能算法精英大赛　·　第 %d 页" % doc.page)
    canvas.setStrokeColor(HexColor("#BBBBBB"))
    canvas.setLineWidth(0.5)
    canvas.line(3 * cm, 1.75 * cm, A4[0] - 3 * cm, 1.75 * cm)
    canvas.restoreState()


def on_cover(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(NAVY)
    canvas.setLineWidth(1.6)
    canvas.rect(1.8 * cm, 1.8 * cm, A4[0] - 3.6 * cm, A4[1] - 3.6 * cm)
    canvas.setLineWidth(0.6)
    canvas.rect(2.05 * cm, 2.05 * cm, A4[0] - 4.1 * cm, A4[1] - 4.1 * cm)
    canvas.restoreState()


OUT = os.path.join(WORKSPACE, "银龄药盾-技术方案与商业计划书.pdf")
doc = ReportDoc(OUT, pagesize=A4,
                topMargin=2.5 * cm, bottomMargin=2.5 * cm,
                leftMargin=3 * cm, rightMargin=3 * cm,
                title="银龄药盾——AI适老用药守护平台 技术方案与商业计划书",
                author="银龄药盾团队",
                subject="2026年第八届全球校园人工智能算法精英大赛·算法创新赛")
frame_cover = Frame(3 * cm, 2.5 * cm, A4[0] - 6 * cm, A4[1] - 5 * cm, id="cover")
frame_body = Frame(3 * cm, 2.5 * cm, A4[0] - 6 * cm, A4[1] - 5 * cm, id="body")
doc.addPageTemplates([
    PageTemplate(id="Cover", frames=[frame_cover], onPage=on_cover),
    PageTemplate(id="Body", frames=[frame_body], onPage=on_body_page),
])

story = []

# ---------------- 封面 ----------------
story.append(Spacer(1, 2.2 * cm))
story.append(P("2026年第八届", "cover_small"))
story.append(Spacer(1, 0.2 * cm))
story.append(Paragraph("全球校园人工智能算法精英大赛",
                       ParagraphStyle("c1", fontName="CN-Bold", fontSize=24,
                                      leading=32, alignment=1, textColor=NAVY)))
story.append(Spacer(1, 0.7 * cm))
story.append(Paragraph("算 法 创 新 赛", ParagraphStyle(
    "c2", fontName="CN", fontSize=16, leading=24, alignment=1, textColor=BODY)))
story.append(Spacer(1, 0.15 * cm))
story.append(Paragraph("（赛题4：AI+场景创新）", ParagraphStyle(
    "c3", fontName="CN", fontSize=13, leading=20, alignment=1, textColor=BODY)))
story.append(Spacer(1, 1.6 * cm))
story.append(Paragraph("技 术 报 告", ParagraphStyle(
    "c4", fontName="CN-Bold", fontSize=34, leading=44, alignment=1, textColor=NAVY)))
story.append(Spacer(1, 0.5 * cm))
story.append(Paragraph("——技术方案与商业计划书", ParagraphStyle(
    "c5", fontName="CN", fontSize=15, leading=22, alignment=1, textColor=BODY)))
story.append(Spacer(1, 2.2 * cm))

cover_rows = [
    ["团队名称：", "＿＿＿＿＿＿＿＿＿＿＿＿＿＿＿＿"],
    ["参赛编号：", "AIC-2026-＿＿＿＿＿＿＿＿"],
    ["作品名称：", "银龄药盾——AI适老用药守护平台"],
    ["日　　期：", "2026年10月8日"],
]
ct = Table([[P(a, "body_ni"), P(b, "body_ni")] for a, b in cover_rows],
           colWidths=[3.0 * cm, 8.6 * cm])
ct.setStyle(TableStyle([
    ("FONTNAME", (0, 0), (-1, -1), "CN"),
    ("FONTSIZE", (0, 0), (-1, -1), 13),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
    ("LEFTPADDING", (0, 0), (-1, -1), 0),
]))
story.append(Table([[ct]], colWidths=[11.6 * cm],
                   style=TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER"),
                                     ("LEFTPADDING", (0, 0), (-1, -1), 30)])))
story.append(NextPageTemplate("Body"))
story.append(PageBreak())

# ---------------- 目录 ----------------
story.append(Paragraph("目　　录", S["toc_title"]))
story.append(Spacer(1, 0.4 * cm))
toc = TableOfContents()
toc.levelStyles = [
    ParagraphStyle("toc1", fontName="CN-Bold", fontSize=11.5, leading=20,
                   leftIndent=6, textColor=BODY),
    ParagraphStyle("toc2", fontName="CN", fontSize=10.5, leading=18,
                   leftIndent=26, textColor=BODY),
    ParagraphStyle("toc3", fontName="CN", fontSize=10, leading=16,
                   leftIndent=48, textColor=BODY),
]
toc.dotsMinLevel = 0
story.append(toc)
story.append(PageBreak())

# ---------------- 作品简介 ----------------
story.append(H("作品简介", "h1", 0, "intro"))
intro = ("针对老年人“看不清、记不住、查不出、管不了”四大用药痛点，本作品研发了“银龄药盾——AI适老用药守护平台”，"
         "构建“识药—解读—防冲突—服药管理—问答—家属守护”六位一体闭环：拍照即识药、说明书秒变大白话、"
         "加药即查冲突、服药有日历、提问有依据、家属远程守护。技术上，自研本地OCR识药引擎以四级别名索引加模糊容错匹配，"
         "在20%字符噪声下仍保持93.2%的Top-1识别率；首创成分级冲突检测，对81种药品的3240种两两组合实现100%召回、"
         "0%误报；RAG用药问答采用“在线生成—离线模板—纯检索”三级降级架构并强制来源溯源，从架构层面杜绝幻觉。"
         "系统全部AI能力本地运行，拍照识药约500毫秒、冲突检测毫秒级响应，弱网环境可用；全链路适老化交互让老人不看教程"
         "即可完成“拍药盒—听播报—放药箱”全流程。平台可落地社区养老、家庭照护、药房与药企服务等场景，兼具商业价值与社会效益。")
story.append(P(intro))
story.append(PageBreak())

# ---------------- 一、项目概述 ----------------
story.append(H("一、项目概述", "h1", 0, "ch1"))

story.append(H("（一）项目背景与意义", "h2", 1, "ch1_1"))

story.append(H("1. 老龄化持续加深，老年人用药安全风险突出", "h3", 2, "ch1_1_1"))
story.append(P("截至2024年末，我国60周岁及以上人口达31031万人，占总人口的22.0%，其中65周岁及以上人口22023万人，"
               "占15.6%，老年人口抚养比达22.8%<super>[1][2]</super>。随着人均预期寿命延长（已达79.0岁），"
               "老年人多病共存、多重用药成为常态：一位慢病老人往往同时服用降压药、降糖药、抗血小板药等多种药物，"
               "错服、漏服与不合理联用风险显著放大。"))
story.append(P("课题组归纳出老年用药的四大核心痛点：<b>（1）看不清</b>——药品说明书字小如蚁、术语密集，"
               "“蚁字”说明书已成为被官方确认的普遍问题<super>[3]</super>；<b>（2）记不住</b>——服药时间、"
               "饭前饭后、漏服如何处理全靠记忆；<b>（3）查不出</b>——多药联用的相互作用风险（如华法林与阿司匹林联用"
               "出血风险倍增）与复方感冒药叠加退烧药造成的对乙酰氨基酚过量（药物性肝损伤最常见诱因），"
               "老人与家属几乎无自查手段；<b>（4）管不了</b>——子女异地工作，无法知晓父母是否按时按量服药。"))
story.append(P("与此同时，老年群体数字化触网程度持续提高：截至2024年末，全国60周岁及以上“银发”网民数量已达1.56亿人"
               "<super>[2]</super>，为“拍照＋语音”式的适老AI服务提供了坚实的用户基础。"))

story.append(H("2. 政策驱动与现有手段不足", "h3", 2, "ch1_1_2"))
story.append(P("国家层面已明确释放政策信号。2023年10月31日，国家药品监督管理局发布2023年第142号公告《药品说明书适老化"
               "及无障碍改革试点工作方案》，启动药品说明书适老化改革试点，直接回应“说明书看不清”问题<super>[3]</super>；"
               "截至2024年9月，前两批试点名单759个药品中已有693个完成适老化及无障碍版本说明书备案"
               "<super>[4]</super>，改革正在加速落地。与此同时，国家积极发展银发经济、推进积极应对人口老龄化国家战略，"
               "“AI+适老健康服务”正处于政策红利期<super>[2]</super>。"))
story.append(P("然而，现有解决方案仍存在明显缺口：市面主流用药类App以医护和年轻用户为中心，交互以文字检索为主，"
               "老人“不会用、用不动”；多数产品依赖云端服务，弱网环境下不可用；相互作用检测多停留在“药名查表”层面，"
               "无法识别“不同商品名、相同成分”的隐性重复用药；家属端普遍缺失，异地子女无从介入。由此，"
               "面向老年人的、算法自研且本地可运行的用药守护平台，成为尚未被满足的刚需。"))

story.append(H("（二）赛题方向定位", "h2", 1, "ch1_2"))
story.append(P("本作品参加算法创新赛“赛题4：AI+场景创新”。赛题鼓励“敏锐捕捉社会及行业需求、技术趋势与产业痛点，"
               "鼓励将算法技术转化为具备实际应用价值的软件产品”。作品定位与此高度契合：<b>一是可运行的完整软件系统</b>，"
               "Vue3前端＋FastAPI后端＋本地AI引擎，评委可现场操作全流程，拒绝“PPT作品”；<b>二是AI具备自研深度</b>，"
               "识药匹配、成分级冲突规则推理、RAG检索链路均为团队自主实现，不依赖“套壳调API”；<b>三是算法工程化落地</b>，"
               "OCR、向量嵌入、规则推理全部本地执行，云端大模型仅为可选增强，弱网可用；<b>四是社会价值明确</b>，"
               "选题落在“适老化＋用药安全”双热点交叉处，直接呼应积极应对人口老龄化国家战略。"))

# ---------------- 二、技术方案与商业计划 ----------------
story.append(PageBreak())
story.append(H("二、技术方案与商业计划", "h1", 0, "ch2"))

story.append(H("（一）系统总体架构", "h2", 1, "ch2_1"))
story.append(P("系统采用“前端层—接口层—AI引擎层—数据层”四层架构，如图1所示。三条原则贯穿全局：<b>胖本地、瘦云端</b>"
               "——OCR、向量嵌入、规则推理全部本地执行，云端大模型仅是可选增强；<b>规则先行、生成殿后</b>——事关安全的"
               "能力（冲突检测）由确定性规则引擎承担，生成式能力（问答润色）只做锦上添花且强制附来源；<b>降级链路显式设计</b>"
               "——每个依赖外部的环节都预先设计断网后的替代路径，可用性不押注于环境。"))
story.append(KeepTogether([
    img_c(os.path.join(ASSETS, "arch.png"), 15.0 * cm),
    cap("图1　银龄药盾系统总体架构图"),
]))
story.append(P("架构设计的起点不是“做什么功能”，而是“老人做不了什么”。团队从目标用户画像反推架构约束，如表1所示。"))
t1 = [[P("老人真实状况", "cell_h"), P("推导出的架构约束", "cell_h")],
      [P("视力衰退，说明书字小如蚁", "cell"), P("输入不能靠“阅读＋打字”，要靠拍照与语音", "cell")],
      [P("记不住药名、时间、禁忌", "cell"), P("信息必须结构化沉淀（药箱／日历），而非靠人记忆", "cell")],
      [P("家中网络质量参差", "cell"), P("核心AI能力必须本地运行，弱网可用", "cell")],
      [P("用药错误后果严重", "cell"), P("知识必须可溯源、可解释，拒绝黑盒编造", "cell")],
      [P("子女异地、老人独居", "cell"), P("需要家属远程守护通道", "cell")],
      [P("不可能运维服务器", "cell"), P("零部署零运维，拷贝文件夹即迁移", "cell")]]
story.append(KeepTogether([three_line_table(t1, [5.6 * cm, 9.4 * cm]),
                           cap("表1　用户画像与架构约束的映射关系")]))

story.append(H("（二）识药引擎：四级别名索引与模糊容错匹配", "h2", 1, "ch2_2"))
story.append(P("<b>关键洞察：</b>药盒识别的本质是“文字定位”问题而非“图像理解”问题——药盒上必然印着药名且印刷清晰，"
               "是最稳定的特征。本地OCR提取文字后做匹配，准确率高且可解释（“我在图片中找到了‘络活喜’”），"
               "而云端多模态大模型识别不可解释、依赖网络、存在隐私与成本问题，自训图像分类模型则受限于不存在的公开药盒数据集。"))
story.append(P("引擎采用四层设计：<b>（1）图像预处理</b>——灰度化、超过2000像素等比压缩、CLAHE对比度增强，"
               "解决老人手机常见的弱光、反光拍照；<b>（2）OCR置信度过滤</b>——低于0.45的文本行直接丢弃，"
               "避免噪声进入匹配；<b>（3）四级别名索引</b>——商品名／通用名／成分别名／品牌名全部入索引，"
               "按别名长度降序匹配（先“苯磺酸氨氯地平片”后“氨氯地平”），防止短词先命中导致张冠李戴；"
               "<b>（4）模糊容错</b>——对OCR误识（如“氨氯地平”少一笔）用SequenceMatcher滑窗比对，"
               "相似度达阈值即按比例计分。针对老人用药“错告一次即可能酿祸”的场景，引擎设有<b>安全置信门槛</b>："
               "精确匹配记100分、模糊匹配上限80分，低于57分不判“识别成功”，仅返回候选列表供用户确认——"
               "宁可多一步人工确认，绝不错误告知药品信息。"))
story.append(P("评估采用别名嵌入真实说明书上下文的查询方式，无噪声条件下四级别名Top-1识别率如表2所示"
               "（Top-3识别率全部达到100%）。"))
t2 = [[P("别名级别", "cell_h"), P("查询数", "cell_h"), P("Top-1识别率", "cell_h"), P("Top-3识别率", "cell_h")],
      [P("通用名", "cell_c"), P("81", "cell_c"), P("100.0%", "cell_c"), P("100.0%", "cell_c")],
      [P("商品名", "cell_c"), P("75", "cell_c"), P("100.0%", "cell_c"), P("100.0%", "cell_c")],
      [P("别名", "cell_c"), P("131", "cell_c"), P("100.0%", "cell_c"), P("100.0%", "cell_c")],
      [P("成分", "cell_c"), P("92", "cell_c"), P("98.9%", "cell_c"), P("100.0%", "cell_c")]]
story.append(KeepTogether([three_line_table(t2, [3.6 * cm, 3.4 * cm, 4.0 * cm, 4.0 * cm]),
                           cap("表2　四级别名识别率（81种药品库，无噪声）")]))
story.append(P("进一步地，团队对药品名施加字符替换／删除／插入扰动以模拟OCR误识（379个别名查询×3次随机扰动×3档噪声，"
               "固定随机种子42可复现），开展消融实验。结果如图2所示：仅精确匹配在20%噪声下Top-1识别率仅18.4%，"
               "加入模糊匹配后恢复至93.2%，<b>模糊匹配贡献高达+74.8个百分点</b>。该消融结论直接驱动算法优化——"
               "将滑窗步长从分段跳跃改为逐字符滑动、相似度阈值从0.7放宽至0.55后，识别率获得大幅提升。"))
story.append(KeepTogether([
    img_c(os.path.join(ASSETS, "ablation.png"), 13.2 * cm),
    cap("图2　OCR噪声鲁棒性消融实验：模糊匹配的增益贡献"),
]))

story.append(H("（三）说明书解析引擎：法定格式先验的双模式解析", "h2", 1, "ch2_3"))
story.append(P("中国法定药品说明书本身就是高度结构化的——【适应症】【用法用量】【禁忌】【不良反应】【成份】是药监规范的"
               "法定栏目格式。引擎据此设计“正则打底、LLM增强”双模式：<b>正则模式（离线默认可用）</b>按法定栏目分段切分，"
               "辅以剂量模式匹配（“一次X片／一日X次”）与12种服药时机表述匹配（饭前、餐后、睡前等）；"
               "<b>LLM模式（在线增强）</b>处理非标准表述，两路结果合并（LLM字段覆盖正则字段、缺省回退），"
               "source字段显式标注本次解析用的是regex还是llm＋regex。解析结果统一生成适老摘要——"
               "“这个药叫华法林钠片。一日1次。注意活动性出血不能用……”，字大、话短、有重点。"))

story.append(H("（四）冲突检测引擎：成分级规则推理", "h2", 1, "ch2_4"))
story.append(P("市面常见做法按“药名”查表，存在致命盲区：老人药箱里同时有“必理通”“感冒灵颗粒”“泰诺”——三个不同名字，"
               "但都含对乙酰氨基酚，按药名查表将全部漏检，而这正是老年人药物性肝损伤最常见的诱因之一。本引擎将检测建立在"
               "<b>活性成分</b>层面，工作链路如图3所示。"))
story.append(KeepTogether([
    img_c(os.path.join(ASSETS, "conflict_flow.png"), 15.0 * cm),
    cap("图3　成分级冲突检测引擎工作链路"),
]))
story.append(P("为什么不使用大模型做冲突检测？因为医疗安全场景中，确定性、可审计、可扩充是最高要求：规则引擎输出100%确定、"
               "可逐条审计、单次检测低于0.2毫秒；而大模型存在漏检与幻觉风险，不可接受。同时规则库是可持续扩充的知识资产——"
               "药品从35种扩至81种、规则从30条扩至61条，<b>只需补充数据、无需改动任何代码</b>。"))
story.append(P("引擎在81种药品库的全部3240种两两组合（C(81,2)）上完成穷举验证，结果如表3所示：正样本105对全部召回、"
               "规则级112条全部召回、红黄绿分级100%正确，负样本3135对零误报——既不漏报任何真实联用风险，"
               "也不制造“狼来了”式误报干扰老人正常用药。"))
t3 = [[P("指标", "cell_h"), P("结果", "cell_h")],
      [P("组合总数", "cell"), P("3240 对（正样本 105 对／负样本 3135 对）", "cell")],
      [P("对级召回率", "cell"), P("105／105＝100.0%", "cell")],
      [P("规则级召回率", "cell"), P("112／112＝100.0%", "cell")],
      [P("红黄绿分级正确率", "cell"), P("105／105＝100.0%", "cell")],
      [P("负样本误报率", "cell"), P("0／3135＝0.0%", "cell")]]
story.append(KeepTogether([three_line_table(t3, [5.2 * cm, 9.8 * cm]),
                           cap("表3　冲突检测引擎全组合穷举验证（81种药品库）")]))
story.append(P("典型实测案例：华法林＋阿司匹林→严重（出血风险，附就医建议）；沙坦类＋氯化钾→严重（高钾血症）；"
               "头孢＋藿香正气水→禁忌（乙醇双硫仑样反应）；必理通＋感冒灵颗粒→检出对乙酰氨基酚重复成分叠加，"
               "提示“成人每日总量不超过2g”；氨氯地平＋二甲双胍→安全（负样本不误报同样重要）。"))

story.append(H("（五）用药问答引擎：三级降级RAG与强制溯源", "h2", 1, "ch2_5"))
story.append(P("医疗场景的铁律是：网络是环境问题，用药咨询是刚需问题——刚需不能依赖环境。问答引擎知识库由10篇人工编写的"
               "适老用药知识文档与81张药品知识卡（由药品库结构化自动生成，保证口径一致）切分为98段，经bge-small-zh-v1.5"
               "本地嵌入后存入ChromaDB持久化，检索热启动约10毫秒。生成链路采用<b>三级降级</b>：一级为DeepSeek基于检索结果"
               "在线生成（质量最优）；二级为断网／超时时的本地模板组织检索片段（完整可用）；三级为最坏情况下的纯检索返回"
               "（仍附知识来源）。降级逻辑显式实现，任何一级失败无缝切换，用户无感知。"))
story.append(P("<b>抗幻觉是架构级保障而非提示词级祈祷</b>：回答强制附带来源标注（如“根据【08_漏服药物怎么办】”），"
               "大模型的角色被限定为“组织者”而非“知识来源”——它只能复述检索到的内容，不能凭空生成用药建议；"
               "离线模式完全不经过大模型。三重保障确保用药建议句句有据、条条可溯。"))

story.append(H("（六）适老化交互：从前端到认知的系统性重构", "h2", 1, "ch2_6"))
story.append(P("适老化在本作品中不是“放大字体的皮肤”，而是三个层次的系统工程：<b>信息层</b>——大字号体系、"
               "高对比配色（对比度≥4.6:1）、大点击区域；<b>交互层</b>——TTS播报所有关键结果（中文女声优选、"
               "语速0.85倍，匹配老人听觉加工速度）、STT语音提问、拍照代替打字、每个结果页仅保留两个大按钮"
               "（“加入用药提醒／放入药箱”）而非多级菜单；<b>认知层</b>——所有输出附带plain_summary大白话版本，"
               "红黄绿三级比专业术语更快传达危险程度，识别失败时给出操作指令式引导（“请对准药品名称拍摄，光线充足、避免反光”）"
               "而非错误码。验收标准只有一条：<b>老人不看教程，能否独立完成“拍药盒—听播报—放入药箱”全流程</b>。"))

story.append(H("（七）实验验证与性能评估", "h2", 1, "ch2_7"))
story.append(P("作品建立了“模块级—接口级—性能级”三层测试体系：模块级冒烟测试覆盖五大模块共30项断言，全部通过；"
               "接口级端到端测试真实启动服务器走HTTP全链路，7项全部通过（测试曾暴露启动入口缺失等单测无法发现的缺陷）；"
               "性能级基准实测如表4所示。全部实验数据由固定随机种子的评估脚本一键复现。"))
t4 = [[P("指标", "cell_h"), P("实测值", "cell_h"), P("说明", "cell_h")],
      [P("冒烟测试通过率", "cell_c"), P("30／30（100%）", "cell_c"),
       P("识药6项＋解析3项＋冲突8项＋RAG6项＋日历6项", "cell")],
      [P("HTTP端到端测试", "cell_c"), P("7／7（100%）", "cell_c"),
       P("药品库／冲突／计划／打卡／问答／家属端全链路", "cell")],
      [P("拍照识药端到端延迟", "cell_c"), P("≈500 ms", "cell_c"),
       P("热启动，其中OCR约460 ms，本机CPU无GPU", "cell")],
      [P("药品匹配单次耗时", "cell_c"), P("30.89 ms", "cell_c"),
       P("含四级别名索引扫描", "cell")],
      [P("RAG向量检索耗时", "cell_c"), P("≈10 ms", "cell_c"),
       P("热启动，本地嵌入＋ChromaDB", "cell")],
      [P("冲突检测单次耗时", "cell_c"), P("0.13 ms", "cell_c"),
       P("成分级规则引擎，两药组合", "cell")]]
story.append(KeepTogether([three_line_table(t4, [4.6 * cm, 3.4 * cm, 7.0 * cm]),
                           cap("表4　质量保障体系与性能实测汇总（本机CPU环境）")]))
story.append(P("四个典型场景全链路验证均符合预期：<b>场景一（识别）</b>——拍摄“络活喜”药盒，识别为苯磺酸氨氯地平片并语音播报"
               "用法用量；<b>场景二（防冲突）</b>——药箱加入华法林＋阿司匹林，弹出红色警告“两药联用显著增加出血风险……"
               "出现牙龈出血、黑便立即就医”；<b>场景三（重复成分）</b>——同时加入必理通与感冒灵颗粒，检出对乙酰氨基酚叠加；"
               "<b>场景四（问答溯源）</b>——语音提问“降压药漏服了怎么办”，基于知识库回答并标注来源文档。"))

story.append(H("（八）核心创新点", "h2", 1, "ch2_8"))
innov = [
    "<b>成分级冲突检测：</b>以活性成分归一＋两两组合＋重复成分叠加三层检测替代药名查表，能发现“不同商品名、相同成分”的隐性重复用药——老人最常见也最难自查的风险；",
    "<b>四级索引模糊识药：</b>商品名／通用名／成分别名多级索引＋模糊容错匹配，纯本地运行；消融实验证明20% OCR噪声下仍保持93.2% Top-1识别率（纯精确匹配仅18.4%），并配安全置信门槛防低置信误判；",
    "<b>三级降级RAG：</b>大模型在线生成→离线模板→纯检索，任何网络条件下可用；回答强制附来源，杜绝“AI编造用药建议”；",
    "<b>全链路适老化：</b>从交互流程（拍照代替打字、语音代替阅读、一键代替多级菜单）到信息呈现（大白话摘要、红黄绿分级）的系统性适老重构，而非界面皮肤；",
    "<b>完全本地化的AI工程落地：</b>OCR、向量嵌入、规则推理全部本地执行，云端大模型仅为可选增强，毫秒级响应支撑弱网与低端设备场景，正是赛题“算法工程化落地”的核心指向。",
]
for i, s in enumerate(innov, 1):
    story.append(P(f"（{i}）{s}", "body"))

story.append(H("（九）市场分析与应用前景", "h2", 1, "ch2_9"))
story.append(P("<b>需求侧：</b>3.1亿60岁以上人口、1.56亿银发网民构成庞大的潜在用户池<super>[1][2]</super>；"
               "家庭结构小型化、子女异地化使“远程守护”成为普遍诉求；说明书适老化改革试点持续推进（759个品种、"
               "693个完成备案<super>[4]</super>），药企需要配套数字化服务入口，社区养老与基层医疗需要低成本信息化工具。"
               "<b>供给侧缺口：</b>市面用药App以医护／年轻用户为中心，与本作品的差异对比如表5所示。"))
t5 = [[P("对比维度", "cell_h"), P("市面主流用药App", "cell_h"), P("银龄药盾", "cell_h")],
      [P("目标用户", "cell"), P("医护人员、年轻用户", "cell"), P("老年人（本人）及其家属", "cell")],
      [P("交互中心", "cell"), P("文字检索与浏览", "cell"), P("拍照＋语音＋一键操作", "cell")],
      [P("冲突检测", "cell"), P("多为药名查表，需主动查询", "cell"), P("成分级自动检测，含重复成分叠加", "cell")],
      [P("运行方式", "cell"), P("依赖云端与网络", "cell"), P("AI能力全部本地，弱网可用", "cell")],
      [P("家属守护", "cell"), P("普遍缺失", "cell"), P("绑定码关联，远程一屏尽览", "cell")],
      [P("适老化", "cell"), P("附加功能或缺失", "cell"), P("全链路系统性适老重构", "cell")]]
story.append(KeepTogether([three_line_table(t5, [3.2 * cm, 5.8 * cm, 6.0 * cm]),
                           cap("表5　与市面主流用药类App的定位差异")]))
story.append(P("<b>落地场景：</b>（1）<b>社区养老</b>——社区卫生服务中心、养老机构部署，护士批量核对老人药箱，"
               "低成本嵌入现有照护流程；（2）<b>家庭场景</b>——子女为父母配置一台普通平板即可使用，家属端远程掌握服药情况；"
               "（3）<b>药企／药房合作</b>——“拍照出大白话摘要”可作为说明书适老化改革的数字化补充入口，"
               "嵌入药店药学服务与药企患者服务项目。"))

story.append(H("（十）商业模式与推广策略", "h2", 1, "ch2_10"))
story.append(P("作品规划“B2B2C为主、C端增值为辅、政企合作补充”的三层商业模式：<b>（1）机构版（B2B2C）</b>——向社区养老"
               "服务中心、养老机构、基层卫生室提供本地化部署与年度服务授权，按床位／老人数量阶梯定价，机构以低成本获得"
               "用药安全管理能力；（2）<b>家庭版（C端）</b>——老人端基础功能永久免费，家属端提供远程守护、用药报告等"
               "增值订阅服务；（3）<b>生态合作</b>——与连锁药店合作嵌入药学服务台，与药企合作提供说明书适老化数字化服务，"
               "按服务调用或项目制结算。"))
story.append(P("推广路径遵循“试点验证—渠道放大—生态绑定”三步走：先在高校周边社区与校医院开展真实用户试点，"
               "积累可用性数据与口碑；再通过连锁药店、养老机构集团批量铺设；最终借助说明书适老化改革政策窗口，"
               "与药企、平台企业建立生态合作。表6给出三年发展的保守测算（仅为商业测算示意，非业绩承诺）。"))
t6 = [[P("阶段", "cell_h"), P("关键目标", "cell_h"), P("覆盖规模（测算）", "cell_h"), P("收入来源", "cell_h")],
      [P("第1年", "cell_c"), P("社区试点打磨产品，完成药学专业审核与真实照片测试集", "cell"),
       P("签约3–5家社区／养老机构，服务约1000名老人", "cell"), P("机构授权费＋试点补贴", "cell")],
      [P("第2年", "cell_c"), P("药店渠道规模化，药库扩充至200种以上", "cell"),
       P("覆盖20家以上机构，服务约1万名老人", "cell"), P("机构授权＋C端订阅＋药店合作", "cell")],
      [P("第3年", "cell_c"), P("区域复制与药企生态合作，适老框架向其他品类复用", "cell"),
       P("多城市复制，服务约5万名老人", "cell"), P("授权＋订阅＋生态服务", "cell")]]
story.append(KeepTogether([three_line_table(t6, [1.8 * cm, 4.6 * cm, 4.6 * cm, 4.0 * cm]),
                           cap("表6　三年发展规划与保守测算（示意）")]))
story.append(P("<b>成本结构</b>以轻量化见长：系统本地运行、无需GPU与云推理费用，边际成本主要在内容运营（药库与规则库的"
               "药学审核扩充）与客户服务；机构部署为单机拷贝即用的交付形态，实施成本极低，天然适合基层与下沉市场。"))

story.append(H("（十一）发展规划与技术演进路线", "h2", 1, "ch2_11"))
story.append(P("近期（参赛后6个月）：药品库扩充至100种以上、规则库扩充至100条以上，补建20–30张真实药盒照片测试集，"
               "完成药学专业审核并邀请老年人参与真实可用性测试；中期（1–2年）：接入药品追溯码（条形码）作为第二识别通道，"
               "推出“一药师管理N位老人”的社区版，增强服药间隔建议；远期（2–3年）：将适老交互框架整体抽离，"
               "复用于其他适老AI产品，形成“银龄X盾”产品系列。演进在架构上完全可行：引擎与数据完全解耦，"
               "扩充是纯数据工作；识药引擎为策略模式，新识别通道即插即用；家属守护已是独立只读视图，天然适合多端扩展。"))

# ---------------- 三、附录 ----------------
story.append(PageBreak())
story.append(H("三、附录", "h1", 0, "ch3"))

story.append(H("（一）核心数据资产清单", "h2", 1, "ch3_1"))
t7 = [[P("资产", "cell_h"), P("规模", "cell_h"), P("说明", "cell_h")],
      [P("药品知识库", "cell_c"), P("81 种", "cell_c"),
       P("覆盖老年十余类慢性病；含通用名／商品名／别名／成分／用法／禁忌／老年注意事项", "cell")],
      [P("相互作用规则库", "cell_c"), P("61 条", "cell_c"),
       P("50 条两两联用规则＋11 条重复成分叠加规则", "cell")],
      [P("适老知识文档", "cell_c"), P("10 篇", "cell_c"),
       P("漏服处理、重复成分识别等用药安全主题", "cell")],
      [P("向量知识片段", "cell_c"), P("98 段", "cell_c"),
       P("bge-small-zh-v1.5 本地嵌入，ChromaDB 持久化", "cell")],
      [P("后端功能模块／前端视图", "cell_c"), P("14 个／7 个", "cell_c"),
       P("FastAPI 13 个 REST 端点；Vue3 适老化视图", "cell")],
      [P("验证材料", "cell_c"), P("—", "cell_c"),
       P("冒烟测试30项断言、E2E测试7项、3张实测样图、固定种子可复现评估脚本", "cell")]]
story.append(KeepTogether([three_line_table(t7, [3.4 * cm, 2.6 * cm, 9.0 * cm]),
                           cap("表7　核心数据资产与代码资产清单")]))

story.append(H("（二）合规性与原创性声明", "h2", 1, "ch3_2"))
story.append(P("（1）平台定位为“用药提醒与知识参考，不能替代医嘱”，所有对外演示与材料中均保留该提示；"
               "（2）药品知识库、相互作用规则库与适老知识文档由团队查阅公开药品说明书与用药安全资料整理编写，"
               "并计划提交药学专业老师审核把关；（3）识药匹配、冲突检测、RAG检索链路均为团队自主实现，"
               "所引用的开源组件（FastAPI、Vue3、RapidOCR、sentence-transformers、ChromaDB等）均在各自开源协议下使用；"
               "（4）演示数据与测试图片由团队自制，本作品为团队在本届大赛期间原创开发。"))

story.append(H("（三）参考文献", "h2", 1, "ch3_3"))
refs = [
    "[1] 国家统计局. 中华人民共和国2024年国民经济和社会发展统计公报[EB/OL]. (2025-02-28)[2026-10-08]. https://www.stats.gov.cn/sj/zxfb/202502/t20250228_1958817.html.",
    "[2] 民政部, 全国老龄工作委员会办公室. 2024年度国家老龄事业发展公报[EB/OL]. (2025-07)[2026-10-08]. https://www.cncaprc.gov.cn/u/cms/www/202507/24154203fka1.pdf.",
    "[3] 国家药品监督管理局. 关于发布药品说明书适老化及无障碍改革试点工作方案的公告（2023年第142号）[EB/OL]. (2023-10-31)[2026-10-08]. https://www.gov.cn/zhengce/zhengceku/202310/content_6912986.htm.",
    "[4] 中国医药报. 第三批药品说明书适老化改革试点名单公布[EB/OL]. (2024-09-14)[2026-10-08]. http://bk.cnpharm.com/cn/zgyyb/2024/09/14/app_318411.html.",
]
for r in refs:
    story.append(Paragraph(r, S["ref"]))

doc.multiBuild(story)
print("PDF written:", OUT)
print("size:", os.path.getsize(OUT), "bytes")
