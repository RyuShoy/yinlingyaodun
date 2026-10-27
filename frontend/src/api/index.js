import axios from 'axios'

const api = axios.create({ baseURL: '/api', timeout: 60000 })

// ---- 药品 ----
export const recognizeDrug = (file) => {
  const fd = new FormData()
  fd.append('file', file)
  return api.post('/drug/recognize', fd)
}
export const parseInstruction = (file) => {
  const fd = new FormData()
  fd.append('file', file)
  return api.post('/drug/parse-instruction', fd)
}
export const searchDrugs = (q = '') => api.get('/drugs', { params: { q } })
export const drugDetail = (id) => api.get(`/drugs/${id}`)

// ---- 冲突检测 ----
export const checkInteractions = (drugIds) => api.post('/interaction/check', { drug_ids: drugIds })

// ---- 老人档案（多老人支持）----
export const listElders = () => api.get('/elders')
export const createElder = (name) => api.post('/elders', { name })

// ---- 服药计划（均按 elder_id 区分老人）----
export const getPlans = (elderId) => api.get('/schedule/plans', { params: { elder_id: elderId } })
export const createPlan = (data) => api.post('/schedule/plans', data)
export const deletePlan = (id, elderId) => api.delete(`/schedule/plans/${id}`, { params: { elder_id: elderId } })
export const todaySchedule = (elderId) => api.get('/schedule/today', { params: { elder_id: elderId } })
export const checkin = (planId, timePoint, elderId) =>
  api.post('/schedule/checkin', { plan_id: planId, time_point: timePoint, elder_id: elderId })

// ---- 家属端 ----
export const familySummary = (code) => api.get('/family/summary', { params: { code } })

// ---- 问答 ----
export const askQuestion = (question, history = []) => api.post('/chat/ask', { question, history })

// ---- 算法仪表盘 ----
export const getMetrics = () => api.get('/metrics')

export default api
