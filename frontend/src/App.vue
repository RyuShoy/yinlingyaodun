<script setup>
import { ref, onMounted } from 'vue'
import { SwitchButton } from '@element-plus/icons-vue'
import { speak } from '@/utils/speech'

const bigMode = ref(localStorage.getItem('elder_big_mode') === '1')

function toggleBigMode() {
  bigMode.value = !bigMode.value
  document.documentElement.classList.toggle('big-mode', bigMode.value)
  localStorage.setItem('elder_big_mode', bigMode.value ? '1' : '0')
}

onMounted(() => {
  if (bigMode.value) document.documentElement.classList.add('big-mode')
})
</script>

<template>
  <div id="app-root">
    <router-view />
    <nav class="mode-banner">
      <router-link to="/">
        <span class="nav-icon"><el-icon><HomeFilled /></el-icon></span>
        首页
      </router-link>
      <router-link to="/recognize">
        <span class="nav-icon"><el-icon><Camera /></el-icon></span>
        识药
      </router-link>
      <router-link to="/schedule">
        <span class="nav-icon"><el-icon><AlarmClock /></el-icon></span>
        今日
      </router-link>
      <router-link to="/chat">
        <span class="nav-icon"><el-icon><ChatDotRound /></el-icon></span>
        问答
      </router-link>
      <router-link to="/family">
        <span class="nav-icon"><el-icon><User /></el-icon></span>
        家属
      </router-link>
      <a href="#" class="mode-toggle" @click.prevent="toggleBigMode">
        <span class="nav-icon"><el-icon><SwitchButton /></el-icon></span>
        {{ bigMode ? '标准' : '大字' }}
      </a>
    </nav>
  </div>
</template>

<style>
#app-root {
  min-height: 100vh;
}
</style>
