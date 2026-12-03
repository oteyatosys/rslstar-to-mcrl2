"""Shared code for the benchmarks: scale the train models to n trains and
m segments, and run the mCRL2 tools with timing."""
import os
import re
import shutil
import statistics
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "mcrl2")
OUT = os.path.join(ROOT, "out", "benchmark")
TIMEOUT = 900
TOOLS = ["mcrl22lps", "lpsinfo", "lps2lts", "lps2pbes", "pbessolve"]


def setup():
    """Check that the mCRL2 tools are on PATH and create the output directory."""
    missing = [t for t in TOOLS if shutil.which(t) is None]
    if missing:
        sys.exit("Error: " + ", ".join(missing) + " not found. Add the mCRL2 tools to PATH.")
    os.makedirs(OUT, exist_ok=True)


MODEL_DIRS = ["direct", "idiomatic"]
PROPERTIES = os.path.join(SRC, "properties")


def read_model(name):
    """Read a model from one of the model folders, by file name."""
    for d in MODEL_DIRS:
        path = os.path.join(SRC, d, name + ".mcrl2")
        if os.path.exists(path):
            with open(path) as f:
                return f.read()
    raise FileNotFoundError(f"{name}.mcrl2 not found in " + ", ".join(MODEL_DIRS))


def write_model(path, text):
    with open(path, "w") as f:
        f.write(text)


def scale(text, n, m):
    """Scale a model with trains t1, t2 and segments 1..5 to n trains and m
    segments. Train i starts on segment 2i - 1. Works on the direct and the
    idiomatic models, not on the unfolded ones."""
    trains = [f"t{i}" for i in range(1, n + 1)]
    start = {t: 1 + 2 * i for i, t in enumerate(trains)}
    if start[trains[-1]] > m:
        raise ValueError(f"{n} trains do not fit on {m} segments")

    def sub(pattern, repl, text, flags=0):
        new, count = re.subn(pattern, repl, text, flags=flags)
        assert count > 0 or pattern in OPTIONAL, f"no match for {pattern!r}"
        return new

    text = sub(r"struct t1 \| t2;", "struct " + " | ".join(trains) + ";", text)
    text = sub(r"_max = 5;", f"_max = {m};", text)
    text = sub(r"init_position\(t1\) = 1;\s*init_position\(t2\) = 4;",
               "\n    ".join(f"init_position({t}) = {start[t]};" for t in trains), text)
    # Only in the idiomatic models.
    text = sub(r"if\(init_position\(t1\).*?free\)\);",
               "".join(f"if(init_position({t}) == s, occupied({t}),\n      " for t in trains)
               + "free" + ")" * n + ";", text, flags=re.S)
    text = sub(r"Train\(t1, init_position\(t1\)\)\s*\|\| Train\(t2, init_position\(t2\)\)",
               "\n       || ".join(f"Train({t}, init_position({t}))" for t in trains), text)
    text = sub(r"Segment\(1, init_occupancy\(1\)\)(\s*\|\| Segment\(\d, init_occupancy\(\d\)\))*",
               "\n       || ".join(f"Segment({s}, init_occupancy({s}))" for s in range(1, m + 1)), text)
    return text


# Patterns that only occur in some of the models.
OPTIONAL = {
    r"if\(init_position\(t1\).*?free\)\);",
    r"Train\(t1, init_position\(t1\)\)\s*\|\| Train\(t2, init_position\(t2\)\)",
    r"Segment\(1, init_occupancy\(1\)\)(\s*\|\| Segment\(\d, init_occupancy\(\d\)\))*",
}


def run(cmd):
    """Run a tool and return (seconds, output). Fails on a non-zero exit."""
    t = time.perf_counter()
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=TIMEOUT)
    if r.returncode:
        raise RuntimeError(" ".join(cmd) + "\n" + r.stderr)
    return time.perf_counter() - t, r.stdout + r.stderr


def measure(base, formula):
    """Linearise, count summands, generate the state space and, if formula is
    given, check it. base is the model path without .mcrl2."""
    res = {}
    res["lin"], _ = run(["mcrl22lps", "-q", base + ".mcrl2", base + ".lps"])
    _, info = run(["lpsinfo", base + ".lps"])
    res["summands"] = int(re.search(r"action summands\s*:\s*(\d+)", info).group(1))
    res["lts"], out = run(["lps2lts", "-v", base + ".lps"])
    states, trans = re.findall(r"(\d+) states and (\d+) transitions", out)[-1]
    res["states"], res["trans"] = int(states), int(trans)
    res["pbes"] = res["solve"] = None
    res["result"] = "-"
    if formula:
        res["pbes"], _ = run(["lps2pbes", "-f", os.path.join(PROPERTIES, formula), base + ".lps", base + ".pbes"])
        res["solve"], out = run(["pbessolve", base + ".pbes"])
        res["result"] = out.strip()
    return res


def measure_median(base, formula, repeats):
    """Run measure repeats times and take the median of each time. The counts
    and the result are the same in every run."""
    runs = [measure(base, formula) for _ in range(repeats)]
    res = dict(runs[0])
    for key in ["lin", "lts", "pbes", "solve"]:
        if res[key] is not None:
            res[key] = statistics.median(r[key] for r in runs)
    return res


HEADER = (f"{'model':<13}{'n':>2}{'m':>5} {'solution':<20}{'states':>8}{'trans':>9}"
          f"{'summands':>9}{'lin':>7}{'lts':>8}{'pbes':>7}{'solve':>8}  result")


def row(model, n, m, solution, res):
    def t(x):
        return f"{x:.2f}" if x is not None else "-"
    return (f"{model:<13}{n:>2}{m:>5} {solution:<20}{res['states']:>8}{res['trans']:>9}"
            f"{res['summands']:>9}{t(res['lin']):>7}{t(res['lts']):>8}{t(res['pbes']):>7}"
            f"{t(res['solve']):>8}  {res['result']}")
