# LimbVolume

림프부종 경과 관찰을 위한 부분 스캔·AI 형상 복원·체적 기록 비교 수업 프로젝트입니다.

## 이번 반영

- 검토 목표일: 2026-10-28
- 담당: 박현준
- 코드 묶음: 6/20 · 부분 스캔과 3D 조회

전체 코드를 미리 구현하고 기능의 의존 순서에 따라 나눠 반영합니다. 날짜는 팀 검토·반영 계획이며, 커밋에는 실제 작업한 시각을 사용합니다.

## 현재 들어 있는 파일

| 위치 | 파일 수 |
|---|---:|
| `.gitattributes` | 1 |
| `.github/` | 3 |
| `.gitignore` | 1 |
| `CONTRIBUTING.md` | 1 |
| `LICENSE` | 1 |
| `THIRD_PARTY_NOTICES.md` | 1 |
| `ai/` | 4 |
| `api/` | 4 |
| `docs/` | 1 |
| `examples/` | 5 |
| `ios/` | 16 |
| `pytest.ini` | 1 |
| `requirements-ai.txt` | 1 |
| `requirements-dev.txt` | 1 |
| `requirements.txt` | 1 |
| `schemas/` | 1 |
| `shared/` | 3 |
| `tests/` | 3 |
| `tools/` | 1 |
| `web/` | 11 |

## 확인

저장소 루트에서 실행합니다.

```text
python tools/check_examples.py
python -m unittest discover -s tests -v
```

추가 모듈은 `python -m pip install -r requirements-dev.txt`로 설치합니다. 현재 포함된 Python 테스트는 `python -m pytest -q`로 실행할 수 있습니다.

웹 실행 파일은 `web/`에서 `npm ci` 후 `npm run build`로 생성합니다. API 실행은 `python -m uvicorn api.app:app --host 127.0.0.1 --port 8000`을 사용합니다.

iOS 실행에는 macOS·Xcode와 지원 기기가 필요합니다. 이 코드를 준비한 Windows 환경에서는 Swift 컴파일·기기 촬영을 검증하지 않았습니다.

협업은 각자의 기능 브랜치에서 진행하고 상대 리뷰 후 main에 병합합니다. 외부 라이브러리 고지는 `THIRD_PARTY_NOTICES.md`에서 확인합니다.
