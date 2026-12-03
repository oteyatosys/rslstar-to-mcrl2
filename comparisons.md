# Comparing the direct and the idiomatic translations

To find out whether idiomatic mCRL2 is faster than the direct translation,
we compare the running times of the mCRL2 tools on both. The comparison only
makes sense if both models do the same amount of work, so we also compare
different ways of checking the LTL assertion
`G(one_train_per_segment)` (see "Alternative ways to check `G p`" in
[translation.md](translation.md)).

The files used for the comparison do not include `isSegmentId`. It adds
complexity that is not essential to the comparison, and it changes the size of
the state spaces (see "Initial values outside the subtype" in
[translation.md](translation.md)).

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
        ((position(t) < _max) &&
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
     (p < _max) -> MOVE_RIGHT(t) | release(t, p) | claim(t, p + 1) . Train(t, p + 1)
   + (p > _min) -> MOVE_LEFT(t)  | release(t, p) | claim(t, p - 1) . Train(t, p - 1)
   + at(t, p) . Train(t, p);
```

In the uncontrolled model a move is just `MOVE_RIGHT(t) . Train(t, p + 1)`.
In the controlled model the RSL* condition over all other trains is replaced
by **one process per segment**, which knows whether it is free and which train
is on it. A move releases the old segment and claims the new one in the same
multi-action, so it can only happen if the new segment is free:

```
sort Occupancy = struct free | occupied(train: TrainId);

proc Segment(s: SegmentId, o: Occupancy) =
     (o == free) -> sum t: TrainId. accept(t, s) . Segment(s, occupied(t))
   + (o != free) -> yield(train(o), s) . Segment(s, free);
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
      comm({claim   | accept -> claimed,
            release | yield  -> released},
          Train(t1, init_position(t1))
       || Train(t2, init_position(t2))
       || Segment(1, init_occupancy(1))
       || ...
       || Segment(5, init_occupancy(5))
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
reports itself to the monitor with `right(t)` or `left(t)`:

```
proc Train(t: TrainId, p: SegmentId) =
     (p < _max) -> MOVE_RIGHT(t) | release(t, p) | claim(t, p + 1) | right(t) . Train(t, p + 1)
   + (p > _min) -> MOVE_LEFT(t)  | release(t, p) | claim(t, p - 1) | left(t)  . Train(t, p - 1);
```

The monitor follows the moves and updates its copy of the state. Because it
has the whole state, it can use the same Boolean function and check branch as
the direct translation:

```
proc Monitor(position: Positions) =
     sum t: TrainId. m_right(t) . Monitor(position[t -> position(t) + 1])
   + sum t: TrainId. m_left(t)  . Monitor(position[t -> position(t) - 1])
   + check_one_train_per_segment(one_train_per_segment(position)) . Monitor(position);
```

The monitor is one more component in the parallel composition, with two more
communications. Every move must now synchronise with the monitor as well:

```
init
  hide({claimed, released, moved_right, moved_left},
    allow({MOVE_RIGHT | released | claimed | moved_right,
           MOVE_LEFT  | released | claimed | moved_left,
           check_one_train_per_segment},
      comm({claim   | accept  -> claimed,
            release | yield   -> released,
            right   | m_right -> moved_right,
            left    | m_left  -> moved_left},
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
small to measure. For the comparison we scale each model to `n` trains and
`m` segments: we extend `TrainId`, set `_max = m`, place train `i` on segment
`2i - 1`, and add the extra `Train` and `Segment` processes to `init`. The
formulas need no change. The scaling and timing are done by
`benchmark/solutions.py` (this section), `benchmark/fair.py` (the fair
comparison below) and `benchmark/direct_encodings.py` (the encodings on the
direct translation). They write their models to `out/benchmark/`. We measure each
step of the tool chain:

```
mcrl22lps model.mcrl2 model.lps          # lin
lps2lts model.lps                        # lts
lps2pbes -f formula.mcf model.lps model.pbes
pbessolve model.pbes                     # solve
```

## Results

Single runs, times in seconds. All runs give the expected verdict: `false`
for the uncontrolled model and `true` for the controlled model.

| Model        | n | m   | Solution            | States | Transitions | lin  | lts    | solve  |
|--------------|---|-----|---------------------|-------:|------------:|-----:|-------:|-------:|
| uncontrolled | 2 | 100 | direct + check      | 10000  | 49600       | 0.06 | 0.45   | 0.15   |
|              |   |     | idiomatic + at      | 10000  | 59600       | 0.04 | 0.18   | 0.15   |
|              |   |     | idiomatic + monitor | 10000  | 49600       | 0.06 | 0.39   | 0.15   |
| uncontrolled | 3 | 25  | direct + check      | 15625  | 105625      | 0.04 | 1.01   | 0.15   |
|              |   |     | idiomatic + at      | 15625  | 136875      | 0.04 | 0.25   | 0.16   |
|              |   |     | idiomatic + monitor | 15625  | 105625      | 0.05 | 0.81   | 0.15   |
| uncontrolled | 4 | 10  | direct + check      | 10000  | 82000       | 0.05 | 1.00   | 0.15   |
|              |   |     | idiomatic + at      | 10000  | 112000      | 0.04 | 0.22   | 0.18   |
|              |   |     | idiomatic + monitor | 10000  | 82000       | 0.05 | 0.81   | 0.15   |
| controlled   | 2 | 100 | direct + check      | 4950   | 24354       | 0.06 | 0.43   | 0.55   |
|              |   |     | idiomatic + at      | 4950   | 29304       | 2.22 | 124.33 | 147.72 |
|              |   |     | idiomatic + monitor | 4950   | 24354       | 3.19 | 244.70 | 147.16 |
| controlled   | 3 | 25  | direct + check      | 2300   | 14444       | 0.05 | 0.43   | 0.54   |
|              |   |     | idiomatic + at      | 2300   | 19044       | 0.22 | 7.21   | 9.33   |
|              |   |     | idiomatic + monitor | 2300   | 14444       | 0.27 | 7.45   | 8.93   |
| controlled   | 4 | 10  | direct + check      | 210    | 1218        | 0.05 | 0.17   | 0.19   |
|              |   |     | idiomatic + at      | 210    | 1848        | 0.08 | 0.35   | 0.44   |
|              |   |     | idiomatic + monitor | 210    | 1218        | 0.10 | 0.36   | 0.40   |

Size of the linear process (`lpsinfo`) for the controlled model:

| Solution, n = 2, m = 100 | Action summands | Process parameters |
|--------------------------|----------------:|-------------------:|
| direct + check           | 3               | 1                  |
| idiomatic + at           | 39602           | 102                |
| idiomatic + monitor      | 39601           | 103                |

## Observations

- **The property encoding has little effect.** The monitor gives exactly the
  same state space as the direct translation, and the `at` encoding has 20–50%
  more transitions. Even so, the times of the two idiomatic solutions are close,
  except for the controlled model with 100 segments.
- **The controlled idiomatic model is slow because of the segments.**
  `mcrl22lps` turns the parallel composition into one process with a summand
  for every way a train, its old segment and its new segment can
  synchronise. With 100 segments that is almost 40,000 summands and 102
  parameters, against 3 summands and 1 parameter in the direct translation.
  Both `lps2lts` and `pbessolve` try all summands in every state, so the
  idiomatic model is about 300 times slower there. With few segments
  (`m = 10`) it is only about 2 times slower.
- **The uncontrolled idiomatic model is faster than the direct one.** The
  trains keep their positions as separate `Int` parameters, while the direct
  translation keeps one function `TrainId -> SegmentId` and updates it with
  `position[t -> ...]`. Function-valued state is probably more expensive to
  rewrite, but we have not isolated it. The monitor puts this function back,
  and its times are close to the direct translation's.
- **The uncontrolled solve times are all about 0.15 s.** The property is false
  there, and `pbessolve` probably stops as soon as it finds a counterexample.

## Fair comparison: the same encoding on both sides

The question is whether the idiomatic style is a better way to model the
problem. To answer it, the direct and the idiomatic model must check the
property in the same way. The table above already has one fair pair:
direct + check against idiomatic + monitor. We add two more:

- **Both with `at`.** We make a variant of the direct translation that reports
  positions with `at(t, p)` instead of the check branch, so it can use
  `one_train_per_segment_at.mcf`. The check branch is replaced by:

  ```
      sum t: TrainId. at(t, position(t)) . controlled_trains(position);
  ```

- **Both without a property.** We remove the observation from both models:
  the check branch in the direct model and `at(t, p) . Train(t, p)` in
  `Train` are both replaced by `delta`. We then only time linearisation and
  state-space generation. This measures the modelling style on its own.

We use two configurations: 2 trains with 60 segments, and 3 trains with 25
segments. In every pair the two models have exactly the same number of states
and transitions.

| Model        | n | m  | Encoding | States | Transitions | Style     | Summands | lin  | lts   | solve |
|--------------|---|----|----------|-------:|------------:|-----------|---------:|-----:|------:|------:|
| uncontrolled | 2 | 60 | at       | 3600   | 21360       | direct    | 3        | 0.06 | 0.25  | 0.15  |
|              |   |    |          |        |             | idiomatic | 6        | 0.04 | 0.15  | 0.15  |
|              |   |    | none     | 3600   | 14160       | direct    | 2        | 0.05 | 0.24  | -     |
|              |   |    |          |        |             | idiomatic | 4        | 0.04 | 0.15  | -     |
| uncontrolled | 3 | 25 | at       | 15625  | 136875      | direct    | 3        | 0.04 | 1.04  | 0.16  |
|              |   |    |          |        |             | idiomatic | 9        | 0.04 | 0.24  | 0.16  |
|              |   |    | none     | 15625  | 90000       | direct    | 2        | 0.04 | 0.97  | -     |
|              |   |    |          |        |             | idiomatic | 6        | 0.04 | 0.24  | -     |
| controlled   | 2 | 60 | at       | 1770   | 10384       | direct    | 3        | 0.05 | 0.24  | 0.31  |
|              |   |    |          |        |             | idiomatic | 14162    | 0.74 | 16.63 | 19.89 |
|              |   |    | none     | 1770   | 6844        | direct    | 2        | 0.05 | 0.24  | -     |
|              |   |    |          |        |             | idiomatic | 14160    | 0.75 | 16.74 | -     |
| controlled   | 3 | 25 | at       | 2300   | 19044       | direct    | 3        | 0.05 | 0.44  | 0.59  |
|              |   |    |          |        |             | idiomatic | 3603     | 0.21 | 7.15  | 9.26  |
|              |   |    | none     | 2300   | 12144       | direct    | 2        | 0.05 | 0.43  | -     |
|              |   |    |          |        |             | idiomatic | 3600     | 0.21 | 7.22  | -     |

Summands are the action summands of the linear process (`lpsinfo`). With
`none` the direct model has one summand fewer because `delta` is not an action
summand.

To test whether the direct model's function-valued state explains the
uncontrolled results, we also timed the unfolded direct translations at
2 trains and 60 segments (with the check branch). They keep the positions as
separate `Int` parameters, like the idiomatic trains:

| Model        | Direct (function) | Unfolded direct (`Int`) | Idiomatic |
|--------------|------------------:|------------------------:|----------:|
| uncontrolled | 0.25              | 0.15                    | 0.15      |
| controlled   | 0.24              | 0.14                    | 16.63     |

These are `lps2lts` times in seconds. The unfolded state space has fewer
transitions (17760 and 8614), because the check branch adds one self-loop per
state instead of one per train.

### Conclusion

- **The property encoding is not what matters.** With `at` and without a
  property, the times are almost the same in every configuration, and the same
  holds for the check-based pair (direct + check against idiomatic + monitor).
- **Uncontrolled: the idiomatic model is 1.6–4 times faster, but not because
  of the style.** The unfolded direct translation is as fast as the idiomatic
  model. The gain comes from keeping the positions as plain `Int` parameters
  instead of a function `TrainId -> SegmentId` with function updates, and a
  direct translation can get that gain too.
- **Controlled: the idiomatic model is 16–70 times slower, and the gap grows
  with the number of segments.** The interaction between the trains is spread
  over many parallel processes. Linearisation gives one summand for every
  possible synchronisation of a train with its old and its new segment
  (14160 with 60 segments, against 2 in the direct model), and the tools try
  every summand in every state.

The idiomatic style describes the problem more locally, and the property
encoding can be made equal on both sides. But it is not a better model for the
mCRL2 tools here. When the components interact, as the trains and segments do
in the controlled specification, the size of the linear process dominates the
running time.

## Property encodings on the direct translation

The direct (folded) translation has the whole state in one process, so all
the property encodings from "Alternative ways to check `G p`" in
[translation.md](translation.md) can be used there. We compare them on
`Controlled_trains_instance.mcrl2`, where the property holds. The
uncontrolled model, where it fails, is a contrast. The script is
`benchmark/direct_encodings.py`.

| Encoding    | Change to the check branch                                         | Check |
|-------------|--------------------------------------------------------------------|-------|
| none        | replaced by `delta` (baseline)                                     | state space only |
| check       | unchanged: `check_one_train_per_segment(one_train_per_segment(position))` | `[true*][check_one_train_per_segment(false)]false` |
| at          | `sum t: TrainId. at(t, position(t))`                               | `one_train_per_segment_at.mcf` |
| violation   | `!one_train_per_segment(position) -> violation`                    | `[true*][violation]false` |
| violation/a | the same model as violation                                        | `lps2lts --action=violation`, no PBES |

A monitor is left out: in the direct translation it would only copy the
state that the process already has.

Controlled model (the property holds):

| n | m  | Encoding    | Transitions | lin  | lts  | pbes | solve | Result       |
|---|----|-------------|------------:|-----:|-----:|-----:|------:|--------------|
| 2 | 60 | none        | 6844        | 0.06 | 0.25 | -    | -     | -            |
|   |    | check       | 8614        | 0.05 | 0.25 | 0.06 | 0.30  | true         |
|   |    | at          | 10384       | 0.05 | 0.25 | 0.05 | 0.32  | true         |
|   |    | violation   | 6844        | 0.05 | 0.25 | 0.05 | 0.30  | true         |
|   |    | violation/a | 6844        | 0.06 | 0.25 | -    | -     | no violation |
| 3 | 25 | none        | 12144       | 0.05 | 0.46 | -    | -     | -            |
|   |    | check       | 14444       | 0.05 | 0.44 | 0.05 | 0.55  | true         |
|   |    | at          | 19044       | 0.06 | 0.47 | 0.05 | 0.60  | true         |
|   |    | violation   | 12144       | 0.05 | 0.49 | 0.05 | 0.61  | true         |
|   |    | violation/a | 12144       | 0.05 | 0.50 | -    | -     | no violation |
| 4 | 12 | none        | 2640        | 0.05 | 0.23 | -    | -     | -            |
|   |    | check       | 3135        | 0.05 | 0.23 | 0.05 | 0.30  | true         |
|   |    | at          | 4620        | 0.05 | 0.23 | 0.05 | 0.29  | true         |
|   |    | violation   | 2640        | 0.05 | 0.27 | 0.05 | 0.32  | true         |
|   |    | violation/a | 2640        | 0.06 | 0.26 | -    | -     | no violation |

The number of states does not depend on the encoding: 1770, 2300 and 495.

Uncontrolled model (the property fails):

| n | m  | Encoding    | Transitions | lts  | solve | Result                        |
|---|----|-------------|------------:|-----:|------:|-------------------------------|
| 2 | 60 | none        | 14160       | 0.24 | -     | -                             |
|   |    | check       | 17760       | 0.24 | 0.15  | false                         |
|   |    | at          | 21360       | 0.25 | 0.15  | false                         |
|   |    | violation   | 14220       | 0.27 | 0.14  | false                         |
|   |    | violation/a | 14220       | 0.27 | -     | violation found in 60 states  |
| 3 | 25 | none        | 90000       | 1.08 | -     | -                             |
|   |    | check       | 105625      | 1.06 | 0.15  | false                         |
|   |    | at          | 136875      | 1.04 | 0.16  | false                         |
|   |    | violation   | 91825       | 1.37 | 0.16  | false                         |
|   |    | violation/a | 91825       | 1.42 | -     | violation found in 1825 states |
| 4 | 12 | none        | 152064      | 2.04 | -     | -                             |
|   |    | check       | 172800      | 2.09 | 0.17  | false                         |
|   |    | at          | 235008      | 2.06 | 0.20  | false                         |
|   |    | violation   | 160920      | 2.96 | 0.17  | false                         |
|   |    | violation/a | 160920      | 3.09 | -     | violation found in 8856 states |

The uncontrolled state spaces have 3600, 15625 and 20736 states. `lin` and
`pbes` take about 0.05 s in every run.

### Conclusion

- **On the direct translation the choice of encoding hardly matters.** `at`
  has up to 75% more transitions than the baseline, but state-space generation
  takes the same time. Most of the time goes into the work done in every state,
  such as rewriting the function-valued state, not into the extra
  transitions. The solve times differ by less than 0.05 s.
- **Skipping the PBES saves little.** For the controlled model,
  `lps2lts --action=violation` gives the verdict in about 0.3 s, against about
  0.4 s for `mcrl22lps`, `lps2pbes` and `pbessolve`. Its advantage is that it
  can give a trace to a violation (`--trace`) and needs no formula.
- **The quantified `at` formula does not slow down the PBES** as the number of
  trains grows: with 4 trains it is solved as fast as the check formula.
- **When the property fails, `pbessolve` is fast for every encoding** (about
  0.15 s), probably because it stops at the first counterexample.
  `lps2lts --action` does not stop: it explores the whole state space and
  reports every violation.
- **The violation encoding made state-space generation 30–45% slower in the
  uncontrolled model** (2.96 s against 2.09 s with 4 trains). Its guard is
  evaluated in every state and fires in many of them (8856 of 20736). We have
  not isolated the cause.

We keep the check branch for the direct translation. It costs the same as the
alternatives, it is mechanical, and the idiomatic monitor can use the same
formula. The violation encoding with `lps2lts --action=violation --trace` is
the quickest way to get a counterexample trace.

## Open points

- Each configuration ran once, and runs under about 0.5 s are dominated by tool
  start-up. Repeated runs are needed before reporting exact numbers.
- The unfolded comparison only covers 2 trains, because the unfolded files
  have one rule per train and are not scaled automatically.
- The tools were run with their default options. Other linearisation or
  rewriter options may change the picture, especially for the controlled
  idiomatic model.
- A controlled idiomatic model with fewer parallel processes, for example one
  process that holds the occupancy of all segments, may avoid the summand
  explosion. It would also be closer to the direct translation.
