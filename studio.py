import os, io, time, secrets, re, threading, tempfile, unicodedata, shutil, logging
from pathlib import Path
from fastapi import FastAPI, UploadFile, Form, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image, ImageOps, ImageDraw

app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
import phone_auth as auth
app.include_router(auth.router)
jobs={}
lock=threading.Lock()
last=0
quota_until=0
quota_error="Free GPU quota exhausted. No video was created. Try again after the provider resets its quota."
Image.MAX_IMAGE_PIXELS=18000000

@app.middleware("http")
async def headers(request:Request, call_next):
    if request.method=="POST" and request.headers.get('origin') not in (None,auth.ROOT):
        from fastapi.responses import JSONResponse
        return JSONResponse({'detail':'Open the original Render page to submit.'},403)
    if request.url.path.startswith(('/api/generate','/api/result/','/api/jobs/','/api/test')) and not auth.identity(request):
        from fastapi.responses import JSONResponse
        return JSONResponse({'detail':'Sign in to use your private studio.'},401,headers={'Cache-Control':'no-store'})
    if request.method=="POST" and (not request.headers.get("content-length","").isdigit() or int(request.headers["content-length"])>21*1024**2):
        from fastapi.responses import JSONResponse
        return JSONResponse({"detail":"Upload a file below 20 MB."},413)
    response=await call_next(request)
    response.headers.update({"Cache-Control":"no-store","X-Content-Type-Options":"nosniff","Referrer-Policy":"no-referrer","Content-Security-Policy":"default-src 'self'; img-src 'self' blob:; media-src 'self' blob:; frame-ancestors 'none'; base-uri 'none'"})
    return response

def render(job,frame,prompt,seconds,quality,account):
    global quota_until
    try:
        from gradio_client import Client,handle_file
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"frame.jpg"
            frame.save(path,quality=95)
            job['status']='Connecting to Wan 2.2'
            client=Client(account['name']+'/OpenFrame',token=account['token'],download_files=tmp,verbose=False)
            job['status']='Waiting for GPU or generation'
            task=client.submit(handle_file(str(path)),prompt,seconds,quality,True,api_name="/render_video")
            for _ in range(300):
                if task.done(): break
                status=task.status()
                if status.rank is not None: job['status']=f"Queue position {status.rank+1}"
                elif status.code.name=="PROCESSING": job['status']="Processing on Hugging Face"
                time.sleep(2)
            if not task.done():
                task.cancel()
                raise TimeoutError()
            result=task.result()[1]
            video=Path(result.get("path") or result.get("video") if isinstance(result,dict) else result).resolve()
            if not video.is_relative_to(Path(tmp).resolve()) or not 1024<video.stat().st_size<60000000: raise ValueError("Invalid video")
            with video.open('rb') as f:
                if f.read(8)[4:]!=b'ftyp': raise ValueError("No MP4")
            shutil.copyfile(video,job['path'])
            job['status']='completed'
    except Exception as exc:
        reason=str(exc).lower()
        message="The private Wan worker could not finish. Try later with a shorter clip."
        if "quota" in reason or "gpu time limit" in reason:
            message=quota_error
            wait=re.search(r"(?:retry|try again|reset)[^0-9]{0,30}(\d{1,2}):([0-5]\d):([0-5]\d)",reason)
            if wait:
                h,m,s=map(int,wait.groups())
                quota_until=time.time()+min(86400,3600*h+60*m+s)
            else:
                quota_until=time.time()+60
        elif "rate limit" in reason or "429" in reason: message="The free worker is handling too many requests. Wait and retry later."
        elif "sign in" in reason or "login" in reason or "authenticat" in reason: message="Sign out and reconnect your Hugging Face account."
        elif isinstance(exc,TimeoutError): message="The GPU queue took over 10 minutes. Try again later."
        elif "render_video" in reason: message="The private studio endpoint is still starting. Retry shortly."
        elif "space" in reason or "config" in reason: message="The Hugging Face Space is unavailable. Try again later."
        logging.warning("Wan failure %s %s",type(exc).__name__,message)
        job.update(status='failed',error=message)
    finally:
        job['expires']=time.time()+1800
        lock.release()

@app.get('/api/health')
def health(request:Request):
    account=auth.identity(request)
    return {'model':'Wan 2.2 TI2V 5B Turbo','signed_in':bool(account),'busy':lock.locked(),'cooldown':max(0,int(quota_until-time.time())) if account else 0}

