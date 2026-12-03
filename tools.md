# mCRL2 tools

mCRL2 is a toolset for modelling and verifying concurrent systems. A model is
written as a process specification (`.mcrl2`). The command-line tools then
convert it step by step into formats that can be simulated, checked against
properties, or compared with other models. Each tool reads one file and writes
another, so the tools can be chained.

## Pipeline

```
.mcrl2 --mcrl22lps--> .lps --lps2pbes + .mcf--> .pbes --pbessolve--> true/false
                        |
                        +--lps2lts--> .aut/.lts --ltscompare--> true/false
```

- **LPS** (linear process specification): a normal form of the process.
  Almost every other tool starts from it.
- **LTS** (labelled transition system): the explicit state space.
- **PBES** (parameterised Boolean equation system): the model and a
  property combined into one equation system. Its solution answers whether
  the property holds.

## Tools used in this project

| Tool | What it does | Example |
|---|---|---|
| `mcrl22lps` | Parses and type-checks a specification and linearises it to an LPS. | `mcrl22lps model.mcrl2 model.lps` |
| `lps2pbes` | Combines an LPS with a modal mu-calculus formula (`.mcf`) into a PBES. | `lps2pbes --formula=prop.mcf model.lps model.pbes` |
| `pbessolve` | Solves a PBES. Prints `true` if the property holds and `false` if not. | `pbessolve model.pbes` |
| `lpsactionrename` | Renames actions in an LPS using a rename file (`.ren`). | `lpsactionrename --renamefile=r.ren in.lps out.lps` |
| `lps2lts` | Generates the state space of an LPS. The output format follows the extension (`.aut`, `.lts`). | `lps2lts model.lps model.aut` |
| `ltscompare` | Checks whether two LTSs are equivalent, for example under strong bisimulation (`-ebisim`). | `ltscompare -ebisim a.aut b.aut` |

`run.sh` chains these tools to check the property in
`mcrl2/properties/one_train_per_segment_check.mcf` and to compare the translations.

## Other useful tools

| Tool | What it does |
|---|---|
| `mcrl2ide` | Graphical editor. Parses, simulates and checks properties from one window. A good place to start. |
| `lpsxsim` | Interactive simulator. Step through a model one action at a time. |
| `ltsgraph` | Draws a (small) state space as a graph. |
| `lpsinfo`, `ltsinfo` | Print summary information, such as the number of states and transitions. |
| `ltsconvert` | Converts between LTS formats and reduces an LTS modulo an equivalence, e.g. `-ebisim`. |
| `lps2lts -D -t` | Detects deadlocks and writes a trace to each one. |
| `pbessolve --file=model.lps` | Writes a counterexample or witness for the property. The PBES must be made with `lps2pbes -c`. |

## Tips

- Every tool has `--help`, which lists its options.
- `-v` (verbose) shows progress; useful for large state spaces.
- Full documentation: <https://www.mcrl2.org/web/user_manual/tools/tools.html>
