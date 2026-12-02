# API

담당: 박현준

FastAPI로 측정 JSON과 OBJ를 검증·저장하고 웹 화면에 제공합니다. 저장소 루트에서 실행합니다.

```text
python -m pip install -r requirements.txt
python -m uvicorn api.app:app --host 127.0.0.1 --port 8000
```

웹 화면을 쓰려면 서버를 시작하기 전에 `web/`에서 `npm ci`와 `npm run build`를 실행합니다. 설치부터 브라우저 시연까지의 순서는 [빠른 시작](../docs/quickstart.md)에 있습니다.

| 경로 | 기능 |
| --- | --- |
| `GET /api/health` | 서버 상태 |
| `POST /api/records` | multipart의 `metadata` JSON과 `mesh` OBJ 저장 (`201`) |
| `GET /api/records` | 기록 목록 |
| `GET /api/records/{id}` | 메타데이터 조회 |
| `GET /api/records/{id}/mesh` | OBJ 다운로드 |
| `GET /api/compare?baseline=...&current=...` | 같은 대상과 관심영역의 체적 차이 및 변화율(JSON) |
| `GET /api/compare.csv?baseline=...&current=...` | 같은 비교 결과를 UTF-8 CSV로 다운로드 |

두 파일을 UTF-8로 저장하고, 업로드할 OBJ 이름을 측정 JSON의 `mesh.file`과 동일하게 맞춥니다. 저장 전에 스키마, UTC 시각, mm 단위, ROI 경계, 메쉬 폐합과 방향, 체적 일치를 검사합니다. 비교할 두 기록은 대상 ID, 부위, 좌우, ROI, 좌표계와 단위가 일치해야 합니다.

| 응답 | 상황과 확인할 항목 |
| --- | --- |
| `404` | 기록이 없습니다. 목록에서 조회하거나 비교할 ID를 확인합니다. |
| `409` | 같은 측정 ID가 이미 있습니다. 기존 기록을 열거나 새 측정 결과에 새 ID를 사용합니다. |
| `413` | 파일 또는 요청 크기 제한을 넘었습니다. JSON은 256 KiB, OBJ는 8 MiB까지 올릴 수 있습니다. |
| `422` | 필수 파일 누락, 검증 실패 또는 비교 조건 불일치입니다. 응답의 `detail`에서 원인을 확인합니다. |
| `503` | `/`에서 웹 빌드를 제공할 수 없습니다. `web/`에서 빌드하고 API 서버를 다시 시작합니다. |

기록은 기본 `uploads/` 아래에 보관합니다. `LIMBVOLUME_STORAGE`로 위치를 바꿀 수 있습니다. 검증된 두 파일을 임시 디렉터리에 쓴 뒤 기록 디렉터리로 옮깁니다. 같은 경로에서 서버를 다시 실행하면 기록을 조회할 수 있습니다.

로컬 시연을 위한 구성입니다. 외부 공개 시 인증·접근 제한·보관 정책을 별도로 구성해야 합니다. 자기교차나 해부학적 타당성은 현재 기하 검사의 범위 밖입니다.

API 테스트와 시연 도구는 `python -m pip install -r requirements-dev.txt`로 의존성을 설치한 뒤 실행합니다. `python -m pytest tests/api -q`는 API 테스트를, `python tools/demo_pipeline.py`는 실행 중인 로컬 서버에서 합성 스캔 복원부터 업로드·비교까지 확인합니다.
