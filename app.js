// For split hosting, replace "" with your HTTPS backend origin, e.g. https://api.example.com
const API_BASE = "";
const $ = id => document.getElementById(id);
let selectedFile = null, activeJob = null;
async function checkEngine(){try{const r=await fetch(API_BASE+"/api/health");const d=await r.json();$("connection").textContent=d.inference_configured?"ENGINE CONNECTED":"ENGINE NOT CONFIGURED";$("connection").style.color=d.inference_configured?"#c7f36b":"#f2bd75";updateButton()}catch{$("connection").textContent="BACKEND OFFLINE";updateButton()}}
function updateButton(){const ready=selectedFile&&$("prompt").value.trim()&&$("consent").checked;$("generate").disabled=!ready}
$("image").addEventListener("change",e=>setFile(e.target.files[0]));
function setFile(file){if(!file)return;if(!["image/png","image/jpeg","image/webp"].includes(file.type)){ $("message").textContent="Please choose a PNG, JPG, or WEBP image.";return;}selectedFile=file;const img=$("preview");img.src=URL.createObjectURL(file);img.hidden=false;$("uploadContent").hidden=true;updateButton()}
$("drop").addEventListener("dragover",e=>{e.preventDefault();$("drop").style.borderColor="#c7f36b"});
$("drop").addEventListener("dragleave",()=> $("drop").style.borderColor="");
$("drop").addEventListener("drop",e=>{e.preventDefault();$("drop").style.borderColor="";setFile(e.dataTransfer.files[0])});
$("prompt").addEventListener("input",()=>{$("count").textContent=$("prompt").value.length+" / 2000";updateButton()});
$("consent").addEventListener("change",updateButton);
$("generate").addEventListener("click",async()=>{if(!selectedFile)return;const btn=$("generate");btn.disabled=true;btn.textContent="Submitting…";$("message").textContent="Sending your image to the configured inference engine…";$("result").hidden=true;try{const fd=new FormData();fd.append("image",selectedFile);fd.append("prompt",$("prompt").value);const r=await fetch(API_BASE+"/api/generate",{method:"POST",body:fd});const d=await r.json();if(!r.ok)throw Error(d.detail||"Could not submit job.");activeJob=d.id;$("result").hidden=false;poll(activeJob)}catch(e){$("message").textContent=e.message;btn.textContent="Try again";updateButton()}});
async function poll(id){$("jobstate").textContent="Queued";const tick=async()=>{try{const r=await fetch(API_BASE+"/api/jobs/"+id);const d=await r.json();$("jobstate").textContent=d.status;if(d.status==="completed"){$("video").src=API_BASE+d.result_url;$("download").href=API_BASE+d.result_url;$("message").textContent="Your video is ready."; $("generate").textContent="Generate another video ↗";updateButton();return}if(d.status==="failed")throw Error(d.error||"Generation failed.");setTimeout(tick,2500)}catch(e){$("jobstate").textContent="Error";$("message").textContent=e.message;$("generate").textContent="Try again";updateButton()}};tick()}
checkEngine();