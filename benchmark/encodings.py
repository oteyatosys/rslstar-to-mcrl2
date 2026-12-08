"""Cost of two encodings of G(one_train_per_segment) on the folded direct
translation of the controlled instance (report, LTL section): the check
summand of the translation and the observation actions at(t, p).
20 segments, 3 to 5 trains, median of 3 runs.

Run with the mCRL2 tools on PATH:  python3 benchmark/encodings.py
"""
import os

from common import HEADER, OUT, measure_median, read_model, row, scale, setup, write_model
from fair import direct

ENCODINGS = [  # (name, rewrite of the model, formula)
    ("check", lambda text: text, "one_train_per_segment_check.mcf"),
    ("at", direct, "one_train_per_segment_at.mcf"),
]


def main():
    setup()
    print(HEADER, flush=True)
    for n in [3, 4, 5]:
        for name, rewrite, formula in ENCODINGS:
            base = os.path.join(OUT, f"encodings_{name}_{n}_20")
            write_model(base + ".mcrl2", rewrite(scale(read_model("Controlled_trains_instance"), n, 20)))
            print(row("controlled", n, 20, "direct + " + name,
                      measure_median(base, formula, 3)), flush=True)


if __name__ == "__main__":
    main()
