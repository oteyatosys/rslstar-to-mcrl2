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
we just write `sort SegmentId = Int;`. The bound is not checked in mCRL2. We
rely on the RSL* specification being well-typed; see Keeping variables inside
a subtype.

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

We do not check that the start values satisfy the subtype; see Initial values
outside the subtype under Open questions.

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
moving a variable outside its subtype. We add no check for this, because in
RSL* such a move would make the specification ill-typed (see Initial values
outside the subtype), and in our specifications it cannot happen: the guard of
each rule already keeps the new value in range.

Example: the rule `MOVE_RIGHT_t1` sets `position_t1' = position_t1 + 1`, with
the guard `position_t1 < max`. If `position_t1` is a `SegmentId`, the guard
makes sure that `position_t1 + 1 <= max`, so the new value is a `SegmentId`
too:

```
(position_t1 < _max) ->
  MOVE_RIGHT_t1 . uncontrolled_trains(position_t1 + 1, position_t2)
```

An earlier version added `isSegmentId(e)` to the condition of every rule, with
a function `isSegmentId: Int -> Bool` for the subtype condition. In our
specifications that check never changed anything, and it would only hide a
mistake in a specification with a weaker guard: the move would silently be
blocked instead of reported.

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

## Open questions

### Initial constraints that do not fix all variables

We expect the initial constraints to fix every variable with one `x = v`.
RSL* allows any Boolean expression in `init_constraint`, for example
`position_t2 > 3`, but the RSL* unfolder only accepts specifications where
every variable has exactly one constraint of the form `x = v`. How to
translate other forms is still open.

### Initial values outside the subtype

We do not check in mCRL2 that the initial values, or the values the rules
compute, satisfy the subtype. This needs a discussion in the report.

Such a specification is not well-typed in RSL*. The RSL type checker only
checks maximal types (`Int`), so it does not reject it, but the subtype
condition becomes a confidence condition: a proof obligation. For the initial
values it is easy to decide when they are fixed with `x = v`, as we expect
them to be (`1` and `4` are in `1..5`). For the rules it is an invariant: if
the old value is in the subtype and the guard holds, the new value must be in
it too. In our specifications this follows directly from the guards.

We considered three ways to handle the subtype in mCRL2:

1. Check it in mCRL2 with `isSegmentId`: on `init`, and on the new value in
   every rule. If the check on `init` is false, the model deadlocks in its
   first state, and every `G p` property then holds trivially, so the error
   goes unnoticed. A failing check on a rule silently blocks the move.
2. Check it in mCRL2, but report a failure with an error action, for example
   `init c -> P(...) <> invalid_initial_state`, and check
   `[true*][invalid_initial_state]false`.
3. Leave it to RSL* (the confidence conditions) and add no check in mCRL2.

We use option 3. It matches RSL*, where a subtype is a property the
specification must satisfy, not a guard on the behaviour.

The check also had a cost in the state space. `init c -> P(...)` is not a plain
process call, so `mcrl22lps` adds a control parameter for it and the start
state appears twice: 26 instead of 25 states for the uncontrolled instance,
and 11 instead of 10 for the controlled one. In the component-based
(idiomatic) translation the check cannot be placed on `init` at all, because
`mcrl22lps` rejects a condition around a parallel composition. Putting it on
each component in `init` adds a start state per component (36 instead of 25
and 62 instead of 10 states). It worked only as a condition around the body of
each `Train` process. Leaving the check out also keeps the state spaces of all
models the same, which matters for the performance comparison.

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
