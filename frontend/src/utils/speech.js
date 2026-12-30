/**
 * 语音工具：TTS 朗读
 *
 * TTS 策略（重要）：
 *   主通道 → 后端 /api/tts（Windows SAPI 合成，返回 WAV）
 *   兜底   → Web Speech API（浏览器里可用，但 WebView2 桌面窗口支持不确定）
 *
 * 之所以反过来：本项目桌面版用 WebView2 承载界面，而 `window.speechSynthesis`
 * 在 WebView2 里可能不存在或没有中文语音，会表现为「播报一点声音都没有」。
 * 后端 SAPI 引擎由操作系统保证有中文语音（如 Microsoft Huihui Desktop），
 * 实测单次合成约 130 毫秒，且带缓存，重复语句瞬时返回。
 */

const synth = typeof window !== 'undefined' ? window.speechSynthesis : null

let currentAudio = null

/** Web Speech API 兜底 */
function webSpeak(text, rate) {
  if (!synth) return
  try {
    synth.cancel()
    const u = new SpeechSynthesisUtterance(text)
    const voices = synth.getVoices ? synth.getVoices() : []
    const voice =
      voices.find((v) => /zh[-_]CN/i.test(v.lang) && /female|Huihui|Yaoyao|Xiaoxiao/i.test(v.name)) ||
      voices.find((v) => /zh[-_]CN/i.test(v.lang)) ||
      voices.find((v) => /^zh/i.test(v.lang)) ||
      null
    if (voice) u.voice = voice
    u.lang = 'zh-CN'
    u.rate = rate
    u.pitch = 1
    synth.speak(u)
  } catch (e) {
    /* 底层不支持则静默 */
  }
}

/**
 * 朗读一段文字
 * @param {string} text
 * @param {{rate?: number}} opts rate 为语速倍率（1 为正常，0.85 为放慢）
 */
export function speak(text, { rate = 0.85 } = {}) {
  if (!text) return
  stopSpeak()

  // 语速倍率 → SAPI 语速（-10 ~ 10）
  const sapiRate = Math.max(-10, Math.min(10, Math.round((rate - 1) * 10)))

  if (window.familyOnly) return webSpeak(text, rate)
  const audio = new Audio()
  currentAudio = audio
  fetch('/api/tts', {
    method:'POST', headers: {'Content-Type':'application/json', 'X-Yinling':'ui'},
    body:JSON.stringify({text, rate:sapiRate})
  }).then(async r => {
    if (!r.ok) throw Error()
    const blob = await r.blob()
    if (currentAudio !== audio) return
    audio.src = URL.createObjectURL(blob)
    audio.onended = () => URL.revokeObjectURL(audio.src)
    await audio.play()
  }).catch(() => {
    if (currentAudio === audio) webSpeak(text, rate)
  })
}

/** 停止当前播报 */
export function stopSpeak() {
  if (currentAudio) {
    try {
      currentAudio.pause()
      if (currentAudio.src) URL.revokeObjectURL(currentAudio.src)
      currentAudio.currentTime = 0
    } catch (e) {
      /* ignore */
    }
    currentAudio = null
  }
  if (synth) {
    try {
      synth.cancel()
    } catch (e) {
      /* ignore */
    }
  }
}

/** 是否正在播报 */
export function isSpeaking() {
  if (currentAudio && !currentAudio.paused && !currentAudio.ended) return true
  return synth ? synth.speaking : false
}
