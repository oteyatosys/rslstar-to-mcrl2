# Comparing the direct and the idiomatic translations

To find out whether idiomatic mCRL2 is faster than the direct translation,
we compare the running times of the mCRL2 tools on both. The comparison only
makes sense if both models do the same amount of work, so we also compare
different ways of checking the LTL assertion
`G(one_train_per_segment)` (see "Alternative ways to check `G p`" in
[translation.md](translation.md)).

All models check the subtype with `isSegmentId` on every update, the direct
models in each rule and the idiomatic models in the moves of `Train`. The
initial values are not checked (see "Keeping variables inside a subtype" and
"Initial values outside the subtype" in [translation.md](translation.md)).
The check does not change the state spaces.

## The solutions

We compare three solutions. Each one is a model style combined with a way of
making the property visible to the mu-calculus formula. All three exist for
both the uncontrolled and the controlled specification.

| Solution          | Files                                       | Formula                              |
|-------------------|---------------------------------------------|--------------------------------------|
| direct + check    | `Uncontrolled_trains_instance.mcrl2`, `Controlled_trains_instance.mcrl2` | `one_train_per_segment_check.mcf`          |
| idiomatic + at    | `idiomatic_at_uncontrolled_instance.mcrl2`, `idiomatic_at_controlled_instance.mcrl2` | `one_train_per_segment_at.mcf` |
| idiomatic + monitor | `idiomatic_monitor_uncontrolled_instance.mcrl2`, `idiomatic_monitor_controlled_instance.mcrl2` | `one_train_per_segment_check.mcf`          |

The models are in `mcrl2/direct/` and `mcrl2/idiomatic/`, and the formulas
in `mcrl2/properties/`. The unfolded translations
(`*_unfolded.mcrl2`) are not part of the timing comparison. `run.sh` already
shows that they are strongly bisimilar to the direct translations.

### Direct + check

The direct translation copies the RSL* transition system. It is **one process**
whose parameter is the whole state, the array variable `position`, which
becomes a function from trains to segments:

```
sort Positions = TrainId -> SegmentId;

proc controlled_trains(position: Positions) = ...
```

Each quantified RSL* rule becomes one summand with `sum t: TrainId`. The guard
can read the whole state, so the control condition from RSL* (no other train
on the destination segment) is copied directly as a quantifier. The update is
a function update:

```
    (sum t: TrainId.
        ((position(t) < _max) && isSegmentId(position(t) + 1) &&
         (forall tr2: TrainId. (tr2 != t => position(tr2) != position(t) + 1))) ->
            MOVE_RIGHT(t) .
            controlled_trains(position[t -> position(t) + 1]))
```

The property is copied as a Boolean function over the state:

```
map one_train_per_segment: Positions -> Bool;
var position: Positions;
eqn one_train_per_segment(position) =
      forall tr1,tr2: TrainId.
        (tr1 != tr2 => position(tr1) != position(tr2));
```

An extra summand reports its value in every state, without changing the state:

```
    check_one_train_per_segment(one_train_per_segment(position)) .
        controlled_trains(position);
```

The formula only has to say that `false` is never reported:

```
[true*][check_one_train_per_segment(false)]false
```

Cost of the property: **one self-loop per state.**

### Idiomatic + at

The idiomatic translation uses the usual mCRL2 style. Every train is its
**own process with local state**: it knows only its identity and its
position, as a plain `Int`. The guard keeps only the local part of the RSL*
guard (the bound check):

```
proc Train(t: TrainId, p: SegmentId) =
     (p < _max && isSegmentId(p + 1)) -> MOVE_RIGHT(t) | t_release(p) | t_claim(p + 1) . Train(t, p + 1)
   + (p > _min && isSegmentId(p - 1)) -> MOVE_LEFT(t)  | t_release(p) | t_claim(p - 1) . Train(t, p - 1)
   + at(t, p) . Train(t, p);
```

