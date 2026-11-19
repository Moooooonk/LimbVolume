# 합성 데모 모델

`demo-model.json`은 이 저장소의 `ai.train`을 실행해 얻은 MLP 가중치입니다. 생성 규칙이 공개된 합성 형상 1,000개를 원본 형상 단위로 학습 750개·검증 150개·시험 100개로 나눴습니다.

- `demo-model.json`: NumPy·Swift 공통 추론용 JSON
- `training.json`: 실제 실행 시각, 환경 버전, 학습 설정, 분할 ID, 손실 기록
- `golden.json`: 독립 구현의 출력·부피 비교용 고정 입력과 예상 결과

모델·예제는 저장소의 MIT 라이선스로 제공합니다. 외부 라이브러리의 사용 조건은 루트의 `THIRD_PARTY_NOTICES.md`에 정리했습니다. 이 모델은 합성 입력의 복원과 앱 연동을 확인하는 데 사용합니다.

다시 학습하려면 저장소 루트에서 `python -m ai.train --output outputs/retrained-model`을 실행합니다. 새 모델과 실행 기록이 지정한 경로에 저장됩니다. 앱과 코어 테스트 리소스를 갱신하는 방법은 `ios/README.md`에 정리했습니다.
