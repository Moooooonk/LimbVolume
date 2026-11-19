# iOS

담당: 박문기

두 경계를 지정해 부분점군을 취득하고, 합성자료로 학습한 모델을 이용해 형상을 복원합니다. 결과는 체적과 함께 JSON·OBJ로 내보낼 수 있습니다. 앱 실행에는 macOS·Xcode와 XcodeGen이 필요하며, 깊이 촬영에는 iOS 17 이상과 LiDAR 지원 기기를 사용합니다.

## 합성 예제 실행

저장소의 모델과 입력 파일이 앱 리소스에 포함되어 있습니다. `ios/`에서 다음 명령으로 프로젝트를 만든 뒤 Xcode에서 엽니다.

```text
xcodegen generate
open LimbVolume.xcodeproj
```

`LimbVolume` 스킴에서 시뮬레이터나 기기를 선택해 실행하고, 앱의 합성 예제 재생 기능을 사용합니다. 복원 결과를 저장하면 mm 단위 OBJ와 측정 구간·mL 체적·모델 버전이 담긴 JSON을 얻습니다. 좌표계는 `docs/data-format.md`의 ROI 로컬 좌표계를 따릅니다.

## 추론 검증

`ios/LimbVolumeCore/`에서 `swift test`를 실행합니다. 고정 입력의 특징 벡터, 예측 반경, 체적을 Python 기준값과 비교하고 관측값 유지·경계·단위·폐합 상태를 검사합니다. 앱의 모델 로딩과 합성 예제 재생은 Xcode의 Test 또는 GitHub Actions에서 확인합니다.

모델을 다시 학습한 경우 `ai/artifacts/demo-model.json`과 `golden.json`을 앱의 `Resources/`와 코어 테스트의 `Fixtures/` 양쪽에 복사합니다. 합성 예제를 새로 만들었다면 `examples/synthetic-limb/partial-a.json`도 앱의 `Resources/`에 복사합니다. 파일을 교체한 뒤 Swift 전체 테스트와 앱 테스트를 실행합니다.