In the uncontrolled model a move is just `MOVE_RIGHT(t) . Train(t, p + 1)`.
In the controlled model the RSL* condition over all other trains is replaced
by **one process per segment**, which knows whether it is free. A move releases the old segment and claims the new one in the same
multi-action, so it can only happen if the new segment is free:

```
proc Segment(s: SegmentId, free: Bool) =
      free -> s_claim(s)   . Segment(s, false)
   + !free -> s_release(s) . Segment(s, true);
```

The processes are put in parallel. `comm` matches the train side with the
segment side, `allow` only lets complete moves through, one at a time, and
`hide` removes the synchronisations from the visible moves:

```
init
  hide({claimed, released},
    allow({MOVE_RIGHT | released | claimed,
           MOVE_LEFT  | released | claimed,
           at},
      comm({t_claim   | s_claim   -> claimed,
            t_release | s_release -> released},
          Train(t1, init_position(t1))
       || Train(t2, init_position(t2))
       || Segment(1, init_free(1))
       || ...
       || Segment(5, init_free(5))
      )));
```

No process knows the whole state, so the property cannot be a function over
it. Instead, each train shows its position with the observation action
`at(t, p)` (the last summand of `Train`), and the property is written in the
formula, in terms of these actions: two different trains must never offer
`at` for the same segment in the same state.

```
[true*] forall tr1, tr2: TrainId, s: Int.
  (val(tr1 != tr2) => !(<at(tr1, s)>true && <at(tr2, s)>true))
```

Cost of the property: **one self-loop per train per state**, and a formula
that quantifies over trains and segments. The property also had to be
rewritten by hand.

### Idiomatic + monitor

This solution keeps the idiomatic trains and segments, but adds a
**monitor process** that keeps a copy of all positions, only for checking the
property. The trains no longer have `at` actions. Instead, each move also
synchronises with the monitor. The train offers `t_move_right(t)`, the
monitor `m_move_right(t)`, and the communication is the visible
`MOVE_RIGHT(t)` (likewise for left):

```
proc Train(t: TrainId, p: SegmentId) =
     (p < _max && isSegmentId(p + 1)) -> t_move_right(t) | t_release(p) | t_claim(p + 1) . Train(t, p + 1)
   + (p > _min && isSegmentId(p - 1)) -> t_move_left(t)  | t_release(p) | t_claim(p - 1) . Train(t, p - 1);
```

The monitor follows the moves and updates its copy of the state. Because it
has the whole state, it can use the same Boolean function and check branch as
the direct translation:

```
proc Monitor(position: Positions) =
     sum t: TrainId. m_move_right(t) . Monitor(position[t -> position(t) + 1])
   + sum t: TrainId. m_move_left(t)  . Monitor(position[t -> position(t) - 1])
   + check_one_train_per_segment(one_train_per_segment(position)) . Monitor(position);
```

The monitor is one more component in the parallel composition, with two more
communications. Every move must now synchronise with the monitor as well:

```
init
  hide({claimed, released},
    allow({MOVE_RIGHT | released | claimed,
           MOVE_LEFT  | released | claimed,
           check_one_train_per_segment},
      comm({t_move_right | m_move_right -> MOVE_RIGHT,
            t_move_left  | m_move_left  -> MOVE_LEFT,
            t_claim      | s_claim      -> claimed,
            t_release    | s_release    -> released},
          Train(t1, init_position(t1))
       || ...
       || Monitor(init_position)
      )));
```

The formula is the same as for the direct translation,
`[true*][check_one_train_per_segment(false)]false`.

Cost of the property: **one self-loop per state**, as in the direct
translation, plus a copy of the state in the monitor. The monitor's state is
determined by the trains' state, so it adds no states. The models are strongly
bisimilar to the direct translations, without hiding any actions. This is the
only one of the three idiomatic encodings that gives exactly the same state
space as the direct translation, so it is the fair one to compare with.

## Method

