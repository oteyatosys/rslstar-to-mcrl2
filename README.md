# rslstar-to-mcrl2

Manual translations of four RSL* train specifications to mCRL2, and a check
that no two trains are ever on the same segment.

Each of the four original `.mcrl2` files translates the RSL* scheme of the same name in
`rsl/`. mCRL2 has no counterpart of an RSL* scheme, so the file name is the
only link between a translation and its scheme.

`mcrl2/properties/one_train_per_segment_check.mcf` states that no reachable state can perform
`check_one_train_per_segment(false)`. This is the translation of the RSL*
assertion `one_train_per_segment`.

## Idiomatic translations

`mcrl2/idiomatic/idiomatic_at_uncontrolled_instance.mcrl2` and
`mcrl2/idiomatic/idiomatic_at_controlled_instance.mcrl2` translate the two non-unfolded
schemes in the usual mCRL2 style instead of copying the RSL* structure. Each
train is its own process, and the processes run in parallel. In the controlled
version each segment is also a process, and a train must claim a free segment
before it can enter it. That replaces the RSL* guard over all other trains.
`mcrl2/idiomatic/idiomatic_controller_controlled_instance.mcrl2` is a variant
of the controlled version with one controller process instead of the segment
processes, and `mcrl2/idiomatic/idiomatic_monitor_controlled_instance.mcrl2`
adds a monitor process that keeps a copy of all positions and reports
`check_one_train_per_segment(b)` like the direct translation.
These files are an alternative modelling strategy for these two schemes, not a
general way of translating RSL*.

Their property is in `mcrl2/properties/one_train_per_segment_at.mcf`. It uses the
action `at(t, p)`, which each train offers for its current position, instead
of `check_one_train_per_segment`.

## Run

Put the mCRL2 tools on `PATH` and run:

```sh
./run.sh
```

Generated files go to
`out/`. The expected output is:

```
Uncontrolled_trains_instance_unfolded: false
Controlled_trains_instance_unfolded: true
Uncontrolled_trains_instance: false
Controlled_trains_instance: true
Uncontrolled_trains_instance bisimilar to Uncontrolled_trains_instance_unfolded: true
Controlled_trains_instance bisimilar to Controlled_trains_instance_unfolded: true
idiomatic_at_uncontrolled_instance: false
idiomatic_at_controlled_instance: true
idiomatic_controller_controlled_instance: true
idiomatic_at_uncontrolled_instance bisimilar to Uncontrolled_trains_instance: true
idiomatic_at_controlled_instance bisimilar to Controlled_trains_instance: true
idiomatic_controller_controlled_instance bisimilar to Controlled_trains_instance: true
idiomatic_monitor_controlled_instance: true
idiomatic_monitor_controlled_instance bisimilar to Controlled_trains_instance: true
```

`false` means that two trains can reach the same segment. Lines 5 and 6
compare each translation with its unfolded version up to strong bisimulation.
The script first renames actions such as `MOVE_RIGHT(t1)` to `MOVE_RIGHT_t1`;
the comment in `run.sh` explains why. Lines 10 to 12 compare each idiomatic
translation with the direct translation of the same scheme, with the
observation actions hidden on both sides. The monitor version reports
`check_one_train_per_segment(b)` like the direct translation, so the last two
lines use the same formula file and compare it without hiding. The results were produced with
mCRL2 202607.0.

## Benchmarks

The scripts in `benchmark/` scale the models to more trains and segments,
write them to `out/benchmark/` and time the mCRL2 tools (median of 3 runs).
Each one produces a result in the report:

```sh
python3 benchmark/fair.py        # Table 3: direct vs idiomatic, 2 trains, 10/20/40 segments, about 2 minutes
python3 benchmark/trains.py      # Table 4: direct vs idiomatic, 20 segments, 3 to 5 trains, about 20 minutes
python3 benchmark/encodings.py   # check summand vs observation actions on the direct model, about 2 minutes
python3 benchmark/formulas.py    # the two placements of the quantifiers in the at formula, about 1 minute
```

`common.py` holds the shared code for scaling the models and running the tools.
