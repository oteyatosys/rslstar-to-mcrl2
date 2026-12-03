# Report plan

*Translating RSL\* Railway Models to mCRL2*

Hand-in: 9 December. Target: about 12–15 pages before the appendix.

## Principles

- **One running example.** The direct translation is presented on the
  controlled instance (`Controlled_trains_instance`). It has every construct:
  array variable, quantified rules, a quantified guard and the assertion.
- **The simpler cases are short.** The uncontrolled instance only differs in
  the guard, and the unfolded versions are a special case of the same
  translation. Each gets a paragraph, not a section.
- **The new work gets the space.** The supervisors have already seen the
  direct translations. The parts that are new since the meeting are the
  alternative property encodings, the idiomatic translation and the
  performance comparison.
- **Few, small results.** Each result section shows one main table. Full
  tables go in the appendix or stay in `comparisons.md`.
- **The details are in the repository.** `translation.md` explains every
  construct. The report explains the ideas and refers to the repository for
  the rest.

## Sections

### 1. Introduction (≈ 1 page)

- Goal of the course: translate RSL* transition systems to mCRL2 and find the
  challenges of doing so.
- What was done: a direct translation, an idiomatic translation, alternative
  property encodings and a performance comparison.
- Overview of the report.

Source: `report/sources/1_introduction.tex` (update the contributions).

### 2. Background (≈ 2 pages)

- 2.1 RSL* transition systems: variables, `init_constraint`, named guarded
  rules, `[=]` and quantified rules, LTL assertions. The unfolder, briefly.
- 2.2 mCRL2: sorts and maps, processes with parameters, `+`, `sum`, conditions,
  parallel composition with `comm`, `allow` and `hide`, multi-actions, the
  modal mu-calculus, and the tool chain `mcrl22lps`, `lps2lts`, `lps2pbes`,
  `pbessolve`.

The parallel composition part is new: it is needed for section 6.

Source: `report/sources/2_background.tex`.

### 3. The railway specifications (≈ 1 page)

- The controlled instance in full, as an RSL* listing: 2 trains and
  5 segments. This is the running example.
- The uncontrolled instance: the same without the control condition in the
  guard. Show only the difference.
- The unfolded versions: produced by the unfolder, with one variable and one
  rule per train. One sentence and a short excerpt.
- The property `one_train_per_segment`, and the expected results: false for
  uncontrolled, true for controlled.
- Mention that the transition system of the controlled instance was renamed
  to `controlled_trains` (TODO.md).

Source: `report/sources/3_running_example.tex`.

### 4. Direct translation (≈ 3 pages)

All on the controlled instance, with short listings from
`mcrl2/direct/Controlled_trains_instance.mcrl2`.

- 4.1 Scheme, types and values: schemes have no counterpart, variant type →
  `struct`, subtype → `Int`, `_min` and `_max`, the axiom as an equation.
- 4.2 State and initial state: one process, array variable → function-typed
  parameter `Positions`, `init_position`.
- 4.3 Transition rules: quantified rule → `sum t: TrainId`, guard → condition,
  update → function update `position[t -> ...]`, `[=]` → `+`. The quantified
  control guard copied as `forall`.
- 4.4 Subtypes: no check in mCRL2. The three options and why we choose to leave
  the check to RSL* (confidence conditions). Mention the extra start state
  that a check on `init` gives. Source: "Keeping variables inside a subtype"
  and "Initial values outside the subtype" in `translation.md`.
- 4.5 The LTL assertion: Boolean function plus check branch, and the formula
  `[true*][check_one_train_per_segment(false)]false`. Refer forward to
  section 5 for the alternatives.
- 4.6 The other three specifications, briefly:
  - Uncontrolled: the control condition is left out.
  - Unfolded: one `Int` parameter per variable, one action per rule without
    parameters, and the unfolded text kept as it is, including
    `t1 != t1` and similar.
  - Correctness: each translation is strongly bisimilar to the translation of
    its unfolded version, after renaming the actions. So the unfolder is not
    needed: mCRL2 does the unfolding with `sum`.

Sources: `report/sources/4_unfolded_uncontrolled.tex`, `5_unfolded_controlled.tex`
and `6_before_unfolding.tex` (merge and rewrite around the controlled
instance).

**Result to show:** the verdict table from `run.sh` (4 direct translations,
plus the 2 bisimulation checks).

### 5. Checking LTL assertions in mCRL2 (≈ 1.5 pages)

mCRL2 has no LTL and checks actions, not states. For `G p` the state, or the
value of `p`, must be made visible as actions. The four approaches, each with
a two-line snippet:

1. Check branch (Boolean self-loop) — the translation in section 4.
2. Observation actions `at(t, p)`, with `p` written in the formula.
3. Violation action only where `p` is false, checked with a formula or with
   `lps2lts --action=violation`.
4. Monitor process that copies the state, for component-based models.

One table with the trade-offs: mechanical or by hand, needs global state or
not, transitions added, formula.