The instances in the repository have 2 trains and 5 segments, which is too
small to measure. For the benchmarks we scale each model to `n` trains and
`m` segments: we extend `TrainId`, set `_max = m`, place train `i` on segment
`2i - 1`, and add the extra `Train` and `Segment` processes to `init`. The
formulas need no change. We measure each step of the tool chain:

```
mcrl22lps model.mcrl2 model.lps          # lin
lps2lts model.lps                        # lts
lps2pbes -f formula.mcf model.lps model.pbes
pbessolve model.pbes                     # solve
```

There are two benchmarks, one per question:

| Benchmark | Script | Question | Configurations |
|-----------|--------|----------|----------------|
| Property encodings | `benchmark/direct_encodings.py` | does the way `G p` is encoded matter? | controlled direct model, 3 trains, 25 segments, median of 5 runs |
| Direct vs idiomatic | `benchmark/fair.py` | is the idiomatic model a better model for the tools? | both instances, 2 trains, 10, 20 and 40 segments, median of 3 runs |

The models are written to `out/benchmark/`. All models check the subtype on
updates with `isSegmentId`. Times are in seconds, mCRL2 202607.0, default
options. Runs under about 0.2 s are dominated by tool start-up.

`benchmark/solutions.py` times the three solutions above against each other.
It is kept for reference but not used in the report: it mixes the modelling
style with the property encoding.

## Property encodings on the direct translation

The direct (folded) translation has the whole state in one process, so all
the property encodings from "Alternative ways to check `G p`" in
[translation.md](translation.md) can be used there. We compare them on
`Controlled_trains_instance.mcrl2`, where the property holds.

| Encoding    | Change to the check branch                                         | Check |
|-------------|--------------------------------------------------------------------|-------|
| none        | replaced by `delta` (baseline)                                     | state space only |
| check       | unchanged: `check_one_train_per_segment(one_train_per_segment(position))` | `[true*][check_one_train_per_segment(false)]false` |
| at          | `sum t: TrainId. at(t, position(t))`                               | `one_train_per_segment_at.mcf` |
| violation   | `!one_train_per_segment(position) -> violation`                    | `[true*][violation]false` |

A monitor is left out: in the direct translation it would only copy the
state that the process already has.

3 trains, 25 segments, 2300 states for every encoding:

| Encoding  | Transitions        | lin  | lts  | pbes | solve | Result |
|-----------|-------------------:|-----:|-----:|-----:|------:|--------|
| none      | 12144              | 0.06 | 0.55 | -    | -     | -      |
| check     | 14444 (+1 × 2300)  | 0.05 | 0.56 | 0.05 | 0.67  | true   |
| at        | 19044 (+3 × 2300)  | 0.06 | 0.57 | 0.05 | 0.72  | true   |
| violation | 12144 (+0)         | 0.05 | 0.62 | 0.05 | 0.75  | true   |

### Conclusion

- **The encodings differ exactly in the number of transitions they add.** The
  check branch adds one self-loop per state, `at` one per train per state, and
  the violation action one per violating state, which is none here.
- **The running time hardly depends on the encoding.** The times differ by at
  most about 15%. Most of the time goes into the work done in every state, not
  into the extra transitions.
- `lps2lts --action=violation` gives the verdict without a PBES and can give a
  trace to a violation (`--trace`), which makes it the quickest way to a
  counterexample.

We keep the check branch for the direct translation. It costs the same as the
alternatives, it is mechanical, and the idiomatic monitor can use the same
formula.

## Direct vs idiomatic: the same encoding on both sides

> The unfolded rows below are kept as a record. `fair.py` no longer measures
> the unfolded model; the report argues instead that it cannot differ much from
> the folded one (bisimilar, same conditions per state, no growth in summands).

The question is whether the idiomatic style is a better way to model the
problem for the mCRL2 tools. To answer it, the direct and the idiomatic model
must check the property in the same way. Both therefore use `at(t, p)` and
`one_train_per_segment_at.mcf`. In the direct models the check branch is
replaced by:

```
    sum t: TrainId. at(t, position(t)) . controlled_trains(position);
```

