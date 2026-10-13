# LimbVolume

림프부종 경과 관찰을 위한 부분 스캔·AI 형상 복원·체적 기록 비교 수업 프로젝트입니다.

## 이번 반영

- 최초 검토 목표일: 2026-10-12
- 조정된 반영일: 2026-10-13 (박현준 담당분)
- 담당: 박현준
- 코드 묶음: 2/20 · 저장소와 공통 규격

전체 코드를 미리 구현하고 기능의 의존 순서에 따라 나눠 반영합니다. 날짜는 팀 검토·반영 계획이며, 커밋에는 실제 작업한 시각을 사용합니다.

## 현재 들어 있는 파일

| 위치 | 파일 수 |
|---|---:|
| `.gitattributes` | 1 |
| `.github/` | 3 |
| `.gitignore` | 1 |
| `CONTRIBUTING.md` | 1 |
| `LICENSE` | 1 |
| `THIRD_PARTY_NOTICES.md` | 1 |
| `ai/` | 1 |
| `api/` | 1 |
| `docs/` | 1 |
| `examples/` | 5 |
| `ios/` | 1 |
| `schemas/` | 1 |
| `tests/` | 1 |
| `tools/` | 1 |
| `web/` | 1 |

## 확인

저장소 루트에서 실행합니다.

```text
python tools/check_examples.py
python -m unittest discover -s tests -v
```

협업은 각자의 기능 브랜치에서 진행하고 상대 리뷰 후 main에 병합합니다. 외부 라이브러리 고지는 `THIRD_PARTY_NOTICES.md`에서 확인합니다.
