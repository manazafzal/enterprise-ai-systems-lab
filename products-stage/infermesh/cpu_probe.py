"""Actual local NumPy attention forward timings, random synthetic weights, not an LLM/GPU benchmark."""

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np
from time import perf_counter_ns
import json, platform, statistics
from engine import pct


class TinyAttention:
    def __init__(self, seed=77, width=64, vocab=256, max_seq=512):
        rng = np.random.default_rng(seed)
        self.E = rng.normal(0, 0.15, (vocab, width)).astype(np.float32)
        self.P = rng.normal(0, 0.05, (max_seq, width)).astype(np.float32)
        self.q, self.k, self.v, self.o = [
            rng.normal(0, 1 / (width**0.5), (width, width)).astype(np.float32) for _ in range(4)
        ]
        self.lm = rng.normal(0, 0.1, (width, vocab)).astype(np.float32)
        self.scale = np.float32(width**-0.5)

    def forward(self, tokens, past=None):
        prev = 0 if past is None else len(past[0])
        x = self.E[np.asarray(tokens, dtype=np.int64)] + self.P[prev : prev + len(tokens)]
        # A BLAS GEMM may select different float32 reduction kernels for an
        # entire prefix, a smaller suffix, and a single decoded token. Cache
        # contents must be independent of how identical input tokens are
        # partitioned. Use an explicit per-token contraction with the same
        # summation order in each partition, rather than batch-shape GEMM.
        q, k, v = (
            np.einsum("ij,jk->ik", x, weights, optimize=False)
            for weights in (self.q, self.k, self.v)
        )
        if past is not None:
            k = np.concatenate((past[0], k))
            v = np.concatenate((past[1], v))
        scores = q @ k.T * self.scale
        mask = np.arange(len(k))[None, :] > (prev + np.arange(len(tokens)))[:, None]
        scores = np.where(mask, -np.inf, scores)
        scores -= scores.max(axis=1, keepdims=True)
        a = np.exp(scores)
        a /= a.sum(axis=1, keepdims=True)
        y = x + (a @ v) @ self.o
        return y @ self.lm, (k, v)


def benchmark(rounds=24):
    model = TinyAttention()
    rng = np.random.default_rng(11)
    rows = []
    for length in [32, 64, 128, 256]:
        tok = rng.integers(0, 256, length).tolist()
        prefix = length // 2
        full, kv = model.forward(tok)
        _, p = model.forward(tok[:prefix])
        tail, cache = model.forward(tok[prefix:], p)
        err = float(np.max(np.abs(full[prefix:] - tail)))
        next_token = int(np.argmax(full[-1]))
        # Warmups precede separately measured cold-prefill, cached suffix and first-decode calls.
        for _ in range(4):
            model.forward(tok)
            model.forward(tok[prefix:], p)
            model.forward([next_token], kv)
        for _ in range(rounds):
            row = {"length": length, "prefix_tokens": prefix, "cache_parity_max_abs": err}
            for name, fn in [
                ("full_prefill", lambda: model.forward(tok)),
                ("cached_suffix", lambda: model.forward(tok[prefix:], p)),
                ("one_decode_token", lambda: model.forward([next_token], kv)),
            ]:
                start = perf_counter_ns()
                fn()
                row[name + "_us"] = (perf_counter_ns() - start) / 1000
            rows.append(row)
    summaries = []
    for length in [32, 64, 128, 256]:
        r = [x for x in rows if x["length"] == length]
        summaries.append(
            {
                "length": length,
                "prefix_tokens": length // 2,
                "n": len(r),
                "max_cache_parity_error": max(x["cache_parity_max_abs"] for x in r),
                **{
                    name: {
                        "p50_us": statistics.median([x[name + "_us"] for x in r]),
                        "p95_us": pct([x[name + "_us"] for x in r], 0.95),
                    }
                    for name in ["full_prefill", "cached_suffix", "one_decode_token"]
                },
            }
        )
    return {
        "label": (
            "MEASURED LOCAL CPU — one-layer random-weight attention forward, synthetic tokens; no trained"
            " model, no GPU, no production calibration"
        ),
        "python": platform.python_version(),
        "numpy": np.__version__,
        "platform": platform.machine(),
        "rounds": rounds,
        "summaries": summaries,
        "samples": rows,
    }


if __name__ == "__main__":
    print(json.dumps(benchmark(), indent=2))