and in the unfolded direct models by `at(t1, position_t1)` and
`at(t2, position_t2)`. The unfolded models keep the positions as separate
`Int` parameters, like the idiomatic trains, which separates the effect of the
style from the effect of the function-valued state. They have one rule per
train, so the number of trains is fixed at 2 and only the number of segments
grows.

Within each instance and size the three models have exactly the same number of
states and transitions. All verdicts are as expected: `false` for the
uncontrolled instance and `true` for the controlled one.

Controlled instance:

| m  | States | Transitions | Model     | Summands | lin  | lts   | solve |
|---:|-------:|------------:|-----------|---------:|-----:|------:|------:|
| 10 | 45     | 234         | direct    | 3        | 0.05 | 0.14  | 0.14  |
|    |        |             | unfolded  | 5        | 0.05 | 0.13  | 0.14  |
|    |        |             | idiomatic | 362      | 0.06 | 0.18  | 0.19  |
| 20 | 190    | 1064        | direct    | 3        | 0.05 | 0.15  | 0.16  |
|    |        |             | unfolded  | 5        | 0.05 | 0.14  | 0.16  |
|    |        |             | idiomatic | 1522     | 0.09 | 0.88  | 0.98  |
| 40 | 780    | 4524        | direct    | 3        | 0.05 | 0.20  | 0.24  |
|    |        |             | unfolded  | 5        | 0.05 | 0.14  | 0.26  |
|    |        |             | idiomatic | 6242     | 0.22 | 12.68 | 14.36 |

Uncontrolled instance:

| m  | States | Transitions | Model     | Summands | lin  | lts   | solve |
|---:|-------:|------------:|-----------|---------:|-----:|------:|------:|
| 10 | 100    | 560         | direct    | 3        | 0.05 | 0.14  | 0.14  |
|    |        |             | unfolded  | 5        | 0.05 | 0.13  | 0.14  |
|    |        |             | idiomatic | 6        | 0.05 | 0.13  | 0.14  |
| 20 | 400    | 2320        | direct    | 3        | 0.05 | 0.15  | 0.14  |
|    |        |             | unfolded  | 5        | 0.05 | 0.14  | 0.14  |
|    |        |             | idiomatic | 6        | 0.05 | 0.14  | 0.14  |
| 40 | 1600   | 9440        | direct    | 3        | 0.05 | 0.22  | 0.14  |
|    |        |             | unfolded  | 5        | 0.04 | 0.16  | 0.15  |
|    |        |             | idiomatic | 6        | 0.04 | 0.15  | 0.14  |

Summands are the action summands of the linear process (`lpsinfo`).

### Conclusion

- **Controlled: the idiomatic model is much slower, and the gap grows with
  the number of segments.** `mcrl22lps` turns the parallel composition into
  one process with a summand for every way a train, its old segment and its
  new segment can synchronise. Each time the number of segments doubles, the
  number of summands roughly quadruples (362, 1522, 6242), against 3 in the
  direct model. Both `lps2lts` and `pbessolve` try every summand in every
  state, so at 40 segments the idiomatic model is about 60 times slower.
- **Uncontrolled: the idiomatic model is slightly faster, but not because of
  the style.** At 40 segments the idiomatic and the unfolded direct model are
  about equally fast (0.15 and 0.16 s) and the folded direct model is slower
  (0.22 s). The
  gain comes from keeping the positions as plain `Int` parameters instead of
  a function `TrainId -> SegmentId` with function updates, and a direct
  translation can get that gain too. The effect is small at these sizes.
- **When the property fails, `pbessolve` is fast for every model** (about
  0.14 s), probably because it stops at the first counterexample.

The idiomatic style describes the problem more locally, and the property
encoding can be made equal on both sides. But it is not a better model for the
mCRL2 tools here. When the components interact, as the trains and segments do
in the controlled specification, the size of the linear process dominates the
running time.

## Open points

