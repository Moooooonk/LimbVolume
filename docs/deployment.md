# Docker로 웹과 API 실행하기

## 로컬 시연

Docker Engine과 Docker Compose를 준비한 뒤 저장소 루트에서 실행합니다. Compose가 정적 웹을 빌드하고 API와 함께 제공합니다.

```sh
docker compose -f deploy/compose.yaml up --build -d
docker compose -f deploy/compose.yaml ps
```

브라우저에서 `http://127.0.0.1:8000`을 엽니다. 서버 상태는 `http://127.0.0.1:8000/api/health`에서 확인할 수 있습니다. 포트는 호스트의 루프백에만 연결됩니다. 기록은 `limbvolume-records`라는 Compose 볼륨의 `/data/records`에 저장됩니다.

## 다시 시작한 뒤 기록 확인

1. **합성 예제 2개 불러오기**를 눌러 `synthetic-box-a`와 `synthetic-box-b`를 등록합니다.
2. 기록 상세와 3D 메쉬를 엽니다. A를 기준, B를 비교로 선택해 **비교**와 **CSV 내려받기**를 실행합니다. 화면과 CSV에서 1,000 → 1,100 mL, +100 mL, +10%를 확인합니다.
3. `docker compose -f deploy/compose.yaml restart limbvolume`으로 서버를 다시 시작합니다. 상태 API가 응답하면 웹을 새로고침하고, 파일을 다시 올리지 않은 상태에서 목록, 상세, 메쉬, 비교와 CSV를 확인합니다.
4. 컨테이너 재생성까지 확인하려면 아래 명령을 실행한 다음 3번과 같은 방식으로 조회합니다. `down`은 볼륨을 보존합니다.

```sh
docker compose -f deploy/compose.yaml down
docker compose -f deploy/compose.yaml up -d
```

GitHub Actions의 `Docker deployment checks`는 Ubuntu에서 이 이미지를 빌드하고 합성 기록을 등록합니다. 서버 재시작과 컨테이너 재생성 직후에 상세 JSON, OBJ, 비교 JSON과 다운로드 CSV를 재조회해 앞선 응답과 대조합니다.

## 외부 접속 전 준비

현재 배포 설정은 로컬 시연용입니다. 외부 호스팅 전에는 HTTPS, 사용자 인증·권한, 업로드 접근 제한, 저장·백업·삭제 정책을 팀에서 정합니다. 공개 시연에는 합성 예제를 사용합니다. 앱 내보내기와 실기기 검증 범위는 [시연·검증 기록](verification.md)에 정리돼 있습니다.
