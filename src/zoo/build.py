"""Build the CPU model zoo: train or create each model and export it to ONNX.

Run from the project root:

    .venv/bin/python -m src.zoo.build

Outputs go to models/<name>.onnx plus models/manifest.json.
All exported models use a dynamic batch axis and a float32 input named "x"
(tiny_bert uses int64 "input_ids" and "attention_mask" with dynamic batch and
sequence length instead).
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
MODELS_DIR = ROOT / "models"
SEED = 0
OPSET = 15  # onnxmltools converters support up to opset 15

TAB_ROWS_MIN, TAB_ROWS_MAX = 1, 64
SEQ_MIN, SEQ_MAX = 8, 128
BERT_VOCAB = 8000


def _tab_data(n_features: int, n_samples: int = 6000):
    """Synthetic tabular classification data with a fixed seed."""
    from sklearn.datasets import make_classification
    from sklearn.model_selection import train_test_split

    X, y = make_classification(
        n_samples=n_samples,
        n_features=n_features,
        n_informative=n_features // 2,
        n_redundant=n_features // 8,
        n_classes=4,
        random_state=SEED,
    )
    X = X.astype(np.float32)
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.2, random_state=SEED)
    return Xtr, Xte, ytr, yte


def _sk_to_onnx(model, n_features: int, out_path: Path):
    from skl2onnx import convert_sklearn
    from skl2onnx.common.data_types import FloatTensorType

    onx = convert_sklearn(
        model,
        name=out_path.stem,
        initial_types=[("x", FloatTensorType([None, n_features]))],
        options={id(model): {"zipmap": False}},
        target_opset=OPSET,
    )
    out_path.write_bytes(onx.SerializeToString())


def _check_tab(model, Xte, yte, n_features, out_path: Path, label: str):
    """Compare the ONNX output with the sklearn model on a few rows."""
    import onnxruntime as ort

    sess = ort.InferenceSession(str(out_path), providers=["CPUExecutionProvider"])
    rows = Xte[:8]
    proba_ref = model.predict_proba(rows)
    outs = sess.run(None, {"x": rows})
    proba_onnx = outs[-1]
    if isinstance(proba_onnx, list):  # zipmap-style output, should not happen
        raise RuntimeError("unexpected ZipMap output")
    proba_onnx = np.asarray(proba_onnx, dtype=np.float32)
    max_diff = float(np.max(np.abs(proba_ref - proba_onnx)))
    acc = float(np.mean(model.predict(Xte) == yte))
    print(f"  [{label}] holdout acc={acc:.3f}  max|proba diff| vs onnx={max_diff:.2e}")
    return acc, max_diff


def build_logreg_tab(out_dir: Path) -> dict:
    from sklearn.linear_model import LogisticRegression

    F = 32
    Xtr, Xte, ytr, yte = _tab_data(F)
    model = LogisticRegression(max_iter=2000, random_state=SEED).fit(Xtr, ytr)
    path = out_dir / "logreg_tab.onnx"
    _sk_to_onnx(model, F, path)
    acc, diff = _check_tab(model, Xte, yte, F, path, "logreg_tab")
    return dict(
        file="logreg_tab.onnx", family="sklearn_linear", size_knob="rows",
        size_min=TAB_ROWS_MIN, size_max=TAB_ROWS_MAX, n_features=F,
        notes=f"sklearn LogisticRegression, {F} features, 4 classes, trained on "
              f"synthetic make_classification (seed {SEED}). holdout acc {acc:.3f}.",
    )


def build_rf_pipe(out_dir: Path) -> dict:
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import StandardScaler

    F = 64
    Xtr, Xte, ytr, yte = _tab_data(F)
    model = Pipeline([
        ("scale", StandardScaler()),
        ("rf", RandomForestClassifier(n_estimators=200, max_depth=12,
                                      n_jobs=-1, random_state=SEED)),
    ]).fit(Xtr, ytr)
    path = out_dir / "rf_pipe.onnx"
    _sk_to_onnx(model, F, path)
    acc, diff = _check_tab(model, Xte, yte, F, path, "rf_pipe")
    return dict(
        file="rf_pipe.onnx", family="sklearn_forest", size_knob="rows",
        size_min=TAB_ROWS_MIN, size_max=TAB_ROWS_MAX, n_features=F,
        notes=f"sklearn Pipeline(StandardScaler, RandomForest 200 trees, depth 12), "
              f"{F} features, 4 classes. holdout acc {acc:.3f}.",
    )


def build_lgbm_tab(out_dir: Path) -> dict:
    import lightgbm as lgb
    import onnxmltools
    from onnxmltools.convert.common.data_types import FloatTensorType

    F = 64
    Xtr, Xte, ytr, yte = _tab_data(F)
    model = lgb.LGBMClassifier(n_estimators=300, learning_rate=0.1, num_leaves=31,
                               random_state=SEED, verbose=-1).fit(Xtr, ytr)
    onx = onnxmltools.convert_lightgbm(
        model, name="lgbm_tab",
        initial_types=[("x", FloatTensorType([None, F]))],
        zipmap=False, target_opset=OPSET,
    )
    path = out_dir / "lgbm_tab.onnx"
    path.write_bytes(onx.SerializeToString())
    acc, diff = _check_tab(model, Xte, yte, F, path, "lgbm_tab")
    return dict(
        file="lgbm_tab.onnx", family="gbdt_lightgbm", size_knob="rows",
        size_min=TAB_ROWS_MIN, size_max=TAB_ROWS_MAX, n_features=F,
        notes=f"LightGBM LGBMClassifier, 300 trees, {F} features, 4 classes, "
              f"converted with onnxmltools. holdout acc {acc:.3f}.",
    )


def build_xgb_tab(out_dir: Path) -> dict:
    import onnxmltools
    import xgboost as xgb
    from onnxmltools.convert.common.data_types import FloatTensorType

    F = 64
    Xtr, Xte, ytr, yte = _tab_data(F)
    model = xgb.XGBClassifier(n_estimators=300, max_depth=6, learning_rate=0.1,
                              random_state=SEED, n_jobs=1).fit(Xtr, ytr)
    onx = onnxmltools.convert_xgboost(
        model, name="xgb_tab",
        initial_types=[("x", FloatTensorType([None, F]))],
        target_opset=OPSET,
    )
    path = out_dir / "xgb_tab.onnx"
    path.write_bytes(onx.SerializeToString())
    acc, diff = _check_tab(model, Xte, yte, F, path, "xgb_tab")
    return dict(
        file="xgb_tab.onnx", family="gbdt_xgboost", size_knob="rows",
        size_min=TAB_ROWS_MIN, size_max=TAB_ROWS_MAX, n_features=F,
        notes=f"XGBoost XGBClassifier, 300 trees, depth 6, {F} features, 4 classes, "
              f"converted with onnxmltools. holdout acc {acc:.3f}.",
    )


def _torch_export(model, dummy, path: Path, input_names, output_names, dynamic_axes):
    import torch

    model.eval()
    with torch.no_grad():
        torch.onnx.export(
            model, dummy, str(path),
            input_names=input_names, output_names=output_names,
            dynamic_axes=dynamic_axes, opset_version=OPSET,
            dynamo=False, do_constant_folding=True,
        )


def build_mlp(out_dir: Path) -> dict:
    import torch
    from torch import nn

    torch.manual_seed(SEED)
    model = nn.Sequential(
        nn.Linear(128, 512), nn.ReLU(),
        nn.Linear(512, 512), nn.ReLU(),
        nn.Linear(512, 10),
    )
    path = out_dir / "mlp.onnx"
    dummy = torch.randn(4, 128)
    _torch_export(model, dummy, path, ["x"], ["logits"],
                  {"x": {0: "batch"}, "logits": {0: "batch"}})
    return dict(
        file="mlp.onnx", family="torch_mlp", size_knob="rows",
        size_min=TAB_ROWS_MIN, size_max=TAB_ROWS_MAX, n_features=128,
        notes="torch MLP 128->512->512->10 with ReLU, random init (seed 0). "
              "Latency-only: weights are not trained.",
    )


def build_cnn(out_dir: Path) -> dict:
    import torch
    from torch import nn

    torch.manual_seed(SEED)
    model = nn.Sequential(
        nn.Conv2d(3, 32, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2),   # 16x16
        nn.Conv2d(32, 64, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2),  # 8x8
        nn.Flatten(),
        nn.Linear(64 * 8 * 8, 10),
    )
    path = out_dir / "cnn.onnx"
    dummy = torch.randn(4, 3, 32, 32)
    _torch_export(model, dummy, path, ["x"], ["logits"],
                  {"x": {0: "batch"}, "logits": {0: "batch"}})
    return dict(
        file="cnn.onnx", family="torch_cnn", size_knob="rows",
        size_min=TAB_ROWS_MIN, size_max=TAB_ROWS_MAX, n_features=None,
        input_shape=[3, 32, 32],
        notes="small torch CNN: 2x (conv3x3 + ReLU + maxpool2) then linear to 10 logits; "
              "input (N,3,32,32), random init (seed 0). Latency-only: weights are not trained.",
    )


def build_tiny_bert(out_dir: Path) -> dict:
    import torch
    from transformers import BertConfig, BertModel

    torch.manual_seed(SEED)
    cfg = BertConfig(
        vocab_size=BERT_VOCAB, hidden_size=256, num_hidden_layers=4,
        num_attention_heads=4, intermediate_size=1024,
        max_position_embeddings=SEQ_MAX, attn_implementation="eager",
    )
    model = BertModel(cfg).eval()

    class Wrapper(torch.nn.Module):
        def __init__(self, m):
            super().__init__()
            self.m = m

        def forward(self, input_ids, attention_mask):
            out = self.m(input_ids=input_ids, attention_mask=attention_mask)
            return out.last_hidden_state, out.pooler_output

    path = out_dir / "tiny_bert.onnx"
    dummy_ids = torch.randint(0, BERT_VOCAB, (1, 16), dtype=torch.long)
    dummy_mask = torch.ones(1, 16, dtype=torch.long)
    dyn = {
        "input_ids": {0: "batch", 1: "seq_len"},
        "attention_mask": {0: "batch", 1: "seq_len"},
        "last_hidden_state": {0: "batch", 1: "seq_len"},
        "pooler_output": {0: "batch"},
    }
    _torch_export(Wrapper(model), (dummy_ids, dummy_mask), path,
                  ["input_ids", "attention_mask"],
                  ["last_hidden_state", "pooler_output"], dyn)
    n_params = sum(p.numel() for p in model.parameters())
    return dict(
        file="tiny_bert.onnx", family="transformer_bert", size_knob="seq_len",
        size_min=SEQ_MIN, size_max=SEQ_MAX, n_features=None, vocab_size=BERT_VOCAB,
        notes=f"BertModel from a randomly initialised BertConfig (4 layers, hidden 256, "
              f"4 heads, vocab {BERT_VOCAB}, {n_params/1e6:.1f}M params). No pretrained "
              f"weights, no downloads. LATENCY-ONLY: outputs are meaningless. "
              f"Batch and sequence length are dynamic; batch is fixed to 1 by the runner.",
    )


def _io_spec(path: Path) -> dict:
    """Read graph inputs/outputs; dynamic dims are recorded by their symbolic name."""
    import onnx
    from onnx import TensorProto

    m = onnx.load(str(path))
    onnx.checker.check_model(m)
    dt = {TensorProto.FLOAT: "float32", TensorProto.INT64: "int64"}

    def spec(vi):
        shape = []
        for i, d in enumerate(vi.type.tensor_type.shape.dim):
            if d.dim_param:
                shape.append(d.dim_param)
            elif d.dim_value > 0:
                shape.append(int(d.dim_value))
            elif i == 0:
                # skl2onnx / onnxmltools leave the batch dim unnamed (no dim_param)
                shape.append("batch")
            else:
                raise ValueError(f"{vi.name}: unnamed non-batch dynamic dim {i}")
        return {"name": vi.name, "dtype": dt[vi.type.tensor_type.elem_type], "shape": shape}

    return {
        "inputs": [spec(v) for v in m.graph.input],
        "outputs": [spec(v) for v in m.graph.output],
    }


BUILDERS = {
    "logreg_tab": build_logreg_tab,
    "lgbm_tab": build_lgbm_tab,
    "xgb_tab": build_xgb_tab,
    "rf_pipe": build_rf_pipe,
    "mlp": build_mlp,
    "cnn": build_cnn,
    "tiny_bert": build_tiny_bert,
}


def _build_one(name: str) -> None:
    """Build one model in this process and write its manifest fragment."""
    t0 = time.time()
    print(f"building {name} ...", flush=True)
    entry = BUILDERS[name](MODELS_DIR)
    entry["name"] = name
    path = MODELS_DIR / entry["file"]
    entry["size_mb"] = round(path.stat().st_size / 1e6, 3)
    entry.update(_io_spec(path))
    parts = MODELS_DIR / ".parts"
    parts.mkdir(parents=True, exist_ok=True)
    (parts / f"{name}.json").write_text(json.dumps(entry))
    print(f"  -> {path.name} ({entry['size_mb']} MB, {time.time()-t0:.1f}s)", flush=True)


def main() -> None:
    """Each model is built in a fresh subprocess. Loading torch together with
    LightGBM/XGBoost in one process hung torch conv2d on macOS (OpenMP clash)."""
    import shutil
    import subprocess
    import sys

    if len(sys.argv) == 3 and sys.argv[1] == "--only":
        MODELS_DIR.mkdir(parents=True, exist_ok=True)
        _build_one(sys.argv[2])
        return

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    parts = MODELS_DIR / ".parts"
    shutil.rmtree(parts, ignore_errors=True)
    for name in BUILDERS:
        subprocess.run([sys.executable, "-m", "src.zoo.build", "--only", name],
                       cwd=ROOT, check=True)

    entries = [json.loads((parts / f"{name}.json").read_text()) for name in BUILDERS]
    shutil.rmtree(parts, ignore_errors=True)
    manifest = {"seed": SEED, "opset": OPSET, "models": entries}
    (MODELS_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2))
    print(f"wrote {MODELS_DIR / 'manifest.json'} with {len(entries)} models")


if __name__ == "__main__":
    main()
