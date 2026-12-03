"""Section 7: is the idiomatic model a better model for the mCRL2 tools than
the direct translation? Both use the same property encoding, at(t, p) with
one_train_per_segment_at.mcf, so their state spaces are identical (see
comparisons.md). Three models per instance:

  direct     the folded direct translation, positions as a function
  idiomatic  trains (and segments) in parallel, positions as Int parameters
  unfolded   the unfolded direct translation, positions as Int parameters;
             it has one rule per train, so it only exists for 2 trains

The number of segments grows, the number of trains is fixed at 2. The times
are the median of REPEATS runs.

Run from anywhere, with the mCRL2 tools on PATH:  python3 benchmark/fair.py
"""
import os
import re

from common import HEADER, OUT, measure_median, read_model, row, scale, setup, write_model

CONFIGS = [(2, 10), (2, 20), (2, 40)]   # (trains, segments)
REPEATS = 3
FORMULA = "one_train_per_segment_at.mcf"

CHECK = re.compile(r"check_one_train_per_segment\(one_train_per_segment\((\w+)\)\) \.\s*(\w+)\(\1\);")
UNFOLDED_CHECK = re.compile(
    r"check_one_train_per_segment\(one_train_per_segment\(position_t1, position_t2\)\) \.\s*(\w+)\(position_t1, position_t2\);")


def direct(text, encoding="at"):
    """Replace the check branch of a folded direct model by the given encoding
    (at, or none for no observation)."""
    if encoding == "at":
        text = text.replace("act check_one_train_per_segment: Bool;", "act at: TrainId # SegmentId;")
        text, count = CHECK.subn(r"sum t: TrainId. at(t, \1(t)) . \2(\1);", text)
    else:
        text, count = CHECK.subn("delta;", text)
    assert count == 1, "check branch not found"
    return text


def unfolded(text):
    """Replace the check branch of an unfolded model by at(t1, ...) and at(t2, ...)."""
    text = text.replace("act check_one_train_per_segment: Bool;", "act at: TrainId # SegmentId;")
    text, count = UNFOLDED_CHECK.subn(
        r"at(t1, position_t1) . \1(position_t1, position_t2)\n  + at(t2, position_t2) . \1(position_t1, position_t2);", text)
    assert count == 1, "check branch not found"
    return text


def main():
    setup()
    print(HEADER, flush=True)
    for k in ["uncontrolled", "controlled"]:
        for n, m in CONFIGS:
            models = [
                ("direct + at", lambda: direct(scale(read_model(f"{k.capitalize()}_trains_instance"), n, m))),
                ("idiomatic + at", lambda: scale(read_model(f"idiomatic_at_{k}_instance"), n, m)),
                ("unfolded + at", lambda: unfolded(read_model(f"{k.capitalize()}_trains_instance_unfolded")
                                                   .replace("_max = 5;", f"_max = {m};"))),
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
