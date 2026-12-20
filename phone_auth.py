"""Short-lived, server-side sessions. Credentials never go to JavaScript."""
import base64
import hashlib
import secrets
import time
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse, JSONResponse

router = APIRouter()
ROOT = 'https://openframe-lily-studio.onrender.com'
HF = 'https://huggingface.co'
CALLBACK = ROOT+'/auth/callback'
CLIENT = '20178e9b-f92d-460e-a728-9457ed06dcc6'
OWNER = 'f7ae8cd99a9a56be0fc8dfe27eae5539b945042da2f8928e57cefa1998eba2be'
SID = '__Host-studio'
FLOW = '__Host-login'
sessions, flows = {}, {}

def expire():
    for table in (sessions, flows):
        for key, value in list(table.items()):
            if value['until'] <= time.time():
                table.pop(key, None)

def identity(req):
    expire()
    return sessions.get(req.cookies.get(SID))

def set_cookie(res, name, value, ttl):
    res.set_cookie(name, value, max_age=ttl, httponly=True, secure=True, samesite='lax', path='/')

@router.get('/auth/login')
async def login(req: Request):
    expire()
    if len(flows) >= 1024:
        return RedirectResponse('/?login=busy',303)
    state, verifier = secrets.token_urlsafe(32), secrets.token_urlsafe(64)
    ticket = secrets.token_urlsafe(32)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip('=')
    flows[ticket] = dict(state=state, verifier=verifier, until=time.time()+600)
    params = dict(response_type='code', client_id=CLIENT, redirect_uri=CALLBACK,
                  scope='openid profile read-repos', state=state,
                  code_challenge=challenge, code_challenge_method='S256')
    res = RedirectResponse(HF+'/oauth/authorize?'+urlencode(params),303)
    set_cookie(res, FLOW, ticket, 600)
    return res

@router.get('/auth/callback')
async def callback(req: Request, code: str='', state: str='', error: str=''):
    expire()
    entry = flows.pop(req.cookies.get(FLOW),None)
    if not entry or not secrets.compare_digest(state.encode(),entry['state'].encode()):
        return RedirectResponse('/?login=expired',303)
    if error or not code:
        return RedirectResponse('/?login=denied',303)
    stage = 'exchange'
    try:
        async with httpx.AsyncClient(timeout=20) as client:
            r = await client.post(HF+'/oauth/token', data=dict(grant_type='authorization_code',code=code,
                redirect_uri=CALLBACK,client_id=CLIENT,code_verifier=entry['verifier']))
            r.raise_for_status()
            grant = r.json()
            token = grant['access_token']
            ttl = min(3600,int(grant.get('expires_in',3600)))
            stage='profile'
            r = await client.get(HF+'/oauth/userinfo',headers={'Authorization':'Bearer '+token})
            r.raise_for_status()
            name = r.json()['preferred_username']
            if hashlib.sha256(name.lower().encode()).hexdigest()!=OWNER:
                return RedirectResponse('/?login=owner',303)
    except Exception:
        return RedirectResponse('/?login='+stage,303)
    sid = secrets.token_urlsafe(32)
    sessions.pop(req.cookies.get(SID),None)
    sessions[sid] = dict(name=name,token=token,until=time.time()+ttl)
    res=RedirectResponse('/',303)
    set_cookie(res,FLOW,'',0)
    set_cookie(res,SID,sid,ttl)
    return res

@router.post('/auth/logout')
async def logout(req: Request):
    sessions.pop(req.cookies.get(SID),None)
    res=JSONResponse({'ok':True})
    set_cookie(res,SID,'',0)
    return res
