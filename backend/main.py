"""
银龄药盾 - 应用入口

单进程同时提供：后端 API（/api/*）+ 前端界面（/）
启动后访问 http://127.0.0.1:8000 即是完整软件，无需另起前端服务。

第八届全球校园人工智能算法精英大赛 算法创新赛：AI+场景创新
"""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from core.config import settings
from api.router import api_router

# 前端构建产物（与后端同源托管，构成一个完整应用）
DIST_DIR = Path(__file__).resolve().parent.parent / "frontend" / "dist"
INDEX_HTML = DIST_DIR / "index.html"


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("=" * 60)
    print(f"  {settings.APP_NAME} v{settings.APP_VERSION}")
    print("  第八届全球校园人工智能算法精英大赛 AI+场景创新")
    print("=" * 60)

    from core import schedule_db
    schedule_db.init_db()
    print("[启动] 服药计划数据库已就绪")

    try:
        from rag import store
        count = store.initialize()
        print(f"[启动] 药品知识库已就绪，共 {count} 个知识段")
    except Exception as e:
        print(f"[启动] 知识库加载警告: {e}")

    llm_mode = "DeepSeek在线模式" if settings.LLM_API_KEY else "离线降级模式（配置LLM_API_KEY启用大模型）"
    print(f"[启动] LLM问答: {llm_mode}")

    ui = "已加载（/ 即为软件界面）" if INDEX_HTML.exists() else "未找到 frontend/dist，仅提供 API"
    print(f"[启动] 前端界面: {ui}")
    print("[启动] 服务就绪: http://127.0.0.1:8000")
    print("=" * 60)
    yield
    print("[关闭] 服务已停止")


app = FastAPI(
    title=settings.APP_NAME,
    description="""
    银龄药盾 - AI适老用药守护平台

    ## 功能模块
    - **拍照识药**：药盒拍照 → OCR → 81 种老年常用药智能匹配
    - **说明书解读**：说明书拍照 → LLM/正则结构化解析 → 大字卡片 + 语音
    - **用药冲突检测**：药箱多药 → 成分级规则引擎 → 红黄绿分级预警
    - **服药日历**：计划管理 + 按时打卡 + 依从性统计
    - **老人档案**：多老人建档，各自数据独立
    - **家属守护**：绑定码远程查看老人服药情况与漏服提醒
    - **知识问答**：RAG 药品知识库智能问答（带来源引用）
    - **算法仪表盘**：数据资产 / 实测延迟 / 全量评估结论

    ## 技术栈
    - FastAPI + RapidOCR + 自研规则引擎
    - DeepSeek LLM（可选）+ bge-small-zh + ChromaDB (RAG)
    - SQLite 服药计划与老人档案

    注：访问 `/` 打开软件界面；`/docs` 为 API 文档。
    """,
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)


@app.get("/api/health")
def health():
    return {"status": "ok", "app": settings.APP_NAME}


# ---------------- 前端界面（与 API 同端口） ----------------
# 放在所有 API 路由之后注册，避免遮挡 /api/* 与 /docs
if INDEX_HTML.exists():

    @app.get("/{full_path:path}", include_in_schema=False)
    async def spa(full_path: str):
        """静态资源直出；其余路径回退 index.html（支持前端路由刷新）"""
        if full_path:
            target = (DIST_DIR / full_path).resolve()
            try:
                target.relative_to(DIST_DIR.resolve())   # 防目录穿越
            except ValueError:
                return FileResponse(INDEX_HTML)
            if target.is_file():
                return FileResponse(target)
        return FileResponse(INDEX_HTML)

else:

    @app.get("/", include_in_schema=False)
    def no_frontend():
        return {
            "app": settings.APP_NAME,
            "hint": "未找到前端构建产物 frontend/dist，请先构建前端",
        }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
