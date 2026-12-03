"""Compare the ways of checking G(one_train_per_segment) on the direct
(folded) translation, which has the whole state in one process (see
comparisons.md):

  none         no observation, state-space generation only (baseline)
  check        check_one_train_per_segment(b) in every state (the translation)
  at           at(t, p) for every train, idiomatic_one_train_per_segment.mcf
  violation    violation only where the property is false,
               checked with [true*][violation]false
  violation/a  the same model, checked with lps2lts --action=violation
               instead of a PBES

The controlled model is the main case (the property holds). The uncontrolled
model is the contrast (the property fails).

Run from anywhere, with the mCRL2 tools on PATH:  python3 benchmark/direct_encodings.py
"""
import os
import re

from common import HEADER, OUT, measure, read_model, row, run, scale, setup, write_model
from fair import CHECK, direct

CONFIGS = [(2, 60), (3, 25), (4, 12)]   # (trains, segments)

FORMULAS = {
    "none": None,
    "check": "one_train_per_segment.mcf",
    "at": "idiomatic_one_train_per_segment.mcf",
    "violation": os.path.join(OUT, "violation.mcf"),
}


def encode(text, encoding):
    if encoding == "check":
        return text
    if encoding == "violation":
        text = text.replace("act check_one_train_per_segment: Bool;", "act violation;")
        text, count = CHECK.subn(r"!one_train_per_segment(\1) -> violation . \2(\1);", text)
        assert count == 1, "check branch not found"
        return text
    return direct(text, encoding)


def search(base):
    """Look for the violation action during state-space generation."""
    res = {}
    res["lin"], _ = run(["mcrl22lps", "-q", base + ".mcrl2", base + ".lps"])
    _, info = run(["lpsinfo", base + ".lps"])
    res["summands"] = int(re.search(r"action summands\s*:\s*(\d+)", info).group(1))
    res["lts"], out = run(["lps2lts", "-v", "--action=violation", base + ".lps"])
    states, trans = re.findall(r"(\d+) states and (\d+) transitions", out)[-1]
    res["states"], res["trans"] = int(states), int(trans)
    res["pbes"] = res["solve"] = None
    found = len(re.findall(r"Action 'violation' found", out))
    res["result"] = f"violation found in {found} states" if found else "no violation"
    return res


def main():
    setup()
    write_model(FORMULAS["violation"], "[true*][violation]false\n")
    print(HEADER, flush=True)
    for k in ["controlled", "uncontrolled"]:
        for n, m in CONFIGS:
            src = scale(read_model(f"{k.capitalize()}_trains_instance"), n, m)
            for encoding in ["none", "check", "at", "violation"]:
                base = os.path.join(OUT, f"direct_{k}_{encoding}_{n}_{m}")
                try:
                    write_model(base + ".mcrl2", encode(src, encoding))
                    print(row(k, n, m, encoding, measure(base, FORMULAS[encoding])), flush=True)
                    if encoding == "violation":
                        print(row(k, n, m, "violation/a", search(base)), flush=True)
                except Exception as e:
                    print(f"{k:<13}{n:>2}{m:>5} {encoding:<20} FAILED: {str(e)[:300]}", flush=True)


if __name__ == "__main__":
    main()
