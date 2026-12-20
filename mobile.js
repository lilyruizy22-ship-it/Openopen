const $=id=>document.getElementById(id), message=t=>$('message').textContent=t
let signedIn=false,resumed=false,file,busy=false,url,blockedUntil=0,active=null
$('connection').textContent='CHECKING SESSION'
$('connection').style.color='#c7f36b'
document.querySelector('.sub').textContent='Choose a still and describe what moves. Your private Wan 2.2 Space renders the MP4 here.'
document.querySelector('.consent label').textContent="I’m 18+ and own the rights. Any characters are fictional, consenting adults. No real people, minors or explicit imagery. I agree to send this image and prompt to my private Hugging Face Space through Render."
document.querySelector('footer span').textContent='Wan 2.2 TI2V 5B Turbo · Hugging Face ZeroGPU'
$('message').setAttribute('role','status')
$('drop').insertAdjacentHTML('afterend','<button type="button" id="example" class="small">Try a sunset image</button>')
document.querySelector('.consent').insertAdjacentHTML('beforebegin','<div class="options"><label>Duration<select id="duration"><option value="1">1 second · short</option><option value="2" selected>2 seconds</option><option value="3">3 seconds</option><option value="4">4 seconds</option><option value="5">5 seconds</option></select></label><label>Resolution<select id="quality"><option>Draft</option><option selected>Standard</option><option>HD</option></select></label></div><p class="hint">Sensual, non-explicit fiction only. Shared GPU time is limited. If today’s quota runs out, try again after reset. Save results promptly. Files expire after 30 minutes or a restart.</p>')
$('result').insertAdjacentHTML('afterend','<section class="panel"><h2>Recent jobs</h2><div id="recent"></div><button id="clear" class="small">Clear history on this device</button></section>')
$('prompt').maxLength=1500
document.querySelector('.eyebrow').textContent='PRIVATE STUDIO · WAN 2.2 5B TURBO'
document.querySelector('.hero').insertAdjacentHTML('beforebegin','<section id="privateStudio"><strong id="access">Checking your session…</strong><p id="explain">Use your own free GPU quota. Your image, prompt and video stay in this workflow on Render and Hugging Face.</p><a id="login" href="/auth/login" hidden>Sign in with Hugging Face ↗</a><button id="test" class="small" hidden>Test GPU with a sunset · 2s</button><button class="small" id="logout" hidden>Sign out</button></section>')
const errors={expired:'Sign-in expired. Open this page in Chrome and retry.',denied:'Access was not granted.',owner:'Use the Hugging Face account that owns this OpenFrame Space.',exchange:'Could not finish sign-in. Please reconnect.',profile:'Could not verify your Hugging Face account.',busy:'Too many sign-in attempts. Wait a few minutes.'}
const issue=errors[new URLSearchParams(location.search).get('login')]
if(location.search||location.hash)history.replaceState(null,'','/')
function session(ok){
  signedIn=ok
  $('login').hidden=ok
  $('test').hidden=$('logout').hidden=!ok
  $('access').textContent=ok?'Signed in · Private studio':'Connect your private GPU'
  $('explain').textContent=ok?'One-hour sign-in. Keep this page open during generation. The test uses free GPU time.':(issue?issue+' ':'')+'Sign in before choosing an image. Hugging Face requests profile and private repository read access. OpenFrame uses it only for your Space.'
  $('image').disabled=$('example').disabled=!ok
  $('drop').style.pointerEvents=ok?'auto':'none'
  $('logout').disabled=busy
  refresh()
}
$('logout').onclick=async()=>{await fetch('/auth/logout',{method:'POST',body:''});location.replace('/')}
let historyList=[]
try{historyList=JSON.parse(localStorage.getItem('recent')||'[]').filter(v=>/^[a-f0-9]{48}$/.test(v.id)&&Date.now()<(v.expires||v.time+1800000))}catch{}
function historyView(){
  $('recent').textContent=historyList.length?'':'Jobs will appear here as soon as you submit them.'
  historyList.forEach(v=>{
    let b=document.createElement('button')
    b.className='small'
    b.textContent=new Date(v.time).toLocaleTimeString()+' · '+v.seconds+'s · '+(v.state||'Play video')
    b.onclick=()=>inspect(v,true)
    $('recent').append(b)
  })
  try{localStorage.setItem('recent',JSON.stringify(historyList))}catch{}
}
$('clear').onclick=()=>{historyList=[];historyView()}
$('recent').textContent='Sign in to view your jobs.'
function show(id){
  $('video').src='/api/result/'+id
  $('download').href='/api/result/'+id+'?download=true'
  $('result').hidden=false
  $('jobstate').textContent='MP4'
  $('result').scrollIntoView({behavior:'smooth'})
}
$('video').onerror=()=>message('Video unavailable or expired. Try a new generation.')
function refresh(){
  $('test').disabled=busy||Date.now()<blockedUntil
  $('logout').disabled=busy
  $('generate').disabled=!signedIn||Date.now()<blockedUntil||busy||!file||!$('consent').checked||!$('prompt').value.trim()
  $('generate').textContent=busy?'Generating…':'Generate video'
  $('count').textContent=$('prompt').value.length+' / 1500'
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
  if(r.status===401){session(false);$('privateStudio').scrollIntoView();throw Object.assign(Error('Reconnect your account to resume.'),{status:401})}
  const data=await r.json().catch(()=>({detail:'Server unavailable. Please retry.'}))
  if(!r.ok||data.detail)throw Object.assign(Error(typeof data.detail==='string'?data.detail:'Check your image and prompt.'),{status:r.status})
  return data
}

