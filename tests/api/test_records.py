from copy import deepcopy
from pathlib import Path
import json
import pytest
from fastapi.testclient import TestClient
from api.app import create_app, MAX_JSON, MAX_BODY
from shared.validation import ROOT

@pytest.fixture
def client(tmp_path):
    with TestClient(create_app(tmp_path/'records')) as value:
        yield value

def pair(name='box-a'):
    folder=ROOT/'examples/synthetic-box'
    return json.loads((folder/f'{name}.json').read_text()),(folder/f'{name}.obj').read_bytes()

def upload(client,value=None,mesh=None,filename=None,name='box-a'):
    default,default_mesh=pair(name)
    value=default if value is None else value
    mesh=default_mesh if mesh is None else mesh
    return client.post('/api/records',files={'metadata':('metadata.json',json.dumps(value).encode(),'application/json'),
                                           'mesh':(filename or value['mesh']['file'],mesh,'text/plain')})

def test_health(client): assert client.get('/api/health').json()=={'status':'ok'}

def test_upload_read_mesh_and_compare_csv(client):
    assert upload(client).status_code==201
    assert upload(client,name='box-b').status_code==201
    assert len(client.get('/api/records').json())==2
    assert client.get('/api/records/synthetic-box-a').json()['volume']['value']==1000
    assert client.get('/api/records/synthetic-box-a/mesh').content==pair()[1]
    result=client.get('/api/compare',params={'baseline':'synthetic-box-a','current':'synthetic-box-b'})
    assert result.status_code==200
    assert result.json()['delta_ml']==100
    assert result.json()['percent_change']==10
    csv=client.get('/api/compare.csv',params={'baseline':'synthetic-box-a','current':'synthetic-box-b'})
    assert csv.content.startswith(b'\xef\xbb\xbf')
    assert 'baseline_id,current_id' in csv.text
    assert 'synthetic-box-a,synthetic-box-b' in csv.text

def test_duplicate_does_not_replace(client):
    assert upload(client).status_code==201
    assert upload(client).status_code==409
    assert len(client.get('/api/records').json())==1
