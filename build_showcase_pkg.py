"""白名单构建 2.1 体验包，不收集运行数据。"""
import csv
import io
import json
import os
import struct
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "银龄药盾-2.1-账号版体验包.zip"
REPORT = "docs/算法量化评估.md"


def files():
    fixed = [
        "README.md", "账号版验收.md", REPORT, "build_showcase_pkg.py", "一键安装依赖.bat",
        "applogo.png", "docs/app_icon_preview.png", "app/银龄药盾.ico", "backend/app.ico",
        "frontend/export-brand.cjs", "frontend/public/favicon.ico", "frontend/dist/favicon.ico",
        "tools/make_icon.py", "tools/make_favicon.py",
        "app/银龄药盾.exe", "app/银龄药盾.dll", "app/银龄药盾.runtimeconfig.json",
        "app/银龄药盾.deps.json","app/WebView2Loader.dll","app/Microsoft.Web.WebView2.Core.dll",
        "app/Microsoft.Web.WebView2.WinForms.dll",
        "app_src/Program.cs", "app_src/app.ico","app_src/YinlingYaodun.csproj",
        "backend/main.py", "backend/requirements.txt", "backend/ablation_eval.py", "backend/test_safety.py",
        "backend/test_accounts.py","backend/migrate_legacy.py","绑定旧档案.bat",
        "backend/validation.py", "backend/smoke_test.py", "backend/data/drugs.json","backend/data/interactions.json",
        "backend/test_images/box_luohuaxi.jpg","backend/test_images/box_ganmaoling.jpg",
        "backend/test_images/instruction_warfarin.jpg", "backend/test_images/examples.csv",
        "frontend/src/components/brand.svg","frontend/index.html","frontend/package.json","frontend/package-lock.json","frontend/vite.config.js",
        "frontend/dist/index.html",
        "docs/screenshots/01-home.png",
        "docs/screenshots/02-recognize.png", "docs/screenshots/03-instruction.png",
        "docs/screenshots/04-box.png", "docs/screenshots/05-schedule.png", "docs/screenshots/06-chat.png",
        "docs/screenshots/07-family.png", "docs/screenshots/08-elders.png", "docs/screenshots/09-dashboard.png",
        "docs/screenshots/17-settings.png", "LICENSE", "tools/fetch_bge_model.py",
        "docs/screenshots/10-me.png",
        "docs/screenshots/11-login.png",
        "docs/screenshots/12-register.png",
        "docs/screenshots/13-large-home.png",
        "docs/screenshots/14-large-me.png",
        "docs/screenshots/15-mobile-login.png",
        "docs/screenshots/16-mobile-register.png",
    ]
    for name in fixed:
        yield ROOT/name
    for glob in ("backend/api/**/*.py","backend/rag/*.py","backend/core/*.py","backend/models/*.py",
                 "backend/knowledge/[0-9][0-9]_*.md","frontend/src/**/*.vue","frontend/src/**/*.js",
                 "frontend/src/**/*.css","frontend/dist/assets/*.js","frontend/dist/assets/*.svg","frontend/dist/assets/*.css",
                 "backend/models/huggingface/hub/models--BAAI--bge-small-zh-v1.5/snapshots/**/*",
                 "runtime/python/**/*"):
        for p in sorted(ROOT.glob(glob)):
            rel=p.relative_to(ROOT)
            if not p.is_file() or "__pycache__" in rel.parts or p.suffix in {".pyc",".pyo"}:
                continue
            if "runtime" in rel.parts and ({"test","tests","idle_test"} & set(rel.parts)):
                continue
            yield p


