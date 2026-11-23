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

@pytest.mark.parametrize('change',[
    lambda v:v.update(schema_version='9.0'),
    lambda v:v.update(measurement_id='../escape'),
    lambda v:v['mesh'].update(file='../escape.obj'),
    lambda v:v['mesh'].update(unit='m'),
    lambda v:v['volume'].update(value=0),
    lambda v:v['volume'].update(value=1100),
    lambda v:v['volume'].update(value=float('nan')),
    lambda v:v['roi'].update(upper_mm=0),
    lambda v:v['roi'].update(upper_mm=101),
    lambda v:v.update(recorded_at='yesterday'),
    lambda v:v.update(extra='unknown'),
    lambda v:v['shape'].update(dimensions_mm=[1,2,3]),
])
def test_bad_metadata_rejected(client,change):
    value,mesh=pair(); change(value)
    assert upload(client,value,mesh).status_code==422
    assert client.get('/api/records').json()==[]

def test_wrong_pair_name(client): assert upload(client,filename='wrong.obj').status_code==422

def test_open_mesh(client):
    _,mesh=pair()
    lines=mesh.decode().splitlines()
    index=next(i for i,line in enumerate(lines) if line.startswith('f '))
    del lines[index]
    assert upload(client,mesh='\n'.join(lines).encode()).status_code==422

def test_bad_utf8(client): assert upload(client,mesh=b'\xff\xfe').status_code==422

def test_metadata_size_limit(client):
    result=client.post('/api/records',files={'metadata':('large.json',b' '* (MAX_JSON+1)), 'mesh':('box-a.obj',pair()[1])})
    assert result.status_code==413

def test_body_size_limit(client):
    response=client.post('/api/records',content=b'x'*(MAX_BODY+1),headers={'content-type':'application/octet-stream'})
    assert response.status_code==413

def test_multipart_body_size_limit(client):
    response=client.post('/api/records',files={'metadata':('large.json',b'x'*(MAX_BODY+1)), 'mesh':('box-a.obj',pair()[1])})
    assert response.status_code==413

def test_unknown_record(client): assert client.get('/api/records/missing').status_code==404

def test_compare_different_roi(client):
    assert upload(client).status_code==201
    value,mesh=pair('box-b'); value['roi']['id']='other'
    assert upload(client,value,mesh).status_code==201
    assert client.get('/api/compare?baseline=synthetic-box-a&current=synthetic-box-b').status_code==422

def test_restart_preserves_records(tmp_path):
    with TestClient(create_app(tmp_path)) as client:
        assert upload(client).status_code==201
    with TestClient(create_app(tmp_path)) as client:
        assert len(client.get('/api/records').json())==1
