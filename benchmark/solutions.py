"""Time the three solutions of comparisons.md on scaled instances:
direct + check, idiomatic + at and idiomatic + monitor.

Run from anywhere, with the mCRL2 tools on PATH:  python3 benchmark/solutions.py
"""
import os

from common import HEADER, OUT, measure, read_model, row, scale, setup, write_model

CONFIGS = [(2, 5), (2, 10), (3, 5), (3, 10)]   # (trains, segments)

SOLUTIONS = [  # (name, model file, formula)
    ("direct + check",      "{K}_trains_instance",           "one_train_per_segment_check.mcf"),
    ("idiomatic + at",      "idiomatic_at_{k}_instance",         "one_train_per_segment_at.mcf"),
    ("idiomatic + monitor", "idiomatic_monitor_{k}_instance", "one_train_per_segment_check.mcf"),
]


def main():
    setup()
    print(HEADER, flush=True)
    for k in ["uncontrolled", "controlled"]:
        for n, m in CONFIGS:
            for name, pattern, formula in SOLUTIONS:
                model = pattern.format(k=k, K=k.capitalize())
                base = os.path.join(OUT, f"{model}_{n}_{m}")
                try:
                    write_model(base + ".mcrl2", scale(read_model(model), n, m))
                    print(row(k, n, m, name, measure(base, formula)), flush=True)
                except Exception as e:
                    print(f"{k:<13}{n:>2}{m:>5} {name:<20} FAILED: {str(e)[:300]}", flush=True)


if __name__ == "__main__":
    main()
