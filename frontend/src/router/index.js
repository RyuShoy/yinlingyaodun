import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  { path: '/', name: 'Home', component: () => import('@/views/Home.vue'), meta: { title: '首页' } },
  { path: '/recognize', name: 'Recognize', component: () => import('@/views/Recognize.vue'), meta: { title: '拍照识药' } },
  { path: '/instruction', name: 'Instruction', component: () => import('@/views/Instruction.vue'), meta: { title: '说明书解读' } },
  { path: '/box', name: 'Box', component: () => import('@/views/MedicineBox.vue'), meta: { title: '我的药箱' } },
  { path: '/schedule', name: 'Schedule', component: () => import('@/views/Schedule.vue'), meta: { title: '今日用药' } },
  { path: '/chat', name: 'Chat', component: () => import('@/views/Chat.vue'), meta: { title: '用药问答' } },
  { path: '/family', name: 'Family', component: () => import('@/views/Family.vue'), meta: { title: '家属守护' } },
  { path: '/elders', name: 'Elders', component: () => import('@/views/Elders.vue'), meta: { title: '老人档案' } },
  { path: '/dashboard', name: 'Dashboard', component: () => import('@/views/Dashboard.vue'), meta: { title: '算法仪表盘' } },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.afterEach((to) => {
  document.title = `${to.meta.title} - 银龄药盾`
})

export default router
