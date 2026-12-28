# Actual photographic benchmark | VisionForge — REFRAME / HOLD for deployment

**Observed: weak defect discrimination under curated domain shifts. No release or factory action.** This separate audit does not change the existing VisionForge stage. The prior synthetic examples remain mechanics tests only.

72 original Amazon Science [RobustAD](https://huggingface.co/datasets/AmazonScience/RobustAD) MetalParts JPEGs, CC BY 4.0, verified by publisher LFS SHA-256 and pinned revision; 16 source normals for training, 8 separate source normals for calibration; 48 untouched test photographs (8 normal, 8 defect in each of three publisher target folders). 23.86 MB source images downloaded to scratch only; no images or learned model included. Two simple, predeclared normal-only classifiers: nearest global descriptor vs nearest-neighbour patch descriptor (local texture and gradient statistics after resizing), calibrated ranks. Repeat run reproduces all score rows/metrics exactly on this host, not just rounded aggregates.

| Metric | Global nearest baseline | Patch nearest |
|---|---:|---:|
| AUROC | 0.540 | 0.559 |
| Average precision (balanced subset) | 0.537 | 0.546 |
| Defects flagged block | 10/24 | 18/24 |
| Defects left provisional pass, after review band | 10/24 | 3/24 |
| Normal images unnecessarily routed to review/block | 14/24 | 16/24 |
| All review/block workload | 28/48 | 37/48 |
| Target domain 0/1/2 AUROC | 0.547 / 0.438 / 0.688 | 0.594 / 0.594 / 0.516 |

The patch method improves some error counts at substantial review burden but overall scores approximate chance and no general superiority. A 50% defective test subset is intentionally balanced and not a factory's prevalence. **Three actual defective images still received provisional pass**, so no automatic release/reject. At such performance neither method should control a line. Thresholds were frozen on source normals; rank p-values are not defect probabilities, and calibration sample of 8 gives coarse 1/9 resolution. Conformal/misclassification guarantees do not carry across shift. A coarse 256-bit mean-threshold image similarity screen found 30/48 near-source representations at Hamming distance ≤6; exact duplicate source hashes were absent. This flags repeated geometry/possible physical-item correlation, not proof of exact leakage. Dataset has no verified independent item IDs or actual plant outcomes; no confidence intervals or generalization claim.

## Practical operator use: line-change evidence, not defect detector product
At a material/lens/lighting/camera/SKU changeover, the inspection engineer faces a trade-off: false rejection can create unnecessary scrap/review; missed defects can be worse. Incumbent machine vision plus operator inspection is the benchmark; do not replace a qualified inspection rule. Our observed poor cross-domain scores substantiate the need to measure domain shift, not proof of business demand or detector performance.
A bounded consented pilot would replay one customer's prior changeover photos of known independently tagged actual part IDs (at least 20 normal and 20 verified defect parts per approved condition for an initial diagnostic, expanded by their quality plan); retain independent holdout lots; freeze customer tolerance categories; compare against incumbent threshold recipe and blinded inspector. Show false pass, false reject, human-review burden, confidence/risk coverage and minutes to diagnose shift; no machine control and no automatic accept/reject. Require an actual quality engineer to review misses and confirm action. Stop if incumbent vision configuration already catches changeovers or if false pass/review effort exceeds operator-defined tolerance. Buyer: manufacturing quality engineer/plant quality manager, budget owner operations/QMS manager; no outreach or paid pilot verified. Design condition not official plant QA certification.

## Reproducibility
Use `python acquire.py <new-temp-dir> source-manifest.json` to download the exact frozen sample through official HF endpoint (requires network; no paid API; pinned recorded revision), then `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python benchmark.py <temp-dir>`. Frozen `source-manifest.json` lists exact revision, source filenames, SHA-256 and split; the supplied replay command uses this pinned revision and manifest rather than a changed main branch. Source file checksum and metric repetition are recorded in `repeat-verification.json`. Source image files are not deliverables. Dataset license assessment is in SOURCE_RIGHTS.md; replacement candidate buyer gate is in REPLACEMENT_CANDIDATES.md.

**HOLD** any public or manufacturing performance claim; keep as honest real-photo adverse benchmark. No production writes or safety claim.
