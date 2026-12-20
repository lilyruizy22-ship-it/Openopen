const $=id=>document.getElementById(id), message=t=>$('message').textContent=t
let file,busy=false,url
$('connection').textContent='WAN 2.2 · FREE QUEUE'
$('connection').style.color='#c7f36b'
document.querySelector('.sub').textContent='Choose a still and describe what moves. Wan 2.2 renders a short MP4 using a shared GPU.'
document.querySelector('.consent label').textContent="I’m 18+ and own the rights. Any characters are fictional, consenting adults. No real people, minors or explicit imagery. I agree to send this image and prompt to a public Hugging Face Space. No private material."
document.querySelector('footer span').textContent='Wan 2.2 I2V · Hugging Face ZeroGPU'
$('message').setAttribute('role','status')
$('drop').insertAdjacentHTML('afterend','<button type="button" id="example" class="small">Try a sunset image</button>')
document.querySelector('.consent').insertAdjacentHTML('beforebegin','<div class="options"><label>Duration<select id="duration"><option value="2">2 seconds</option><option value="3">3 seconds</option><option value="4">4 seconds</option></select></label><label>Sampling<select id="steps"><option value="4">4 steps</option><option value="6">6 steps</option></select></label></div><p class="hint">Sensual, non-explicit fiction only. Shared GPU time is limited. If today’s quota runs out, try again after reset. Save results promptly. Files expire after 30 minutes or a restart.</p>')
$('result').insertAdjacentHTML('afterend','<section class="panel"><h2>Recent videos</h2><div id="recent"></div><button id="clear" class="small">Clear history on this device</button></section>')
let historyList=[]
try{historyList=JSON.parse(localStorage.getItem('recent')||'[]').filter(v=>Date.now()-v.time<1800000)}catch{}
function historyView(){
  $('recent').textContent=historyList.length?'':'No recent videos on this device.'
  historyList.forEach(v=>{
    let b=document.createElement('button')
    b.className='small'
    b.textContent=new Date(v.time).toLocaleTimeString()+' · '+v.seconds+'s MP4'
    b.onclick=()=>show(v.id)
    $('recent').append(b)
  })
  try{localStorage.setItem('recent',JSON.stringify(historyList))}catch{}
}
$('clear').onclick=()=>{historyList=[];historyView()}
historyView()
function show(id){
  $('video').src='/api/result/'+id
  $('download').href='/api/result/'+id+'?download=true'
  $('result').hidden=false
  $('jobstate').textContent='MP4'
  $('result').scrollIntoView({behavior:'smooth'})
}
$('video').onerror=()=>message('Video unavailable or expired. Try a new generation.')
function refresh(){
  $('generate').disabled=busy||!file||!$('consent').checked||!$('prompt').value.trim()
  $('generate').textContent=busy?'Generating…':'Generate video'
  $('count').textContent=$('prompt').value.length+' / 2000'
}
function choose(f){
  if(!f)return
  file=null;$('consent').checked=false
  if(url)URL.revokeObjectURL(url)
  $('preview').hidden=true;$('uploadContent').hidden=false
  if(!['image/jpeg','image/png','image/webp'].includes(f.type)||f.size>20971520){message('Choose a JPG, WebP or PNG under 20 MB.');refresh();return}
  file=f
  $('preview').src=url=URL.createObjectURL(f)
  $('preview').hidden=false;$('uploadContent').hidden=true
  message('Check the prompt and consent box to continue.');refresh()
}
$('image').onchange=e=>choose(e.target.files[0])
$('drop').ondragover=e=>e.preventDefault()
$('drop').ondrop=e=>{e.preventDefault();choose(e.dataTransfer.files[0])}
$('example').onclick=async()=>{
  try{choose(new File([await (await fetch('/sunset.png')).blob()],'sunset.png',{type:'image/png'}))
  $('prompt').value='Small ripples move across the lake, shimmering in the sunset. The camera stays still.';refresh()}catch{message('Unable to load image. Check your connection.')}
}
$('prompt').oninput=$('consent').onchange=refresh
async function api(path,options){
  const r=await fetch('/api/'+path,options)
  const data=await r.json().catch(()=>({detail:'Server unavailable. Please retry.'}))
  if(!r.ok||data.detail)throw Error(typeof data.detail==='string'?data.detail:'Check your image and prompt.')
  return data
}
$('generate').onclick=async()=>{
  if(busy)return
  busy=true;refresh();message('Uploading image…')
  const fd=new FormData(),seconds=$('duration').value
  Object.entries({image:file,prompt:$('prompt').value,seconds,steps:$('steps').value,consent:$('consent').checked}).forEach(([k,v])=>fd.append(k,v))
  try{
    const {id}=await api('generate',{method:'POST',body:fd})
    while(true){
      const d=await api('jobs/'+id)
      if(d.status==='failed')throw Error(d.error)
      if(d.status==='completed'){
        historyList.unshift({id,seconds,time:Date.now()});historyView();show(id);message('Video ready. Download it before it expires.');break
      }
      message(d.status+'…');await new Promise(resolve=>setTimeout(resolve,3000))
    }
  }catch(e){message(e.message)}finally{busy=false;refresh()}
}
refresh()
