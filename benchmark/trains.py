"""Section 6: how do the direct and idiomatic models scale with the number of
trains? Controlled instance only, 20 segments, 3 to 5 trains. Both models use
the at(t, p) encoding, as in fair.py, so their state spaces are identical.

The idiomatic model becomes very slow, so each tool call has a time limit
(TIMEOUT seconds) and later configurations of a model are skipped after a
timeout. Times are the median of REPEATS runs.

Run from anywhere, with the mCRL2 tools on PATH:  python3 benchmark/trains.py
"""
import os
import subprocess

import common
from common import HEADER, OUT, measure_median, read_model, row, scale, setup, write_model
from fair import FORMULA, direct

SEGMENTS = 20
TRAINS = [3, 4, 5]
REPEATS = 3
common.TIMEOUT = 300


def main():
    setup()
    print(HEADER, flush=True)
    models = [
        ("direct + at", lambda n: direct(scale(read_model("Controlled_trains_instance"), n, SEGMENTS))),
        ("idiomatic + at", lambda n: scale(read_model("idiomatic_at_controlled_instance"), n, SEGMENTS)),
    ]
    for name, make in models:
        for n in TRAINS:
            base = os.path.join(OUT, f"trains_controlled_{name.split()[0]}_{n}_{SEGMENTS}")
            try:
                write_model(base + ".mcrl2", make(n))
                print(row("controlled", n, SEGMENTS, name, measure_median(base, FORMULA, REPEATS)), flush=True)
            except subprocess.TimeoutExpired as e:
                print(f"{'controlled':<13}{n:>2}{SEGMENTS:>5} {name:<20} TIMEOUT after "
                      f"{common.TIMEOUT} s in {e.cmd[0]}", flush=True)
                break
            except Exception as e:
                print(f"{'controlled':<13}{n:>2}{SEGMENTS:>5} {name:<20} FAILED: {str(e)[:300]}", flush=True)
                break


if __name__ == "__main__":
    main()
