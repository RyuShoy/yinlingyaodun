import axios from 'axios'

const api = axios.create({ baseURL: '/api', timeout: 60000, headers: { 'X-Yinling': 'ui' } })

// ---- 药品 ----
export const recognizeDrug = (file, elder_id) => {
  const fd = new FormData()
  fd.append('file', file)
  return api.post('/drug/recognize', fd, { params: { elder_id } })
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
export const checkin = (body) => api.post('/schedule/checkin', body)
export const getBox = (uid, candidate) => api.get('/elders/' + uid + '/box', { params:{ candidate } })
export const changeBox = (uid, drug_id, action, fields={}) =>
  api.post('/elders/' + uid + '/box', { drug_id, action, ...fields })
export const notifyError = (e) => {
  const msg = e?.response?.data?.detail
  return typeof msg === 'string' ? msg : e?.response?.status === 422 ? '请核对输入格式' : '暂时无法连接，请重试'
}

// ---- 问答 ----
export const askQuestion = (question, history = []) => api.post('/chat/ask', { question, history })

// ---- 算法仪表盘 ----
export const getMetrics = () => api.get('/metrics')

export default api

api.interceptors.response.use(res=>{
  if(res.config.url.startsWith('/schedule/') && res.config.method!=='get')
    window.dispatchEvent(new Event('plans-changed'))
  return res
})
