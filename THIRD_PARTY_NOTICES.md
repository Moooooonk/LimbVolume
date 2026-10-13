# 외부 소프트웨어 고지

현재 실행 코드는 Python 표준 라이브러리만 사용합니다. 외부 라이브러리의 소스·바이너리·모델 가중치는 포함되어 있지 않습니다.

## 도입 시 기록할 항목

제안서에 적은 NumPy·PyTorch 등은 구현 단계에서 사용할 버전을 정한 뒤 아래 형식으로 기록합니다. MIT는 팀이 작성한 코드에 적용하며, 외부 소프트웨어에는 각각의 라이선스가 유지됩니다.

| 항목 | 기록 내용 |
| --- | --- |
| 이름·버전 | 실제 사용한 패키지와 버전 |
| 출처 | 공식 저장소 또는 배포 페이지 |
| 사용 범위 | 호출만 하는지, 소스·바이너리를 함께 배포하는지 |
| 라이선스 | 해당 버전의 LICENSE 원문 기준 |
| 고지 | 원저작권 표시, 라이선스 전문, 추가 NOTICE |

NumPy와 PyTorch의 BSD-3-Clause 고지 등은 사용 버전을 정한 뒤 해당 배포물의 LICENSE에서 가져옵니다. 배포에 포함되는 의존성과 모델에는 추가 조건이 있는지도 확인합니다.

## CI에서 참조하는 도구

다음 GitHub Actions는 GitHub 실행 환경에서 호출합니다. 이 저장소에는 해당 도구의 소스나 실행 파일이 포함되어 있지 않습니다.

- [actions/checkout](https://github.com/actions/checkout) `v7` · MIT
- [actions/setup-python](https://github.com/actions/setup-python) `v7` · MIT

공식 README 확인일: 2026-10-10. 이후 구현에서 버전을 바꾸면 workflow와 이 문서를 함께 갱신합니다.
