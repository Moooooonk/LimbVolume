# 부분 스캔 복원과 체적 평가

담당: 박문기

같은 관심구간의 표면을 일부만 촬영했을 때, 관측한 지점의 반지름은 보존하고 빈 영역의 반지름을 MLP로 추정합니다. 완성된 표면을 삼각형 메쉬로 연결하고 양 끝을 닫아 구간 체적을 mL로 계산합니다.

## 입력부터 체적까지

1. **반지름 격자.** 입력 점군은 경계 A가 `y=0`, 경계 B가 `y=length_mm`인 구간 좌표계(mm)로 정렬합니다. 길이 방향 단면 16개와 둘레 방향 16칸으로 나누고, 각 칸에 들어온 점에서 중심축까지의 거리 중앙값을 구합니다. 한 칸에 점이 여러 개 있어도 대표 반지름은 하나입니다. [입력 예제](../examples/synthetic-limb/partial-a.json)
2. **미관측 영역 추론.** 반지름 256개를 100 mm로 나누고, 관측 마스크 256개와 500 mm로 나눈 구간 길이를 이어 513개 입력값을 만듭니다. 은닉층 두 개(각 96개, ReLU)를 거쳐 256개 반지름을 예측합니다. 출력을 mm로 환산해 5~150 mm로 제한한 뒤, 관측한 칸에는 입력 중앙값을 다시 넣습니다. 이 때문에 관측면에 남은 잡음도 결과에 반영됩니다. [NumPy 추론 코드](infer.py)
3. **폐곡면과 체적.** 이웃한 단면을 삼각형으로 연결하고 양 끝 단면의 중심점을 추가합니다. 정점 258개와 삼각형 512개로 이루어진 메쉬에서 부호 있는 사면체 체적을 합산하고, mm³를 1,000으로 나눠 mL로 변환합니다. [메쉬·체적 계산 코드](geometry.py)

## 합성 시험 결과

원본 합성 형상 1,000개를 먼저 학습 750개·검증 150개·시험 100개로 나눴습니다. 학습과 검증에는 형상마다 세 개의 부분 관측을 만들었습니다. 반지름 제곱오차에 미관측 칸 1, 관측 칸 0.15의 가중치를 적용했고, 180 epoch 중 검증 손실이 가장 낮은 146번째 모델을 선택했습니다. [학습 설정과 원본 형상 분할](artifacts/training.json)

시험 형상에는 관측 각도 5종과 각도별 세 개의 시점을 적용했습니다. 같은 부분 관측 1,500건을 MLP와 주기적 선형 보간으로 각각 복원하고, 가리기 전 합성 메쉬의 체적을 기준으로 절대백분율오차를 평균했습니다. 각 조건은 300건이며 아래 값에 모든 시험 사례를 포함했습니다.

| 관측 각도 | MLP 체적 MAPE | 보간 체적 MAPE |
| ---: | ---: | ---: |
| 90° | 11.82% | 4.62% |
| 135° | 4.37% | 1.60% |
| 180° | 1.42% | 4.68% |
| 225° | 1.03% | 4.64% |
| 270° | 1.01% | 2.67% |

90°와 135°에서는 보간의 체적 오차가 작았고, 180°·225°·270°에서는 MLP의 오차가 작았습니다. 이 결과는 중심축과 경계를 맞춘 합성 형상에서 얻은 값입니다. 실제 팔·다리는 자세 변화와 경계 지정 오차가 생기므로, 물 변위법 기준 체적과 반복 촬영 자료로 별도 평가해야 합니다. [관측률·미관측 반지름 오차와 평가 조건](../evaluation/RESULTS.md) · [사례별 결과](../evaluation/synthetic-cases.csv)

## 재현 방법

저장소 루트에서 실행합니다. 아래 명령은 포함 모델로 예제 한 건을 복원한 다음, 시험 분할 전체를 별도 폴더에 다시 평가합니다.

```sh
python -m pip install -r requirements-dev.txt
python -m ai.reconstruct --input examples/synthetic-limb/partial-a.json --output outputs/scan-a
python -m ai.evaluate --output outputs/recheck-evaluation
python -m pytest tests/ai -q
```

`outputs/scan-a/`의 측정 JSON과 같은 이름의 OBJ가 웹에 등록할 파일입니다. `.qc.json`에는 관측 칸의 비율과 관측값 보존 여부, 경계 단면의 관측이 빠졌을 때의 주의 문구가 들어갑니다. 같은 입력을 같은 폴더에 다시 복원할 때는 새 `--measurement-id`를 지정합니다. [앱 출력과 웹 비교 시연](../docs/verification.md)

재학습할 때는 PyTorch를 설치하고 출력 경로를 따로 지정합니다. 새 가중치를 평가할 때는 같은 실행에서 나온 학습 분할 기록도 함께 지정합니다.

```sh
python -m pip install -r requirements-ai.txt
python -m ai.train --output outputs/retrained-model
python -m ai.evaluate --model outputs/retrained-model/demo-model.json --training outputs/retrained-model/training.json --output outputs/retrained-evaluation
```

학습을 마치면 지정한 폴더에 `demo-model.json`(가중치), `training.json`(분할·학습 기록), `golden.json`(같은 모델의 고정 입력과 예상 반지름·체적)이 생성됩니다. `golden.json`은 첫 시험 형상의 180° 부분 관측을 사용하며, PyTorch 출력과 JSON 가중치를 읽은 NumPy 출력의 최대 반지름 차이가 0.002 mm 이내인지 확인한 뒤 저장합니다. Swift 구현에서도 같은 입력과 기준 출력으로 추론을 검증합니다. [모델 파일 안내](artifacts/README.md) · [iOS 실행과 검증](../docs/ios-setup.md)
