"""Schema and cross-file checks for metadata/mesh pairs."""
from functools import lru_cache
from datetime import datetime, timedelta
from pathlib import Path
import json
import math
import re
from jsonschema import Draft202012Validator, FormatChecker
from .geometry import parse_obj, volume_ml

ROOT = Path(__file__).resolve().parents[1]
IDENTIFIER = re.compile(r'^[a-zA-Z0-9_-]{1,100}$')

@lru_cache(maxsize=1)
def schema_validator():
    schema = json.loads((ROOT/'schemas/measurement.schema.json').read_text(encoding='utf-8'))
    return Draft202012Validator(schema,format_checker=FormatChecker())

def finite_values(value):
    if isinstance(value,float) and not math.isfinite(value):
        raise ValueError('유한한 숫자만 사용할 수 있습니다.')
    if isinstance(value,dict):
        for child in value.values(): finite_values(child)
    elif isinstance(value,list):
        for child in value: finite_values(child)

def validate_pair(metadata:dict, obj_text:str, filename:str):
    finite_values(metadata)
    errors = sorted(schema_validator().iter_errors(metadata),key=lambda e:str(e.path))
    if errors:
        error = errors[0]
        raise ValueError(f"측정 JSON {'.'.join(map(str,error.path))}: {error.message}")
    if not IDENTIFIER.fullmatch(metadata['measurement_id']) or not IDENTIFIER.fullmatch(metadata['object_id']):
        raise ValueError('ID는 영문·숫자·밑줄·하이픈 1~100자로 입력하세요.')
    try:
        timestamp=datetime.fromisoformat(metadata['recorded_at'].replace('Z','+00:00'))
        if 'T' not in metadata['recorded_at'] or timestamp.tzinfo is None or timestamp.utcoffset()!=timedelta(0):
            raise ValueError()
    except ValueError:
        raise ValueError('recorded_at은 UTC ISO 8601 날짜·시간이어야 합니다.')
    if filename != metadata['mesh']['file']:
        raise ValueError('JSON의 mesh.file과 선택한 OBJ 파일명이 다릅니다.')
    roi = metadata['roi']
    if roi['upper_mm'] <= roi['lower_mm'] or roi['upper_mm']-roi['lower_mm'] > 10_000:
        raise ValueError('측정 구간의 상한·하한을 확인하세요.')
    mesh = parse_obj(obj_text)
    lo,hi = min(p[1] for p in mesh.vertices),max(p[1] for p in mesh.vertices)
    if abs(lo-roi['lower_mm']) > 0.01 or abs(hi-roi['upper_mm']) > 0.01:
        raise ValueError('메쉬의 Y축 경계와 JSON의 ROI가 다릅니다.')
    computed = volume_ml(mesh)
    if 'shape' in metadata:
        dimensions=[max(p[i] for p in mesh.vertices)-min(p[i] for p in mesh.vertices) for i in range(3)]
        if any(not math.isclose(actual,declared,abs_tol=0.01,rel_tol=1e-6) for actual,declared in zip(dimensions,metadata['shape']['dimensions_mm'])):
            raise ValueError('직육면체의 크기 정보와 메쉬 좌표가 다릅니다.')
    if not math.isclose(computed,metadata['volume']['value'],rel_tol=1e-4,abs_tol=0.002):
        raise ValueError('JSON의 체적과 메쉬에서 계산한 체적이 다릅니다.')
    return mesh

def compare_records(baseline:dict,current:dict):
    for field in ['object_id','body_site','side','roi','coordinate_system']:
        if baseline[field] != current[field]:
            raise ValueError(f'같은 측정 조건의 기록을 선택하세요: {field}')
    if baseline['mesh']['unit'] != current['mesh']['unit'] or baseline['volume']['unit'] != current['volume']['unit']:
        raise ValueError('기록 단위가 다릅니다.')
    before,after = baseline['volume']['value'],current['volume']['value']
    if not math.isfinite(before) or not math.isfinite(after) or before <= 0 or after <= 0:
        raise ValueError('양의 체적값이 필요합니다.')
    return {'baseline_id':baseline['measurement_id'],'current_id':current['measurement_id'],
            'baseline_ml':before,'current_ml':after,'delta_ml':after-before,'percent_change':(after-before)/before*100}
