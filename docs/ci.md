# CI 검사와 실행 조건

| 워크플로 | 실행 조건 | 확인 내용 |
| --- | --- | --- |
| [Data contract tests](../.github/workflows/contract-tests.yml) | `push`, `pull_request` · Ubuntu · Python 3.12 | 표준 라이브러리 예제 검사, unittest, 전체 pytest, 포함된 측정 JSON·OBJ 여섯 쌍과 16×16 모델 추론 |
| [iOS and web checks](../.github/workflows/ios-regressions.yml) | `push`, `pull_request` · macOS 15 및 Ubuntu · Node.js 24 | Swift 코어, 시뮬레이터 앱 빌드와 호스트 테스트, 웹 단위 테스트·빌드, 실제 앱 내보내기 파일을 사용한 Chromium 테스트 |
| [Docker deployment checks](../.github/workflows/docker-compose.yml) | 관련 경로 변경이 있는 `pull_request` · Ubuntu | 이미지 빌드와 기동, 비루트 API 실행, 재시작·컨테이너 재생성 후 동일 볼륨의 목록·상세·OBJ·비교 JSON·CSV 확인 |

데이터 계약 워크플로는 `requirements-dev.txt`를 설치합니다. 학습용 PyTorch가 필요한 추론 대조는 설치 환경에 따라 생략될 수 있습니다. 결과를 기록할 때 통과와 생략 수를 함께 적습니다.

## 앱 내보내기와 브라우저 검사

1. macOS 잡이 Swift 코어를 검사하고 iPhone 시뮬레이터에서 앱 테스트를 실행합니다. 합성 스캔 A·B의 측정 JSON·OBJ를 `ios-app-exports`에 저장합니다.
2. 후속 Ubuntu 잡이 **같은 실행의 아티팩트**를 내려받아, Chromium에서 두 기록을 등록하고 새로고침 후 상세·메쉬를 확인합니다. 비교 화면과 CSV의 ID·체적·변화율도 대조합니다.
3. 아티팩트 보관 기간은 7일입니다. 로컬에서 재현할 때 실행의 SHA를 기록하고, 압축을 푼 폴더의 절대 경로를 `LIMBVOLUME_IOS_EXPORTS`로 지정합니다. [실행 명령](../web/README.md#브라우저-통합-테스트)

시뮬레이터와 합성 사례는 앱·AI·API·웹의 연결을 확인하는 범위입니다. 실기기 촬영과 실제 체적 정확도의 추가 확인 항목은 [검증 기록](verification.md)에 정리돼 있습니다.

## 결과를 기록하는 방법

PR에는 검토한 전체 SHA와 실행 링크를 남깁니다. 새 커밋을 올리면 그 커밋의 Checks를 다시 확인합니다. Docker가 실행되지 않았으면 경로 필터를 확인합니다. 최종 릴리스는 [릴리스 절차](release.md)에 따라 병합된 `main`의 실행을 확인합니다.
