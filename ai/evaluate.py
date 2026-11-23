"""Held-out synthetic-shape evaluation against periodic linear interpolation."""

from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
from hashlib import sha256
import json
import platform
from pathlib import Path
import time
import numpy as np

from ai.geometry import grid_volume_ml, interpolate_grid
from ai.infer import DEFAULT_MODEL, RadialMLP
from ai.synthetic import complete_shape, partial_observation, split_shape_ids


COVERAGE_LEVELS = (90, 135, 180, 225, 270)
NOISE_STD_MM = 0.5
EVALUATION_VIEW_START = 1000


def held_out_shapes(model, training):
    """Verify the manifest agrees with the synthetic run that produced the model."""
    if not isinstance(training, dict):
        raise ValueError("training record must be a JSON object")
    splits = training.get("split_shape_ids", {})
    split_names = ("train", "validation", "test")
    if not isinstance(splits, dict) or set(splits) != set(split_names):
        raise ValueError("training record must contain train, validation and test splits")
    if any(
        not isinstance(ids, list) or any(type(shape_id) is not int for shape_id in ids)
        for ids in splits.values()
    ):
        raise ValueError("training record shape IDs must be lists of integers")
    groups = [set(splits[name]) for name in split_names]
    if sum(map(len, groups)) != len(set.union(*groups)):
        raise ValueError("original shape IDs overlap between splits")

    embedded = model.model.get("training")
    if not isinstance(embedded, dict) or not embedded or any(
        training.get(key) != value for key, value in embedded.items()
    ):
        raise ValueError("training record does not match the model training metadata")
    seed, shape_count = embedded.get("seed"), embedded.get("shape_count")
    if (
        embedded.get("data_kind") != "synthetic"
        or embedded.get("generator") != "ai.synthetic.complete_shape-v1"
        or embedded.get("split_unit") != "original_complete_shape_id"
        or type(seed) is not int or seed < 0
        or type(shape_count) is not int or shape_count < 20
    ):
        raise ValueError("unsupported synthetic training metadata")
    if splits != split_shape_ids(shape_count, seed):
        raise ValueError("training split IDs do not match the recorded seed and shape count")
    return seed, splits["test"]