@app.post('/api/generate')
async def generate(request:Request,image:UploadFile,prompt:str=Form(...),consent:bool=Form(False),seconds:int=Form(2),quality:str=Form('Standard')):
    global last
    prompt=unicodedata.normalize('NFKC',prompt).strip()
    if not consent or re.search(r'\b(child\w*|underage|teen\w*|minor[s]?|kid[s]?|schoolgirl|schoolboy|loli|shota|preteen|young|baby|toddler|rape\w*|forced|asleep|unconscious|drugged|non[ -]?consensual|deepfake\w*|face[ -]?swap|celebrity|real person|nude\w*|naked|nudity|porn\w*|undress\w*|sex|explicit|(?:[0-9]|1[0-7])[ -]?(?:yo|years? old))\b',prompt,re.I):
        raise HTTPException(400,"Use only authorized, non-explicit images and prompts. No real people, minors or coercion.")
    if not 1<=len(prompt)<=1500 or seconds not in (1,2,3,4,5) or quality not in ("Draft","Standard","HD"): raise HTTPException(400,"Check prompt, duration and resolution.")
    if quota_until>time.time(): raise HTTPException(429,quota_error)
    raw=await image.read(20971521)
    if len(raw)>20971520: raise HTTPException(413,"20 MB maximum.")
    try:
        with Image.open(io.BytesIO(raw),formats=['JPEG','PNG','WEBP']) as src:
            if src.width*src.height>18000000 or min(src.size)<64 or max(src.size)>3*min(src.size): raise ValueError()
            src.thumbnail((1280,1280))
            frame=ImageOps.exif_transpose(src).convert("RGB")
            frame.info.clear()
    except Exception: raise HTTPException(400,"Choose a valid JPG, WebP or PNG, 64 px minimum, up to 18 MP and 3:1 aspect ratio.")
    return enqueue(request,frame,prompt,seconds,quality)

@app.post('/api/test')
async def sunset_test(request: Request):
    # Fixed non-personal health test, no supplied media or text.
    with Image.open('static/sunset.png') as image:
        return enqueue(request,image.convert('RGB'),'Small waves ripple across the lake in sunset light. Still camera.',2,'Standard')

def enqueue(request,frame,prompt,seconds,quality):
    global last
    account=auth.identity(request)
    if not account: raise HTTPException(401,"Sign in again.")
    if quota_until>time.time(): raise HTTPException(429,quota_error)
    if time.time()-last<15 or not lock.acquire(False): raise HTTPException(429,"One free job at a time. Please retry in a minute.")
    last=time.time()
    key=secrets.token_hex(24)
    jobs[key]=job=dict(status='Queued',path=Path('/tmp')/(key+'.mp4'),expires=float('inf'))
    threading.Thread(target=render,args=(job,frame,prompt,seconds,quality,account),daemon=True).start()
    return {"id":key}

def clean():
    while True:
        time.sleep(60)
        auth.expire()
        for k,j in list(jobs.items()):
            if time.time()>j['expires']:
                j['path'].unlink(missing_ok=True)
                jobs.pop(k,None)
threading.Thread(target=clean,daemon=True).start()

@app.get('/api/jobs/{key}')
def status(key:str):
    if key not in jobs or jobs[key]['expires']<=time.time(): raise HTTPException(404,"Job expired or server restarted.")
    job=jobs[key]
    data={k:v for k,v in job.items() if k in ('status','error')}
    if job['expires']!=float('inf'):
        data['remaining']=max(0,int(job['expires']-time.time()))
    return data

@app.get('/api/result/{key}')
def video(key:str, download:bool=False):
    if status(key)['status']!='completed': raise HTTPException(409,"Video is not ready.")
    return FileResponse(jobs[key]['path'],media_type='video/mp4',filename='OpenFrame.mp4' if download else None)

def landscape():
    im=Image.new('RGB',(640,384))
    draw=ImageDraw.Draw(im)
    for i in range(384):
        draw.line((0,i,640,i),(55+i//2,42+i//3,112+i//5))
    draw.ellipse((260,108,380,228),fill='#ffdb99')
    draw.polygon([(0,140),(220,250),(450,220),(640,130),(640,384),(0,384)],fill='#302852')
    draw.rectangle((0,254,640,384),fill='#50507a')
    for i in range(40):
        x=300+(i*17%50)-i
        draw.line((x,256+3*i,x+i*2+10,256+3*i),fill='#f5b5a1')
    im.save('static/sunset.png')
landscape()
app.mount('/',StaticFiles(directory='static',html=True))
