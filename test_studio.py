from fastapi.testclient import TestClient
from studio import app
from pathlib import Path

client=TestClient(app)

def test_page():
    assert client.get('/').status_code==200
    assert 'generate_video' not in client.get('/app.js').text
    assert 'api' in client.get('/app.js').text

def test_reject():
    for prompt,consent in [('face swap',True),('still lake',False),('teen',True)]:
        assert client.post('/api/generate',files={'image':('sample.png',Path('static/sunset.png').read_bytes())},data={'prompt':prompt,'consent':consent}).status_code==400
    assert client.post('/api/generate',files={'image':('sample.png',b'bad')},data={'prompt':'lake','consent':True}).status_code==400
    assert client.get('/api/result/unknown').status_code==404

def test_quota(monkeypatch):
    import studio,time
    monkeypatch.setattr(studio,'quota_until',time.time()+60)
    assert 0<client.get('/api/health').json()['cooldown']<=60
    response=client.post('/api/generate',files={'image':('lake.png',Path('static/sunset.png').read_bytes())},data={'prompt':'waves','consent':True,'seconds':1})
    assert response.status_code==429 and 'No video' in response.json()['detail']

def test_job_state(monkeypatch):
    import studio,time
    monkeypatch.setitem(studio.jobs,'test',dict(status='failed',error='No video',expires=time.time()+1800,path=Path('/private')))
    data=client.get('/api/jobs/test').json()
    assert data['status']=='failed' and 'path' not in data and 0<data['remaining']<=1800
