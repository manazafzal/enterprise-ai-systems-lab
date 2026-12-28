"""VisionForge: authored synthetic visual inspection; no external images or actions."""

from __future__ import annotations
import hashlib, io, json, os, tempfile, time
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter, sobel
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import average_precision_score, roc_auc_score, brier_score_loss
from sklearn.pipeline import make_pipeline

VERSION = "1.1.0"
SIZE = 64
SEED = 2718
BUDGETS = (12, 24, 48)
POLICIES = ("random", "uncertainty", "hybrid")
SPLITS = {"seed": 20, "pool": 180, "calibration": 80, "heldout": 120, "negative": 16}


def canonical(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def sha(x):
    return hashlib.sha256(canonical(x)).hexdigest()


def image_data(split, index, mask=False):
    if split not in SPLITS or not 0 <= index < SPLITS[split]:
        raise ValueError("invalid image")
    seed = SEED + list(SPLITS).index(split) * 10000 + index
    rng = np.random.default_rng(seed)
    held = split in ("heldout", "negative")
    yy, xx = np.mgrid[:SIZE, :SIZE]
    # Two held-out surface conditions not used for model fitting or calibration.
    condition = (
        ("cross_brush" if index % 2 else "fine_brush")
        if held
        else ("horizontal" if index % 2 else "vertical")
    )
    phi = (
        0
        if condition == "horizontal"
        else np.pi / 2 if condition == "vertical" else 0.4 if condition == "fine_brush" else 1.0
    )
    direction = np.cos(phi) * xx + np.sin(phi) * yy
    texture = 8 * np.sin(direction / rng.uniform(1.3, 2.2)) + rng.normal(0, 2.5, (SIZE, SIZE))
    if condition == "cross_brush":
        texture += 5 * np.sin((xx - yy) / 2.8)
    illumination = (
        rng.uniform(95, 155) + rng.uniform(-0.22, 0.22) * (xx - 32) + rng.uniform(-0.22, 0.22) * (yy - 32)
    )
    base = np.clip(illumination + texture, 0, 255).astype(np.uint8)
    y = int(index % 3 != 0) if split not in ("seed", "negative") else int(index % 2)
    kind = "normal"
    defectmask = Image.new("L", (SIZE, SIZE))
    draw = ImageDraw.Draw(defectmask)
    if y:
        kinds = ["scratch", "pit", "dent"] if not held else ["scratch", "pit", "scuff"]
        kind = kinds[(index // 3) % 3]
        x = int(rng.integers(14, 50))
        y0 = int(rng.integers(14, 50))
        if kind == "scratch":
            length = int(rng.integers(10, 23))
            draw.line(
                [(x - 8, y0 - 6), (min(62, x + length - 8), min(62, y0 + int(rng.integers(-8, 12))))],
                fill=255,
                width=int(rng.integers(1, 3)),
            )
        elif kind == "pit":
            radius = int(rng.integers(2, 5))
            draw.ellipse([x - radius, y0 - radius, x + radius, y0 + radius], fill=255)
        elif kind == "dent":
            draw.ellipse([x - 6, y0 - 3, x + 6, y0 + 3], fill=255)
            defectmask = defectmask.filter(ImageFilter.GaussianBlur(2))
        else:
            for _ in range(5):
                dx, dy = rng.integers(-6, 7, 2)
                draw.line(
                    [(x + int(dx), y0 + int(dy)), (x + int(dx) + 4, y0 + int(dy) + 4)], fill=255, width=1
                )
            defectmask = defectmask.filter(ImageFilter.GaussianBlur(0.8))
        strength = rng.uniform(22, 65) if kind != "scuff" else rng.uniform(13, 28)
        base = np.clip(base.astype(float) - np.array(defectmask) / 255 * strength, 0, 255).astype(np.uint8)
    quality = "usable"
    if split == "negative":
        quality = ["blank", "overexposed", "blurred", "underexposed"][index % 4]
        if quality == "blank":
            base = np.full((SIZE, SIZE), 128, np.uint8)
        if quality == "overexposed":
            base = np.clip(base.astype(float) + 125, 0, 255).astype(np.uint8)
        if quality == "underexposed":
            base = np.clip(base.astype(float) - 125, 0, 255).astype(np.uint8)
        if quality == "blurred":
            base = np.asarray(Image.fromarray(base).filter(ImageFilter.GaussianBlur(6)))
    meta = {
        "split": split,
        "id": f"{split}-{index:03}",
        "label": y,
        "defect": kind,
        "condition": condition,
        "quality": quality,
        "seed": seed,
        "source": "original algorithmic synthetic raster",
        "pixel_sha256": hashlib.sha256(base.tobytes()).hexdigest(),
    }
    return (base, meta, np.asarray(defectmask)) if mask else (base, meta)


def validated_image(a):
    # Restrict to actual 64x64 grayscale numeric raster. No coercion of strings,
    # booleans, complex/object arrays or nonfinite/out-of-range pixels.
    try:
        x = np.asarray(a)
    except Exception:
        raise ValueError("invalid raster") from None
    if (
        x.shape != (SIZE, SIZE)
        or x.dtype.kind not in "iuf"
        or not np.all(np.isfinite(x))
        or np.any(x < 0)
        or np.any(x > 255)
    ):
        raise ValueError("invalid raster")
    return x.astype(float)


def featurize(a):
    a = validated_image(a)
    low = gaussian_filter(a, 2.5)
    r = a - low
    g = np.hypot(sobel(a, 0), sobel(a, 1))
    med = np.median(r)
    blocks = [r[i : i + 8, j : j + 8] for i in range(0, SIZE, 8) for j in range(0, SIZE, 8)]
    patches = np.array([np.mean(np.abs(b)) for b in blocks])
    f = [np.quantile(r, q) for q in [0.001, 0.01, 0.05, 0.25, 0.5, 0.75, 0.95, 0.99, 0.999]]
    f += [
        r.std(),
        np.max(abs(r)),
        np.mean(r < -15),
        np.mean(r < -25),
        np.quantile(g, 0.95),
        np.quantile(g, 0.99),
        np.max(g),
        np.std(g),
        patches.max(),
        np.quantile(patches, 0.9),
        np.std(patches),
        np.mean(abs(r)),
        np.mean((r - med) ** 2),
    ]
    # coarse multiscale dark-residual and direction-sensitive features
    rr = a - gaussian_filter(a, 5)
    f.extend(
        [
            np.quantile(rr, 0.005),
            np.min(rr),
            np.mean(rr < -20),
            np.mean(abs(sobel(r, 0))),
            np.mean(abs(sobel(r, 1))),
        ]
    )
    return np.array(f, dtype=np.float64)


def quality_ok(a):
    try:
        x = validated_image(a)
    except ValueError:
        return False
    hi = x - gaussian_filter(x, 1)
    return bool(
        x.std() > 2.6
        and np.mean(x > 250) < 0.2
        and np.mean(x < 5) < 0.2
        and hi.std() > 1.3
        and 25 < x.mean() < 230
    )


def dataset(split):
    data = [image_data(split, i) for i in range(SPLITS[split])]
    return (
        np.stack([featurize(a) for a, m in data]),
        np.array([m["label"] for a, m in data]),
        [m for a, m in data],
        np.array([quality_ok(a) for a, m in data]),
    )


def model(train_x, train_y):
    return make_pipeline(StandardScaler(), LogisticRegression(C=0.7, max_iter=1000, random_state=SEED)).fit(
        train_x, train_y
    )


def checked_probabilities(p):
    p = np.asarray(p)
    if p.dtype.kind not in "iuf" or not np.all(np.isfinite(p)) or np.any(p < 0) or np.any(p > 1):
        raise ValueError("invalid probability evidence")
    return p.astype(float)


def probs(model, x):
    return checked_probabilities(model.predict_proba(x)[:, 1])


def calibration(raw, y):
    p = np.clip(checked_probabilities(raw), 1e-6, 1 - 1e-6)
    z = np.log(p / (1 - p)).reshape(-1, 1)
    c = LogisticRegression(C=1, max_iter=1000, random_state=SEED).fit(z, y)

    def predict(p):
        p = np.clip(checked_probabilities(p), 1e-6, 1 - 1e-6)
        return checked_probabilities(c.predict_proba(np.log(p / (1 - p)).reshape(-1, 1))[:, 1])

    return predict


def select(poolx, pred, selected, n, policy, rng):
    remain = np.array([i for i in range(len(poolx)) if i not in selected])
    p = pred[remain]
    if policy == "random":
        return rng.choice(remain, n, replace=False).tolist()
    uncertainty = 1 - 2 * np.abs(p - 0.5)
    if policy == "uncertainty":
        return remain[np.argsort(-uncertainty, kind="stable")[:n]].tolist()
    # Greedy diversity + uncertainty on standardized features, unsupervised pool scale.
    z = StandardScaler().fit_transform(poolx)
    picked = []
    for _ in range(n):
        anchors = selected + picked
        if anchors:
            dist = np.min(np.linalg.norm(z[remain, None, :] - z[anchors][None, :, :], axis=2), axis=1)
        else:
            dist = np.linalg.norm(z[remain], axis=1)
        dist = dist / (np.max(dist) + 1e-9)
        score = 0.7 * uncertainty + 0.3 * dist
        for i in picked:
            score[remain == i] = -np.inf
        picked.append(int(remain[np.argmax(score)]))
    return picked


def metrics(y, p, decision):
    y = np.asarray(y)
    p = checked_probabilities(p)
    ds = np.asarray(decision)
    accept = ds == "accept"
    reject = ds == "reject"
    review = ds == "review"
    tp = int(np.sum(reject & (y == 1)))
    tn = int(np.sum(accept & (y == 0)))
    fp = int(np.sum(reject & (y == 0)))
    fn = int(np.sum(accept & (y == 1)))
    defect = int(np.sum(y == 1))
    return {
        "n": len(y),
        "defects": defect,
        "auto_confusion": {"tp": tp, "tn": tn, "fp": fp, "fn": fn},
        "defect_escapes": fn,
        "defect_escape_rate": fn / defect,
        "coverage": float(np.mean(~review)),
        "review_count": int(np.sum(review)),
        "auroc": float(roc_auc_score(y, p)),
        "auprc": float(average_precision_score(y, p)),
        "brier": float(brier_score_loss(y, p)),
    }


def verdict(p, q, lo=0.2, hi=0.8):
    p = np.asarray(p)
    q = np.asarray(q)
    # Shape mismatch cannot be mapped to trustworthy case decisions. Fail closed.
    if p.shape != q.shape:
        raise ValueError("probability and quality shape mismatch")
    out = np.full(p.shape, "review", dtype="<U6")
    if p.dtype.kind not in "iuf" or q.dtype.kind != "b":
        return out
    if (
        type(lo) not in (int, float)
        or type(hi) not in (int, float)
        or not np.isfinite(lo)
        or not np.isfinite(hi)
        or not 0 <= lo < hi <= 1
    ):
        return out
    eligible = q & np.isfinite(p) & (p >= 0) & (p <= 1)
    out[eligible & (p <= lo)] = "accept"
    out[eligible & (p >= hi)] = "reject"
    return out


REAL_EVIDENCE = Path(__file__).resolve().parent.parent / "visionforge-real-evidence" / "results.json"
REAL_SHA256 = "d8a562cc5aea451a446eab929e085a34328f62d06c2bfbc4195138e1e99bcf6d"


def gate_groups(rows):
    groups = []
    for group in sorted({r["condition"] for r in rows}):
        sub = [r for r in rows if r["condition"] == group]
        d = [r for r in sub if r["label"] == 1]
        groups.append(
            {
                "condition": group,
                "n": len(sub),
                "defects": len(d),
                "defect_escapes": sum(r["decision"] == "accept" for r in d),
                "coverage": sum(r["decision"] != "review" for r in sub) / len(sub),
            }
        )
    return groups


def synthetic_release_gate(cases):
    groups = {name: gate_groups([r for r in rows if r["split"] == "heldout"]) for name, rows in cases.items()}
    escapes = sum(g["defect_escapes"] for gs in groups.values() for g in gs)
    insufficient = not groups or any(not gs or any(g["defects"] == 0 for g in gs) for gs in groups.values())
    invalid = any(
        r["split"] == "negative" and r["decision"] != "review" for rows in cases.values() for r in rows
    )
    return {
        "decision": "BLOCK" if escapes or insufficient or invalid else "REVIEW",
        "reason_codes": (
            (["OBSERVED_SYNTHETIC_DEFECT_ESCAPES"] if escapes else [])
            + (["MISSING_DEFECT_GROUP_EVIDENCE"] if insufficient else [])
            + (["QUALITY_NEGATIVE_NOT_REVIEWED"] if invalid else [])
            + ["SYNTHETIC_ONLY_NO_RELEASE_AUTHORITY"]
        ),
        "groups": groups,
    }


def real_release_evidence(path=None):
    fallback = {
        "decision": "BLOCK",
        "reason_codes": [
            "REAL_EVIDENCE_UNAVAILABLE_OR_INTEGRITY_FAILED",
            "NO_QUALIFIED_FACTORY_RELEASE_AUTHORITY",
        ],
        "verified": False,
        "source": "Pinned public real-photo benchmark only",
        "no_auto_release": True,
    }
    try:
        p = Path(path) if path is not None else REAL_EVIDENCE
        if p.stat().st_size > 262144:
            return fallback
        raw = p.read_bytes()
        if hashlib.sha256(raw).hexdigest() != REAL_SHA256:
            return fallback
        obj = json.loads(raw)
        alg = []
        # Recompute safety-critical groups and outcomes from the frozen per-image results.
        for model in obj["algorithms"]:
            rows = model["rows"]
            groups = []
            for domain in sorted({r["split"] for r in rows}):
                sub = [r for r in rows if r["split"] == domain]
                defects = [r for r in sub if r["label"] == 1]
                normal = [r for r in sub if r["label"] == 0]
                if (
                    not defects
                    or not normal
                    or any(
                        r["state"] not in ("PROVISIONAL_PASS", "REVIEW", "BLOCK_FOR_INSPECTION") for r in sub
                    )
                ):
                    return fallback
                miss = sum(r["state"] == "PROVISIONAL_PASS" for r in defects)
                false_review = sum(r["state"] != "PROVISIONAL_PASS" for r in normal)
                groups.append(
                    {
                        "domain": domain,
                        "n": len(sub),
                        "defects": len(defects),
                        "normals": len(normal),
                        "defect_provisional_pass": miss,
                        "normal_review_or_block": false_review,
                        "provisional_pass_coverage": (
                            sum(r["state"] == "PROVISIONAL_PASS" for r in sub) / len(sub)
                        ),
                    }
                )
            actual = model["overall"]
            miss = sum(g["defect_provisional_pass"] for g in groups)
            normal_review = sum(g["normal_review_or_block"] for g in groups)
            if (
                miss != actual["defective_provisional_pass"]
                or normal_review != actual["normal_review_or_block"]
            ):
                return fallback
            alg.append(
                {
                    "method": model["method"],
                    "n": len(rows),
                    "defects": sum(g["defects"] for g in groups),
                    "normals": sum(g["normals"] for g in groups),
                    "auroc": actual["auroc"],
                    "average_precision": actual["average_precision"],
                    "defect_provisional_pass": miss,
                    "normal_review_or_block": normal_review,
                    "review_or_block_fraction": actual["review_or_block_fraction"],
                    "groups": groups,
                }
            )
        if not alg or any(a["n"] != 48 for a in alg):
            return fallback
        unsafe = any(g["defect_provisional_pass"] > 0 for a in alg for g in a["groups"])
        return {
            "decision": "BLOCK" if unsafe else "REVIEW",
            "reason_codes": (
                (["OBSERVED_REAL_DOMAIN_DEFECT_MISSES"] if unsafe else [])
                + ["PUBLIC_BENCHMARK_NOT_SITE_VALIDATION", "NO_QUALIFIED_FACTORY_RELEASE_AUTHORITY"]
            ),
            "verified": True,
            "source": (
                "Amazon Science RobustAD MetalParts (actual photographs; controlled acquisition dataset, not"
                " live production outcomes)"
            ),
            "license": "CC BY 4.0",
            "source_url": "https://huggingface.co/datasets/AmazonScience/RobustAD",
            "evidence_sha256": REAL_SHA256,
            "actual_images": obj["actual_images"],
            "train_normal": obj["train_normal"],
            "calibration_normal": obj["calibration_normal"],
            "holdout_count": obj["heldout_count"],
            "near_source_similarity_count": len(obj["phash_cross_split_near"]),
            "algorithms": alg,
            "no_auto_release": True,
            "limits": obj["limits"],
        }
    except (OSError, ValueError, KeyError, TypeError, OverflowError):
        return fallback


def run(budget=24):
    if type(budget) is not int or budget not in BUDGETS:
        raise ValueError("budget not allowed")
    start = time.perf_counter_ns()
    data = {k: dataset(k) for k in SPLITS}
    sx, sy, sm, sq = data["seed"]
    px, py, pm, pq = data["pool"]
    cx, cy, cm, cq = data["calibration"]
    hx, hy, hm, hq = data["heldout"]
    nx, ny, nm, nq = data["negative"]
    # Simple trained one-feature logistic baseline, same initial+pool annotation budget, random selection.
    rows = {}
    selecteds = {}
    all_cases = {}
    for policy in POLICIES:
        selected = []
        rng = np.random.default_rng(SEED)
        while len(selected) < budget:
            model0 = model(np.concatenate([sx, px[selected]], axis=0), np.concatenate([sy, py[selected]]))
            selected += select(px, probs(model0, px), selected, min(6, budget - len(selected)), policy, rng)
        tr = np.concatenate([sx, px[selected]], axis=0)
        ty = np.concatenate([sy, py[selected]])
        trained = model(tr, ty)
        cal = calibration(probs(trained, cx), cy)
        p = cal(probs(trained, hx))
        d = verdict(p, hq)
        negp = cal(probs(trained, nx))
        nd = verdict(negp, nq)
        row = metrics(hy, p, d)
        row.update(
            {
                "initial_labels": len(sy),
                "active_labels": len(selected),
                "calibration_labels": len(cy),
                "negative_review_count": int(np.sum(nd == "review")),
                "negative_count": len(nq),
                "calibration_brier": float(brier_score_loss(cy, cal(probs(trained, cx)))),
            }
        )
        rows[policy] = row
        selecteds[policy] = [pm[i]["id"] for i in selected]
        all_cases[policy] = [
            m | {"probability": float(v), "decision": str(k), "quality_pass": bool(q)}
            for m, v, k, q in zip(hm, p, d, hq)
        ] + [
            m | {"probability": float(v), "decision": str(k), "quality_pass": bool(q)}
            for m, v, k, q in zip(nm, negp, nd, nq)
        ]
        if policy == "random":
            baseline = model(tr[:, [10]], ty)
            bc = calibration(probs(baseline, cx[:, [10]]), cy)
            bp = bc(probs(baseline, hx[:, [10]]))
            bd = verdict(bp, hq)
            bn = bc(probs(baseline, nx[:, [10]]))
            bnd = verdict(bn, nq)
            rows["single_feature_baseline"] = metrics(hy, bp, bd) | {
                "initial_labels": len(sy),
                "active_labels": len(selected),
                "calibration_labels": len(cy),
                "negative_review_count": int(np.sum(bnd == "review")),
                "negative_count": len(nq),
                "calibration_brier": float(brier_score_loss(cy, bc(probs(baseline, cx[:, [10]])))),
            }
            all_cases["single_feature_baseline"] = [
                m | {"probability": float(v), "decision": str(k), "quality_pass": bool(q)}
                for m, v, k, q in zip(hm, bp, bd, hq)
            ] + [
                m | {"probability": float(v), "decision": str(k), "quality_pass": bool(q)}
                for m, v, k, q in zip(nm, bn, bnd, nq)
            ]
    manifest = {
        "version": VERSION,
        "generator_seed": SEED,
        "core_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "dataset_sha256": sha({k: [m for m in d[2]] for k, d in data.items()}),
        "splits": SPLITS,
        "budget": budget,
        "source": "original algorithmic synthetic grayscale images; NOT real factory data",
        "thresholds": {
            "accept_max": 0.2,
            "reject_min": 0.8,
            "quality": "review if low contrast/gradient or saturation/exposure",
        },
        "metrics": rows,
        "release_qa": {
            "synthetic": synthetic_release_gate(all_cases),
            "real_photo": real_release_evidence(),
            "automatic_release_enabled": False,
        },
        "selected_pool_ids": selecteds,
        "cases": all_cases,
        "elapsed_ns": time.perf_counter_ns() - start,
        "api_spend_usd": 0,
        "limits": (
            "Calibration is same-domain held separately, not calibrated to unseen domain; no real defect"
            " detection claim."
        ),
    }
    return {"sha256": sha(manifest), "manifest": manifest}


def png(split, index):
    a, _ = image_data(split, index)
    b = io.BytesIO()
    Image.fromarray(a).save(b, format="PNG")
    return b.getvalue()


def persist(store, e):
    p = Path(store)
    p.mkdir(parents=True, exist_ok=True)
    assert e["sha256"] == sha(e["manifest"])
    target = p / (e["sha256"] + ".json")
    fd, t = tempfile.mkstemp(dir=p)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(canonical(e))
            f.flush()
            os.fsync(f.fileno())
        try:
            os.link(t, target)
        except FileExistsError:
            if target.read_bytes() != canonical(e):
                raise RuntimeError("tampering")
    finally:
        os.unlink(t)
    return target
