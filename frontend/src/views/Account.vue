<script setup>
import { ref, computed, watch, onBeforeUnmount } from 'vue'
import { useRoute } from 'vue-router'
import api, { notifyError } from '@/api'
import { accountChanged } from '@/utils/elder'
import LineIcon from '@/components/LineIcon.vue'
import ShieldMark from '@/components/ShieldMark.vue'

const route=useRoute()
const registering=computed(()=>route.path==='/register')
const next=computed(()=>['/box','/elders','/schedule'].includes(route.query.next) ? route.query.next : '/me')
const username=ref(''), password=ref(''), repeat=ref(''), nickname=ref('')
const visible=ref(false), busy=ref(false), error=ref('')
let active=true
watch(registering,()=>{
  error.value=''
  password.value=repeat.value=nickname.value=''
  visible.value=false
})
onBeforeUnmount(()=>{active=false})

async function submit(){
  if(busy.value) return
  error.value=''
  if(!username.value.trim() || !password.value){
    error.value='请填写账号和密码'
    return
  }
  const payload={username:username.value.trim(), password:password.value}
  if(registering.value){
    if(password.value.length<8){error.value='密码至少需要 8 个字符';return}
    if(password.value!==repeat.value){error.value='两次密码不一致，请重新确认';return}
    payload.nickname=nickname.value.trim()
  }
  const dest=next.value
  busy.value=true
  try{
    await api.post(registering.value?'/auth/register':'/auth/login',payload)
    password.value=repeat.value=''
    accountChanged(active?dest:'/')
  }catch(e){
    error.value=notifyError(e)
    busy.value=false
  }
}
</script>
<template>
  <main class="page-wrap account">
    <form class="directory" @submit.prevent="submit">
      <div class="intro">
        <ShieldMark :size="50"/>
        <div>
          <h2>{{registering?'创建个人账号':'欢迎回来'}}</h2>
          <p v-if="registering">注册时会为你建立第一份档案。</p>
          <p v-else-if="route.query.expired">登录已失效，请重新登录。</p>
          <p v-else>登录后可使用档案、药箱和提醒。</p>
        </div>
      </div>
      <label for="username">账号 <span v-if="registering">汉字、字母、数字、下划线</span></label>
      <input id="username" v-model="username" maxlength="20" autocomplete="username" autocapitalize="none" spellcheck="false"
        :placeholder="registering?'请输入 2 至 20 个字符':'请输入账号'" required/>
      <template v-if="registering">
        <label for="nickname">称呼 <span>选填，默认用账号名</span></label>
        <input id="nickname" v-model="nickname" placeholder="希望我们怎么称呼你？" maxlength="20" autocomplete="nickname"/>
      </template>
      <label for="password">密码</label>
      <div class="password">
        <input id="password" v-model="password" :type="visible?'text':'password'" maxlength="128" required
          :autocomplete="registering?'new-password':'current-password'" :placeholder="registering?'请设置至少 8 位密码':'请输入密码'"/>
        <button type="button" class="quiet" :aria-pressed="visible" @click="visible=!visible">{{visible?'隐藏':'显示'}}</button>
      </div>
      <template v-if="registering">
        <label for="repeat">确认密码</label>
        <input id="repeat" v-model="repeat" :type="visible?'text':'password'" placeholder="请再次输入密码" maxlength="128" required autocomplete="new-password"/>
      </template>
      <p v-if="error" role="alert">{{error}}</p>
      <button class="submit" type="submit" :disabled="busy">
        {{busy?'请稍候…':registering?'注册并登录':'登录'}} <LineIcon name="arrow" :size="22"/>
      </button>
      <div class="switch" v-if="!busy">
        {{registering?'已有账号？':'还没有账号？'}}
        <router-link class="quiet" replace :to="{path:registering?'/login':'/register',query:{next}}">
          {{registering?'账号登录':'注册账号'}}
        </router-link>
      </div>
    </form>
    <p class="footnote"><ShieldMark :size="20"/>数据保存在本机，暂不跨设备同步。</p>
  </main>
</template>
<style scoped>
.account{max-width:570px;padding-block:18px}
form{padding:22px clamp(20px,4vw,36px)}
.intro,.switch,.submit{display:flex;align-items:center}
.intro{gap:16px;margin-bottom:16px}
.intro h2{margin:0;font-size:var(--fs-h2);color:var(--ink)}
.intro p,label span,.switch{font-size:var(--fs-small);color:var(--text-secondary);font-weight:400}
.intro p{margin:4px 0 0}
label{display:block;margin:12px 0 6px;font-size:var(--fs-body);font-weight:650}
label span{margin-left:7px}
input{border-radius:12px;color:var(--ink);border:1px solid #90afa3;width:100%;font-size:var(--elder-font);height:54px;box-sizing:border-box;padding:0 15px;background:#fbfcfa}
input::placeholder{color:#60736c;font-size:var(--fs-small)}
.password{position:relative}
.password input{padding-right:76px}
.password button{position:absolute;inset:0 14px 0 auto}
.submit{background:var(--primary);color:white;min-height:55px;border:0;border-radius:12px;width:100%;font-weight:700;font-size:var(--fs-body);justify-content:center;gap:12px;margin-top:20px}
.submit:hover{background:var(--primary-strong)}
.submit:disabled{opacity:.7}
.switch{justify-content:center;gap:6px;margin:6px 0 -6px}
.footnote{margin-top:14px}
@media(max-width:500px){
 .intro img{display:none}
 label span{margin-left:2px}
 input{padding-inline:11px}
 .footnote{text-align:center}
}
</style>
