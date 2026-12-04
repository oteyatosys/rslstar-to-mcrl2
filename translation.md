# How we translate RSL* to mCRL2

This file goes over each RSL* construct used in our specifications and says
shortly how we translate it to mCRL2.

## Scheme

mCRL2 has no schemes. We use the scheme name as the file name, so
`scheme X = class ... end` becomes the file `X.mcrl2`.

## Variant types

`type TrainId == t1 | t2` translates directly to a structured sort:
`sort TrainId = struct t1 | t2;`.

## Subtypes

mCRL2 has no subtypes. For `SegmentId = {| n : Int :- n >= min /\ n <= max |}`
we write `sort SegmentId = Int;` and a function for the subtype condition:

```
map isSegmentId: Int -> Bool;
var n: Int;
eqn isSegmentId(n) = (n >= _min && n <= _max);
```

The function is used as a guard on every update of a `SegmentId` variable,
not on the initial values; see Keeping variables inside a subtype.

## Values

`value max : Int = 5` becomes a constant with an equation:
`map _max: Int; eqn _max = 5;`. We add `_` to `min` and `max` because those
names are built-in functions in mCRL2.

## Axioms

When a value has no definition and an axiom fixes it, as in `max : Int` with
`axiom max = 5`, we translate the axiom as an equation: `eqn _max = 5;`.

## Transition system

A `transition_system [controlled_trains]` becomes a process with the same name:
`proc controlled_trains(...)`.

## Variables

The variables are the state, so we put them in as process parameters.
`position_t1 : SegmentId` becomes the parameter `position_t1: SegmentId`.

An array variable `position[t : TrainId] : SegmentId` becomes one parameter
of function type, `position: TrainId -> SegmentId`.

## Initial constraints

We give each start value a name and pass the names to the process in `init`.
For the name we use the RSL* variable name with the prefix `init_`, because
mCRL2 does not allow a constant with the same name as a variable:

```
map init_position_t1, init_position_t2: SegmentId;
eqn init_position_t1 = 1;
    init_position_t2 = 4;

init uncontrolled_trains(init_position_t1, init_position_t2);
```

For an array we do the same with one function, with one equation per index
(`init_position(t1) = 1`, `init_position(t2) = 4`), and then call the process
with `init_position`.

We assume that the start values satisfy the subtype and do not check them in
mCRL2; see Initial values outside the subtype under Open questions.

## Transition rules

Each named rule `[R] guard ==> x' = e` becomes one branch of the process.
The guard becomes the condition, the rule name becomes an action, and the
recursive call gives the new value:

```
guard -> R . process(e, ...)
```

The other variables are passed on unchanged.

For an array update `position'[.t.] = e` we use function update:
`position[t -> e]`. All other indexes keep their old values.

## Keeping variables inside a subtype

In mCRL2, `SegmentId` is just `Int`, so nothing in mCRL2 stops a rule from
moving a variable outside its subtype. We therefore add `isSegmentId(e)` to the
guard of every rule that assigns a new value `e` to a `SegmentId` variable:

```
(position_t1 < _max && isSegmentId(position_t1 + 1)) ->
  MOVE_RIGHT_t1 . uncontrolled_trains(position_t1 + 1, position_t2)
```

In our specifications the check never changes anything: if `position_t1` is a
`SegmentId`, the guard `position_t1 < max` already makes sure that
`position_t1 + 1 <= max`. In general it keeps the state space finite whatever
the guards are, and states outside the subtype become unreachable. With a
weaker guard, for example a rule that moves right without checking `max`, the
model without the check has infinitely many states.

The price is that a move that would leave the subtype is blocked silently
instead of reported. In a specification with a mistake in a guard, this hides
the mistake. An error action (see Initial values outside the subtype) would
report it instead.

In the idiomatic models the check is on the moves of the `Train` process,
which is where the position changes. The monitor process only copies the moves
of the trains, so it needs no check.

## Choice between rules

The RSL* choice `[=]` becomes `+` in mCRL2.

## Rules over all values of a type

`([=] t : TrainId :- [MOVE_RIGHT] ...)` makes one rule per train. In mCRL2 we
use `sum t: TrainId. ...` and give the action the train as a parameter,
`MOVE_RIGHT(t)`. Then we can see which train moved.

## Quantifiers and operators

