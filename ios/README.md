# iOS

담당: 박문기

두 경계를 지정해 부분점군을 취득하고, 합성자료로 학습한 모델을 이용해 형상을 복원합니다. 결과는 체적과 함께 JSON·OBJ로 내보낼 수 있습니다. 앱 실행에는 macOS·Xcode와 XcodeGen이 필요하며, 깊이 촬영에는 iOS 17 이상과 LiDAR 지원 기기를 사용합니다.

자세한 촬영 절차, 좌표계와 시뮬레이터 테스트 명령은 [iOS 실행 안내](../docs/ios-setup.md)에서 확인할 수 있습니다.

## 합성 예제 실행

저장소의 모델과 입력 파일이 앱 리소스에 포함되어 있습니다. `ios/`에서 다음 명령으로 프로젝트를 만든 뒤 Xcode에서 엽니다.

```text
xcodegen generate
open LimbVolume.xcodeproj
```

`LimbVolume` 스킴에서 시뮬레이터나 기기를 선택해 실행하고, 앱의 합성 예제 재생 기능을 사용합니다. 복원 결과를 저장하면 mm 단위 OBJ와 측정 구간·mL 체적·모델 버전이 담긴 JSON을 얻습니다. 좌표계는 `docs/data-format.md`의 ROI 로컬 좌표계를 따릅니다.

## 추론 검증

`ios/LimbVolumeCore/`에서 `swift test`를 실행합니다. 고정 입력의 특징 벡터, 예측 반경, 체적을 Python 기준값과 비교하고 관측값 유지·경계·단위·폐합 상태를 검사합니다. 앱의 모델 로딩과 합성 예제 재생은 Xcode의 Test 또는 GitHub Actions에서 확인합니다.

모델이나 합성 예제를 갱신한 뒤 저장소 루트에서 다음 명령을 실행하면 앱과 코어 테스트 리소스를 함께 준비할 수 있습니다.

```text
python tools/prepare_ios_resources.py
```

앱의 `Resources/`에는 모델·golden 기준값·부분점군 입력을, 코어 테스트의 `Fixtures/`에는 모델과 golden 기준값을 복사합니다. 리소스를 갱신한 뒤 Swift 전체 테스트와 앱 테스트를 실행합니다. 별도 폴더에서 확인하려면 `--output`으로 앱 리소스 경로를, `--fixtures-output`으로 테스트 리소스 경로를 지정합니다.
