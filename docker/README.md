# RSL* toolchain in Docker

One Docker image with the RSL* tools from Mathias Vegeberg Edvold's MSc thesis
*Model Checking Support for the RSL\* Specification Language* (DTU, 2026). This
is the toolchain described in the paper *Verifying Railway Control Systems Using
the RSL\* Language and Tools*. The image also contains the model checkers the
tools drive, and mCRL2.

Every command and output in this README was run against the image.

## Contents

| Command | Version | Purpose | Licence |
|---|---|---|---|
| `rslst` | [Edvold/rslstar-model-checker](https://github.com/Edvold/rslstar-model-checker) @ `c3c5e37` | type checks and unfolds RSL\* specs | MIT |
| `Transpiler` | same commit | translates RSL\* to nuXmv / NuSMV / RT-Tester, can run the model checker | MIT |
| `nuXmv` | 2.2.0 | default model checker | FBK: academic/non-commercial only, **no redistribution** |
| `NuSMV`, `ltl2smv` | 2.7.1 | open-source model checker | LGPL |
| mCRL2 (`mcrl22lps`, `lps2lts`, `lps2pbes`, `pbessolve`, …) | 202607.0 (same as the macOS app) | the special course's target language | Boost |

**Not included:**

* **RT-Tester (`rtt-rsl`).** It is commercial (Verified Systems International).
  `--backend rtt` can still *translate*, but `check --backend rtt` will fail.
* **The old toolchain (`rsltc`, SAL).** The thesis replaces it.

The thesis used nuXmv 2.1.0, which can no longer be downloaded, so the image
uses 2.2.0.

## Build

You need Docker Desktop and an internet connection. The first build takes about
4–5 minutes, and the image is about 1.1 GB.

```sh
cd docker                 # from the repository root
docker build -t rslstar .
```

**On Apple Silicon:** the image is `linux/amd64`, because nuXmv and the mCRL2
`.deb` exist only for x86-64. Docker Desktop runs it under Rosetta (enabled by
default). The .NET tools are compiled natively and cross-targeted, so the
build itself is not emulated.

> **nuXmv licence:** the build downloads nuXmv, and by building you accept its
> licence (academic, non-commercial use only; redistribution in any form is not
> allowed). **Do not push this image to a registry or pass the image file
> around.** To share it, share the `docker/` folder and let others build it
> themselves.

## Run

Mount the folder that contains your specs as `/work`:

```sh
docker run --rm -it --platform linux/amd64 -v "$PWD":/work rslstar          # shell
docker run --rm     --platform linux/amd64 -v "$PWD":/work rslstar \
    Transpiler check Spec.rsl --unfold                                      # one command
```

For convenience, add an alias to `~/.zshrc`:

```sh
alias rsl='docker run --rm -it --platform linux/amd64 -v "$PWD":/work rslstar'
#   rsl                                    -> shell in the current folder
#   rsl Transpiler check Spec.rsl --unfold
#   rsl nuXmv -int Spec.smv
```

* **Only the mounted folder is visible.** Symlinks that point outside it don't
  resolve, so mount a folder that contains everything you need.
* **Files the tools write appear in your folder.** On a Linux host, add
  `--user "$(id -u):$(id -g)"` so they are not owned by root. This isn't needed
  on macOS.
* **`-t` is optional.** Without a TTY, error messages wrap at 100 columns
  (see [Changes to upstream](#changes-to-upstream)).

## The pipeline

```
Spec.rsl ── rslst typecheck ─────────────▶ OK, or type errors
         ── rslst unfold ────────────────▶ Spec_unfolded.rsl   (generic constructs expanded)
         ── Transpiler translate --unfold ▶ Spec.smv  or  Spec.rtt
         ── Transpiler check --unfold ────▶ runs nuXmv / NuSMV / rtt-rsl, reports the verdict
```

`Transpiler` has the type checker and unfolder built in, so in practice
`Transpiler check Spec.rsl --unfold` does everything. Use `rslst` when you want
to look at the type checker's or the unfolder's output on its own.

### `rslst`

| Command | What it does |
|---|---|
| `rslst typecheck Spec.rsl` | Parses and type checks. Prints nothing and exits 0 when the spec is OK. |
| `rslst unfold Spec.rsl` | Type checks and unfolds. Writes `Spec_unfolded.rsl` **next to the input and overwrites it if it exists**. |
| `rslst unfold Spec.rsl --transition-expr` | Also folds the transition rules into one transition expression, which is the form the SMV/RTT translators need. |

### `Transpiler`

* `Transpiler translate Spec.rsl [options]` writes `Spec.smv` (nuXmv/NuSMV) or
  `Spec.rtt` next to `Spec.rsl`.
* `Transpiler check Spec.rsl [options]` translates, runs the model checker, and
  then deletes the generated file.

| Option | Meaning |
|---|---|
| `--unfold` | Type check and unfold first. **Always pass it**, unless the input was made by `rslst unfold --transition-expr` (see the "Things that will bite you" list below). |
| `--backend nuxmv\|nusmv\|rtt` | Target language. The default is `nuxmv`. |
| `--lower_bound_int N`, `--upper_bound_int N` | Range used for unbounded `Int` (default −100..100). SMV needs finite integers. |
| `--keep-generated` | `check` only: keep the `.smv`/`.rtt` file. |
| `--check-file F` | `check` only: the command script fed to nuXmv/NuSMV (see [Check files](#check-files)). |

Exit code: 0 means all properties hold. 1 means a translation error, a violated
property, or a model checker error. 2 means the check file was not found.

## Worked example: the course's train specs

Work on **copies**. `rslst unfold` would otherwise overwrite the
`*_unfolded.rsl` reference files in `rsl/`.

```sh
mkdir -p out/scratch && cp rsl/*_trains_instance.rsl out/scratch/ && cd out/scratch
rsl
```

Inside the container:

```console
# rslst typecheck Controlled_trains_instance.rsl          # no output = OK
# rslst unfold Controlled_trains_instance.rsl             # -> Controlled_trains_instance_unfolded.rsl
#                                                          #    (identical to rsl/, apart from whitespace)
# Transpiler check Controlled_trains_instance.rsl --unfold
Translating to nuxmv backend...
× Identifier `min` is reserved keyword  (Controlled_trains_instance.rsl:8:16)
╰─▶ The identifier `min` is a reserved keyword in the backend nuxmv
```

`min` and `max` are built-in names in nuXmv/NuSMV, which is the same kind of
clash as in mCRL2. Rename them, keeping the
file name and the scheme name unchanged:

```console
# sed -i -E 's/\bmin\b/seg_min/g; s/\bmax\b/seg_max/g' *_trains_instance.rsl

# Transpiler check Controlled_trains_instance.rsl --unfold
Translating to nuxmv backend...
Finished translation successfully.
Model checking...
Model checking successful!

# Transpiler check Uncontrolled_trains_instance.rsl --unfold
...
× An error occured while model checking using nuxmv
╰─▶ LTL property 'G ((((t1 != t1 -> position_t1 != position_t1) & (t1 != t2 -> ...
The following counterexample was found:
  -> State: 1.1 <-
    uncontrolled_trains.position_t1 = 1
    uncontrolled_trains.position_t2 = 4
  -> State: 1.2 <-   position_t1 = 2
  -- Loop starts here
  -> State: 1.3 <-   position_t1 = 3
  -> State: 1.4 <-   position_t2 = 3        <- both trains on segment 3
  ...

# Transpiler check Controlled_trains_instance.rsl --unfold --backend nusmv
...
Model checking successful!

# Transpiler translate Controlled_trains_instance.rsl --unfold   # keep Controlled_trains_instance.smv to read
```

These are the same verdicts your mCRL2 translations give: `one_train_per_segment`
holds for the controlled spec and fails for the uncontrolled one.

## Things that will bite you

All of these were reproduced in the image.

1. **`rslst unfold X.rsl` overwrites `X_unfolded.rsl`.** In `rsl/`, that
   file is the supervisors' reference output.
2. **The scheme name must equal the file name.** Otherwise the Transpiler stops
   with `Module Name Mismatch`. Rename the copy, not just the file.
3. **Backend keywords can't be used as identifiers.** `min` and `max` (and
   other nuXmv keywords) are rejected for `nuxmv`/`nusmv`.
4. **Always use `--unfold`.** An `rslst unfold` output still contains
   transition *rules*. Without `--unfold` they are dropped, the `.smv` gets an
   empty `TRANS`, and nuXmv reports `syntax error at token "LTLSPEC"`. Only
   `rslst unfold --transition-expr` output can skip `--unfold`.
5. **Generic specs without configuration can only be type checked.**
   `Uncontrolled_trains_generic.rsl` fails to translate with
   `The type TrainId cannot be unfolded`. Abstract types and values need
   concrete values first.
6. **RT-Tester has no LTL.** The `rtt` backend rejects `ltl_assertion`
   ("Use the invariant construct instead"). `rtt-rsl` isn't in the image anyway.
7. **Default invariant checking is bounded.** The default check files use BMC
   for `invariant` properties. A message like
   `Invariant '... is true or false' is false` **with no counterexample** means
   "not decided within the BMC bound", not necessarily "violated". It never
   reports a false pass. For a definite answer, use a complete algorithm
   ([Check files](#check-files)).

## Check files

`Transpiler check` runs nuXmv/NuSMV in batch mode with a command script. The
defaults live next to the executable in `/opt/rslstar/bin/`:

| File | Used for | Commands |
|---|---|---|
| `check_file.txt` | nuXmv | `go_msat`, `msat_check_invar_bmc` (bounded), `check_ltlspec_ic3` |
| `check_file_nusmv.txt` | NuSMV (picked automatically) | `go`, `check_invar_bmc` (bounded), `check_ltlspec` |

To use your own, pass `--check-file F`. An absolute path is used as is. A
relative path is looked up in the current directory first, then in
`/opt/rslstar/bin/`. Complete (unbounded) checking of both invariants and LTL
looks like this:

```sh
# nuXmv: IC3 for invariants and LTL
printf 'read_model\ngo_msat\nbuild_boolean_model\ncheck_invar_ic3\ncheck_ltlspec_ic3\nquit\n' > proof_nuxmv.txt
Transpiler check Spec.rsl --unfold --check-file proof_nuxmv.txt

# NuSMV: BDD-based
printf 'go\ncheck_invar\ncheck_ltlspec\nquit\n' > proof_nusmv.txt
Transpiler check Spec.rsl --unfold --backend nusmv --check-file proof_nusmv.txt
```

## Using the model checkers and mCRL2 directly

```sh
Transpiler translate Spec.rsl --unfold      # -> Spec.smv
nuXmv -int Spec.smv                         # interactive nuXmv shell
NuSMV Spec.smv                              # NuSMV batch run (BDD)
```

The mCRL2 scripts of this repository run unchanged in the container. For
example, `sh run.sh` works when the repository root is mounted. The mCRL2 GUI
tools (`mcrl2ide`, `ltsgraph`, …) are installed but have no display in the
container, so use the macOS app for those.

## Bundled examples

`/opt/rslstar/examples` contains the thesis's benchmark specs (generic sources;
regenerate the `*_unfolded.rsl` files with `rslst unfold`):

* `elevators/`, `stations/` (OneStation … TenStations, three-train variants,
  array variants) and `scalability/`.
  * `rslst_ltl/` folders use `ltl_assertion`.
  * `rslst_invar/` folders use the `invariant` construct.
* `translator-test-cases/`: the translator's per-backend test inputs, both
  valid and invalid.

Copy them out to work on them: `cp -r /opt/rslstar/examples /work/thesis-examples`.

## Changes to upstream

`patches/` holds two small fixes, applied at build time. To build the
unmodified upstream code instead, run
`docker build --build-arg APPLY_PATCHES=0 -t rslstar-upstream .`

* **`0001-diagnostics-utf8-and-no-tty.patch`** affects only how errors are
  printed. Upstream switches stdout to UTF-16, which suits a Windows console
  but garbles output on Linux. It also wraps text at the terminal width, which
  is 0 without a TTY. As a result, *every* error report crashed with
  `ArgumentException: chunkSize = -8` in scripts and pipes.
* **`0002-check-file-resolution.patch`** fixes how `--check-file` is resolved.
  Upstream ignores an absolute `--check-file` and resolves a relative one only
  against the install directory. With any other path, nuXmv cannot find the
  script and exits quietly, and the Transpiler then reports
  **`Model checking successful!` even for a violated property**. The patch also
  makes NuSMV use `check_file_nusmv.txt` by default. Upstream fed it the nuXmv
  script, which fails with `unknown command 'go_msat'`.

Both issues are probably worth reporting to the thesis author or the
supervisors.

## Changing versions

All versions are build arguments; see the top of the `Dockerfile`:

```sh
docker build --build-arg RSLSTAR_COMMIT=<full git sha> -t rslstar .
```

| Build arg | Default |
|---|---|
| `RSLSTAR_REPO`, `RSLSTAR_COMMIT` | `github.com/Edvold/rslstar-model-checker` @ `c3c5e37c…` |
| `NUXMV_VERSION`, `NUXMV_SHA256` | 2.2.0 |
| `NUSMV_VERSION`, `NUSMV_SHA256` | 2.7.1 (the URL scheme only fits 2.7.x) |
| `MCRL2_VERSION`, `MCRL2_SHA256` | 202607.0 |
| `APPLY_PATCHES` | `1` |

When you change a model checker version, also update its `*_SHA256`. Get it
from the `.sha256sum` file next to the nuXmv/NuSMV download, or from the
asset's digest on the mCRL2 GitHub release page. If a newer upstream commit no
longer accepts the patches, build with `APPLY_PATCHES=0`.

## Troubleshooting

* **`WARNING: The requested image's platform (linux/amd64) does not match the detected host platform`**:
  add `--platform linux/amd64` to `docker run`. The warning is harmless.
* **`exec format error`, or everything is very slow**: in Docker Desktop, go
  to Settings → General and enable *Use Rosetta for x86_64/amd64 emulation on
  Apple Silicon*.
* **`shift/reduce error at state …` during the build**: these are normal
  messages from the parser generator (FsYacc), not build errors.