- Runs under about 0.2 s are dominated by tool start-up, so the small
  configurations mainly show the number of summands, not the running time.
- The unfolded comparison only covers 2 trains, because the unfolded files
  have one rule per train and are not scaled automatically.
- The tools were run with their default options. Other linearisation or
  rewriter options may change the picture, especially for the controlled
  idiomatic model.
- A controlled idiomatic model with one controller process instead of the
  segment processes (`idiomatic_controller_controlled_instance.mcrl2`) avoids
  the summand explosion. It is not part of `fair.py`. Measured with the same
  scaling, 2 trains, `at`, median of 3 runs:

  | m  | Summands | lts  | solve |
  |---:|---------:|-----:|------:|
  | 10 | 6        | 0.13 | 0.14  |
  | 20 | 6        | 0.15 | 0.17  |
  | 40 | 6        | 0.20 | 0.32  |

  It is as fast as the direct translation, but it puts the shared information
  back in one process.

## Scaling the number of trains (`benchmark/trains.py`)

Controlled instance, 20 segments, 2 to 5 trains, both models with `at`, single
run, default options. All verdicts `true`.

| n | States | Transitions | Model     | Summands | lin  | lts    | solve  |
|--:|-------:|------------:|-----------|---------:|-----:|-------:|-------:|
| 2 | 190    | 1064        | direct    | 3        | 0.06 | 0.15   | 0.16   |
|   |        |             | idiomatic | 1522     | 0.09 | 0.89   | 1.00   |
| 3 | 1140   | 9234        | direct    | 3        | 0.05 | 0.34   | 0.43   |
|   |        |             | idiomatic | 2283     | 0.11 | 6.96   | 7.91   |
| 4 | 4845   | 50388       | direct    | 3        | 0.06 | 1.57   | 2.07   |
|   |        |             | idiomatic | 3044     | 0.13 | 38.33  | 45.00  |
| 5 | 15504  | 193800      | direct    | 3        | 0.05 | 7.13   | 9.87   |
|   |        |             | idiomatic | 3805     | 0.16 | 153.57 | 185.43 |

- Each extra train adds 761 idiomatic summands (linear in n at fixed m).
- Cost per state grows in both: direct about 0.3 ms (n=3) to 0.5 ms (n=5),
  from the quantifier over trains; idiomatic about 6 to 10 ms.
- From 3 trains on the idiomatic model stays about 20 times slower.
- An earlier attempt at 40 segments was stopped: the direct model took 28.6 s
  (lts) for 4 trains (91390 states), and 5 trains has 658008 states; the
  idiomatic model would have taken hours.

Rerun with median of 3 runs, 3 to 5 trains (`trains.py`, used in the report):

| n | States | Model     | Summands | lin  | lts    | solve  |
|--:|-------:|-----------|---------:|-----:|-------:|-------:|
| 3 | 1140   | direct    | 3        | 0.05 | 0.35   | 0.42   |
|   |        | idiomatic | 2283     | 0.11 | 6.84   | 7.84   |
| 4 | 4845   | direct    | 3        | 0.05 | 1.61   | 2.15   |
|   |        | idiomatic | 3044     | 0.13 | 37.74  | 44.90  |
| 5 | 15504  | direct    | 3        | 0.05 | 7.06   | 9.84   |
|   |        | idiomatic | 3805     | 0.16 | 151.02 | 184.58 |

## Deriving the `at` formula from the RSL* predicate

Four forms of the `at` formula for `G(all tr1, tr2 :- tr1 ~= tr2 => position[.tr1.] ~= position[.tr2.])`,
`pbessolve`, 30-60 s limit:

