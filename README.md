# LimbVolume

림프부종 경과 관찰을 위한 부분 스캔·AI 형상 복원·체적 기록 비교 수업 프로젝트입니다.

## 이번 반영

- 검토 목표일: 2026-11-02
- 담당: 박현준
- 코드 묶음: 8/20 · 초기 모델과 기록 조회

전체 코드를 미리 구현하고 기능의 의존 순서에 따라 나눠 반영합니다. 날짜는 팀 검토·반영 계획이며, 커밋에는 실제 작업한 시각을 사용합니다.

## 현재 들어 있는 파일

| 위치 | 파일 수 |
|---|---:|
| `.gitattributes` | 1 |
| `.github/` | 4 |
| `.gitignore` | 1 |
| `CONTRIBUTING.md` | 1 |
| `LICENSE` | 1 |
| `THIRD_PARTY_NOTICES.md` | 1 |
| `ai/` | 8 |
| `api/` | 4 |
| `docs/` | 1 |
| `examples/` | 5 |
| `ios/` | 18 |
| `pytest.ini` | 1 |
| `requirements-ai.txt` | 1 |
| `requirements-dev.txt` | 1 |
| `requirements.txt` | 1 |
| `schemas/` | 1 |
| `shared/` | 3 |
| `tests/` | 4 |
| `tools/` | 1 |
| `web/` | 12 |

## 확인

저장소 루트에서 실행합니다.

```text
python tools/check_examples.py
python -m unittest discover -s tests -v
```

추가 모듈은 `python -m pip install -r requirements-dev.txt`로 설치합니다. 현재 포함된 Python 테스트는 `python -m pytest -q`로 실행할 수 있습니다.

웹 검사는 `web/`에서 다음 순서로 실행합니다. `npm test`는 숫자·날짜·도메인 표기와 API 오류 메시지에 대한 테스트 4개를 실행하고, `npm run build`는 정적 웹 실행 파일을 생성합니다.

```text
npm ci
npm test
npm run build
```

API 실행은 `python -m uvicorn api.app:app --host 127.0.0.1 --port 8000`을 사용합니다.

## 합성자료 학습과 복원 실행

```text
python -m pip install -r requirements-ai.txt
python -m ai.train
python -m ai.make_examples --output outputs/synthetic-limb
python -m ai.reconstruct --input outputs/synthetic-limb/partial-a.json --output outputs/reconstructed --measurement-id demo-a
```

학습은 원본 합성 형상 1,000개를 학습 750개·검증 150개·시험 100개로 나눈 뒤, 각 형상에서 부분 관측 3개를 생성합니다. 같은 원본에서 만든 관측은 같은 분할에 속합니다. 기본 학습 횟수는 180 epoch이며, 검증 손실이 가장 낮은 모델을 선택합니다.

학습 결과는 `ai/artifacts/`에 저장됩니다. `demo-model.json`은 NumPy 추론용 가중치, `training.json`은 학습 조건과 분할 기록, `golden.json`은 추론 결과 대조용 자료입니다. 모델 JSON과 iOS 리소스는 다음 앱 추론 단계에서 함께 반영할 예정입니다.

복원 결과에는 측정 정보 JSON, mm 단위 OBJ 메쉬, 관측 범위 등의 진단 정보가 담긴 QC JSON이 포함됩니다. 이미 결과가 있는 폴더에서는 새 측정 ID 또는 새 출력 경로를 사용합니다. 위 실행 예제는 합성자료를 사용합니다.

`measurement_id`와 `object_id`는 영문·숫자·밑줄·하이픈으로 구성된 1~100자 문자열을 사용합니다. 측정 ID를 생략하면 입력 파일명에서 확장자를 뺀 뒤 `-ai`를 붙이므로, 이 접미사를 포함해 100자 이내여야 합니다. 길이나 형식이 맞지 않으면 결과 파일을 만들기 전에 오류를 반환합니다.

## iOS 검증 범위

iOS 실행에는 macOS·Xcode와 LiDAR 지원 기기가 필요합니다. 10월 28일 GitHub Actions에서 Swift 회귀 검사 9개와 iOS 시뮬레이터 빌드를 확인했습니다. 모델 리소스를 포함한 전체 앱 검사와 실기기 촬영·복원·공유는 앱 연동 후 확인할 예정입니다.

협업은 각자의 기능 브랜치에서 진행하고 상대 리뷰 후 main에 병합합니다. 외부 라이브러리 고지는 `THIRD_PARTY_NOTICES.md`에서 확인합니다.
