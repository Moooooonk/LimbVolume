"""Record directories, committed atomically after validating both files."""
from pathlib import Path
from threading import Lock
import json
import os
import tempfile
import shutil
from shared.validation import IDENTIFIER

class RecordStore:
    def __init__(self,folder:Path):
        self.folder = folder.resolve()
        self.folder.mkdir(parents=True,exist_ok=True)
        self.lock = Lock()

    def path(self,identifier):
        if not IDENTIFIER.fullmatch(identifier): raise KeyError(identifier)
        path = self.folder/identifier
        if path.parent.resolve() != self.folder: raise KeyError(identifier)
        return path

    def save(self,metadata:dict,mesh:bytes):
        path = self.path(metadata['measurement_id'])
        with self.lock:
            if path.exists(): raise FileExistsError('같은 ID의 기록이 이미 있습니다.')
            temp = Path(tempfile.mkdtemp(prefix='.upload-',dir=self.folder))
            try:
                (temp/'metadata.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2),encoding='utf-8')
                (temp/metadata['mesh']['file']).write_bytes(mesh)
                os.rename(temp,path)
            finally:
                if temp.exists(): shutil.rmtree(temp)
        return metadata

    def get(self,identifier):
        path = self.path(identifier)/'metadata.json'
        if not path.is_file(): raise KeyError(identifier)
        return json.loads(path.read_text(encoding='utf-8'))

    def list(self):
        records = []
        for path in self.folder.iterdir():
            if path.is_dir() and IDENTIFIER.fullmatch(path.name) and (path/'metadata.json').is_file():
                records.append(self.get(path.name))
        return sorted(records,key=lambda row:row['recorded_at'],reverse=True)
