# mCRL2 to RSL*: a vending machine

A translation in the reverse direction, from an mCRL2 model to an RSL*
transition system. This folder is self-contained and does not depend on the
rest of the repository.

| File | What it is |
|---|---|
| `vm02.mcrl2` | The vending machine of the second variation of the mCRL2 tutorial (<https://mcrl2.org/web/user_manual/tutorial/machine/index.html>), unchanged |
| `vm02a.mcf`, `vm02b.mcf`, `vm02c.mcf` | Properties of the machine, the three the tutorial asks for in its exercise |
| `vm02d.mcf` | An extra property: no apple after two 10ct coins |
| `Vending_machine.rsl` | The RSL* translation. States are numbered U0-U4 and M0-M6. The properties are LTL assertions with the same names, with the mCRL2 versions as comments |
| `Vending_machine.mcrl2` | The 13 rules of the RSL* model written back as an mCRL2 process, one summand per rule. `run.sh` compares it with `vm02.mcrl2` |
| `run.sh` | Checks the properties on both sides: mCRL2 on `vm02.mcrl2`, nuXmv on the RSL* translation, and writes the linear process of `vm02` to `out/vm02_lps.txt`. `mcrl22lps` numbers the enumeration values differently from run to run, so this file can differ in names |

## The translation

* Each mCRL2 process becomes a state variable of a variant type, whose
  values are the states of the process. A state is the term that is left
  to do. The states are numbered in the order in which they are found
  when working through the terms from the process body (`U0`-`U4` for the
  user, `M0`-`M6` for the machine), and a comment gives the remaining term
  of each.
* Each transition of the composed system becomes a transition rule named
  after its action (`coin10` becomes `COIN_10`). An action that can happen from
  several pairs of states gets one rule per pair (`COIN_10_a`, `COIN_10_b`).
  `prod` is not synchronised and only changes the machine's state.
* A variable `last` holds the last action, so that LTL assertions can refer
  to actions. Every rule sets it, and `none` marks the start state, which no
  action leads into.
* A property `[true* . a1 . ... . an] false` becomes
  `G(~(p1 /\ X(p2 /\ ... X(pn))))`, where `pi` is `last = ai`. A negated
  action `!a` becomes `last ~= a /\ last ~= none`, since it must be an
  action that has happened.

## Run

Put the mCRL2 tools on `PATH` and run `./run.sh`. For the RSL* side it uses
`rslst`, `Transpiler` and `nuXmv` from the RSL* toolchain
(<https://github.com/Edvold/rslstar-model-checker>) if it is on `PATH`, and
otherwise a Docker image with the toolchain, named in `RSLSTAR_IMAGE`
(default `rslstar`). The expected output is:

```
vm02a (mCRL2): true
vm02b (mCRL2): true
vm02c (mCRL2): true
vm02d (mCRL2): true
Vending_machine.mcrl2 vs vm02 (strong bisimilarity): true
Vending_machine.rsl (type check): OK
vm02a (RSL*): true
vm02b (RSL*): true
vm02c (RSL*): true
vm02d (RSL*): true
```

Generated files go to `out/`. The results were produced with mCRL2 202607.0
and the RSL* toolchain at commit `c3c5e37`.
