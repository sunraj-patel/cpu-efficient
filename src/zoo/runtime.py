"""ONNX Runtime wrapper for the CPU model zoo, plus a latency calibration CLI.

Library use:

    from src.zoo.runtime import ZooModel
    import numpy as np

    m = ZooModel("lgbm_tab", intra_threads=1)
    outputs = m.run(size=32, rng=np.random.default_rng(0))

Calibration CLI (from the project root):

    .venv/bin/python -m src.zoo.runtime                 # all models
    .venv/bin/python -m src.zoo.runtime --models mlp cnn

Size semantics:
  * size_knob "rows" (logreg_tab, lgbm_tab, xgb_tab, rf_pipe, mlp, cnn):
    size is the batch size, 1..64.
  * size_knob "seq_len" (tiny_bert): size is the sequence length, 8..128,
    with batch fixed to 1.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from functools import lru_cache
from pathlib import Path

import numpy as np
import onnxruntime as ort

ROOT = Path(__file__).resolve().parents[2]
MODELS_DIR = ROOT / "models"

_NP_DTYPES = {"float32": np.float32, "int64": np.int64}


@lru_cache(maxsize=None)
def load_manifest(models_dir: str = str(MODELS_DIR)) -> dict:
    """Return {name: entry} from models/manifest.json."""
    data = json.loads((Path(models_dir) / "manifest.json").read_text())
    return {e["name"]: e for e in data["models"]}


def _entry(name: str, models_dir: str = str(MODELS_DIR)) -> dict:
    manifest = load_manifest(models_dir)
    if name not in manifest:
        raise KeyError(f"unknown model {name!r}; available: {sorted(manifest)}")
    return manifest[name]


def check_size(name: str, size: int, models_dir: str = str(MODELS_DIR)) -> None:
    e = _entry(name, models_dir)
    if not (e["size_min"] <= size <= e["size_max"]):
        raise ValueError(
            f"{name}: {e['size_knob']}={size} outside [{e['size_min']}, {e['size_max']}]"
        )


def make_input(name: str, size: int, rng: np.random.Generator,
               models_dir: str = str(MODELS_DIR)) -> dict:
    """Build the ONNX feed dict for model `name` at `size`.

    Tabular/mlp/cnn: {"x": float32 (size, ...)}.
    tiny_bert: {"input_ids": int64 (1, size), "attention_mask": int64 (1, size)}
    with random token ids in [0, vocab_size) and an all-ones mask.
    """
    e = _entry(name, models_dir)
    check_size(name, size, models_dir)
    knob = e["size_knob"]
    feed = {}
    for inp in e["inputs"]:
        dims = []
        for d in inp["shape"]:
            if isinstance(d, int):
                dims.append(d)
            elif knob == "rows" and d == "batch":
                dims.append(size)
            elif knob == "seq_len" and d == "batch":
                dims.append(1)
            elif knob == "seq_len" and d == "seq_len":
                dims.append(size)
            else:
                raise ValueError(f"{name}: cannot resolve dynamic dim {d!r} for {knob}")
        if any(d <= 0 for d in dims):
            raise ValueError(f"{name}: input {inp['name']} has non-positive dims {dims}")
        dtype = _NP_DTYPES[inp["dtype"]]
        if inp["name"] == "input_ids":
            feed[inp["name"]] = rng.integers(0, e["vocab_size"], size=dims, dtype=dtype)
        elif inp["name"] == "attention_mask":
            feed[inp["name"]] = np.ones(dims, dtype=dtype)
        else:
            feed[inp["name"]] = rng.standard_normal(size=dims).astype(dtype)
    return feed


class ZooModel:
    """An ONNX model from the zoo, run on CPU with a fixed thread budget."""

    def __init__(self, name: str, intra_threads: int = 1, models_dir: str | Path = MODELS_DIR):
        self.name = name
        self.models_dir = str(models_dir)
        self.entry = _entry(name, self.models_dir)
        self.path = Path(self.models_dir) / self.entry["file"]

        so = ort.SessionOptions()
        so.intra_op_num_threads = int(intra_threads)
        so.inter_op_num_threads = 1
        so.log_severity_level = 3
        so.add_session_config_entry("session.intra_op.allow_spinning", "0")
        so.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
        self.session = ort.InferenceSession(
            str(self.path), sess_options=so, providers=["CPUExecutionProvider"]
        )

    @property
    def size_knob(self) -> str:
        return self.entry["size_knob"]

    @property
    def size_range(self) -> tuple[int, int]:
        return self.entry["size_min"], self.entry["size_max"]

    def make_input(self, size: int, rng: np.random.Generator) -> dict:
        return make_input(self.name, size, rng, self.models_dir)

    def run(self, size: int, rng: np.random.Generator) -> list[np.ndarray]:
        """Generate an input of the given size and execute the model.

        Returns the list of output arrays in the model's declared output order.
        """
        feed = self.make_input(size, rng)
        return self.session.run(None, feed)


def _calibrate(models, runs: int, warmup: int, threads: int, rng_seed: int) -> list[dict]:
    rows = []
    for name in models:
        row = {"model": name, "error": None, "points": []}
        try:
            zm = ZooModel(name, intra_threads=threads)
            lo, hi = zm.size_range
            mid = (lo + hi) // 2
            rng = np.random.default_rng(rng_seed)
            for size in (lo, mid, hi):
                feed = zm.make_input(size, rng)  # generated outside the timed region
                for _ in range(warmup):
                    zm.session.run(None, feed)
                times = []
                for _ in range(runs):
                    t0 = time.perf_counter_ns()
                    zm.session.run(None, feed)
                    times.append((time.perf_counter_ns() - t0) / 1e6)
                row["points"].append({"size": size, "median_ms": statistics.median(times),
                                      "min_ms": min(times), "max_ms": max(times)})
            row["knob"] = zm.size_knob
            row["file_mb"] = zm.entry.get("size_mb")
        except Exception as exc:  # report and keep going
            row["error"] = f"{type(exc).__name__}: {exc}"
        rows.append(row)
    return rows


def _print_table(rows: list[dict], runs: int, warmup: int, threads: int) -> None:
    print(f"\nCPU latency, intra_op_threads={threads}, inter_op_threads=1, "
          f"sequential, median of {runs} runs after {warmup} warmups\n")
    header = f"{'model':<14}{'knob':<9}{'file MB':>9}  {'min':>16}{'mid':>16}{'max':>16}"
    print(header)
    print("-" * len(header))
    for r in rows:
        if r["error"]:
            print(f"{r['model']:<14}FAILED: {r['error']}")
            continue
        cells = [f"{p['median_ms']:.3f} ms @{p['size']}" for p in r["points"]]
        print(f"{r['model']:<14}{r['knob']:<9}{r['file_mb']:>9.2f}  "
              f"{cells[0]:>16}{cells[1]:>16}{cells[2]:>16}")
    print("\n@N is the size value: batch rows for tabular/mlp/cnn, seq_len for tiny_bert.")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--models", nargs="*", default=None,
                        help="model names (default: all in manifest)")
    parser.add_argument("--runs", type=int, default=30)
    parser.add_argument("--warmup", type=int, default=5)
    parser.add_argument("--threads", type=int, default=1)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args(argv)

    manifest = load_manifest(str(MODELS_DIR))
    models = args.models or list(manifest)
    rows = _calibrate(models, args.runs, args.warmup, args.threads, args.seed)
    _print_table(rows, args.runs, args.warmup, args.threads)
    failed = [r["model"] for r in rows if r["error"]]
    if failed:
        print(f"\nfailed: {', '.join(failed)}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
