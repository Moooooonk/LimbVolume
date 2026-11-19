# 합성 다리 형태 예제

이 폴더의 형상은 수식과 난수로 생성한 데모 데이터다. 실제 대상자, 촬영 영상, 임상 측정값을 포함하지 않는다. `body_site: leg`는 파일 연동을 위한 부위 구분이며 사람의 다리를 스캔했다는 뜻은 아니다.

| 파일 | 내용 |
|---|---|
| `partial-a.json`, `partial-b.json` | ROI 정렬된 부분 스캔 포인트 |
| `complete-a.json`·`.obj`, `complete-b.json`·`.obj` | 생성 당시의 완전 형상과 부피 정답 |
| `synthetic-reconstructed-a.json`·`.obj` | 부분 관측 a를 학습 모델로 복원한 결과 |
| `synthetic-reconstructed-b.json`·`.obj` | 부분 관측 b를 학습 모델로 복원한 결과 |
| `synthetic-reconstructed-*.qc.json` | 관측 비율과 계산 시간 등 별도 진단 정보 |

a와 b는 같은 원본 형상, 길이, ROI를 사용한다. b의 반지름을 1.05배로 늘렸으므로 완전 메쉬의 부피는 1.1025배다. 같은 관측 방향으로 부분 스캔을 만들고 표준편차 0.5 mm의 노이즈를 더했다. 이는 실제 시간에 따른 부종 변화를 재현한 실험이 아니라 파일 비교 기능을 확인하기 위한 수학적 예제다.

웹에서는 `complete-a.json`과 `complete-a.obj` 또는 `synthetic-reconstructed-a.json`과 같은 이름의 OBJ를 한 쌍으로 올린다. `partial-*.json`과 `*.qc.json`은 업로드용 측정 메타데이터 형식과 다르다.

다른 폴더에 예제를 다시 생성하려면 저장소 루트에서 실행한다.

```bash
python -m ai.make_examples --output outputs/new-synthetic-limb
```

포함된 합성 데모 모델만으로 실제 팔·다리의 측정 정확도를 주장할 수 없다. 실제 적용에서는 ROI·축 정렬, 움직임, 촬영 품질, GT 부피, 대상자 분리 평가를 별도로 확인해야 한다.