`all t : TrainId :- p` becomes `forall t: TrainId. p`. The operators
`/\`, `=>` and `~=` become `&&`, `=>` and `!=`.

## LTL assertions

mCRL2 has no LTL, so we translate `ltl_assertion [a] ts |- G p` in three steps:

1. We write `p` as a function `a` that returns `Bool`.
2. We add an action `check_a: Bool` and a branch in the process that reports
   the result of `a` in the current state without changing it.
3. We put the formula `[true*][check_a(false)]false` in `a.mcf`. It says that
   no reachable state can report `false`, which is what `G p` means.

Because the check branch leaves the state unchanged, the initial state is
covered too.

### Alternative ways to check `G p`

mCRL2 checks properties over actions, not states, so the model must make the
state, or the value of `p`, visible as actions. There are several ways to do
this:

1. **Check branch** (used in the direct translations). A self-loop
   `check_a(a(state))` reports the value of `p`, and the formula is
   `[true*][check_a(false)]false`. It is mechanical: `p` is copied as a data
   function, and the formula is the same for every assertion. It needs one
   process that holds the whole state, so it does not fit the idiomatic
   models. It adds one transition per state.
2. **Observation actions** (used in the idiomatic translations). Each
   component shows its local state, for example `at(t, p)`, and `p` is written
   in the formula over these actions. It fits parallel components, and the
   model stays the same for every property. But `p` must be rewritten by hand
   in terms of actions that are enabled together, which is not mechanical. It
   adds one transition per component per state.
3. **Violation action**. The branch `!a(state) -> violation . P(state)` only
   fires where `p` is false. We then check `[true*][violation]false`, or skip
   the PBES and search with `lps2lts --action=violation`, which also gives a
   trace. This is as mechanical as option 1, but it adds transitions only in
   violating states. Like option 1, it needs the global state.
4. **Monitor process**. A separate process synchronises on the move actions,
   keeps its own copy of the state and does `violation` when `p` fails. This
   works for component-based models without changing the components, and it
   is the standard way to check safety properties. But the state is
   duplicated, and the monitor has to be written for each property.

For the running-time comparison, both models should use the same encoding.
Option 1 cannot be used in the idiomatic models, but option 2 can be used in
the direct ones by replacing the check branch with
`sum t: TrainId. at(t, position(t)) . P(position)`. We tested this: the
direct models then give the same verdicts with
`one_train_per_segment_at.mcf`, and exactly the same state spaces as
the idiomatic models (25 states and 130 transitions, and 10 states and 44
transitions). With the check branch they have 105 and 34 transitions. The
moves are the same in both (80 and 24). The difference comes from the
encoding: the check branch adds one self-loop per state, because `p` is
evaluated inside the model and only its Boolean result has to be visible.
The `at` actions add one self-loop per train per state, because the formula
evaluates `p` and therefore needs the state itself.
Another option is to time state-space generation without any observation
actions, and time the property check separately.

## Unfolded specifications

The unfolded specifications have no arrays and no quantified rules: the RSL*
unfolder has already expanded them for each train. We translate them in the
same way, which gives:

- one process parameter per variable (`position_t1`, `position_t2`), passed on
  unchanged by the rules that do not update them;
- one action per rule without parameters (`MOVE_RIGHT_t1`), because the rule
  name already says which train moves;
- expressions kept exactly as the unfolder wrote them, including trivial parts
  such as `(t1 != t1) => (position_t1 != position_t1)`. In the controlled
  specification each guard has one implication per train, including one that
  compares the moving train with itself. We do not simplify these, so the
  translation stays a construct-by-construct copy of the RSL* text.

`run.sh` checks that each translation is strongly bisimilar to the translation
of its unfolded version, after renaming `MOVE_RIGHT(t1)` to `MOVE_RIGHT_t1`
and so on.

## Idiomatic (component-based) translation

The translations above mirror the RSL* transition system: one process whose
parameters are the global state, with guards that read the whole state. The
files `idiomatic_at_uncontrolled_instance.mcrl2` and
`idiomatic_at_controlled_instance.mcrl2` use the usual mCRL2 style instead:

- every train, and in the controlled case every segment, is its own process
  with local state;
- the processes run in parallel (`||`) and interact only by synchronising on
  actions (`comm`, `allow`, `hide`);
- the property is stated over actions instead of over a global state.

This is a different modelling strategy for these specifications, not a
mechanical translation of any RSL*: rewriting the guard over all other trains
as "the destination segment is free" only works because of what this
particular guard means.

| RSL*                                        | Idiomatic mCRL2                                                    |
|---------------------------------------------|--------------------------------------------------------------------|
| `position[t : TrainId]`                     | parameter `p` of process `Train(t, p)`                             |
| `SegmentId = {\| n :- min <= n <= max \|}`  | `isSegmentId` on the new value of each move; in the controlled model there is one `Segment` process per value |
| `position'[.t.] = position[.t.] + 1`        | `Train(t, p + 1)`                                                  |
| `tr2 ~= t => position[.tr2.] ~= p + 1`      | (controlled) segment `p + 1` must accept the claim, and it only does so when it is free |
| `([=] t : TrainId :- ...)`                  | one `Train` process per train, in `\|\|`                           |
| `init_constraint`                           | `init_position`, used in `init`                                    |
| `G(all tr1, tr2 :- ...)`                    | the `at(t, p)` actions and the formula in `one_train_per_segment_at.mcf` |

### Uncontrolled

Each RSL* guard only reads the position of the train that moves, so the trains
never interact and nothing stops two trains from being on the same segment.
`allow({MOVE_RIGHT, MOVE_LEFT, at}, ...)` is still needed even though nothing
communicates: without it, `||` also lets both trains act in the same step, as
a multi-action such as `MOVE_RIGHT(t1) | MOVE_LEFT(t2)`. RSL* chooses one rule
instance per step, so only single actions are allowed.

### Controlled

