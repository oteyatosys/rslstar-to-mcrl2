"""Fair comparison of the direct and the idiomatic translation, using the same
property encoding on both sides (see comparisons.md):

  at    both report positions with at(t, p) and use
        idiomatic_one_train_per_segment.mcf;
  none  no observation at all, so only linearisation and state-space
        generation are timed.

For 2 trains it also times the unfolded direct translation, which keeps the
positions as Int parameters instead of a function.

Run from anywhere, with the mCRL2 tools on PATH:  python3 benchmark/fair.py
"""
import os
import re

from common import HEADER, OUT, measure, read_model, row, scale, setup, write_model

CONFIGS = [(2, 60), (3, 25)]   # (trains, segments)

CHECK = re.compile(r"check_one_train_per_segment\(one_train_per_segment\((\w+)\)\) \.\s*(\w+)\(\1\);")


def direct(text, encoding):
    """Replace the check branch of a direct model by the given encoding."""
    if encoding == "at":
        text = text.replace("act check_one_train_per_segment: Bool;", "act at: TrainId # SegmentId;")
        text, count = CHECK.subn(r"sum t: TrainId. at(t, \1(t)) . \2(\1);", text)
    else:
        text, count = CHECK.subn("delta;", text)
    assert count == 1, "check branch not found"
    return text


def idiomatic(text, encoding):
    """The idiomatic models already use at; for none, remove it."""
    if encoding == "none":
        assert "+ at(t, p) . Train(t, p);" in text, "at branch not found"
        text = text.replace("+ at(t, p) . Train(t, p);", "+ delta;")
    return text


def main():
    setup()
    print(HEADER, flush=True)
    for k in ["uncontrolled", "controlled"]:
        for n, m in CONFIGS:
            for encoding in ["at", "none"]:
                formula = "idiomatic_one_train_per_segment.mcf" if encoding == "at" else None
                for style, model, transform in [
                        ("direct", f"{k.capitalize()}_trains_instance", direct),
                        ("idiomatic", f"idiomatic_{k}_instance", idiomatic)]:
                    name = f"{style} + {encoding}"
                    base = os.path.join(OUT, f"fair_{style}_{k}_{encoding}_{n}_{m}")
                    try:
                        write_model(base + ".mcrl2", transform(scale(read_model(model), n, m), encoding))
                        print(row(k, n, m, name, measure(base, formula)), flush=True)
                    except Exception as e:
                        print(f"{k:<13}{n:>2}{m:>5} {name:<20} FAILED: {str(e)[:300]}", flush=True)
            if n == 2:
                # The unfolded files have one rule per train, so only the
                # number of segments can be scaled.
                model = f"{k.capitalize()}_trains_instance_unfolded"
                base = os.path.join(OUT, f"fair_{model}_{m}")
                name = "unfolded + check"
                try:
                    write_model(base + ".mcrl2", read_model(model).replace("_max = 5;", f"_max = {m};"))
                    print(row(k, n, m, name, measure(base, "one_train_per_segment.mcf")), flush=True)
                except Exception as e:
                    print(f"{k:<13}{n:>2}{m:>5} {name:<20} FAILED: {str(e)[:300]}", flush=True)


if __name__ == "__main__":
    main()
