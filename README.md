# LimbVolume

림프부종 경과 관찰을 위한 부분 스캔·AI 형상 복원·체적 기록 비교 수업 프로젝트입니다.

## 이번 반영

- 검토일: 2026-12-02
- 담당: 박현준
- 코드 묶음: 20/20 · 웹·CI·기여·릴리스 정리

전체 코드를 미리 구현하고 기능의 의존 순서에 따라 나눠 반영합니다. 날짜는 팀 검토·반영 계획이며, 커밋에는 실제 작업한 시각을 사용합니다.

## 현재 들어 있는 파일

| 위치 | 파일 수 |
|---|---:|
| `.dockerignore` | 1 |
| `.gitattributes` | 1 |
| `.github/` | 5 |
| `.gitignore` | 1 |
| `CONTRIBUTING.md` | 1 |
| `LICENSE` | 1 |
| `THIRD_PARTY_NOTICES.md` | 1 |
| `ai/` | 13 |
| `api/` | 4 |
| `deploy/` | 2 |
| `docs/` | 7 |
| `evaluation/` | 3 |
| `examples/` | 18 |
| `ios/` | 23 |
| `pytest.ini` | 1 |
| `requirements-ai.txt` | 1 |
| `requirements-dev.txt` | 1 |
| `requirements.txt` | 1 |
| `schemas/` | 1 |
| `shared/` | 3 |
| `tests/` | 9 |
| `tools/` | 5 |
| `web/` | 15 |

## 확인

처음 실행할 때는 [빠른 시작](docs/quickstart.md)을 참고하세요. 기록 등록·조회·비교는 [웹 사용 안내](web/README.md), API 경로와 오류 응답은 [API 안내](api/README.md)를 참고하세요.

iPhone 시뮬레이터에서 내보낸 합성 스캔 두 건으로 시연하려면 [앱 내보내기와 체적 비교](docs/verification.md)를 참고하세요. 사용한 파일을 받는 방법과 브라우저·CSV에서 확인한 값을 함께 정리했습니다.

Docker 이미지 빌드와 서버 재시작 후 확인 순서는 [Docker 실행 안내](docs/deployment.md)에 정리했습니다.

아래 명령은 저장소 루트에서 실행합니다.

```text
python tools/check_examples.py
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
python -m pytest -q
python tools/self_check.py
```

예제 검사는 Python 표준 라이브러리로 실행합니다. 전체 테스트에 필요한 패키지는 `requirements-dev.txt`로 설치합니다.

웹 검사는 `web/`에서 다음 순서로 실행합니다. `npm test`는 숫자·날짜·도메인 표기, API 오류 메시지, 같은 구간 기록 비교·단위·CSV에 대한 테스트 20개를 실행하고, `npm run build`는 정적 웹 실행 파일을 생성합니다.

```text
npm ci
npm test
npm run build
```

모델과 예제 파일은 `python tools/self_check.py`로 점검합니다. 합성 스캔 두 건을 복원해 체적 차이까지 확인하려면 다음 순서로 실행합니다.

1. 저장소 루트에서 `python -m uvicorn api.app:app --host 127.0.0.1 --port 8000`으로 API 서버를 실행합니다.
2. 다른 터미널에서 같은 Python 환경으로 `python tools/demo_pipeline.py`를 실행합니다.
3. 출력된 폴더에서 각 스캔의 측정 JSON과 OBJ, 두 기록의 비교 결과(`comparison.json`, `comparison.csv`)를 확인합니다.