def validate_brand(z):
    icon = z.read("app_src/app.ico")
    for path in ("app/银龄药盾.ico","backend/app.ico","frontend/public/favicon.ico","frontend/dist/favicon.ico"):
        if z.read(path) != icon:
            raise ValueError(f"图标未同步 {path}")
    embedded = z.read("app/银龄药盾.exe")
    count = struct.unpack_from("<H", icon, 4)[0]
    for i in range(count):
        length, offset = struct.unpack_from("<II", icon, 6 + i * 16 + 8)
        if icon[offset:offset+length] not in embedded:
            raise ValueError("请用新版图标重新构建桌面程序")
    svg = z.read("frontend/src/components/brand.svg")
    if not any(n.startswith("frontend/dist/assets/brand-") and z.read(n)==svg for n in z.namelist()):
        raise ValueError("请用新版图标重新构建前端")


def validate(path):
    with ZipFile(path) as z:
        names=z.namelist()
        validate_brand(z)
        if z.testzip() or len(names)!=len(set(names)):
            raise ValueError("压缩校验失败")
        for name in names:
            p=Path(name)
            if name=="runtime/python/Lib/site-packages/pip/_vendor/certifi/cacert.pem":
                if b"PRIVATE KEY" in z.read(name):
                    raise ValueError("证书包异常")
                continue
            if (p.suffix.lower() in {".db",".sqlite",".sqlite3",".log",".key",".pem",".pfx",".wav"}
                    or p.name.startswith(".env") or {"uploads","logs","chroma_db",".venv","WebView2"} & set(p.parts)):
                raise ValueError(f"打包发现非发布文件 {name}")
        if not any(n.endswith("/model.safetensors") for n in names) or "runtime/python/python.exe" not in names:
            raise ValueError("模型或运行时缺失")
        if "runtime/python/Lib/venv/__init__.py" not in names:
            raise ValueError("虚拟环境组件缺失")


def build():
    with NamedTemporaryFile(dir=ROOT,suffix=".part",delete=False) as f:
        path=Path(f.name)
    try:
        with ZipFile(path,"w",ZIP_DEFLATED,compresslevel=5) as z:
            for p in files():
                if not p.resolve().is_relative_to(ROOT):
                    raise ValueError("不允许引入工作目录外文件")
                z.write(p,p.relative_to(ROOT).as_posix())
            z.writestr("README-先看这里.txt","银龄药盾 2.1 账号版\r\n解压后先运行一键安装依赖.bat，安装完成后打开 app 目录内的银龄药盾.exe。\r\n请查看 README.md 与 账号版验收.md。首次打开为游客，请在「我的」中注册或登录。退出登录后提醒暂停。仅用于演示，不能替代医嘱。")
            for name,header in {
                "照片标注模板":"photo,drug_id,scene",
                "独立组合标注模板":"drug_a,drug_b,level,evidence,reviewer,review_date",
                "适老测试记录模板":"participant_id,task,completed,seconds,errors,assistance,feedback"
            }.items():
                z.writestr("docs/验证/"+name+".csv",(header+"\n").encode("utf-8-sig"))
            # 从公开演示库生成新的待审核清单，禁止直接打包可能已填写的工作清单。
            table=io.StringIO()
            rows=csv.writer(table)
            rows.writerow(["type","id","content","source","scope","evidence_level","reviewer","review_date","decision"])
            data=lambda name:json.loads((ROOT/"backend/data"/name).read_text(encoding="utf-8"))
            rules=data("interactions.json")
            for kind,group in [("drug",data("drugs.json")["drugs"]),("rule",rules["pair_rules"]+rules["duplicate_ingredient_rules"])]:
                for item in group:
                    rows.writerow([kind,item.get("id") or "dup_"+item["ingredient"],json.dumps(item,ensure_ascii=False),"","","","","","待审核"])
            z.writestr("docs/验证/药师审核清单.csv",table.getvalue().encode("utf-8-sig"))
        validate(path)
        os.replace(path,OUTPUT)
        print(f"完成 {OUTPUT.name} {OUTPUT.stat().st_size/1024/1024:.1f} MB")
    finally:
        path.unlink(missing_ok=True)


if __name__=="__main__":
    build()
