"""
语音合成（TTS）接口

为什么要走后端而不是纯前端 Web Speech API：
  Web Speech API 在浏览器里可用，但在 **WebView2 桌面窗口**里支持情况不确定，
  会导致「播报没声音」。因此 TTS 以后端为主通道，前端拿不到音频再退回 Web Speech。

  后端用 Windows 自带语音引擎（SAPI / System.Speech），中文语音通常为
  Microsoft Huihui Desktop，无需联网。

接口：
  POST /api/tts    →  audio/wav
  GET /api/tts/voices              →  本机语音列表
  GET /api/tts/selftest            →  全链路自检（含详细报错，排查用）
"""

import hashlib
import os
import subprocess
import sys
import tempfile
from collections import OrderedDict
from pathlib import Path
from typing import Optional, Tuple

from fastapi import APIRouter, Query
from fastapi.responses import JSONResponse, Response

router = APIRouter(tags=["tts"])

MAX_TEXT = 400          # 单次合成文本上限（防滥用）
_CACHE_MAX = 240        # 内存缓存条数
_cache: "OrderedDict[str, bytes]" = OrderedDict()

# SAPI 语速：-10（最慢）~ 10（最快），0 为默认；适老场景放慢一档
DEFAULT_RATE = -2
_create_no_window = 0x08000000 if os.name == "nt" else 0

# 前端上报的环境能力（用于排查 WebView2 是否支持网页语音）
_client_cap: dict = {}


