# 릴리스와 제출 자료 확인

작업 20 PR이 상대 리뷰와 필요한 CI를 통과해 `main`에 병합된 뒤 진행합니다. 최종 코드는 GitHub의 `main`에 있는 커밋의 전체 SHA로 식별합니다.

## 최종 커밋 검증

1. `git switch main`, `git pull --ff-only origin main`, `git rev-parse HEAD` 순으로 실행합니다. GitHub `main`의 SHA와 일치하는지 확인합니다.
2. 해당 SHA의 `main` 실행에서 데이터 계약과 iOS·웹 검사 결과를 확인합니다. iOS 앱 내보내기 아티팩트가 같은 실행의 Chromium 검사에 사용됐는지 확인합니다. [CI 검사와 실행 조건](ci.md)
3. Docker 검사는 관련 변경이 있는 PR에서 실행됩니다. 최종 작업의 Docker 실행과 검증한 PR SHA를 기록하고, 최종 `main`에서 직접 재검증해야 할 때는 [Docker 실행 안내](deployment.md)의 빌드·재시작 절차를 따릅니다.
4. 빠른 시작과 앱 내보내기 시연을 재현해 비교 화면과 CSV를 확인합니다. 보고서에 사용한 합성 평가 결과 및 실기기 검증 범위를 대조합니다. [빠른 시작](quickstart.md) · [시연 기록](verification.md) · [합성 복원 평가](../evaluation/RESULTS.md)

## 태그와 제출본 맞추기

최종 검증을 마치면 합의한 릴리스 버전으로 **검증한 `main`의 전체 SHA**에 주석 태그를 붙입니다. 릴리스 노트에는 버전과 커밋, 실행 방법, 통과한 CI 링크, 합성 시연 결과와 실기기 검증 범위를 적습니다.

Bash에서 `RELEASE_VERSION`에는 합의한 버전을, `VERIFIED_MAIN_SHA`에는 검증한 전체 SHA를 설정한 뒤 실행합니다.

```sh
git tag -a "$RELEASE_VERSION" "$VERIFIED_MAIN_SHA" -m "LimbVolume $RELEASE_VERSION"
git push origin "refs/tags/$RELEASE_VERSION"
```

보고서, 발표 자료와 제출 압축 파일에 같은 릴리스 버전 및 링크를 기록합니다. 앱·화면·모델 파일을 별도로 배포하는 경우 실제 포함된 파일의 버전과 [외부 소프트웨어 고지](../THIRD_PARTY_NOTICES.md)를 확인합니다. 소스와 시연 자료에는 배포할 수 있는 합성 예제만 포함합니다.
