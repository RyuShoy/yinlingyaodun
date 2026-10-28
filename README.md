# 银龄药盾 —— AI 适老用药守护平台

面向老年人用药安全的一站式软件：**拍照识药 · 说明书适老解读 · 成分级冲突检测 · 服药日历打卡 · RAG 用药问答 · 家属远程守护 · 多老人档案**。
四大 AI 引擎（OCR 识药、说明书解析、相互作用规则引擎、向量检索问答）**全部本地运行**，弱网/离线可用。

---

## 界面预览

| 首页 | 拍照识药 | 说明书解读 |
|:---:|:---:|:---:|
| ![](docs/screenshots/01-home.png) | ![](docs/screenshots/02-recognize.png) | ![](docs/screenshots/03-instruction.png) |

| 用药冲突检测 | 今日用药 | 用药问答 |
|:---:|:---:|:---:|
| ![](docs/screenshots/04-box.png) | ![](docs/screenshots/05-schedule.png) | ![](docs/screenshots/06-chat.png) |

| 家属守护 | 老人档案 | 算法仪表盘 |
|:---:|:---:|:---:|
| ![](docs/screenshots/07-family.png) | ![](docs/screenshots/08-elders.png) | ![](docs/screenshots/09-dashboard.png) |

> 截图由无头浏览器从实际运行界面直接抓取，未经修饰。

---

## 一、怎么用（最简单）

### 双击桌面图标

桌面上有一个 **「银龄药盾」** 图标（蓝盾牌）——**双击它就能用**，和普通桌面软件完全一样。

它其实是一个**真正的 Windows 桌面程序**（`app\银龄药盾.exe`）：

- 原生窗口，有自己的图标、标题和任务栏条目（**不是浏览器套壳**，窗口里没有地址栏和标签页）
- 双击后自动在后台拉起本地服务，界面加载完成后即可使用；首次启动需加载知识库，约 10～30 秒
- **关掉窗口 = 退出软件**（它启动的后台服务会自动停止，不留残留进程）
- 开始菜单里也有一份，可以搜索"银龄药盾"打开

### 也可以直接运行 exe

```
app\银龄药盾.exe
```

### 其它方式（备用）

- `启动银龄药盾.bat` —— 早期版本，用浏览器应用窗口打开
- `停止银龄药盾.bat` —— 强制停止后台服务（正常关闭窗口即可，一般用不到）

> 软件只占用 **8000** 端口。演示绑定码：**668866**（内置演示老人"张爷爷"）

---

## 二、功能一览

| 功能 | 说明 |
|---|---|
| **拍照识药** | 拍药盒 → 本地 OCR → 四级索引精确 + 模糊匹配 → 药品卡片 + 语音播报；并可视化 OCR 文字框与候选得分 |
| **说明书解读** | 拍说明书 → 结构化提取 → 大字节卡（药名/用法/时机/禁忌/不良反应），每张卡可单独朗读 |
| **用药冲突检测** | 药箱多药 → **成分级**规则推理 → 红黄绿分级 + 通俗解释 + "药品→成分→规则"推理链关系图 |
| **今日用药** | 大环形完成率、时间轴打卡、漏服提醒；支持手动搜索加药与单条删除 |
| **用药问答** | 本地向量检索（144 个知识段）+ 回答附带知识库来源，可溯源抗幻觉 |
| **老人档案** | 多位老人分别建档，系统自动分配 6 位家属绑定码，**各自的用药数据完全独立** |
| **家属守护** | 子女输入绑定码，远程查看老人服药进度与漏服提醒 |
| **算法仪表盘** | 数据资产 / 实测延迟 / 全量评估结论 / 运行模式，全部现场实时读取 |

**适老化**：一键大字模式（全站字号统一放大）、高对比度（正文对比度实测 ≥ 4.6:1）、无 emoji 图标、TTS 语音播报 + STT 语音输入。

---

## 三、目录结构（软件本体）

```
app/                     桌面程序（真正的 Windows 客户端）
  银龄药盾.exe           双击运行的入口，图标已内嵌
  *.dll / *.json         运行依赖（WebView2 等）
启动银龄药盾.bat         备用启动方式
停止银龄药盾.bat         强制停止后台服务
backend/
  launcher.py           备用启动器（供 .bat 使用）
  main.py               服务入口（同端口提供 API 与界面）
  api/routes/           REST 端点：识药/解析/冲突/药箱/日历/老人档案/家属/问答/指标
  core/                 配置、药品匹配引擎、服药计划与老人档案（SQLite）
  models/               识药引擎、说明书解析引擎、冲突检测引擎
  rag/                  向量知识库（bge-small-zh + ChromaDB）+ 问答链路
  models/huggingface/   内置嵌入模型（bge-small-zh-v1.5，约 92MB）
  data/                 81 种药品库 + 50 条两两规则 + 11 条重复成分规则 + 20 组类别映射
  knowledge/            10 篇适老用药安全知识文档
  test_images/          演示样图（络活喜药盒 / 华法林说明书）
  smoke_test.py         全链路冒烟测试（30 项断言）
frontend/
  dist/                 已构建的前端界面（由后端直接托管）
  src/views/            9 个视图
  src/components/       可视化组件（OCR 叠加 / 成分关系图 / 结论卡 / 得分条 / 盾牌标识）
  src/utils/            speech.js（语音）· elder.js（当前老人）
```

