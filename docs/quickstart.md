# 빠른 시작

## 웹과 API

Python 3.12와 Node.js 20 이상을 준비합니다. GitHub Actions는 Node.js 24를 사용합니다. 저장소 루트에서 가상환경을 만듭니다.

```text
python -m venv .venv
```

Windows PowerShell에서는 `.\.venv\Scripts\Activate.ps1`, macOS에서는 `source .venv/bin/activate`로 활성화합니다. Windows에서 경로 길이 오류가 나면 `C:\Users\사용자\lv-env`처럼 짧은 경로에 가상환경을 만들고 해당 경로에서 활성화 스크립트를 실행합니다.

```text
python -m pip install -r requirements-dev.txt
cd web
npm ci
npm test
npm run build
cd ..
python -m uvicorn api.app:app --host 127.0.0.1 --port 8000
```

브라우저에서 `http://127.0.0.1:8000`을 엽니다. **합성 예제 2개 불러오기**를 눌러 기록을 등록하고 목록에서 기록을 열어 메쉬를 확인합니다. 기준 `synthetic-box-a`와 비교 `synthetic-box-b`를 선택한 상태에서 **비교**를 누르면 1,000 mL와 1,100 mL, +100 mL와 +10%를 확인할 수 있습니다. **CSV 내려받기**로 결과를 저장합니다. 이 수치는 단위와 파일 연결을 확인하는 합성 직육면체 예제에 해당합니다.

메쉬 표시에 필요한 three.js는 빌드에 포함됩니다. 업로드 기록은 기본 `uploads/`에 저장됩니다. `LIMBVOLUME_STORAGE`를 지정하면 다른 위치에 저장하고, 같은 위치로 서버를 다시 실행하면 저장한 기록을 조회할 수 있습니다. 업로드나 비교가 실패하면 [API 오류 응답](../api/README.md)을 확인하세요.

## 학습된 모델 사용

포함된 합성 학습 모델은 앞에서 설치한 NumPy로 추론할 수 있습니다. 다음 명령은 저장소 루트의 별도 터미널에서 같은 Python 환경으로 실행합니다.

```text
python tools/self_check.py
python -m ai.reconstruct --input examples/synthetic-limb/partial-a.json --output outputs/first-scan
```

출력 폴더의 측정 JSON과 OBJ를 웹에 함께 올립니다. `<측정 ID>.qc.json`에는 관측 범위 등의 진단 정보가 들어 있습니다. 같은 출력 경로에서 복원을 반복할 때는 `--measurement-id`로 새 ID를 지정합니다.

API 서버를 켠 상태에서 `python tools/demo_pipeline.py`를 실행하면 합성 스캔 두 건의 복원부터 API 업로드까지 진행합니다. 출력 경로에서 각 측정 JSON·OBJ와 `comparison.json`, `comparison.csv`를 확인할 수 있습니다.

## 다시 학습하기

학습에 필요한 PyTorch는 `requirements-ai.txt`에 지정돼 있습니다. CPU 전용 배포본이 필요한 환경에서는 해당 플랫폼용 PyTorch 2.8.0을 먼저 설치합니다. 별도 출력 경로를 지정하면 포함된 시연 모델을 유지하면서 새 가중치로 평가·복원할 수 있습니다.

```text
python -m pip install -r requirements-ai.txt
python -m ai.train --output outputs/retrained-model
python -m ai.evaluate --model outputs/retrained-model/demo-model.json --training outputs/retrained-model/training.json --output outputs/retrained-evaluation
python -m ai.reconstruct --model outputs/retrained-model/demo-model.json --input examples/synthetic-limb/partial-a.json --output outputs/retrained-scan
```

`ai.make_examples`와 `tools/prepare_ios_resources.py`는 저장소에 포함된 모델을 사용합니다. 앱에서 모델을 교체할 때 필요한 리소스는 [iOS 실행과 검증](ios-setup.md)에 정리돼 있습니다.

## iOS와 추가 검사

[iOS 실행과 검증](ios-setup.md)의 macOS·Xcode 절차를 따릅니다. 합성 예제 재생은 시뮬레이터에서 확인할 수 있습니다. 실제 촬영에는 LiDAR 지원 기기가 필요합니다.

```text
python tools/check_examples.py
python tools/self_check.py
python -m pytest -q
```

iPhone 시뮬레이터에서 내보낸 JSON·OBJ를 Chromium으로 확인하는 절차는 [웹 브라우저 통합 테스트](../web/README.md#브라우저-통합-테스트)를 참고합니다.
