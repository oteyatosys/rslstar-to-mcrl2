"""Placement of the quantifiers in the at formula (report, LTL section):
one_train_per_segment_at_outer.mcf and _inner.mcf on the folded direct
translation with observation actions, 2 trains and 5 segments, with a time
limit of 30 s per tool call.

Run with the mCRL2 tools on PATH:  python3 benchmark/formulas.py
"""
import os
import subprocess

import common
from common import HEADER, OUT, measure, read_model, row, setup, write_model
from fair import direct

common.TIMEOUT = 30


def main():
    setup()
    print(HEADER, flush=True)
    for instance in ["Uncontrolled_trains_instance", "Controlled_trains_instance"]:
        base = os.path.join(OUT, "formulas_" + instance)
        write_model(base + ".mcrl2", direct(read_model(instance)))
        for form in ["outer", "inner"]:
            name = "direct + at, " + form
            try:
                print(row(instance.split("_")[0].lower(), 2, 5, name,
                          measure(base, f"one_train_per_segment_at_{form}.mcf")), flush=True)
            except subprocess.TimeoutExpired as e:
                print(f"{instance.split('_')[0].lower():<13}{2:>2}{5:>5} {name:<20} "
                      f"no result within {common.TIMEOUT} s in {e.cmd[0]}", flush=True)


if __name__ == "__main__":
    main()
