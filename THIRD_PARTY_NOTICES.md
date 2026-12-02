# 외부 소프트웨어 고지

팀이 작성한 코드와 수업용 합성 모델·예제에는 저장소의 [MIT 라이선스](LICENSE)를 적용합니다. 아래 표는 프로젝트에서 직접 지정한 외부 패키지와 사용 범위입니다. 외부 패키지의 저작권 표시와 라이선스 전문은 각 배포본에 들어 있습니다.

## Python 패키지

| 패키지 | 버전 | 프로젝트 라이선스 | 사용 범위 |
| --- | --- | --- | --- |
| [FastAPI](https://pypi.org/project/fastapi/0.115.12/) | 0.115.12 | MIT | 기록 업로드·조회·비교 API |
| [Uvicorn](https://pypi.org/project/uvicorn/0.34.2/) | 0.34.2 | BSD-3-Clause | API 서버 실행 |
| [python-multipart](https://pypi.org/project/python-multipart/0.0.20/) | 0.0.20 | Apache-2.0 | 측정 JSON·OBJ 업로드 요청 파싱 |
| [jsonschema](https://pypi.org/project/jsonschema/4.23.0/) | 4.23.0 | MIT | 측정 JSON의 필드와 형식 검증 |
| [NumPy](https://pypi.org/project/numpy/2.2.6/) | 2.2.6 | BSD-3-Clause | 반지름 격자 계산, 모델 추론·평가 |
| [Trimesh](https://pypi.org/project/trimesh/4.6.12/) | 4.6.12 | MIT | 테스트에서 폐곡면 체적 계산값을 교차 검증 |
| [HTTPX](https://pypi.org/project/httpx/0.28.1/) | 0.28.1 | BSD-3-Clause | 시연 도구의 HTTP 요청과 API 테스트 |
| [pytest](https://pypi.org/project/pytest/8.3.5/) | 8.3.5 | MIT | Python 테스트 실행 |
| [PyTorch](https://pypi.org/project/torch/2.8.0/) | 2.8.0 | BSD-3-Clause | 합성 모델 학습, NumPy 추론 결과 대조 |

Docker 실행 이미지에는 [requirements.txt](requirements.txt)의 패키지와 그 의존성을 설치합니다. 개발 환경은 [requirements-dev.txt](requirements-dev.txt)로 HTTPX와 pytest를 추가하고, 재학습 환경은 [requirements-ai.txt](requirements-ai.txt)로 PyTorch를 설치합니다.

NumPy와 PyTorch의 바이너리 배포본에는 함께 빌드된 구성요소의 별도 고지도 들어 있습니다. 검증에 사용한 Windows 배포본에서 NumPy의 고지는 `numpy-2.2.6.dist-info/LICENSE.txt`, PyTorch CPU판의 고지는 `torch-2.8.0+cpu.dist-info/LICENSE`와 `NOTICE`에 있습니다. 다른 플랫폼의 바이너리 고지는 해당 설치본에서 확인할 수 있습니다.

## 웹 배포 파일

three.js 0.180.0(MIT)은 브라우저에서 OBJ를 읽고 메쉬를 표시·회전하는 데 사용합니다. 웹 빌드는 three.js 모듈, OBJLoader, OrbitControls와 함께 원본 라이선스를 `web/dist/vendor/three/LICENSE`에 복사합니다. Docker 이미지에서도 같은 정적 파일을 제공합니다. 원저작권 표시는 `Copyright © 2010-2025 three.js authors`입니다. [three.js r180 라이선스](https://github.com/mrdoob/three.js/blob/r180/LICENSE) · [빌드 스크립트](web/scripts/build.mjs)

## 빌드·검증 도구

- Playwright Test 1.65.1(Apache-2.0)과 Chromium으로 iOS 앱 내보내기 파일의 웹 등록과 CSV 다운로드를 검사합니다. Playwright는 웹 개발 의존성으로 설치합니다. [Playwright](https://github.com/microsoft/playwright) · [npm 잠금 파일](web/package-lock.json)
- iOS 앱은 Apple SDK의 ARKit 등을 사용하며, Xcode 프로젝트는 XcodeGen(MIT)으로 생성합니다. 프로젝트에 지정한 XcodeGen 최소 버전은 2.40.0입니다. [XcodeGen 라이선스](https://github.com/yonaskolb/XcodeGen/blob/master/LICENSE) · [iOS 프로젝트 설정](ios/project.yml)
- GitHub Actions에서 호출하는 액션은 각각 MIT 라이선스를 따릅니다. [checkout v7](https://github.com/actions/checkout/tree/v7) · [setup-python v7](https://github.com/actions/setup-python/tree/v7) · [setup-node v7](https://github.com/actions/setup-node/tree/v7) · [upload-artifact v7](https://github.com/actions/upload-artifact/tree/v7) · [download-artifact v8](https://github.com/actions/download-artifact/tree/v8)
