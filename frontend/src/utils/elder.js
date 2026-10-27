/**
 * 当前老人（多老人支持）
 *
 * 老人端所有数据（用药计划、打卡、加药）都按 elder_id 区分。
 * 当前选中哪位老人存在 localStorage，默认是演示老人"张爷爷"。
 */

const KEY = 'elder_current'

/** 演示老人：数据库首次启动会自动创建，绑定码固定 */
export const DEFAULT_ELDER = {
  user_id: 'elder_001',
  name: '张爷爷',
  family_code: '668866',
}

export function getCurrentElder() {
  try {
    const raw = localStorage.getItem(KEY)
    if (raw) {
      const e = JSON.parse(raw)
      if (e && e.user_id) return e
    }
  } catch (err) {
    /* 解析失败就回落到默认老人 */
  }
  return { ...DEFAULT_ELDER }
}

export function setCurrentElder(elder) {
  if (!elder || !elder.user_id) return
  localStorage.setItem(
    KEY,
    JSON.stringify({
      user_id: elder.user_id,
      name: elder.name,
      family_code: elder.family_code,
    })
  )
}

export function currentElderId() {
  return getCurrentElder().user_id
}
