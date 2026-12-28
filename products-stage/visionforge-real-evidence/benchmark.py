"""Bounded non-deep-learning actual photographs experiment. No original images emitted."""

import hashlib, json, sys, pathlib, time
import numpy as np
from PIL import Image
from sklearn.metrics import roc_auc_score, average_precision_score, confusion_matrix
from sklearn.neighbors import NearestNeighbors


def features(p):
    with Image.open(p) as im:
        im.verify()
    with Image.open(p) as im:
        if im.width * im.height > 12_000_000:
            raise ValueError("pixel cap")
        a = (
            np.asarray(im.convert("RGB").resize((224, 224), Image.Resampling.BILINEAR), dtype=np.float32)
            / 255
        )
    g = a.mean(2)
    dx = np.abs(np.diff(g, axis=1, prepend=g[:, :1]))
    dy = np.abs(np.diff(g, axis=0, prepend=g[:1, :]))
    channels = np.dstack([a, g, dx, dy])
    patch = channels.reshape(14, 16, 14, 16, 6).transpose(0, 2, 1, 3, 4).reshape(196, 256, 6)
    desc = np.concatenate([patch.mean(1), patch.std(1), np.quantile(patch, 0.9, axis=1)], axis=1)
    baseline = np.concatenate(
        [
            channels.mean((0, 1)),
            channels.std((0, 1)),
            np.quantile(channels, [0.05, 0.5, 0.95], axis=(0, 1)).ravel(),
        ]
    )
    bits = (g.reshape(16, 14, 16, 14).mean((1, 3)) > g.mean()).ravel()
    return baseline, desc, bits


def run(root):
    root = pathlib.Path(root)
    m = json.loads((root / "manifest.json").read_text())
    E = m["entries"]
    fs = []
    for e in E:
        f = root / e["file"]
        d = f.read_bytes()
        if hashlib.sha256(d).hexdigest() != e["sha256"] or len(d) != e["size"]:
            raise ValueError("source checksum mismatch")
        fs.append(features(f))
    if len(set(e["sha256"] for e in E)) != len(E):
        raise ValueError("duplicate image bytes")
    train = [i for i, e in enumerate(E) if e["role"] == "train"]
    cal = [i for i, e in enumerate(E) if e["role"] == "calibration"]
    test = [i for i, e in enumerate(E) if e["role"] == "test"]
    if any(E[i]["label"] for i in train + cal):
        raise ValueError("normal-only train/calibration required")

    def model(mode):
        X = (
            np.concatenate([fs[i][1] for i in train], axis=0)
            if mode == "patch_knn"
            else np.stack([fs[i][0] for i in train])
        )
        center = np.median(X, axis=0)
        scale = np.maximum(np.quantile(X, 0.75, axis=0) - np.quantile(X, 0.25, axis=0), 0.005)
        X = (X - center) / scale
        nn = NearestNeighbors(n_neighbors=1, algorithm="brute").fit(X)

        def score(i):
            x = fs[i][1] if mode == "patch_knn" else fs[i][0][None, :]
            d = nn.kneighbors((x - center) / scale, return_distance=True)[0].ravel()
            return float(np.quantile(d, 0.99)) if mode == "patch_knn" else float(d[0])

        return score

    def evaluate(mode):
        score = model(mode)
        C = np.array([score(i) for i in cal])
        rows = []
        for i in test:
            s = score(i)
            p = (1 + int(np.count_nonzero(C >= s))) / (len(C) + 1)
            state = (
                "BLOCK_FOR_INSPECTION"
                if p <= 1 / (len(C) + 1)
                else "REVIEW" if p <= 3 / (len(C) + 1) else "PROVISIONAL_PASS"
            )
            e = E[i]
            rows.append(
                {
                    "sha256": e["sha256"],
                    "split": e["split"],
                    "label": e["label"],
                    "score": s,
                    "normal_rank_p": p,
                    "state": state,
                }
            )

        def met(r):
            y = np.array([v["label"] for v in r])
            s = [v["score"] for v in r]
            states = np.array([v["state"] for v in r])
            pred = states == "BLOCK_FOR_INSPECTION"
            tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
            return {
                "n": len(r),
                "positive": int(y.sum()),
                "auroc": float(roc_auc_score(y, s)),
                "average_precision": float(average_precision_score(y, s)),
                "binary_block_confusion": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
                "review_count": int((states == "REVIEW").sum()),
                "defective_provisional_pass": int(((states == "PROVISIONAL_PASS") & (y == 1)).sum()),
                "normal_review_or_block": int(((states != "PROVISIONAL_PASS") & (y == 0)).sum()),
                "review_or_block_fraction": float((states != "PROVISIONAL_PASS").mean()),
                "provisional_pass_fraction": float((states == "PROVISIONAL_PASS").mean()),
            }

        return {
            "method": mode,
            "calibration_n": len(C),
            "calibration_scores": C.tolist(),
            "overall": met(rows),
            "domains": {
                d: met([r for r in rows if r["split"] == d]) for d in sorted({r["split"] for r in rows})
            },
            "rows": rows,
        }

    st = time.perf_counter()
    result = [evaluate(k) for k in ("global_knn", "patch_knn")]
    dur = time.perf_counter() - st
    # perceptual proximity warning; not evidence of independent objects.
    near = []
    for i in test:
        distance = min(int(np.count_nonzero(fs[i][2] != fs[j][2])) for j in train + cal)
        if distance <= 6:
            near.append({"sha256": E[i]["sha256"], "split": E[i]["split"], "hamming_256bit": distance})
    return {
        "label": (
            "Actual RobustAD photographs, controlled acquisition dataset; not verified factory line outcomes"
        ),
        "data_license": "CC BY 4.0",
        "source": m["source"],
        "revision": m["revision"],
        "actual_images": len(E),
        "train_normal": len(train),
        "calibration_normal": len(cal),
        "heldout_count": len(test),
        "algorithms": result,
        "phash_cross_split_near": near,
        "host_eval_seconds_excluding_feature_extraction": dur,
        "limits": [
            "Balanced bounded subset; AP cannot be extrapolated to plant defect prevalence",
            (
                "Physical item independence unavailable; similar-looking repeated parts could cross source"
                " domains"
            ),
            (
                "8 calibration normals => p-value resolution 1/9; rank p is not defect probability; under"
                " shift no conformal guarantee"
            ),
            "No deep model, no factory camera or independent operator outcome",
            "No images redistributed",
        ],
    }


if __name__ == "__main__":
    print(json.dumps(run(sys.argv[1]), indent=2))
