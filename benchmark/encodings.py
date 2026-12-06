"""Section 7: what do the encodings of G(one_train_per_segment) cost? The
folded direct translation of the controlled instance, with three encodings:

  check      the check summand of the translation (unchanged)
  at         observation actions sum t: TrainId. at(t, position(t))
  violation  !one_train_per_segment(position) -> violation

Times are the median of REPEATS runs.

Run from anywhere, with the mCRL2 tools on PATH:  python3 benchmark/encodings.py
"""
import os

from common import HEADER, OUT, measure_median, read_model, row, scale, setup, write_model
from fair import CHECK, direct

SEGMENTS = 20
TRAINS = [3, 4, 5]
REPEATS = 3


def violation(text):
    text = text.replace("act check_one_train_per_segment: Bool;", "act violation;")
    text, count = CHECK.subn(r"(!one_train_per_segment(\1)) -> violation . \2(\1);", text)
    assert count == 1, "check branch not found"
    return text


ENCODINGS = [  # (name, rewrite of the model, formula)
    ("check", lambda t: t, "one_train_per_segment_check.mcf"),
    ("at", direct, "one_train_per_segment_at.mcf"),
    ("violation", violation, "one_train_per_segment_violation.mcf"),
]


def main():
    setup()
    print(HEADER, flush=True)
    for n in TRAINS:
        for name, rewrite, formula in ENCODINGS:
            base = os.path.join(OUT, f"encodings_{name}_{n}_{SEGMENTS}")
            model = rewrite(scale(read_model("Controlled_trains_instance"), n, SEGMENTS))
            write_model(base + ".mcrl2", model)
            print(row("controlled", n, SEGMENTS, "direct + " + name,
                      measure_median(base, formula, REPEATS)), flush=True)


if __name__ == "__main__":
    main()
