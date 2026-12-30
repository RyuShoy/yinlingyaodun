import { createRouter, createWebHistory } from 'vue-router'
import { stopSpeak } from '@/utils/speech'

export const tabs = [
  { path: '/', label: '首页', icon: 'home' },
  { path: '/me', label: '我的', icon: 'me' },
  { path: '/settings', label: '设置', icon: 'settings' },
]

const routes = [
  { path: '/', component: () => import('@/views/Home.vue'), meta:{ tab:0, title:'首页' } },
  { path: '/photo', component: () => import('@/views/Photo.vue'), meta:{ tab:0, title:'拍照助手' } },
  { path: '/recognize', redirect:'/photo' },
  { path: '/instruction', redirect:{ path:'/photo', query:{ mode:'leaflet' } } },
  { path: '/chat', component: () => import('@/views/Chat.vue'), meta:{ tab:0, title:'用药问答' } },
  { path: '/me', component: () => import('@/views/Mine.vue'), meta:{ tab:1, title:'我的' } },
  { path: '/login', component: () => import('@/views/Account.vue'), meta:{ tab:1, auth:true, title:'账号登录' } },
  { path: '/register', component: () => import('@/views/Account.vue'), meta:{ tab:1, auth:true, title:'注册账号' } },
  { path: '/elders', component: () => import('@/views/Elders.vue'), meta:{ tab:1, private:true, title:'老人档案' } },
  { path: '/box', component: () => import('@/views/MedicineBox.vue'), meta:{ tab:1, private:true, title:'我的药箱' } },
  { path: '/schedule', component: () => import('@/views/Schedule.vue'), meta:{ tab:1, private:true, title:'今日用药' } },
  { path: '/family', component: () => import('@/views/Family.vue'), meta:{ tab:1, title:'家属守护' } },
  { path: '/settings', component: () => import('@/views/Settings.vue'), meta:{ tab:2, title:'设置' } },
  { path: '/dashboard', component: () => import('@/views/Dashboard.vue'), meta:{ tab:2, title:'算法仪表盘' } },
  { path:'/:pathMatch(.*)*', redirect:'/' },
]

const router = createRouter({
  history:createWebHistory(),
  routes,
  scrollBehavior:() => ({ top:0 })
})
router.afterEach(to => {
  stopSpeak()
  document.title = to.meta.title + ' · 银龄药盾'
})
export default router