**Result to show:** a small table from `benchmark/direct_encodings.py` for one
configuration (controlled, 3 trains, 25 segments). On the direct translation
the encoding hardly matters. `lps2lts --action` gives the quickest
counterexample trace.

Mention that only `G p` is handled. Other LTL operators are an open point
(section 8).

Sources: "LTL assertions" and "Alternative ways to check `G p`" in
`translation.md`, "Property encodings on the direct translation" in
`comparisons.md`.

### 6. Idiomatic translation (≈ 2.5 pages)

- Motivation: the direct translation copies the RSL* structure (one process,
  global state). The usual mCRL2 style is components in parallel with local
  state that synchronise on actions.
- 6.1 Uncontrolled: one `Train` process per train, `||`, and why `allow` is
  needed (one rule per step, no multi-actions). Short.
- 6.2 Controlled: `Segment` processes with `Occupancy`, a move as the
  multi-action `MOVE_RIGHT(t) | release(t, p) | claim(t, p + 1)`, and
  `comm`, `allow` and `hide`. The RSL* guard over all other trains becomes
  "the destination segment accepts the train". Listing of `Train`, `Segment`
  and `init`.
- 6.3 The property: no process has the whole state, so we use `at` (approach 2)
  or a monitor (approach 4). Refer to section 5.
- 6.4 Mapping table from RSL* constructs to the idiomatic model (from
  `translation.md`).
- 6.5 Correctness: strongly bisimilar to the direct translation, with the
  observation actions hidden. The monitor versions are bisimilar without
  hiding.
- Limitation: this is a modelling strategy for this specification, not a
  mechanical translation. Rewriting the guard as "the segment is free" uses
  what the guard means.

Source: "Idiomatic (component-based) translation" in `translation.md`, and the
files `idiomatic_*.mcrl2`.

### 7. Performance comparison (≈ 2 pages)

- Question: is the idiomatic model a better model for the mCRL2 tools?
- Setup: scaling to n trains and m segments, the tool chain that is timed, the
  mCRL2 version and the machine.
- Fairness: both models must use the same property encoding. With the same
  encoding the state spaces are identical.
- **Main table:** direct against idiomatic with the same encoding (`at`),
  uncontrolled and controlled, 2×60 and 3×25: states, transitions, summands,
  and `lps2lts` and `pbessolve` times. Source: `benchmark/fair.py`.
- **Small table:** direct (function), unfolded direct (`Int`) and idiomatic
  for 2×60. It shows that the uncontrolled gain comes from the state
  representation, not the style.
- Explanation:
  - Controlled idiomatic is 16–70 times slower: the summand explosion in
    linearisation (14160 summands against 2).
  - Uncontrolled idiomatic is faster, because of `Int` parameters instead of a
    function.
  - The property encoding is not what matters.
- Threats to validity: single runs, default tool options, small models, one
  machine.

The first experiment (`benchmark/solutions.py`, three solutions) is not
needed in the report: the fair comparison answers the question. It can go in
the appendix or be left out.

Source: `comparisons.md`.

### 8. Challenges and limitations (≈ 1 page)

A list, each with one or two sentences and a reference to `translation.md`:

- Schemes have no counterpart.
- Subtypes are not checked, and initial values outside the subtype
  (section 4.4).
- Initial constraints that do not fix every variable.
- Values that are not fixed by an axiom.
- LTL assertions other than `G p`.
- The idiomatic translation is not mechanical.
- No variadic process parameters: a generic state needs a function or a list,
  which is slower than `Int` parameters.

Source: "Open questions" in `translation.md`, `report/sources/8_challenges.tex`.

### 9. Conclusion and outlook (≈ 1 page)

- Summary: the direct translation is mechanical and works without the unfolder.
  The idiomatic style is more local but not faster when the components
  interact. The property encoding can be made equal for both.
- Outlook / thesis: an automatic translator for the direct translation, more
  LTL operators, larger railway models, and better idiomatic models (fewer
  parallel processes). This links to the thesis outline, which is a separate
  deliverable.

### Appendix

- A. The full controlled translations: direct and idiomatic (monitor version
  optional).
- B. The formula files and `run.sh`.
- C. Optional: the full benchmark tables, or a reference to `comparisons.md`
  and `benchmark/`.

Only the controlled files go in the appendix. The other files are in the
repository.

## Results to produce before writing

1. **Rerun the benchmarks with repetitions** (for example the median of 5
   runs) for the two tables in section 7 and the table in section 5. The
   current numbers are single runs.
2. Write down the mCRL2 version (202607.0) and the machine for the setup.
3. Copy the current model files to `report/examples/`. The copies there are
   from before the subtype change: they still contain `isSegmentId`, and the
   idiomatic files are missing. The LaTeX draft (sections 4, 5, 6 and 8) also
   still describes the `isSegmentId` check, so those parts must be rewritten
   for the "no check" decision.

## Order of work

1. Sections 4 and 3: rewrite the existing draft around the controlled
   instance.
2. Sections 5, 6 and 7: new text, from `translation.md` and `comparisons.md`.
3. Section 8, then 1 and 9 last.
4. Background (section 2): add parallel composition and multi-actions.
