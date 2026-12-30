<script setup>
import { ref, computed, watch, nextTick, onBeforeUnmount, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { recognizeDrug, parseInstruction, notifyError } from '@/api'
import { getCurrentElder } from '@/utils/elder'
import { speak, stopSpeak } from '@/utils/speech'
import Artwork from '@/components/Artwork.vue'
import LineIcon from '@/components/LineIcon.vue'
import Recognize from './Recognize.vue'
import Instruction from './Instruction.vue'

const route=useRoute(), router=useRouter()
const elder=getCurrentElder()
const leaflet=computed(()=>route.query.mode==='leaflet')
const fileInput=ref(null), nativeCamera=ref(null), video=ref(null)
const streaming=ref(false), opening=ref(false), canSnap=ref(false)
const loading=ref(false), error=ref(''), result=ref(null), photo=ref(null), preview=ref('')
const modes=['拍照认药','读说明书']
let stream, generation=0

function stopCamera(){
  stream?.getTracks().forEach(track=>track.stop())
  if(video.value) video.value.srcObject=null
  stream=null
  canSnap.value=false
  streaming.value=false
  opening.value=false
}
function clear(){
  ++generation
  stopCamera()
  stopSpeak()
  URL.revokeObjectURL(preview.value)
  preview.value=''
  photo.value=null
  result.value=null
  loading.value=false
  error.value=''
}
function setMode(i){
  if(leaflet.value===!!i) return
  router.replace({path:'/photo',query:i?{mode:'leaflet'}:{}})
}
watch(leaflet,clear,{flush:'sync'})
function onVisibility(){
  if(document.hidden && (opening.value || streaming.value)) clear()
}
onMounted(()=>document.addEventListener('visibilitychange',onVisibility))
onBeforeUnmount(()=>{
  document.removeEventListener('visibilitychange',onVisibility)
  clear()
})
async function camera(){
  clear()
  if(!navigator.mediaDevices?.getUserMedia){
    nativeCamera.value.click()
    return
  }
  const request=generation
  opening.value=true
  try{
    const media=await navigator.mediaDevices.getUserMedia({video:{facingMode:{ideal:'environment'},width:{ideal:1920},height:{ideal:1440}},audio:false})
    if(request!==generation){media.getTracks().forEach(t=>t.stop());return}
    stream=media
    streaming.value=true
    opening.value=false
    await nextTick()
    if(request!==generation) return
    video.value.srcObject=media
    await video.value.play()
  }catch{
    if(request!==generation) return
    stopCamera()
    error.value='无法打开相机。请检查设备和相机权限，或从相册选择照片。'
  }
}
function snap(){
  if(!canSnap.value) return
  const source=video.value, canvas=document.createElement('canvas')
  const scale=Math.min(1,3000/Math.max(source.videoWidth,source.videoHeight))
  canvas.width=Math.round(source.videoWidth*scale)
  canvas.height=Math.round(source.videoHeight*scale)
  canvas.getContext('2d').drawImage(source,0,0,canvas.width,canvas.height)
  const request=generation
  stopCamera()
  canvas.toBlob(blob=>{
    if(generation!==request) return
    if(!blob){error.value='无法保存这一帧，请重拍。';return}
    processPhoto(new File([blob],'camera.jpg',{type:'image/jpeg'}))
  },'image/jpeg',0.94)
}
function pick(e){
  const f=e.target.files[0]
  e.target.value=''
  if(f) processPhoto(f)
}
async function processPhoto(file){
  clear()
  const request=generation
  if(file.size>10*1024*1024){error.value='图片过大，请选择 10 MB 以内的照片。';return}
  photo.value=file
  preview.value=URL.createObjectURL(file)
  loading.value=true
  try{
    const {data}=await (leaflet.value?parseInstruction(file):recognizeDrug(file,elder.user_id))
    if(request!==generation)return
    result.value=data
    if(!data.success) speak(data.message)
    else if(leaflet.value) speak('文字提取完成，请核对原文中的数字和单位。')
    else speak('可能是'+data.drug.name+'，请核对药盒上的名称、剂型与规格。')
  }catch(e){
    if(request===generation) error.value=notifyError(e)
  }finally{
    if(request===generation) loading.value=false
  }
}
</script>

<template>
  <main class="page-wrap photo-view">
    <div class="mode-switch" role="group" aria-label="选择拍照内容">
      <button v-for="(label,i) in modes" :key="label" :aria-pressed="leaflet===!!i" @click="setMode(i)">
        <LineIcon :name="i?'paper':'box'" :size="24"/>{{label}}
      </button>
    </div>
    <section class="elder-card studio" :class="{compact:result}">
      <div v-if="streaming" class="live">
        <video ref="video" playsinline muted autoplay @loadeddata="canSnap=true"/>
        <div class="frame"></div>
      </div>
      <img v-else-if="preview" class="preview" :src="preview" :alt="leaflet?'已选说明书':'已选药盒'"/>
      <div class="guide" v-else>
        <div class="graphic">
          <Artwork :scene="leaflet?'leaflet':'carton'"/>
          <div class="frame"></div>
        </div>
      </div>
      <div class="directions">
        <template v-if="!preview">
          <h2>{{leaflet?'把说明书平铺拍清楚':'对准一个药盒的正面'}}</h2>
          <p>{{leaflet?'拍全段落，避开折痕和反光。':'请拍全药名、规格和品牌。'}}</p>
        </template>
        <p role="status" v-if="loading">{{leaflet?'正在提取说明书文字…':'正在辨认药盒…'}}</p>
        <p v-if="result" class="muted">{{leaflet?'说明书照片':'药盒照片'}} · {{elder.name}}</p>
        <p v-if="error" role="alert">{{error}}</p>
        <div class="controls">
          <template v-if="streaming || opening">
            <button class="primary" @click="snap" :disabled="!canSnap"><LineIcon name="camera"/>{{opening?'打开中…':'拍下照片'}}</button>
            <button @click="clear">取消</button>
          </template>
          <button v-else-if="loading" @click="clear">取消识别</button>
          <template v-else>
            <button class="primary" @click="camera"><LineIcon name="camera"/>{{preview?'重新拍照':'打开相机'}}</button>
            <button @click="fileInput.click()"><LineIcon name="picture"/>选择照片</button>
          </template>
        </div>
      </div>
      <input hidden ref="fileInput" type="file" accept="image/jpeg,image/png,image/webp" @change="pick"/>
      <input hidden ref="nativeCamera" type="file" accept="image/*" capture="environment" @change="pick"/>
    </section>
    <template v-if="result">
      <Instruction v-if="leaflet" :result="result"/>
      <Recognize v-else :result="result" :elder="elder" :photo="photo" :image-url="preview"/>
    </template>
    <p v-else class="footnote">拍照前请遮挡姓名和证件信息。</p>
  </main>
</template>

<style scoped>
.mode-switch{display:flex;padding:5px;border-radius:16px;background:#e6eee8;gap:5px;margin-bottom:20px}
.mode-switch button,.controls button{display:flex;align-items:center;justify-content:center;gap:10px;font-weight:650;line-height:1.35;border-radius:12px;font-size:var(--fs-body);min-height:56px}
.mode-switch button{flex:1;background:none;border:none;color:var(--text-secondary)}
.mode-switch button[aria-pressed=true]{background:white;color:var(--primary);box-shadow:0 1px 4px #092b1a22}
.studio{padding:clamp(20px,4vw,40px);text-align:center}
.guide{display:flex;justify-content:center}
.graphic,.live{position:relative;display:grid;place-items:center}
.graphic{width:min(100%,325px);height:clamp(135px,25vh,215px);background:#f1f6f0;border-radius:18px}
.graphic svg{width:86%;height:90%;position:absolute}
.frame{position:absolute;inset:0;--corner:linear-gradient(var(--primary) 0 0);background:var(--corner) top left,var(--corner) top left,var(--corner) top right,var(--corner) top right,var(--corner) bottom left,var(--corner) bottom left,var(--corner) bottom right,var(--corner) bottom right;background-size:28px 4px,4px 28px;background-repeat:no-repeat;border-radius:13px;pointer-events:none}
.live{background:#162b24;border-radius:16px;overflow:hidden}
.live .frame{inset:6%;--corner:linear-gradient(white 0 0)}
.live video,.preview{display:block;max-width:100%;max-height:38dvh;border-radius:14px;margin:auto}
.compact{display:flex;align-items:center;gap:24px;text-align:left;padding:18px 24px}
.compact img{max-height:140px;max-width:32%;margin:0}
.directions h2{margin:24px 0 4px;font-size:var(--fs-h1);color:var(--ink)}
.directions p{margin:8px 0}
.directions p:not([role]){color:var(--text-secondary)}
.controls{display:flex;justify-content:center;gap:16px;margin-top:28px;flex-wrap:wrap}
.compact .controls{margin-top:10px;justify-content:flex-start}
.controls button{padding:0 25px;background:white;border:1px solid var(--primary);color:var(--primary)}
.controls .primary{background:var(--primary);color:white}
.controls button:disabled{opacity:.55}
.controls button:hover:not(:disabled){color:white;background:var(--primary-strong)}
@media(max-width:600px){
  .studio{padding:20px 14px}
  .graphic{height:clamp(132px,22dvh,200px)}
  .compact{display:block;text-align:center}
  .compact img{max-width:100%;margin:auto}
  .mode-switch button,.controls button{font-size:var(--elder-font);gap:6px;padding:8px 4px}
  .controls{gap:8px}
  .controls button{flex:1;min-width:118px}
  .directions h2{font-size:var(--fs-h2)}
  .mode-switch button svg,.controls button svg{width:21px}
}
@media(max-width:370px){
  .controls button svg,.mode-switch button svg{display:none}
}
</style>
