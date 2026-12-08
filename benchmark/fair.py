"""Table 3 of the report (performance section): the folded direct translation
and the idiomatic model of the controlled instance with 2 trains and 10, 20
and 40 segments. Both use the observation actions at(t, p) with
one_train_per_segment_at.mcf, so their state spaces are identical. Times are
the median of REPEATS runs.

Run with the mCRL2 tools on PATH:  python3 benchmark/fair.py
"""
import os
import re

from common import HEADER, OUT, measure_median, read_model, row, scale, setup, write_model

CONFIGS = [(2, 10), (2, 20), (2, 40)]   # (trains, segments)
REPEATS = 3
FORMULA = "one_train_per_segment_at.mcf"

CHECK = re.compile(r"check_one_train_per_segment\(one_train_per_segment\((\w+)\)\) \.\s*(\w+)\(\1\);")


def direct(text):
    """Replace the check summand of a folded direct model by the observation
    actions sum t: TrainId. at(t, position(t))."""
    text = text.replace("act check_one_train_per_segment: Bool;", "act at: TrainId # SegmentId;")
    text, count = CHECK.subn(r"sum t: TrainId. at(t, \1(t)) . \2(\1);", text)
    assert count == 1, "check branch not found"
    return text


def main():
    setup()
    print(HEADER, flush=True)
    for k in ["controlled"]:
        for n, m in CONFIGS:
            models = [
                ("direct + at", lambda: direct(scale(read_model(f"{k.capitalize()}_trains_instance"), n, m))),
                ("idiomatic + at", lambda: scale(read_model(f"idiomatic_at_{k}_instance"), n, m)),
            ]
            for name, make in models:
                base = os.path.join(OUT, f"fair_{k}_{name.split()[0]}_{n}_{m}")
                try:
                    write_model(base + ".mcrl2", make())
                    print(row(k, n, m, name, measure_median(base, FORMULA, REPEATS)), flush=True)
                except Exception as e:
                    print(f"{k:<13}{n:>2}{m:>5} {name:<20} FAILED: {str(e)[:300]}", flush=True)


if __name__ == "__main__":
    main()
