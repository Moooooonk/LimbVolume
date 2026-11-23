# 외부 소프트웨어 고지

MIT 라이선스는 팀이 작성한 코드에 적용합니다. 외부 소프트웨어에는 각 배포본의 라이선스가 적용됩니다.

## 도입 시 기록할 항목

새 의존성을 추가하면 실제로 사용하는 배포본을 기준으로 아래 항목을 확인합니다.

| 항목 | 기록 내용 |
| --- | --- |
| 이름·버전 | 실제 사용한 패키지와 버전 |
| 출처 | 공식 저장소 또는 배포 페이지 |
| 사용 범위 | 호출만 하는지, 소스·바이너리를 함께 배포하는지 |
| 라이선스 | 해당 버전의 LICENSE 원문 기준 |
| 고지 | 원저작권 표시, 라이선스 전문, 추가 NOTICE |

NumPy와 PyTorch의 BSD-3-Clause 고지 등은 사용 버전을 정한 뒤 해당 배포물의 LICENSE에서 가져옵니다. 배포에 포함되는 의존성과 모델에는 추가 조건이 있는지도 확인합니다.

## CI에서 참조하는 도구

GitHub Actions와 브라우저 검증에 사용하는 도구입니다.

- [actions/checkout](https://github.com/actions/checkout) `v7` · MIT
- [actions/setup-python](https://github.com/actions/setup-python) `v7` · MIT
- [actions/setup-node](https://github.com/actions/setup-node) `v7` · MIT
- [actions/upload-artifact](https://github.com/actions/upload-artifact) `v7` · MIT
- [actions/download-artifact](https://github.com/actions/download-artifact) `v8` · MIT
- [Playwright Test](https://github.com/microsoft/playwright) · Apache-2.0 · 브라우저 통합 테스트

공식 README 확인일: 2026-11-23. 이후 구현에서 버전을 바꾸면 workflow와 이 문서를 함께 갱신합니다.
