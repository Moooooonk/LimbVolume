"""Train a small CPU MLP on independently generated synthetic shapes."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import time
import numpy as np

from ai import MODEL_FORMAT, PROFILES, ANGLES
from ai.geometry import features_from_grid, grid_volume_ml
from ai.infer import RadialMLP
from ai.synthetic import complete_shape, partial_observation, split_shape_ids, training_arrays


def export_model(network, destination, version, training):
    import torch
    layers = []
    modules = list(network.children())
    for index, module in enumerate(modules):
        if isinstance(module, torch.nn.Linear):
            activation = "relu" if index + 1 < len(modules) and isinstance(modules[index + 1], torch.nn.ReLU) else "linear"
            layers.append({"weights": module.weight.detach().cpu().numpy().astype(float).tolist(),
                           "bias": module.bias.detach().cpu().numpy().astype(float).tolist(),
                           "activation": activation})
    model = {"format": MODEL_FORMAT, "profiles": PROFILES, "angles": ANGLES,
             "radius_scale_mm": 100, "length_scale_mm": 500, "min_radius_mm": 5,
             "max_radius_mm": 150, "model_version": version, "layers": layers,
             "training": training}
    Path(destination).write_text(json.dumps(model, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


def train(args):
    import torch
    torch.set_num_threads(args.threads)
    torch.manual_seed(args.seed)
    np.random.seed(args.seed)
    torch.use_deterministic_algorithms(True)
    split = split_shape_ids(args.shapes, args.seed)
    x, y, mask = training_arrays(split["train"], args.views, args.seed)
    xv, yv, mv = training_arrays(split["validation"], args.views, args.seed)
    xt, yt, mt = torch.from_numpy(x), torch.from_numpy(y), torch.from_numpy(mask)
    xvt, yvt, mvt = torch.from_numpy(xv), torch.from_numpy(yv), torch.from_numpy(mv)
    network = torch.nn.Sequential(torch.nn.Linear(513, 96), torch.nn.ReLU(),
                                  torch.nn.Linear(96, 96), torch.nn.ReLU(),
                                  torch.nn.Linear(96, 256))
    optimizer = torch.optim.AdamW(network.parameters(), lr=args.learning_rate, weight_decay=1e-5)
    scheduler = torch.optim.lr_scheduler.StepLR(optimizer, step_size=60, gamma=0.6)

    def objective(prediction, target, valid):
        weight = torch.where(valid, 0.15, 1.0)
        return (((prediction - target) ** 2) * weight).sum() / weight.sum()

    best_loss, best_state, best_epoch = float("inf"), None, 0
    history = []
    start = time.perf_counter()
    for epoch in range(1, args.epochs + 1):
        network.train()
        order = torch.randperm(len(xt))
        train_loss, count = 0.0, 0
        for indices in order.split(args.batch_size):
            optimizer.zero_grad(set_to_none=True)
            loss = objective(network(xt[indices]), yt[indices], mt[indices])
            loss.backward()
            optimizer.step()
            train_loss += float(loss.detach()) * len(indices)
            count += len(indices)
        network.eval()
        with torch.no_grad():
            val_loss = float(objective(network(xvt), yvt, mvt))
        if val_loss < best_loss:
            best_loss = val_loss
            best_state = {key: value.detach().clone() for key, value in network.state_dict().items()}
            best_epoch = epoch
        if epoch == 1 or epoch % 10 == 0 or epoch == args.epochs:
            history.append({"epoch": epoch, "train_loss": train_loss / count, "validation_loss": val_loss})
            print(f"epoch {epoch:3d} train={train_loss / count:.6f} val={val_loss:.6f}", flush=True)
        scheduler.step()
    elapsed = time.perf_counter() - start
    network.load_state_dict(best_state)
    network.eval()
    destination = Path(args.output)
    destination.mkdir(parents=True, exist_ok=True)
    trained_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    version = f"synthetic-demo-{args.seed}-e{best_epoch}"
    summary = {"data_kind": "synthetic", "generator": "ai.synthetic.complete_shape-v1",
               "seed": args.seed, "shape_count": args.shapes, "views_per_shape": args.views,
               "split_counts": {name: len(ids) for name, ids in split.items()},
               "split_unit": "original_complete_shape_id", "epochs_run": args.epochs,
               "selected_epoch": best_epoch, "selected_validation_loss": best_loss,
               "elapsed_seconds": elapsed, "trained_at_utc": trained_at,
               "torch_version": torch.__version__, "numpy_version": np.__version__,
               "architecture": [513, 96, 96, 256], "loss": "missing MSE + 0.15-weight observed MSE"}
    export_model(network, destination / "demo-model.json", version, summary)
    (destination / "training.json").write_text(json.dumps({**summary, "split_shape_ids": split,
                  "history": history}, indent=2) + "\n", encoding="utf-8")
    shape_id = split["test"][0]
    length, full = complete_shape(shape_id, args.seed)
    observed, valid = partial_observation(full, shape_id, 0, coverage_deg=180, seed=args.seed)
    features = features_from_grid(observed, valid, length)
    inference = RadialMLP(destination / "demo-model.json")
    predicted = inference.predict(observed, valid, length)
    with torch.no_grad():
        raw_torch = network(torch.tensor(features, dtype=torch.float32)).numpy()
    torch_radii = np.clip(raw_torch * 100, 5, 150).reshape(PROFILES, ANGLES)
    torch_radii[valid] = observed[valid]
    parity = float(np.max(np.abs(torch_radii - predicted)))
    if parity > 0.002:
        raise RuntimeError(f"JSON inference parity failed: {parity} mm")
    golden = {"features": features.tolist(), "length_mm": length,
              "observed_radii_mm": observed.ravel().tolist(), "mask": valid.ravel().astype(int).tolist(),
              "expected_radii_mm": predicted.ravel().tolist(),
              "expected_volume_ml": grid_volume_ml(predicted, length), "tolerance_mm": 0.002,
              "shape_id": shape_id, "pytorch_numpy_max_difference_mm": parity}
    (destination / "golden.json").write_text(json.dumps(golden, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({**summary, "pytorch_numpy_max_difference_mm": parity}, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--shapes", type=int, default=1000)
    parser.add_argument("--views", type=int, default=3)
    parser.add_argument("--epochs", type=int, default=180)
    parser.add_argument("--batch-size", type=int, default=128)
    parser.add_argument("--learning-rate", type=float, default=0.003)
    parser.add_argument("--threads", type=int, default=2)
    parser.add_argument("--seed", type=int, default=20261012)
    parser.add_argument("--output", default=str(Path(__file__).parent / "artifacts"))
    args = parser.parse_args()
    if args.epochs < 1 or args.views < 1 or args.threads < 1 or args.batch_size < 1:
        parser.error("epochs, views, threads and batch-size must be positive")
    train(args)


if __name__ == "__main__":
    main()
