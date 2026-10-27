/**
 * 语音工具：TTS 播报 + 语音识别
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

/**
 * 上报本环境的语音能力（排查用）。
 * 结果保存在后端，访问 /api/tts/selftest 可看到——用于判断
 * WebView2 窗口里到底有没有网页语音可用。
 */
function reportCapability() {
  try {
    if (typeof fetch !== 'function') return
    const exists = synth ? 1 : 0
    let count = -1
    if (synth && typeof synth.getVoices === 'function') {
      count = synth.getVoices().length
    }
    fetch(`/api/tts/clientcap?ss=${exists}&voices=${count}` +
          `&ua=${encodeURIComponent(navigator.userAgent || '')}`).catch(() => {})
    // 部分环境语音列表是异步填充的，稍后再报一次
    if (synth && typeof synth.addEventListener === 'function') {
      synth.addEventListener('voiceschanged', () => {
        fetch(`/api/tts/clientcap?ss=1&voices=${synth.getVoices().length}` +
              `&ua=${encodeURIComponent(navigator.userAgent || '')}`).catch(() => {})
      }, { once: true })
    }
  } catch (e) {
    /* ignore */
  }
}
reportCapability()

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

  let fellBack = false
  const fallback = () => {
    if (fellBack) return
    fellBack = true
    webSpeak(text, rate)
  }

  try {
    const audio = new Audio(`/api/tts?text=${encodeURIComponent(text)}&rate=${sapiRate}`)
    audio.onerror = fallback
    currentAudio = audio
    const p = audio.play()
    if (p && typeof p.catch === 'function') p.catch(fallback)
  } catch (e) {
    fallback()
  }
}

/** 停止当前播报 */
export function stopSpeak() {
  if (currentAudio) {
    try {
      currentAudio.pause()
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

/** 语音识别（Chrome/Edge 支持；WebView2 内可能不可用） */
export function listenOnce({ onResult, onEnd, onError } = {}) {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition
  if (!SR) {
    onError && onError('当前运行环境不支持语音识别，可改用键盘输入')
    return null
  }
  const rec = new SR()
  rec.lang = 'zh-CN'
  rec.interimResults = false
  rec.maxAlternatives = 1
  rec.onresult = (e) => {
    const text = e.results[0][0].transcript
    onResult && onResult(text)
  }
  rec.onend = () => onEnd && onEnd()
  rec.onerror = (e) => onError && onError(e.error)
  rec.start()
  return rec
}
