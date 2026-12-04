# TODO

- (done) Remove `isSegmentId` and the initial check from all six models, and
  update translation.md and the model comments. `./run.sh` gives the expected
  ten results, and all models now have the same state counts (25 / 10).

- (done) Switch to not checking initial constraints in any of the models

- (done) Check the subtype with `isSegmentId` on every update again, in all
  eight models (in the idiomatic models on the moves of `Train`). The initial
  values are assumed to be in range and are not checked. The state spaces and
  summand counts are unchanged; the benchmarks are rerun.

- (done) Construct idiomatic mCRL2 models for the railway specifications.

- (done) Document the issue about mussing subtypes what it means for init constraints. A construct limne (check) -> Process(..) will be converted to an extra control state. For the idiomatic models this will have to be checked in each train process
  (Open question "Initial values outside the subtype" in translation.md.)

- Write the discussion of subtypes and initial constraints in the report.
  The material is in the open question "Initial values outside the subtype"
  in translation.md. Section 4.4 "Subtypes" of the report: check on updates,
  initial values assumed in range.

- Mention that i have edited the transition system name for controlled trains to `controlled_trains` in the report, and that the translation is now consistent with that.
  (The rename is done in the RSL* file and the translation; only the report
  text is missing. report.md is still an outline.)

- Compare the idiomatic models with the direct translations. The goal is to see if the idiomatic models are faster to check. See comparisons.md. The models
  are this small (10 and 25 states), so timing them will mostly measure tool
  start-up; bigger instances (more trains, more segments) are probably needed.

- Go over the comments in every model (`mcrl2/direct/`, `mcrl2/idiomatic/`),
  property file (`mcrl2/properties/`) and `run.sh`, so they are consistent
  with the report. Then copy the files used in the report appendix to
  `report/examples/` again.