@router.get("/tts/clientcap", summary="前端上报语音能力（排查用）")
def clientcap(ss: int = Query(-1, description="window.speechSynthesis 是否存在 1/0"),
              voices: int = Query(-1, description="getVoices() 返回数量"),
              ua: str = Query("", description="userAgent")):
    import datetime
    _client_cap.clear()
    _client_cap.update({
        "speechSynthesis_exists": bool(ss == 1),
        "voice_count": voices,
        "user_agent": ua[:200],
        "reported_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    })
    return {"ok": True, "received": _client_cap}

# 合成输出可选的落地目录（依次尝试，全部失败才算失败）
def _out_dirs():
    dirs = []
    try:
        dirs.append(Path(tempfile.gettempdir()))
    except Exception:
        pass
    # 程序自己的目录（程序目录若只读会失败，属正常）
    dirs.append(Path(__file__).resolve().parent.parent.parent / "uploads")
    return dirs


def _run_ps(script: str, timeout: int = 40, cwd: Optional[Path] = None) -> str:
    """
    执行 PowerShell 并把全部输出收集到字符串。

    两个刻意的设计：
      1. **不用管道**（capture_output）：受限环境（沙箱/安全软件）可能拒绝管道（EPERM），
         改为写文件再读，兼容性更好。
      2. **显式指定 UTF-8**：Windows PowerShell 的 `*>` 默认写 UTF-16LE，
         按 UTF-8 读会得到「M\\u0000i\\u0000c」这种乱码。
    """
    if cwd is None:
        with tempfile.TemporaryDirectory() as tmp:
            return _run_ps(script, timeout, Path(tmp))
    d = cwd
    out = d / "_ps_out.txt"
    full = f"& {{ {script} }} *>&1 | Out-File -FilePath '_ps_out.txt' -Encoding utf8"
    try:
        subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", full],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=timeout,
            cwd=str(d),
            creationflags=_create_no_window,
        )
    except subprocess.TimeoutExpired:
        return "(PowerShell 执行超时)"
    except Exception as e:
        return f"(PowerShell 启动失败: {type(e).__name__}: {e})"
    if out.is_file():
        return out.read_text(encoding="utf-8-sig", errors="ignore")
    return "(未产生输出文件)"


def _synthesize(text: str, rate: int) -> Tuple[Optional[bytes], str]:
    """把文字合成为 WAV；返回 (wav字节 或 None, 诊断信息)"""
    if os.name != "nt":
        return None, f"当前系统不是 Windows（{sys.platform}），本接口依赖 Windows SAPI"

    import base64
    safe = base64.b64encode(text.encode("utf-8")).decode("ascii")
    details = []

    for base in _out_dirs():
        try:
            base.mkdir(parents=True, exist_ok=True)
        except Exception as e:
            details.append(f"{base}: 目录不可用 ({type(e).__name__})")
            continue

        with tempfile.TemporaryDirectory(dir=str(base)) as tmp:
            d = Path(tmp)
            wav = d / "out.wav"
            script = (
                "Add-Type -AssemblyName System.Speech;"
                "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer;"
                f"$s.Rate = {rate};"
                "$s.SetOutputToWaveFile([IO.Path]::Combine($pwd.Path,'out.wav'));"
                f"$s.Speak([Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('{safe}')));"
                "$s.Dispose();"
            )
            ps_out = _run_ps(script, cwd=d)

            size = wav.stat().st_size if wav.is_file() else -1
            if size > 44:
                return wav.read_bytes(), f"OK {base}"
            details.append(
                f"{base}: wav={'有' if size >= 0 else '无'} 大小={size} "
                f"ps输出={ps_out.strip()[:300]!r}"
            )

    return None, " | ".join(details)


def _cache_get(key: str) -> Optional[bytes]:
    data = _cache.get(key)
    if data is not None:
        _cache.move_to_end(key)
    return data


def _cache_put(key: str, data: bytes) -> None:
    _cache[key] = data
    _cache.move_to_end(key)
    while len(_cache) > _CACHE_MAX:
        _cache.popitem(last=False)


from pydantic import BaseModel, Field


class Speech(BaseModel):
    text: str
    rate: int = Field(default=DEFAULT_RATE, ge=-10, le=10)


@router.post("/tts")
def tts(req: Speech):
    text, rate, debug = req.text, req.rate, False
    text = (text or "").strip()
    if not text:
        return JSONResponse({"detail": "text 不能为空"}, status_code=400)
    if len(text) > MAX_TEXT:
        text = text[:MAX_TEXT]

    key = hashlib.md5(f"{rate}|{text}".encode("utf-8")).hexdigest()
    cached = _cache_get(key)
    if cached is not None:
        return Response(content=cached, media_type="audio/wav",
                        headers={"Cache-Control": "no-store"})

    data, diag = _synthesize(text, rate)
    if data is None:
        payload = {"detail": "本机语音合成不可用（需要 Windows 自带语音引擎 SAPI）"}
        if debug:
            payload["diagnostics"] = diag
        else:
            payload["hint"] = "加 ?debug=1 可看详细诊断；或访问 /api/tts/selftest"
        return JSONResponse(payload, status_code=503)

    _cache_put(key, data)
    return Response(content=data, media_type="audio/wav",
                    headers={"Cache-Control": "no-store"})


@router.get("/tts/voices", summary="列出本机可用语音")
def voices():
    if os.name != "nt":
        return {"platform": sys.platform, "available": False, "voices": []}
    script = (
        "Add-Type -AssemblyName System.Speech;"
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer;"
        "($s.GetInstalledVoices() | ForEach-Object {"
        "  $i = $_.VoiceInfo;"
        "  \"$($i.Name)|$($i.Culture)|$($i.Gender)|$($_.Enabled)\""
        "}) -join \"`n\";"
        "$s.Dispose();"
    )
    raw = _run_ps(script)
    items = []
    for line in raw.splitlines():
        parts = [p.strip() for p in line.strip().split("|")]
        if len(parts) >= 3 and parts[0]:
            items.append({
                "name": parts[0],
                "culture": parts[1],
                "gender": parts[2],
                "enabled": (parts[3].lower() == "true") if len(parts) > 3 else None,
            })
    return {
        "available": len(items) > 0,
        "voices": items,
        "chinese": [v for v in items if v["culture"].lower().startswith("zh")],
        "raw_output": raw[:600] if not items else None,
    }


@router.get("/tts/selftest", summary="语音合成全链路自检（排查用）")
def selftest():
    """一次性给出：系统信息 / 进程身份 / 语音列表 / 试合成结果 / 详细报错"""
    text = "测试语音播报，银龄药盾"
    probe = (
        "Write-Output ('PS版本: ' + $PSVersionTable.PSVersion);"
        "Write-Output ('PS路径: ' + (Get-Process -Id $PID).Path);"
        "Write-Output ('当前用户: ' + [Security.Principal.WindowsIdentity]::GetCurrent().Name);"
        "Write-Output ('完整性: ' + (whoami /groups | Select-String 'Mandatory Label').ToString().Trim());"
        "Add-Type -AssemblyName System.Speech;"
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer;"
        "Write-Output ('默认语音: [' + $s.Voice.Name + ']');"
        "$vs = $s.GetInstalledVoices();"
        "Write-Output ('语音数量: ' + $vs.Count);"
        "foreach ($v in $vs) {"
        "  Write-Output ('  - ' + $v.VoiceInfo.Name + ' | ' + $v.VoiceInfo.Culture + ' | Enabled=' + $v.Enabled)"
        "};"
        "$s.Dispose();"
    )
    raw = _run_ps(probe)
    data, diag = _synthesize(text, DEFAULT_RATE)
    return {
        "os": sys.platform,
        "python": sys.executable,
        "temp_dir": str(tempfile.gettempdir()),
        "temp_exists": Path(tempfile.gettempdir()).is_dir(),
        "backend_powershell_output": raw.strip(),
        "synthesis_ok": data is not None,
        "wav_bytes": len(data) if data else 0,
        "diagnostics": diag,
        "client_reported": _client_cap or "(前端尚未上报，请刷新页面)",
    }
