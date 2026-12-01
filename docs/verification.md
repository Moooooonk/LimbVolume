# 구동 및 검증 기록

## 합성 스캔에서 웹 기록까지

앱은 같은 합성 관심구간에서 얻은 두 점군을 각각 복원해 측정 JSON과 OBJ를 내보낸다. iPhone 시뮬레이터에서 앱이 생성한 파일을 Chromium에 업로드한 뒤, 새로고침 후 기록 수, 메타데이터, 서버에서 다시 읽은 OBJ, 브라우저의 3D 표시를 확인한다. 화면 비교값과 다운로드한 CSV의 두 기록 ID 및 체적 값을 대조한다. [브라우저 테스트](../web/e2e/ios-export.spec.js) · [11월 23일 main 검증 실행](https://github.com/Moooooonk/LimbVolume/actions/runs/45124093468)

| 측정 A | 측정 B | 차이 | A 대비 변화율 |
| ---: | ---: | ---: | ---: |
| 2,235.21 mL | 2,481.28 mL | +246.07 mL | +11.01% |

12월 1일 Windows에서 동일한 합성 점군을 Python으로 복원하고 로컬 FastAPI에 업로드했다. `python tools/demo_pipeline.py`로 내려받은 CSV의 측정 ID와 네 수치가 API의 비교 JSON과 일치했다. 이 두 건은 파일 교환을 확인하는 연동 예제다. 모델의 성능은 아래 시험 분할에서 평가한다.

## 수업용 모델 재평가

12월 1일 Python 3.12.14와 NumPy 2.2.6에서 포함 모델 `synthetic-demo-20261012-e146`을 다시 평가했다. 학습 데이터와 분리한 시험 형상 100개에 관측 각도 5종, 각도당 3개 뷰를 적용했다. 같은 부분 관측 1,500건을 MLP와 주기적 선형 보간에 입력해 두 방법의 결과 3,000행을 얻었다. 처리 시간을 제외하고 모든 사례의 예측값과 오차가 11월 23일 저장한 사례별 CSV와 일치했다. [평가 방법과 각도별 결과](../evaluation/RESULTS.md) · [사례별 CSV](../evaluation/synthetic-cases.csv)

`python -m ai.evaluate --output outputs/recheck-evaluation`으로 재현한다. 측정 시간에는 반지름 복원, 메쉬 생성, 체적 계산이 포함된다. 기준 체적은 합성 완전 형상의 폐곡면에서 계산한다.

## 실행 범위

| 환경·날짜 | 확인 항목 | 결과 |
| --- | --- | --- |
| Windows · 12월 1일 | `python tools/self_check.py` | 측정 JSON·OBJ 6쌍과 16×16 반지름 출력 확인 |
| Windows · 12월 1일 | `python -m unittest discover -s tests -v` | 데이터 계약 테스트 16개 통과 |
| Windows · 12월 1일 | `python -m pytest -q` | PyTorch 2.8.0+cpu를 설치한 환경에서 88개 통과. 독립 PyTorch 순전파와 NumPy 추론 결과 대조 포함 |
| Actions · 11월 23일 병합 후 | macOS·Xcode 및 Ubuntu·Chromium | Swift 코어 15개, 앱 호스트 3개, 웹 단위 20개, 앱 내보내기 브라우저 통합 1개 통과 |

LiDAR 기기에서 확인할 항목은 A·B 경계 선택, 자세 변화에 따른 관측점 분포, 카메라 권한과 중단 후 복귀, iOS 공유 시트를 통한 파일 전달이다. 인체의 체적 측정 정확도와 반복성 평가는 실측 기준값이 있는 자료가 필요하다. [실기기 점검 순서](ios-setup.md#실기기-확인-항목)
