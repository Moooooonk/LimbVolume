from copy import deepcopy
import math
import pytest
import trimesh
from shared.geometry import Mesh, parse_obj, validate_closed, volume_ml
from shared.validation import ROOT, compare_records
import json

def box(): return parse_obj((ROOT/'examples/synthetic-box/box-a.obj').read_text())

def test_volume_matches_trimesh():
    mesh=box()
    reference=trimesh.Trimesh(vertices=mesh.vertices,faces=mesh.faces,process=False)
    assert reference.is_watertight
    assert math.isclose(volume_ml(mesh),reference.volume/1000,abs_tol=1e-10)

def test_translation_stability():
    mesh=box()
    mesh.vertices=[tuple(p[i]+10_000 for i in range(3)) for p in mesh.vertices]
    validate_closed(mesh)
    assert volume_ml(mesh)==1000

def test_inward_faces_rejected():
    mesh=box(); mesh.faces=[(a,c,b) for a,b,c in mesh.faces]
    with pytest.raises(ValueError): validate_closed(mesh)

def test_disconnected_surfaces_rejected():
    mesh=box(); n=len(mesh.vertices)
    mesh.vertices += [tuple(v+200 for v in p) for p in list(mesh.vertices)]
    mesh.faces += [tuple(i+n for i in f) for f in list(mesh.faces)]
    with pytest.raises(ValueError,match='연결'): validate_closed(mesh)

@pytest.mark.parametrize('tail',['v NaN 0 0','f -1 2 3','f 1 2 3 4','f 9999 1 2','f 1 1 2'])
def test_invalid_obj(tail):
    text=(ROOT/'examples/synthetic-box/box-a.obj').read_text()
    with pytest.raises(ValueError): parse_obj(text+'\n'+tail)

def test_zero_baseline():
    meta=json.loads((ROOT/'examples/synthetic-box/box-a.json').read_text())
    meta['volume']['value']=0
    with pytest.raises(ValueError): compare_records(meta,deepcopy(meta))
