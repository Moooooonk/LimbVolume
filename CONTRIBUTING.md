# 협업 방법

박문기(`Moooooonk`)는 iOS·AI·측정 파일 형식을, 박현준(`hyunjun1819`)은 웹·API·연계를 담당합니다. 데이터 형식이 바뀌면 두 담당자가 함께 확인합니다.

## 작업과 제출

1. 이슈에 담당자와 완료 조건을 적습니다. 선행 작업이 병합되면 `main`에서 `git pull --ff-only origin main`을 실행하고 기능·수정·문서 브랜치를 만듭니다.
2. 작업 범위에 맞춰 커밋합니다. 일정표의 날짜는 검토 계획이며, 커밋 시각은 실제 작업 시각을 사용합니다.
3. 로컬 검사를 실행하고 브랜치를 푸시합니다. `main` 대상 PR에 연결 이슈(`Closes #번호`), 변경 이유, 실제 환경과 명령·결과를 적고 상대 담당자에게 리뷰를 요청합니다.
4. 상대 담당자가 최신 커밋을 승인하고 해당 CI가 통과하면 병합합니다. 경로별 담당자는 [CODEOWNERS](.github/CODEOWNERS)에 있습니다.

## 변경 전 확인

- 데이터 형식을 변경하면 스키마, 문서, 합성 예제와 회귀 테스트를 함께 갱신합니다. 앱·AI·웹 사이의 단위, 좌표계, 기록 ID가 일치하는지 확인합니다.
- 저장소와 리뷰 자료에는 `examples/`의 합성 데이터를 사용합니다. 임상 촬영 자료, 개인정보, 기존 연구 가중치와 개발자 서명 설정은 별도 관리합니다. 커밋 전에 변경 목록에서 토큰과 개인 설정이 빠졌는지 확인합니다.
- 의존성이나 배포 파일을 바꾸면 [외부 소프트웨어 고지](THIRD_PARTY_NOTICES.md)와 실제 배포물의 라이선스 파일을 확인합니다.

## 검사

저장소 루트에서 Python 3.12와 Node.js 20 이상 환경으로 실행합니다.

```sh
python tools/check_examples.py
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
python -m pytest -q
python tools/self_check.py
cd web
npm ci
npm test
npm run build
```

Swift 코어와 앱 테스트 명령은 [iOS 안내](ios/README.md), Chromium 재현은 [웹 통합 검사](web/README.md#브라우저-통합-테스트), 컨테이너 기동과 재시작은 [Docker 실행 안내](docs/deployment.md)에 있습니다. [CI 검사와 실행 조건](docs/ci.md)을 대조해 로컬에서 직접 실행한 항목과 원격 로그에서 확인한 항목을 PR에 구분해 기록합니다.

마지막 작업이 병합되면 [릴리스 절차](docs/release.md)에 따라 `main`의 SHA·검사 결과·제출 자료를 맞춥니다.
