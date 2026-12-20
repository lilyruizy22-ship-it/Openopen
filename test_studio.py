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
