import api from '@/api'

// 当前身份来自服务端会话。不把账号、档案或会话令牌写入浏览器存储。
let identity = null
const guest = Object.freeze({user_id:null, name:'游客'})

export function getAccount() { return identity?.username || '' }
export function getCurrentElder() { return identity?.elder || guest }
export function signedIn() { return !!identity }

export async function loadSession() {
  identity = (await api.get('/auth/session')).data
}

export function accountChanged(path) {
  // 只通知同源其他窗口重新加载，不传递账号资料。
  localStorage.setItem('yl_session_change', String(Date.now()))
  if(path) location.replace(path)
}

export async function setCurrentElder(elder) {
  const {data}=await api.put('/auth/current',{user_id:elder.user_id})
  identity=data
  accountChanged()
}

export const states = {
  taken: '已确认服用', missed: '本人确认漏服', due: '到点待确认', later: '稍后再提醒',
  upcoming: '尚未到时间', review: '旧计划待核对', tomorrow: '明日起提醒'
}