| Form | direct + `sum t. at(t, position(t))`, 2 trains, 5 seg. | idiomatic, 2 trains, 10 seg. |
|------|------:|------:|
| flat: `forall tr1, tr2: TrainId, p1, p2: Int. (<at(tr1,p1)>true && <at(tr2,p2)>true) => val(tr1 != tr2 => p1 != p2)` | 0.14 s | 0.19 s |
| nested, trains outer: `forall tr1, tr2. (forall p1, p2. ...)` | **> 30 s (no result)** | 0.20 s |
| nested, positions outer: `forall p1, p2. (forall tr1, tr2. ...)` | 0.14 s | 0.19 s |
| local exists (used in report §7): `forall tr1, tr2. (val(tr1 != tr2) => exists p1, p2: Int. <at(tr1,p1)>true && <at(tr2,p2)>true && val(p1 != p2))` | 0.14 s | 0.20 s |

All finished runs give the expected verdicts (local exists also checked on the
uncontrolled models: `false`). The local exists form keeps the RSL* predicate and
only replaces each state-reading comparison; it is correct under any quantifier
or negation because each train offers exactly one `at(t, p)` per state. Why the
nested trains-outer form does not terminate on the direct model is not known.

`lps2lts --multiaction="check_one_train_per_segment(false)"` detected nothing on
the uncontrolled direct model in mCRL2 202607.0, although the LTS has 5 such
transitions; `--action` matches by name only.

## Encodings of G(p) on the direct controlled model (report §7)

`python3 benchmark/encodings.py`: folded direct controlled, 20 segments, median of 3.

| Trains | States | Encoding  | Transitions | `lps2lts` (s) | `pbessolve` (s) |
|-------:|-------:|-----------|------------:|------:|------:|
| 3 |  1140 | check     |   6954 | 0.33 |  0.40 |
|   |       | at        |   9234 | 0.33 |  0.41 |
|   |       | violation |   5814 | 0.36 |  0.42 |
| 4 |  4845 | check     |  35853 | 1.56 |  2.01 |
|   |       | at        |  50388 | 1.55 |  2.07 |
|   |       | violation |  31008 | 1.84 |  2.29 |
| 5 | 15504 | check     | 131784 | 7.23 |  9.96 |
|   |       | at        | 193800 | 7.21 | 10.04 |
|   |       | violation | 116280 | 9.14 | 11.93 |

Check and `at` are indistinguishable; violation is ~20% slower despite the
fewest transitions (cause not investigated). All verdicts `true`.

### Why the violation encoding is slower

`lps2lts`, direct controlled, 5 trains, 20 segments (15504 states), median of 3.
Variants of the check branch:

| Check branch | jitty (s) | jittyc (s) |
|---|---:|---:|
| `check(p) . X` (check summand) | 7.18 | 6.67 |
| `delta` (no encoding at all) | 7.26 | 6.63 |
| `!p -> violation . X` | 9.08 | 6.84 |
| `(p == false) -> violation . X`, `p -> delta <> violation . X`, `!p -> violation . delta` | 9.09-9.35 | 6.83-6.86 |
| `p -> ok . X` (positive condition) | 9.16 | 6.83 |
| `true -> ok . X`, `pos(t1) > 0 -> ok . X`, `pos(t1) != pos(t2) -> ok . X` | 7.30-7.34 | - |
| `check(!p) . X` | 7.27 | - |

So the slowdown is not the negation, the missing self-loop or the violation
action: any summand whose *condition* is the full predicate (20 comparisons
for 5 trains) costs ~1.9 s extra with the default jitty rewriter, while the
same expression as an *action argument* costs nothing measurable, and a small
condition costs nothing either. With the compiled rewriter (`-rjittyc`) all
variants are within ~3%. A detail of how `lps2lts` evaluates large summand
conditions with jitty, not a property of the encoding.

Follow-up (jitty, same instance): the extra cost scales with the size of the
condition (10 of the 20 comparisons as condition: +0.8 s, all 20: +1.9 s),
while the same expressions as action argument add nothing. `p -> check(p) . X`
(predicate both as condition and argument) costs the same as the condition
alone (8.94 s). The labels show the argument is fully evaluated
(`check_one_train_per_segment(true)` on all 15504 check transitions).
`--cached` does not help (9.0 s). The cause inside lps2lts was not traced.
