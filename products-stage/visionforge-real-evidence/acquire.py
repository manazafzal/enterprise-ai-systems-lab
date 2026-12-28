"""Acquire bounded CC-BY public images into temporary caller directory; never ship image bytes."""

import subprocess, json, random, hashlib, pathlib, concurrent.futures, urllib.parse, sys

REPO = "AmazonScience/RobustAD"
BASE = "https://huggingface.co"


def curl(url, limit=2_000_000):
    return subprocess.check_output(
        [
            "curl",
            "-fsSL",
            "--retry",
            "1",
            "--retry-max-time",
            "18",
            "--max-time",
            "18",
            "--max-filesize",
            str(limit),
            url,
        ],
        timeout=42,
    )


def collect(root):
    root = pathlib.Path(root)
    root.mkdir(parents=True, exist_ok=True)
    meta = json.loads(curl(f"{BASE}/api/datasets/{REPO}"))
    rev = meta["sha"]
    dirs = [("train", "normal", 24)] + [(f"test{i}", c, 8) for i in (0, 1, 2) for c in ("normal", "anomaly")]
    rng = random.Random(92637)
    entries = []

    def ls(spec):
        split, typ, n = spec
        prefix = f"MetalParts/metal_parts_data_dir_{split}/{typ}"
        rows = json.loads(curl(f"{BASE}/api/datasets/{REPO}/tree/{rev}/{prefix}?limit=1000"))
        rows = [
            r for r in rows if r["type"] == "file" and r["path"].lower().endswith((".jpg", ".jpeg", ".png"))
        ]
        if len(rows) < n:
            raise RuntimeError(f"Insufficient rows {prefix}: {len(rows)}")
        return spec, sorted(rows, key=lambda x: x["path"])

    with concurrent.futures.ThreadPoolExecutor(4) as e:
        listed = list(e.map(ls, dirs))
    for (split, typ, n), rows in listed:
        sampled = rng.sample(rows, n)
        for i, r in enumerate(sampled):
            if r["size"] > 2_000_000:
                raise ValueError("file exceeds predeclared size cap")
            local = f"{split}-{typ}-{i:02}.jpg"
            role = ("train" if i < 16 else "calibration") if split == "train" else "test"
            entries.append(
                {
                    "path": r["path"],
                    "size": r["size"],
                    "sha256": r["lfs"]["oid"],
                    "file": local,
                    "split": split,
                    "label": int(typ == "anomaly"),
                    "role": role,
                    "listing_count": len(rows),
                }
            )
    if sum(r["size"] for r in entries) > 50_000_000:
        raise ValueError("dataset byte cap")
    manifest = {
        "source": REPO,
        "revision": rev,
        "license": "CC BY 4.0",
        "sample_seed": 92637,
        "entries": entries,
        "selection": "Seeded sample from each listed source folder; no images inspected before selection.",
    }
    print("Manifest frozen", rev, len(entries), sum(r["size"] for r in entries), flush=True)
    (root / "manifest.json").write_text(json.dumps(manifest, indent=2))
    fetch_frozen(root, manifest)


def fetch_frozen(root, manifest):
    import re

    root = pathlib.Path(root)
    root.mkdir(parents=True, exist_ok=True)
    entries = manifest["entries"]
    rev = manifest["revision"]
    if (
        manifest["source"] != REPO
        or manifest["license"] != "CC BY 4.0"
        or not re.fullmatch("[a-f0-9]{40}", rev)
        or len(entries) != 72
        or sum(r["size"] for r in entries) > 50_000_000
    ):
        raise ValueError("unexpected manifest")
    seen = set()
    for r in entries:
        if (
            not re.fullmatch(r"(?:train|test[012])-(?:normal|anomaly)-[0-9]{2}\.jpg", r["file"])
            or r["file"] in seen
            or not r["path"].startswith("MetalParts/metal_parts_data_dir_")
            or ".." in pathlib.PurePosixPath(r["path"]).parts
            or not re.fullmatch("[a-f0-9]{64}", r["sha256"])
            or not 0 < r["size"] <= 2_000_000
        ):
            raise ValueError("invalid frozen entry")
        seen.add(r["file"])
    (root / "manifest.json").write_text(json.dumps(manifest, indent=2))

    def download(r):
        b = curl(f"{BASE}/datasets/{REPO}/resolve/{rev}/" + urllib.parse.quote(r["path"], safe="/"))
        if len(b) != r["size"] or hashlib.sha256(b).hexdigest() != r["sha256"]:
            raise ValueError("source checksum mismatch")
        (root / r["file"]).write_bytes(b)
        return r["file"]

    with concurrent.futures.ThreadPoolExecutor(6) as e:
        for i, _ in enumerate(e.map(download, entries), 1):
            if i % 8 == 0:
                print("Downloaded verified", i, flush=True)
    print("Complete", len(entries), flush=True)


if __name__ == "__main__":
    if len(sys.argv) == 3:
        fetch_frozen(sys.argv[1], json.loads(pathlib.Path(sys.argv[2]).read_text()))
    else:
        collect(sys.argv[1])
