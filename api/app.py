"""Same-origin static viewer and local file-backed FastAPI service."""
from pathlib import Path
import csv
import io
import json
import os
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from shared.validation import ROOT, compare_records, validate_pair
from .storage import RecordStore

MAX_JSON = 256*1024
MAX_OBJ = 8*1024*1024
MAX_BODY = MAX_JSON+MAX_OBJ+256*1024

class BodyLimit:
    def __init__(self,app): self.app=app
    async def __call__(self,scope,receive,send):
        if scope['type'] != 'http':
            return await self.app(scope,receive,send)
        headers=dict(scope.get('headers',[]))
        try:
            too_large=int(headers.get(b'content-length',b'0'))>MAX_BODY
        except ValueError:
            response=JSONResponse({'detail':'Content-Length를 확인하세요.'},status_code=400)
            return await response(scope,receive,send)
        if too_large:
            response=JSONResponse({'detail':'업로드 크기 제한을 초과했습니다.'},status_code=413)
            return await response(scope,receive,send)
        total=0
        async def bounded():
            nonlocal total
            message=await receive()
            if message['type']=='http.request':
                total+=len(message.get('body',b''))
                if total>MAX_BODY: raise HTTPException(413,'업로드 크기 제한을 초과했습니다.')
            return message
        await self.app(scope,bounded,send)

def create_app(storage_dir=None):
    app=FastAPI(title='LimbVolume local demo',version='1.0.0')
    app.add_middleware(BodyLimit)
    store=RecordStore(Path(storage_dir or os.environ.get('LIMBVOLUME_STORAGE',ROOT/'uploads')))
    app.state.store=store

    def get_record(identifier):
        try: return store.get(identifier)
        except (KeyError,ValueError): raise HTTPException(404,'기록을 찾을 수 없습니다.')

    @app.get('/api/health')
    def health(): return {'status':'ok'}

    @app.get('/api/records')
    def records(): return store.list()

    @app.post('/api/records',status_code=201)
    async def upload(metadata:UploadFile=File(...),mesh:UploadFile=File(...)):
        try:
            raw_json=await metadata.read(MAX_JSON+1)
            raw_mesh=await mesh.read(MAX_OBJ+1)
            if len(raw_json)>MAX_JSON or len(raw_mesh)>MAX_OBJ:
                raise HTTPException(413,'JSON은 256 KiB, OBJ는 8 MiB까지 올릴 수 있습니다.')
            value=json.loads(raw_json.decode('utf-8-sig'))
            text=raw_mesh.decode('utf-8-sig')
            validate_pair(value,text,mesh.filename or '')
            return store.save(value,raw_mesh)
        except FileExistsError as error: raise HTTPException(409,str(error))
        except (ValueError,UnicodeError,RecursionError) as error: raise HTTPException(422,str(error))
        finally:
            await metadata.close()
            await mesh.close()

    @app.get('/api/records/{identifier}')
    def record(identifier:str): return get_record(identifier)

    @app.get('/api/records/{identifier}/mesh')
    def mesh(identifier:str):
        metadata=get_record(identifier)
        return FileResponse(store.path(identifier)/metadata['mesh']['file'],media_type='text/plain',filename=metadata['mesh']['file'])

    def comparison(baseline,current):
        try: return compare_records(get_record(baseline),get_record(current))
        except ValueError as error: raise HTTPException(422,str(error))

    @app.get('/api/compare')
    def compare(baseline:str,current:str): return comparison(baseline,current)

    @app.get('/api/compare.csv')
    def compare_csv(baseline:str,current:str):
        result=comparison(baseline,current)
        output=io.StringIO(newline='')
        writer=csv.DictWriter(output,fieldnames=list(result))
        writer.writeheader()
        safe={key:("'"+value if isinstance(value,str) and value.lstrip().startswith(('=','+','-','@')) else value) for key,value in result.items()}
        writer.writerow(safe)
        return Response(content=('\ufeff'+output.getvalue()).encode('utf-8'),media_type='text/csv; charset=utf-8',headers={'Content-Disposition':'attachment; filename="limbvolume-comparison.csv"'})

    app.mount('/examples',StaticFiles(directory=ROOT/'examples'),name='examples')
    dist=ROOT/'web/dist'
    if dist.is_dir():
        app.mount('/',StaticFiles(directory=dist,html=True),name='web')
    else:
        @app.get('/')
        def build_hint(): return JSONResponse({'detail':'web 폴더에서 npm ci 및 npm run build를 실행하세요.'},status_code=503)
    return app

app=create_app()