GitHub Actions에서도 웹 단위 테스트와 빌드를 실행합니다. 브라우저 통합 테스트는 iPhone 시뮬레이터에서 앱이 내보낸 JSON·OBJ 두 쌍을 Chromium에서 업로드하고, 기록·메쉬 조회부터 체적 비교와 CSV 다운로드까지 확인합니다. [웹 검증 방법](web/README.md#브라우저-통합-테스트) · [CI 검사와 실행 조건](docs/ci.md)

## 합성자료 학습과 복원 실행

저장소에 포함된 모델로 합성 스캔 한 건을 복원하려면 다음과 같이 실행합니다.

```text
python -m pip install -r requirements-dev.txt
python -m ai.reconstruct --input examples/synthetic-limb/partial-a.json --output outputs/bundled-demo --measurement-id bundled-demo-a
```

학습은 원본 합성 형상 1,000개를 학습 750개·검증 150개·시험 100개로 나눈 뒤, 각 형상에서 부분 관측 3개를 생성합니다. 같은 원본에서 만든 관측은 같은 분할에 속합니다. 기본 학습 횟수는 180 epoch이며, 검증 손실이 가장 낮은 모델을 선택합니다.

학습을 마치면 출력 폴더에 가중치(`demo-model.json`), 학습·분할 기록(`training.json`), Python·Swift 추론을 대조할 기준값(`golden.json`)이 생성됩니다. 새 모델은 저장소에 포함된 모델과 별도 폴더에 보관합니다. [모델 구조와 재학습 방법](ai/README.md)

```text
python -m pip install -r requirements-ai.txt
python -m ai.train --output outputs/retrained-model
python -m ai.reconstruct --model outputs/retrained-model/demo-model.json --input examples/synthetic-limb/partial-a.json --output outputs/retrained-scan
```

복원 결과에는 측정 정보 JSON, mm 단위 OBJ 메쉬, 관측 범위 등의 진단 정보가 담긴 QC JSON이 포함됩니다. 이미 결과가 있는 폴더에서는 새 측정 ID 또는 새 출력 경로를 사용합니다. 위 실행 예제는 합성자료를 사용합니다.

`measurement_id`와 `object_id`는 영문·숫자·밑줄·하이픈으로 구성된 1~100자 문자열을 사용합니다. 측정 ID를 생략하면 입력 파일명에서 확장자를 뺀 뒤 `-ai`를 붙이므로, 이 접미사를 포함해 100자 이내여야 합니다. 길이나 형식이 맞지 않으면 결과 파일을 만들기 전에 오류를 반환합니다.

`examples/synthetic-limb/`의 A/B는 같은 합성 형상에서 두께를 바꿔 만든 연동 예제입니다. 원본 형상은 학습 분할에 속하며, 파일 업로드와 기록 비교를 확인하는 데 사용합니다. `golden.json`의 고정 입력은 시험 분할에서 선택한 형상입니다.

## 관측 범위별 복원 평가

시험 분할의 합성 형상 100개에 관측 각도 5종과 각도당 3개 뷰를 적용했습니다. 동일한 부분 관측을 MLP와 선형 보간에 넣고 체적 오차와 미관측 반지름 오차를 비교했습니다. 실험 설정과 결과는 [합성 형상 복원 평가](evaluation/RESULTS.md)에 정리했습니다.

```text
python -m ai.evaluate --output outputs/recheck-evaluation
```

복원 평가에는 `requirements-dev.txt`의 NumPy로 충분합니다. 새로 학습한 모델을 평가할 때는 같은 학습에서 나온 `demo-model.json`과 `training.json`을 각각 `--model`과 `--training`에 지정합니다.

## iOS 검증 범위

iOS 실행에는 macOS·Xcode가 필요하며, 깊이 촬영은 LiDAR 지원 기기에서 실행합니다. 앱에 포함된 합성 예제는 시뮬레이터에서도 재생할 수 있습니다. 모델 리소스 준비, 빌드, 촬영 순서는 [iOS 실행과 검증](docs/ios-setup.md)에 정리했습니다.

XcodeGen과 iPhone 시뮬레이터를 준비한 Mac에서는 저장소 루트에서 `python3 tools/test_ios_app.py`로 앱 테스트를 실행합니다. [앱 구성과 테스트 절차](ios/README.md)

GitHub Actions는 Swift 전체 테스트와 iOS 시뮬레이터 빌드를 실행합니다. `golden.json`의 반경과 체적을 Swift 출력과 비교하고, 실제 관측값 유지와 폐곡면 생성도 확인합니다. 앱 테스트에서는 번들 모델로 합성 점군을 복원하고 앱 내보내기 기능으로 측정 파일을 생성합니다. 실기기 촬영·복원·공유는 기기에서 추가 확인할 예정입니다.

협업은 [기여 안내](CONTRIBUTING.md)를 따릅니다. 최종 PR이 병합되면 [릴리스 절차](docs/release.md)에 따라 검증 결과와 태그를 최종 `main` 커밋에 맞춥니다. 외부 라이브러리는 [외부 소프트웨어 고지](THIRD_PARTY_NOTICES.md)를 확인하세요.
