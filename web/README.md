# LimbVolume 웹 기록 조회

iOS에서 내보낸 측정 JSON과 OBJ를 함께 저장하고, 복원 형상과 같은 관심영역의 체적 변화를 확인하는 로컬 화면입니다. 개인 식별 정보 입력란과 원본 영상 업로드 기능은 두지 않았습니다.

## 설치와 실행

Python 3.12 환경과 Node.js 20 이상을 준비합니다. CI와 Docker 빌드는 Node.js 24를 사용합니다. 가상환경 설정은 [빠른 시작](../docs/quickstart.md)을 참고하세요. 저장소 루트에서 실행합니다.

```sh
python -m pip install -r requirements.txt
cd web
npm ci
npm test
npm run build
cd ..
python -m uvicorn api.app:app --host 127.0.0.1 --port 8000
```

브라우저에서 `http://127.0.0.1:8000`을 엽니다. API와 정적 화면을 같은 서버에서 제공하므로 웹 개발 서버를 따로 실행할 필요가 없습니다. 빌드 후에는 three.js 파일이 `dist/vendor/three/`에 포함되어 외부 CDN 연결 없이 사용할 수 있습니다. 처음 설치할 때는 npm 레지스트리 연결이 필요합니다. 컨테이너로 실행하려면 [Docker 실행 안내](../docs/deployment.md)를 참고하세요.

## 확인 순서

1. `합성 예제 2개 불러오기`를 눌러 JSON·OBJ를 서버로 업로드합니다.
2. 목록의 기록을 선택하고 메쉬를 회전·확대합니다. 청록색과 주황색 면은 각각 시작·끝 경계입니다.
3. 기준을 `synthetic-box-a`, 비교를 `synthetic-box-b`로 선택합니다.
4. `비교`를 누르면 기준 1,000 mL, 비교 1,100 mL, 차이 +100 mL, 변화율 +10%가 표시됩니다.
5. `CSV 내려받기`로 서버에서 생성한 비교 결과를 저장합니다.
6. 앱에서 내보낸 JSON과 OBJ가 있으면 `기록 추가`에서 같은 측정의 두 파일을 선택합니다.

이미 저장된 예제를 다시 불러오면 기존 기록을 조회합니다. 일반 업로드에서 중복 ID를 사용하면 서버가 409를 반환하고 기존 파일을 보존합니다. 같은 저장 위치에서 서버를 재시작하면 목록과 비교 화면에서 기록을 다시 열 수 있습니다. 파일 규격과 오류 응답은 [API 안내](../api/README.md)에 정리돼 있습니다.

예제는 파일 교환과 계산 연결을 확인하는 합성 상자입니다. 사람의 측정 결과나 정확도 자료로 사용할 수 없습니다. 실측 자료를 이용할 때는 해당 연구의 승인 범위와 보관·접근 조건을 확인해야 합니다. 현재 서버의 기본 사용 범위는 개인 컴퓨터의 로컬 데모입니다.

## 브라우저 통합 테스트

GitHub Actions의 `iOS and web checks`에서 iPhone 시뮬레이터의 앱 테스트를 실행합니다. 앱은 같은 관심영역의 합성 점군 두 건을 복원하고, 저장 버튼이 호출하는 함수로 측정 JSON과 OBJ를 내보냅니다. Chromium에서 두 파일 쌍을 선택해 등록한 뒤 목록·상세 화면과 메쉬를 열고, 비교 화면과 내려받은 CSV의 값을 확인합니다.

로컬에서 재현하려면 같은 합성 예제로 앱이 내보낸 파일을 `a/`와 `b/`에 한 쌍씩 넣습니다. 측정 JSON에서 참조하는 OBJ 파일명을 유지합니다. Python API 의존성을 설치한 상태로 `web/`에서 실행합니다.

```sh
npm ci
npm run build
npx playwright install chromium
LIMBVOLUME_IOS_EXPORTS=/absolute/path/to/ios-app-exports npm run test:e2e
```

PowerShell에서는 `$env:LIMBVOLUME_IOS_EXPORTS = 'C:\path\to\ios-app-exports'`를 설정하고 `npm run test:e2e`를 실행합니다. 앱 테스트가 생성한 `ios-app-exports`는 해당 Actions 실행에서 7일 동안 받을 수 있습니다. 검증 기록을 볼 때는 실행의 커밋과 아티팩트 출처를 함께 확인하세요. [CI 검사와 실행 조건](../docs/ci.md) · [시연에서 확인한 비교값](../docs/verification.md)

## 코드 구성

| 경로 | 역할 |
| --- | --- |
| `src/api.js` | API 요청, multipart 업로드, 예제 업로드, 오류 처리 |
| `src/main.js` | 기록 목록·상세, 상태 표시, 파일 선택, 비교와 다운로드 |
| `src/viewer.js` | OBJ 메쉬, 두 경계면, 회전·확대, 화면 맞춤 |
| `src/compare.js` | 공통 비교 규칙과 CSV 형식의 독립 테스트용 함수 |
| `src/format.js` | 한국어 레이블, 시각·수치 표기 |
| `tests/` | 같은 ROI 비교·단위·CSV·수치 표기 테스트 |
| `e2e/` | 앱 내보내기 파일의 브라우저 통합 테스트 |
| `scripts/build.mjs` | 정적 파일과 three.js 로컬 의존성 복사 |

화면의 체적 비교와 CSV 내려받기는 API 응답을 사용합니다. `compare.js`의 함수는 클라이언트와 서버가 따라야 할 규칙을 독립적으로 확인하는 테스트 대상입니다. 최종 검증 책임은 서버에 있습니다.

## 라이선스

새로 작성한 화면 코드는 저장소의 MIT 라이선스를 따릅니다. three.js 0.180.0은 MIT이며, 해당 `LICENSE`를 빌드 산출물 `dist/vendor/three/LICENSE`에 함께 포함합니다.

## 실행 시 참고

- WebGL을 지원하는 최근 브라우저가 필요합니다. 3D를 사용할 수 없는 환경에서도 메타데이터와 비교 화면은 유지됩니다.
- 파일 오류, 서로 다른 ROI, 서버 연결 실패는 화면에 표시합니다. 업로드 중에는 중복 제출 버튼을 잠급니다.
- 업로드 파일은 JSON 256 KiB, OBJ 8 MiB까지 받을 수 있습니다.
- 기록 ID 등 서버에서 받은 문자열은 `textContent`로 넣습니다.
- 로컬 `dist/`는 빌드 결과이므로 소스와 `package-lock.json`을 공유하고 환경마다 다시 빌드합니다.