$('connection').insertAdjacentHTML('afterend','<p id="quota" role="status" hidden></p>')
function countdown(){
  const seconds=Math.ceil((blockedUntil-Date.now())/1000)
  $('quota').hidden=seconds<=0
  $('quota').textContent='Shared GPU quota exhausted. New requests paused for '+(seconds>60?Math.ceil(seconds/60)+' min':seconds+' s')+'. Availability after that depends on Hugging Face.'
  $('connection').textContent=seconds>0?'GPU PAUSED':(signedIn?'PRIVATE · WAN 2.2':'SIGN IN')
  refresh()
}
async function health(){
  try{
    const h=await api('health')
    session(h.signed_in)
    if(signedIn&&!resumed){
      resumed=true;historyView()
      const pending=historyList.find(v=>v.pending&&!v.reason)
      if(pending)inspect(pending)
      else if(historyList[0]?.reason)message(historyList[0].reason)
    }
    blockedUntil=Date.now()+1000*(h.cooldown||0)
    countdown()
  }catch{session(false);$('connection').textContent='OFFLINE'}
}
setInterval(()=>{if(blockedUntil){countdown();if(Date.now()>=blockedUntil)blockedUntil=0}},1000)
health()
document.addEventListener('visibilitychange',()=>{if(!document.hidden)health()})
function failure(v,reason){
  v.state=reason.includes('quota')?'Quota exhausted':'Failed'
  v.reason=reason
  message(reason)
  historyView()
  health()
}
async function inspect(v,manual=false){
  if(v.reason){message(v.reason);$('message').scrollIntoView({block:'center'});return}
  if(active===v)return
  const track=v.pending
  if(track){
    if(active)return
    active=v;busy=true;refresh();message('Checking saved job…')
  }
  try{
    let retries=0
    while(true){
      let d
      try{d=await api('jobs/'+v.id);retries=0}
      catch(e){
        if(e.status===401){resumed=false;message(e.message);return}
        if(e.status===404){failure(v,'Job expired or the server restarted. No video is available.');return}
        if(!track||++retries>5){
          v.state='Tap to reconnect'
          message('Connection lost. Tap your job under Recent jobs to check again.')
          historyView();return
        }
        message('Connection interrupted. Reconnecting without submitting another job…')
        await new Promise(resolve=>setTimeout(resolve,4000));continue
      }
      if(d.remaining!=null)v.expires=Date.now()+1000*d.remaining
      if(d.status==='failed'){v.pending=false;failure(v,d.error);return}
      if(d.status==='completed'){
        v.pending=false;v.state='Play video'
        historyView();show(v.id)
        $('jobstate').textContent='MP4 · '+Math.ceil((d.remaining||1)/60)+' min left'
        message('Video ready. Download it now to keep it on your phone.')
        return
      }
      v.state=d.status;historyView()
      message(d.status+'…')
      await new Promise(resolve=>setTimeout(resolve,3500))
    }
  }finally{
    if(track){active=null;busy=false;refresh()}
    if(manual&&v.reason)$('message').scrollIntoView({block:'center'})
  }
}
$('generate').onclick=()=>submitJob(false)
$('test').onclick=()=>submitJob(true)
async function submitJob(test){
  if(!signedIn||busy||Date.now()<blockedUntil)return
  busy=true;refresh();message(test?'Submitting the sunset test…':'Uploading image…')
  $('result').hidden=true;$('video').pause()
  $('message').scrollIntoView({block:'center'})
  const fd=new FormData(),seconds=test?2:$('duration').value
  if(!test)Object.entries({image:file,prompt:$('prompt').value,seconds,quality:$('quality').value,consent:$('consent').checked}).forEach(([k,v])=>fd.append(k,v))
  try{
    const {id}=await api(test?'test':'generate',{method:'POST',body:fd})
    const v={id,seconds,time:Date.now(),pending:true,state:'Queued',expires:Date.now()+2400000}
    historyList.unshift(v);historyView()
    await inspect(v)
  }catch(e){message(e.message);health()}finally{busy=false;refresh()}
}
refresh()
