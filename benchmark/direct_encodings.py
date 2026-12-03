"""Section 5: the ways of checking G(one_train_per_segment) on the direct
(folded) controlled translation, which has the whole state in one process
(see comparisons.md):

  none       no observation, state-space generation only (baseline)
  check      check_one_train_per_segment(b) in every state (the translation)
  at         at(t, p) for every train, one_train_per_segment_at.mcf
  violation  violation only where the property is false,
             checked with [true*][violation]false

The point is the number of states and transitions, which differ exactly as
the encodings predict. The times are the median of REPEATS runs and show
that the encoding hardly matters.

Run from anywhere, with the mCRL2 tools on PATH:  python3 benchmark/direct_encodings.py
"""
import os

from common import HEADER, OUT, measure_median, read_model, row, scale, setup, write_model
from fair import CHECK, direct

CONFIGS = [(3, 25)]   # (trains, segments)
REPEATS = 5
ENCODINGS = ["none", "check", "at", "violation"]

FORMULAS = {
    "none": None,
    "check": "one_train_per_segment_check.mcf",
    "at": "one_train_per_segment_at.mcf",
    "violation": os.path.join(OUT, "violation.mcf"),
}


def encode(text, encoding):
    """Replace the check branch of the direct model by the given encoding."""
    if encoding == "check":
        return text
    if encoding == "violation":
        text = text.replace("act check_one_train_per_segment: Bool;", "act violation;")
        text, count = CHECK.subn(r"!one_train_per_segment(\1) -> violation . \2(\1);", text)
        assert count == 1, "check branch not found"
        return text
    return direct(text, encoding)


def main():
    setup()
    write_model(FORMULAS["violation"], "[true*][violation]false\n")
    print(HEADER, flush=True)
    for n, m in CONFIGS:
        src = scale(read_model("Controlled_trains_instance"), n, m)
        for encoding in ENCODINGS:
            base = os.path.join(OUT, f"direct_controlled_{encoding}_{n}_{m}")
            try:
                write_model(base + ".mcrl2", encode(src, encoding))
                print(row("controlled", n, m, encoding, measure_median(base, FORMULAS[encoding], REPEATS)), flush=True)
            except Exception as e:
                print(f"{'controlled':<13}{n:>2}{m:>5} {encoding:<20} FAILED: {str(e)[:300]}", flush=True)


if __name__ == "__main__":
    main()
