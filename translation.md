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
we just write `sort SegmentId = Int;`. To keep the bound, we make a function
`isSegmentId: Int -> Bool` with the same condition. We then check it ourselves
on the initial values and on every new value a rule computes.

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
mCRL2 does not allow a constant with the same name as a variable. We put a
guard in front to check that the values satisfy the subtype:

```
map init_position_t1, init_position_t2: SegmentId;
eqn init_position_t1 = 1;
    init_position_t2 = 4;

init (isSegmentId(init_position_t1) && isSegmentId(init_position_t2)) ->
       uncontrolled_trains(init_position_t1, init_position_t2);
```

For an array we do the same with one function, with one equation per index
(`init_position(t1) = 1`, `init_position(t2) = 4`), and then call the process
with `init_position`.

If the guard is false, the model starts in deadlock. Note that the property check then gives true, because no state is ever reached where it can fail. An alternative is an else branch with a named error action, <> invalid_initial_state, which shows up in the state space and can be checked with [true*][invalid_initial_state]false.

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

When the variable `x` has the type `SegmentId`, we add `isSegmentId(e)` to the
condition of the rule:

```
(guard && isSegmentId(e)) -> R . process(e, ...)
```

In mCRL2, `SegmentId` is just `Int`, so nothing stops `e` from going outside
the bounds. The check makes sure a rule can never move `x` outside its subtype.
If `x` had a type without a restriction, such as `Int` or `TrainId`, we would
not need a check.

Example: the rule `MOVE_RIGHT_t1` sets `position_t1' = position_t1 + 1`. With
`max = 5` and `position_t1 = 5`, the new value would be 6, which is not a
`SegmentId`. `isSegmentId(6)` is false, so the move is not possible:

```
((position_t1 < _max) && isSegmentId(position_t1 + 1)) ->
  MOVE_RIGHT_t1 . uncontrolled_trains(position_t1 + 1, position_t2)
```

In our examples the guard `position_t1 < max` already blocks this move, so the
check never changes anything here. We keep it anyway, because a rule with a
weaker guard would otherwise leave the subtype without us noticing.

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