---

## 四、运行环境

- Windows，Python 3.10+（已内置虚拟环境 `backend/.venv`）
- Python 依赖已装好；如需重装：`backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt`
- 嵌入模型已随软件放在 `backend/models/huggingface/`（约 92MB），**离线可跑，不需要联网**
- 可选：在 `backend/.env` 填 `LLM_API_KEY`（DeepSeek）可启用大模型增强问答；不填则自动走离线模板降级，功能不受影响

---

## 五、开发说明

修改前端源码后需要重新构建界面：

```bash
# 方式一：双击 项目资料\tools\build_frontend.bat
# 方式二：命令行
cd frontend
node node_modules\vite\bin\vite.js build
```

自检：

```bash
cd backend
.venv\Scripts\python.exe smoke_test.py       # 全链路冒烟测试，应 30/30 通过
```

---

## 六、说明

- 本软件为用药提醒与知识参考工具，**不能替代医嘱**；具体用药请遵医嘱并阅读药品说明书。
- 全部 AI 能力在本机运行，老人用药数据不出设备。
---

## 七、开发者：从源码运行

> 如果你是来读代码的，直接从这一节开始。

### 技术栈

| 层 | 技术 |
|---|---|
| 后端 | Python 3.11 · FastAPI · SQLite · ChromaDB |
| AI 引擎 | RapidOCR（本地 OCR）· bge-small-zh-v1.5（本地向量嵌入）· 自研成分级规则引擎 · DeepSeek（可选增强） |
| 前端 | Vue 3 · Vite · Element Plus |
| 桌面端 | C# WinForms + WebView2 |

### 目录结构

```
backend/        后端服务与四大 AI 引擎
  data/         81 种老年常用药品库 + 61 条相互作用规则
  knowledge/    10 篇适老用药知识文档（切分为 144 个向量知识段）
  models/       嵌入模型缓存位置（不入库，见下）
frontend/       Vue 3 源码（dist/ 为构建产物，不入库）
app_src/        桌面程序 C# 源码（WinForms + WebView2）
docs/           技术报告、算法量化评估、答辩材料
tools/          构建与校验脚本
```

### 1. 启动后端

```bat
cd backend
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env
.venv\Scripts\python.exe main.py
```

浏览器访问 <http://127.0.0.1:8000>

> `.env` 里的 LLM 密钥是**可选**的：不填也能跑，系统自动降级为离线模式
> （规则引擎 + 本地模板），全部功能仍可演示。

### 2. 获取嵌入模型

知识库检索依赖 **BAAI/bge-small-zh-v1.5**（约 92 MB），因体积较大不入版本库。
首次运行会自动从 HuggingFace 下载并缓存到 `backend/models/huggingface/`。

### 3. 构建前端（仅修改界面时需要）

```bat
cd frontend
npm install
npm run build
```

产物 `frontend/dist/` 会被后端直接托管，无需单独起前端服务。

### 4. 构建桌面程序（仅修改 C# 时需要）

```bat
cd app_src
dotnet build -c Release
```

产物为 `app_src/bin/Release/net8.0-windows/`，连同 WebView2 的 DLL 一起放到 `app/` 即可。

### 5. 自检与复现

```bat
cd backend
.venv\Scripts\python.exe smoke_test.py        :: 端到端自检，预期 30/30 通过
.venv\Scripts\python.exe ablation_eval.py     :: 复现算法量化评估（固定随机种子）
```

`ablation_eval.py` 的输出即 `docs/算法量化评估.md`，算法仪表盘页面读取的就是这份结果。

### 演示账号

家属绑定码 **668866**（内置演示老人「张爷爷」），也可在「老人档案」页新建老人。

---

## 免责声明

本项目为**用药提醒与知识参考**工具，输出内容不构成医疗建议，不能替代医嘱。
药品与相互作用数据为人工整理的演示数据，实际用药请遵医嘱。

---

## 许可证

本项目采用 [MIT License](LICENSE)。
