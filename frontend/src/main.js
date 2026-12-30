import { createApp } from 'vue'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import { AlarmClock, Camera, CircleCheckFilled, CircleCloseFilled, CirclePlus, Clock, Connection, Cpu, Document, Files, FirstAidKit, Grid, Headset, InfoFilled, Loading, QuestionFilled, Reading, Timer, TrendCharts, UserFilled, View, Warning, WarningFilled } from '@element-plus/icons-vue'
import zhCn from 'element-plus/es/locale/lang/zh-cn'
import App from './App.vue'
import { loadSession, signedIn } from '@/utils/elder'
import api from '@/api'
import router from './router'
import './styles/elder.css'

const app = createApp(App)
app.use(ElementPlus, { locale: zhCn })
for (const [name, component] of Object.entries({ AlarmClock, Camera, CircleCheckFilled, CircleCloseFilled, CirclePlus, Clock, Connection, Cpu, Document, Files, FirstAidKit, Grid, Headset, InfoFilled, Loading, QuestionFilled, Reading, Timer, TrendCharts, UserFilled, View, Warning, WarningFilled })) {
  app.component(name, component)
}
async function boot() {
  const info = await fetch('/api/health').then(r => r.json()).catch(() => ({}))
  window.familyOnly = !!info.family_only
  window.onlineMode = !!info.online
  if (window.familyOnly) router.beforeEach(to => to.path === '/family' ? true : '/family')
  else {
    localStorage.removeItem('elder_family_code')
    localStorage.removeItem('elder_current')
    try { await loadSession() } catch { /* 连接异常时仅提供游客界面 */ }
    window.addEventListener('storage', e => {
      if(e.key==='yl_session_change') location.replace('/')
    })
    window.addEventListener('pageshow', e => { if(e.persisted) location.reload() })
    api.interceptors.response.use(undefined, e => {
      if(e.response?.status===401 && signedIn() && !e.config?.url?.startsWith('/auth/login')){
        location.replace('/login?expired=1')
      }
      return Promise.reject(e)
    })
    router.beforeEach(to => {
      if(to.meta.private && !signedIn()) return {path:'/login',query:{next:to.path}}
      if(to.meta.auth && signedIn()) return '/me'
    })
  }
  app.use(router)
  await router.isReady()
  app.mount('#app')
}
boot()