def evaluate(model_path, training_path, output_dir, views=3):
    if views < 1:
        raise ValueError("views must be positive")
    model = RadialMLP(model_path)
    training_bytes = Path(training_path).read_bytes()
    training = json.loads(training_bytes.decode("utf-8"))
    seed, test_shape_ids = held_out_shapes(model, training)
    rows = []
    first_id = test_shape_ids[0]
    warm_length, warm_full = complete_shape(first_id, seed)
    warm_obs, warm_mask = partial_observation(warm_full, first_id, 0, 180, seed)
    for _ in range(20):
        grid_volume_ml(model.predict(warm_obs, warm_mask, warm_length), warm_length)
        grid_volume_ml(interpolate_grid(warm_obs, warm_mask), warm_length)
    for coverage in COVERAGE_LEVELS:
        for shape_id in test_shape_ids:
            length, full = complete_shape(shape_id, seed)
            gt_ml = grid_volume_ml(full, length)
            for view_id in range(views):
                observed, mask = partial_observation(
                    full, shape_id, view_id + EVALUATION_VIEW_START,
                    coverage_deg=coverage, seed=seed, noise_std_mm=NOISE_STD_MM,
                )
                for method in ("mlp", "interpolation"):
                    start = time.perf_counter()
                    predicted = (model.predict(observed, mask, length) if method == "mlp"
                                 else interpolate_grid(observed, mask))
                    volume = grid_volume_ml(predicted, length)
                    milliseconds = (time.perf_counter() - start) * 1000
                    error = np.abs(predicted - full)
                    rows.append({"shape_id": shape_id, "view_id": view_id,
                                 "coverage_degrees": coverage, "observed_fraction": float(mask.mean()),
                                 "method": method, "ground_truth_ml": gt_ml, "predicted_ml": volume,
                                 "volume_ape_percent": abs(volume - gt_ml) / gt_ml * 100,
                                 "all_bins_mae_mm": float(error.mean()),
                                 "missing_bins_mae_mm": float(error[~mask].mean()),
                                 "inference_and_mesh_ms": milliseconds})
    summaries = []
    for coverage in COVERAGE_LEVELS:
        for method in ("mlp", "interpolation"):
            matching = [row for row in rows if row["coverage_degrees"] == coverage and row["method"] == method]
            timings = [row["inference_and_mesh_ms"] for row in matching]
            summaries.append({"coverage_degrees": coverage, "method": method,
                              "original_shapes": len(test_shape_ids), "partial_scans": len(matching),
                              "mean_observed_percent": float(np.mean([row["observed_fraction"] for row in matching]) * 100),
                              "volume_mape_percent": float(np.mean([row["volume_ape_percent"] for row in matching])),
                              "missing_mae_mm": float(np.mean([row["missing_bins_mae_mm"] for row in matching])),
                              "median_inference_and_mesh_ms": float(np.median(timings)),
                              "p95_inference_and_mesh_ms": float(np.percentile(timings, 95))})
    summary = {"evaluated_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
               "model_version": model.model["model_version"], "data_kind": "synthetic",
               "ground_truth": "closed mesh constructed from the generated complete 16x16 radial grid",
               "model_sha256": sha256(Path(model_path).read_bytes()).hexdigest(),
               "training_sha256": sha256(training_bytes).hexdigest(),
               "seed": seed, "coverage_levels_degrees": COVERAGE_LEVELS,
               "evaluation_view_start": EVALUATION_VIEW_START,
               "noise_std_mm": NOISE_STD_MM, "views_per_shape_per_coverage": views,
               "split_unit": "original_complete_shape_id", "outlier_exclusion": "none",
               "platform": platform.platform(), "processor": platform.processor(),
               "python": platform.python_version(), "numpy": np.__version__, "results": summaries}
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    with (output / "synthetic-cases.csv").open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (output / "synthetic-summary.json").write_text(
        json.dumps(summary, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    lines = ["# 합성 형상 복원 평가", "",
             "같은 부분 관측에서 MLP와 선형 보간으로 복원한 체적을 완전 형상의 체적과 비교했습니다.", "",
             f"- 모델 `{model.model['model_version']}`, 평가 원본 형상 {len(test_shape_ids)}개",
             f"- 각도마다 형상당 부분 관측 {views}회, 각도당 {len(test_shape_ids) * views}회, 전체 {len(COVERAGE_LEVELS) * len(test_shape_ids) * views:,}회",
             f"- 반지름 관측 노이즈의 표준편차 {NOISE_STD_MM} mm. 모든 시험 사례를 집계했습니다.", "",
             "| 관측 각도 | 방법 | 관측 격자 비율 | 체적 MAPE | 미관측 반지름 MAE | 복원·체적 계산 중앙값 |",
             "|---:|---|---:|---:|---:|---:|"]
    for item in summaries:
        name = "MLP" if item["method"] == "mlp" else "주기적 선형 보간"
        lines.append(f"| {item['coverage_degrees']}° | {name} | {item['mean_observed_percent']:.1f}% | "
                     f"{item['volume_mape_percent']:.2f}% | {item['missing_mae_mm']:.2f} mm | "
                     f"{item['median_inference_and_mesh_ms']:.3f} ms |")
    by_condition = {(item["coverage_degrees"], item["method"]): item for item in summaries}
    improved = [str(coverage) + "°" for coverage in COVERAGE_LEVELS if
                by_condition[(coverage, "mlp")]["volume_mape_percent"] <
                by_condition[(coverage, "interpolation")]["volume_mape_percent"]]
    other = [str(coverage) + "°" for coverage in COVERAGE_LEVELS if
             by_condition[(coverage, "mlp")]["volume_mape_percent"] >=
             by_condition[(coverage, "interpolation")]["volume_mape_percent"]]
    lines += [""]
    if improved:
        lines.append(f"MLP의 체적 MAPE는 {', '.join(improved)}에서 더 낮았습니다.")
    if other:
        lines.append(f"{', '.join(other)}에서는 보간의 체적 MAPE가 더 낮거나 같았습니다.")
    lines += ["", "## 평가 방법", "",
              "정답 체적은 합성 완전 형상의 16×16 반지름 격자로 만든 폐곡면 메쉬에서 계산했습니다. 두 방법에 ROI와 중심축이 정렬된 동일한 반지름 격자와 관측 마스크를 입력했습니다. 보간은 각도 방향의 주기적 선형 보간과 길이 방향의 선형 보간을 사용했습니다.", "",
              "체적 MAPE는 각 부분 관측에서 정답 대비 절대백분율오차를 계산한 뒤 평균한 값입니다. 미관측 반지름 MAE는 사례마다 가려진 칸의 절대 오차를 평균한 뒤 사례 간 평균을 구했습니다.", "",
              "처리 시간은 두 방법을 각각 예열한 뒤 복원, 메쉬 생성, 체적 계산에 걸린 경과 시간을 잰 값입니다. 원시 스캔과 점군 격자화, 파일 입출력, 모델 로딩, 앱 화면 갱신은 측정 범위 밖입니다.", "",
              "이번 결과는 같은 합성 생성 규칙에서 학습과 평가를 분리해 얻었습니다. 실제 촬영의 움직임, 축 정렬 오차와 물 변위법 기준의 체적 정확도는 실측 자료로 별도 검증해야 합니다.",
              "", "## 다시 실행", "", "```bash", "python -m ai.evaluate --output outputs/recheck-evaluation", "```", "",
              "사례별 수치는 `synthetic-cases.csv`에 기록했습니다. `synthetic-summary.json`에는 실행 시각, 모델·학습 기록의 SHA-256, 평가 설정과 처리 시간의 95백분위수를 담았습니다."]
    (output / "RESULTS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default=str(DEFAULT_MODEL))
    parser.add_argument("--training", default=str(Path(__file__).parent / "artifacts" / "training.json"))
    parser.add_argument("--output", default="outputs/evaluation")
    parser.add_argument("--views", type=int, default=3)
    args = parser.parse_args()
    if args.views < 1:
        parser.error("views must be positive")
    evaluate(args.model, args.training, args.output, args.views)


if __name__ == "__main__":
    main()
