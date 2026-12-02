# rslstar-to-mcrl2

Manual translations of four RSL* train specifications to mCRL2, and a check
that no two trains are ever on the same segment.

Each `.mcrl2` file in `mcrl2/` translates the RSL* scheme of the same name in
`rsl/`. mCRL2 has no counterpart of an RSL* scheme, so the file name is the
only link between a translation and its scheme.

`mcrl2/one_train_per_segment.mcf` states that no reachable state can perform
`check_one_train_per_segment(false)`. This is the translation of the RSL*
assertion `one_train_per_segment`.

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
```

`false` means that two trains can reach the same segment. The last two lines
compare each translation with its unfolded version up to strong bisimulation.
The script first renames actions such as `MOVE_RIGHT(t1)` to `MOVE_RIGHT_t1`;
the comment in `run.sh` explains why. The results were produced with
mCRL2 202607.0.
