# 외부 소프트웨어 고지

MIT 라이선스는 팀이 작성한 코드에 적용합니다. 외부 소프트웨어에는 각 배포본의 라이선스가 적용됩니다.

## 실행 및 학습 의존성

| 소프트웨어 | 사용 버전 | 라이선스 | 사용 범위·출처 |
| --- | --- | --- | --- |
| NumPy | 2.2.6 | BSD-3-Clause 및 배포물 내 고지 | 수치 연산 · https://github.com/numpy/numpy |
| PyTorch | 2.8.0 | BSD-3-Clause 및 배포물 내 고지 | 모델 학습 · https://github.com/pytorch/pytorch |
| Trimesh | 4.6.12 | MIT | 메쉬 교차 검사 · https://github.com/mikedh/trimesh |
| FastAPI | 0.115.12 | MIT | 웹 API · https://github.com/fastapi/fastapi |
| three.js | 0.180.0 | MIT | 브라우저 3D 표시 · https://github.com/mrdoob/three.js |
| Uvicorn | 0.34.2 | BSD-3-Clause | ASGI 서버 · https://github.com/encode/uvicorn |
| python-multipart | 0.0.20 | Apache-2.0 | 업로드 파싱 · https://github.com/Kludex/python-multipart |
| jsonschema | 4.23.0 | MIT | JSON 형식 검사 · https://github.com/python-jsonschema/jsonschema |

웹 빌드는 three.js와 해당 LICENSE를 정적 파일에 함께 복사합니다. Python 의존성 버전은 저장소 루트의 requirements 파일에서 확인할 수 있습니다.

## CI에서 참조하는 도구

GitHub Actions와 브라우저 검증에 사용하는 도구입니다.

- [actions/checkout](https://github.com/actions/checkout) `v7` · MIT
- [actions/setup-python](https://github.com/actions/setup-python) `v7` · MIT
- [actions/setup-node](https://github.com/actions/setup-node) `v7` · MIT
- [actions/upload-artifact](https://github.com/actions/upload-artifact) `v7` · MIT
- [actions/download-artifact](https://github.com/actions/download-artifact) `v8` · MIT
- [Playwright Test](https://github.com/microsoft/playwright) · Apache-2.0 · 브라우저 통합 테스트

공식 README 확인일: 2026-11-23. 이후 구현에서 버전을 바꾸면 workflow와 이 문서를 함께 갱신합니다.
