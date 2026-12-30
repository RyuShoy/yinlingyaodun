<script setup>
defineProps({ name:String, size:{type:Number,default:26} })
const paths = {
  home:'M3 10.3 10.6 4a2.2 2.2 0 0 1 2.8 0l7.6 6.3V19a2 2 0 0 1-2 2h-4.5v-6a1 1 0 0 0-1-1h-3a1 1 0 0 0-1 1v6H5a2 2 0 0 1-2-2Z',
  me:'M16.2 7.2a4.2 4.2 0 1 1-8.4 0 4.2 4.2 0 1 1 8.4 0ZM4 20.5c0-4.5 3.7-6.3 8-6.3s8 1.8 8 6.3Z',
  settings:'M9.5 3.1 10 2h4l.8 2.5 2.4 1.4 2.5-.5 2 3.5-1.8 2v2.4l1.8 2-2 3.5-2.6-.6-2.3 1.4L14 22h-4l-.8-2.4-2.4-1.4-2.5.6-2-3.5 1.8-2v-2.4l-1.8-2 2-3.5 2.5.5 2.4-1.4Z M15.3 12a3.3 3.3 0 1 1-6.6 0 3.3 3.3 0 1 1 6.6 0Z',
  date:'M7 2v4m10-4v4M5 4h14a2 2 0 0 1 2 2v13a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2Zm-2 5h18M8 13h1m3 0h1m3 0h.2m-8.2 4h1m3 0h1',
  next:'M9 5l7 7-7 7', back:'M15 5l-7 7 7 7', arrow:'M3 12h17m-7-7 7 7-7 7',
  check:'m4 12 5 5L20 6', close:'M5 5l14 14M5 19 19 5',
  listen:'M3 9h4l5-4v14l-5-4H3ZM16 9a4 4 0 0 1 0 6m2.7-9a8 8 0 0 1 0 12',
  camera:'M4 7h3l1.7-3h6.6L17 7h3a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V9a2 2 0 0 1 2-2Zm12 6a4 4 0 1 1-8 0 4 4 0 0 1 8 0Z',
  picture:'M6 3h12a3 3 0 0 1 3 3v12a3 3 0 0 1-3 3H6a3 3 0 0 1-3-3V6a3 3 0 0 1 3-3ZM3 17l6-6 5 5 3-3 4 4M16 8h.1',
  schedule:'M21.5 12a9.5 9.5 0 1 1-19 0 9.5 9.5 0 1 1 19 0ZM12 6.5v6l4 2',
  box:'M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2M5 7h14a3 3 0 0 1 3 3v8a3 3 0 0 1-3 3H5a3 3 0 0 1-3-3v-8a3 3 0 0 1 3-3ZM9 14h6m-3-3v6',
  family:'M14 7.5a3.5 3.5 0 1 1-7 0 3.5 3.5 0 1 1 7 0ZM3 20c0-4 3.5-6 7.5-6s7.5 2 7.5 6M17.5 4.5a3.5 3.5 0 0 1 0 6.4m1 3.5c2.4.9 3.4 2.6 3.4 5.1',
  chart:'M3 3v16a2 2 0 0 0 2 2h16M8 15v-4m5 4V5m5 10V8',
  text:'M3 6h18M12 3v3M7 9c1 5 6 10 13 12m-3-15C16 13 11 19 4 21',
  paper:'M6 2h8l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2Zm7 0v6h6M8 12h7m-7 4h5',
  chat:'M21 11.5c0 5-4.1 8.5-9 8.5a11 11 0 0 1-4.4-.9L3 21l1.2-4.9a8 8 0 0 1-1.7-4.6C2.5 6.8 7 3 12 3s9 3.8 9 8.5ZM8 11h.1m3.9 0h.1m3.9 0h.1',
}
</script>
<template>
  <svg aria-hidden="true" focusable="false" :width="size" :height="size" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round" style="flex:none">
    <path :d="paths[name]"/>
  </svg>
</template>