A segment only knows whether it is free (`Segment(s: SegmentId, free: Bool)`).
Which segments are free initially is computed from `init_position`
(`init_free(s) = forall t: TrainId. init_position(t) != s`), so trains and
segments always start out agreeing, and the start positions are written down
only once.

A train keeps the local part of each RSL* guard (the bound check). It does not
check the other trains. Instead, the move is a multi-action
`MOVE_RIGHT(t) | t_release(p) | t_claim(p + 1)` that releases the current
segment and claims the destination in the same step, so it can only happen if
both segments agree. A free segment accepts any claim. This replaces the RSL*
quantifier over all other trains.

The segment does not need to know which train is on it: only the train on a
segment ever releases it, because a train always releases its own position.
An earlier version stored the train (`sort Occupancy = struct free |
occupied(train: TrainId)`) and passed it in every synchronisation; it had the
same number of summands and a strongly bisimilar state space.

Both sides name the segment, so `comm` only matches them when they agree on
it:

- `comm` pairs the train's `t_claim` with the segment's `s_claim` (giving
  `claimed`) and `t_release` with `s_release` (giving `released`);
- `allow` lets only complete moves happen: a move whose claim or release has no
  partner is blocked. It also blocks two trains moving in the same step, which
  matches RSL* choosing one rule instance per step;
- `hide` removes `claimed` and `released` from each move. Because they are part
  of a multi-action with `MOVE_RIGHT(t)` or `MOVE_LEFT(t)`, this adds no
  `tau` step, so the visible moves are exactly `MOVE_RIGHT(t)` and
  `MOVE_LEFT(t)`.

### Controlled with a controller

`idiomatic_controller_controlled_instance.mcrl2` replaces the segment
processes by one `Controller` process that knows which segments are free,
as a function `Free = SegmentId -> Bool` (initially `init_free`, the same
function as in the segment model). A move is the multi-action
`MOVE_RIGHT(t) | t_grant(p, p + 1)`. The controller offers `c_grant(from, to)`
only when `free(to)` holds, and then marks `from` as free and `to` as not
free. `comm({t_grant | c_grant -> granted}, ...)` pairs the two, and
`granted` is hidden.

The linear process has 6 action summands for any number of segments, against
82 for the segment model at 5 segments and 6242 at 40, and it is as fast as the
direct translation (see comparisons.md). The price is that the shared
information is back in one process, as in the direct translation. If the
controller held all positions instead of the free segments, it could also evaluate
`one_train_per_segment` with the check branch, so no monitor would be needed.
We keep the segment model as the main idiomatic model, because it is the one
that differs from the direct translation.

`run.sh` checks that each idiomatic translation is strongly bisimilar to the
direct translation of the same specification, with the observation actions
hidden.

## Open questions

### Initial constraints that do not fix all variables

We expect the initial constraints to fix every variable with one `x = v`.
RSL* allows any Boolean expression in `init_constraint`, for example
`position_t2 > 3`, but the RSL* unfolder only accepts specifications where
every variable has exactly one constraint of the form `x = v`. How to
translate other forms is still open.

### Initial values outside the subtype

We check the subtype on every update (see Keeping variables inside a subtype),
but not on the initial values. We assume that they satisfy the subtype.

An initial value outside the subtype makes the specification ill-typed in
RSL*. The RSL type checker only checks maximal types (`Int`), so it does not
reject it, but the subtype condition becomes a confidence condition: a proof
obligation. When the initial values are fixed with `x = v`, as we expect them
to be, this is easy to decide (`1` and `4` are in `1..5`), and an automatic
translator can check it at translation time and reject the specification.

We considered three ways to check it in mCRL2 instead:

1. A guard on `init`: `init (forall t: TrainId. isSegmentId(init_position(t))) -> P(...)`.
   If it is false, the model deadlocks in its first state, and every `G p`
   property then holds trivially, so the error goes unnoticed.
2. An error action, for example `init c -> P(...) <> invalid_initial_state`,
   checked with `[true*][invalid_initial_state]false`.
3. No check in mCRL2: leave it to RSL* or to the translator. This is our
   choice.

A check on `init` also has a cost in the state space. `init c -> P(...)` is not
a plain process call, so `mcrl22lps` adds a control parameter for it and the
start state appears twice: 26 instead of 25 states for the uncontrolled
instance, and 11 instead of 10 for the controlled one. In the component-based
(idiomatic) translation the check cannot be placed on `init` at all, because
`mcrl22lps` rejects a condition around a parallel composition. Putting it on
each component in `init` adds a start state per component (36 instead of 25
and 62 instead of 10 states). The checks on the updates do not change the
state spaces.

### Values that are not fixed

We expect every value to have exactly one value, given in its definition or
by one axiom of the form `x = v`. RSL* allows any Boolean expression as an
axiom, for example `max > 3`, or no axiom at all, but the RSL* unfolder only
accepts specifications where every value is fixed. If a value is left open in
mCRL2, it cannot evaluate the guards and stops with an error. How to
translate such specifications is still open.

### LTL assertions other than `G p`

We only translate assertions of the form `G p`, where `p` has no temporal
operators. RSL* also allows other temporal operators in LTL assertions. How to
translate these is still open.
