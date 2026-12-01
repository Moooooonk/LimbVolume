# iOS 실행과 검증

## 구현 범위와 확인 상태

`ios/`에는 ARKit 깊이 취득, 두 경계 설정, ROI 좌표 변환, 반지름 프로파일 생성,
JSON MLP 추론, 폐곡면 생성, 체적 계산, JSON·OBJ 공유 화면이 포함되어 있다.
합성 예제 재생은 LiDAR가 없는 기기에서도 사용할 수 있다. 실제 촬영은 후면 LiDAR와
ARKit `sceneDepth`를 지원하는 iPhone/iPad에서 진행한다.

GitHub Actions에서 Swift 코어 테스트와 iOS 시뮬레이터 빌드, 앱 호스트 테스트를 실행한다. 합성 점군 2건으로 앱이 만든 JSON·OBJ는 웹 통합 테스트에서 사용한다. LiDAR 촬영 품질과 실측 정확도는 지원 기기에서 별도로 평가한다. [검증 실행 기록](https://github.com/Moooooonk/LimbVolume/actions/runs/45124093468)

## 리소스 준비

저장소에는 학습된 모델과 기준 출력이 들어 있다. 모델을 바꾸는 경우 새 가중치와 그에 해당하는 기준 출력을 먼저 준비한다.
`python tools/prepare_ios_resources.py`로 다음 리소스를 복사한다.

| 원본 | 앱 | XCTest |
| --- | --- | --- |
| `ai/artifacts/demo-model.json` | `ios/LimbVolumeApp/Resources/demo-model.json` | `ios/LimbVolumeCore/Tests/LimbVolumeCoreTests/Fixtures/demo-model.json` |
| `ai/artifacts/golden.json` | `ios/LimbVolumeApp/Resources/golden.json` | `ios/LimbVolumeCore/Tests/LimbVolumeCoreTests/Fixtures/golden.json` |
| `examples/synthetic-limb/partial-a.json` | `ios/LimbVolumeApp/Resources/partial-a.json` | — |

앱에 모델이 빠지면 오류 안내가 표시된다. 테스트는 golden/model 파일이 빠지면 실패한다.

## macOS 빌드

Xcode, Command Line Tools와 XcodeGen을 설치한다. 개인 개발자 Team ID나 서명 정보를 공유 저장소에 저장하지 않는다.

```sh
cd ios/LimbVolumeCore
swift test
cd ..
xcodegen generate
xcodebuild -project LimbVolume.xcodeproj -scheme LimbVolume -destination 'generic/platform=iOS Simulator' CODE_SIGNING_ALLOWED=NO build
xcodebuild -project LimbVolume.xcodeproj -scheme LimbVolume -showdestinations
xcodebuild -project LimbVolume.xcodeproj -scheme LimbVolume -destination 'platform=iOS Simulator,id=시뮬레이터_UDID' -parallel-testing-enabled NO CODE_SIGNING_ALLOWED=NO test
```

앱과 Swift Package 단위 테스트는 분리되어 있다. `swift test`에서 Python golden 결과와
Swift 추론 결과, 폐곡면 체적, 좌표계, 관측값 보존, 파일 내보내기를 검사한다.
실기기는 생성된 프로젝트를 Xcode에서 열고 Signing & Capabilities의 Team을 본인 계정으로 선택한 후 실행한다.
Bundle Identifier가 다른 프로젝트와 겹치면 로컬 설정에서 변경한다.
테스트 명령의 `시뮬레이터_UDID`는 `-showdestinations`에 표시된 실제 ID로 바꾼다.
앱 호스트 테스트에서는 번들 모델·골든 파일, 합성 예제 재생 및 결과 파일 준비를 검사한다. 저장소 루트에서 `python tools/test_ios_app.py`를 실행하면 사용할 iPhone 시뮬레이터를 자동으로 선택한다. 먼저 위의 `xcodegen generate`로 프로젝트를 생성한다.

## 실제 촬영

1. 이름 대신 익명 대상 ID를 입력하고 부위·좌우·ROI ID를 지정한다.
2. 초기 반지름을 입력하고 카메라를 시작한다. 대상은 같은 자세로 고정한다.
3. A·B 경계의 앞면 중앙을 순서대로 누른다. 깊이 화면 좌표를 역변환해 표면 세계 좌표를 구한다.
4. 촬영 시작을 누른 뒤 카메라를 이동해 여러 방향의 표면을 취득한다. 대상이 움직이면 처음부터 다시 촬영한다.
5. 촬영 종료·AI 복원을 누른다. 결과 형상을 회전해 확인하고 파일을 준비해 공유한다.
6. 웹에서 측정 JSON과 이름이 같은 OBJ를 함께 업로드한다. `-scan.json`은 모델 입력 점 자료로 별도 보관한다.

깊이 탭은 보이는 표면 위치다. 초기 중심축을 추정할 때는 입력한 반지름만큼
카메라 반대 방향으로 이동한 위치를 초기 경계 중심으로 둔다. 촬영점이 충분하고 횡단면 관측이
세 사분면 이상 확보되면 최소제곱 원 피팅으로 중심을 추가 보정한다. 방정식이 불안정하거나
보정량이 35 mm를 넘으면 초기 중심축을 사용한다. 단면을 하나의 원으로 근사한 보정이므로
비원형 단면, 큰 두께 변화, 한쪽 면 관측에서는 오차가 생길 수 있다. 자동 중심축 정확도는 실기기 평가 항목이다.

깊이는 0.15~1.5 m 범위를 사용하고, ARKit 신뢰도 맵이 제공되면 신뢰도 1 이상인 점을 사용한다. 화면 방향을 반영한 image 좌표를 구한 뒤
intrinsics로 역투영하고, ARKit 카메라 +Y/up·-Z/forward 방향으로 변환한 후 camera transform을 적용한다.
ROI 길이와 점 좌표는 미터에서 mm로 변환한다. 2.5 mm voxel 중복 제거와 80,000점 상한을 적용한다.
촬영 중 대상 움직임 보정, 피부 분할, 자동 배경 제거는 후속 확장·평가 항목이다. ROI 축에서
반지름 150 mm 이내인 다른 물체도 들어올 수 있으므로 촬영 배경과 지지물을 확인한다.

## 추론·체적 계산

- 16개 길이 구간과 16개 각도에서 관측 반지름 중앙값을 구한다. 가장 가까운 격자로 배정하며 .5 동률은 짝수 반올림으로 Python과 맞춘다.
- 관측 반지름 256개(/100), 관측 마스크 256개, 길이 1개(/500)를 이어 513차원 입력을 구성한다.
- JSON dense weights를 순서대로 적용하고 ReLU/linear 연산을 수행한다. 출력 반지름은 5~150 mm로 제한하며 관측 셀은 입력값을 보존한다.
- 16×16 정점과 상·하단 중심으로 258개 정점, 512개 삼각형을 만든다. 모서리의 두 면 연결·반대 방향과 Euler 조건을 검사한다.
- 삼각형 signed tetrahedron 합으로 mm³를 구한 뒤 1,000으로 나누어 mL를 출력한다.
- 16각형 단면의 체적이므로 연속 원 단면 해석식과 차이가 있다. Python·Swift 비교 기준도 동일한 폐곡면 규칙을 사용한다.

`프로파일 관측 비율`은 입력이 존재하는 셀의 비율이다. 전체 표면 취득률 또는 오차 통과 판정과 구분한다.
폐곡면 검사는 계산 가능한 연결 형상인지 확인하는 단계이며 실측 정확도 QC는 별도로 검증한다.

## 실기기 확인 항목

- LiDAR 지원·미지원 기기 안내, 카메라 권한 거부, 세션 중단/복귀
- A·B 경계 순서, 길이/반지름 범위, 배경 혼입, 대상 움직임
- 관측 마스크 분포, 중심 보정 전후 축과 형상, 합성 예제와 실측 자료 구분
- 같은 고정 길이/ROI에서 반복 촬영, Python·Swift 예측과 체적 비교
- JSON schema 검증, 파일 공유, 웹 업로드와 비교 CSV

## API 근거

- [Apple ARFrame.sceneDepth](https://developer.apple.com/documentation/arkit/arframe/scenedepth)
- [Apple scene-depth point-cloud sample](https://developer.apple.com/documentation/arkit/displaying-a-point-cloud-using-scene-depth)
- [Apple ARFrame display transform](https://developer.apple.com/documentation/arkit/arframe/displaytransform(for:viewportSize:))
- [Apple ARSCNView raycast query](https://developer.apple.com/documentation/arkit/arscnview/raycastquery(from:allowing:alignment:))
