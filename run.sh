#!/bin/sh
# Check mcrl2/properties/one_train_per_segment_check.mcf for each of the four translations, then
# check that each translation is strongly bisimilar to its unfolded version.
# Then do the same for the idiomatic translations with observation actions and
# the controller version: check mcrl2/properties/one_train_per_segment_at.mcf,
# and compare each with the direct translation of the same scheme.
# Finally check the monitor version with one_train_per_segment_check.mcf and
# compare it with the direct translation.
# Requires the mCRL2 tools used below on PATH.
set -e
cd "$(dirname "$0")"

for tool in mcrl22lps lps2pbes pbessolve lpsactionrename lps2lts ltsconvert ltscompare; do
    if ! command -v "$tool" >/dev/null 2>&1; then
        echo "Error: $tool not found. Add the mCRL2 tools to PATH." >&2
        exit 1
    fi
done

mkdir -p out
for model in Uncontrolled_trains_instance_unfolded Controlled_trains_instance_unfolded \
             Uncontrolled_trains_instance Controlled_trains_instance; do
    mcrl22lps "mcrl2/direct/$model.mcrl2" "out/$model.lps"
    lps2pbes --formula=mcrl2/properties/one_train_per_segment_check.mcf "out/$model.lps" "out/$model.pbes"
    result=$(pbessolve "out/$model.pbes")
    echo "$model: $result"
done

# Compare each translation with its unfolded version up to strong bisimulation.
# The rule MOVE_RIGHT for train t1 is the action MOVE_RIGHT(t1) in one translation
# and MOVE_RIGHT_t1 in the other, so the actions are renamed first. This keeps the
# check strict: each RSL* rule must map to the same action in both translations.
# Hiding the actions with ltscompare --tau would not check that.
cat > out/rename.ren <<'EOF'
act MOVE_RIGHT_t1, MOVE_RIGHT_t2, MOVE_LEFT_t1, MOVE_LEFT_t2;
rename
  MOVE_RIGHT(t1) => MOVE_RIGHT_t1;
  MOVE_RIGHT(t2) => MOVE_RIGHT_t2;
  MOVE_LEFT(t1) => MOVE_LEFT_t1;
  MOVE_LEFT(t2) => MOVE_LEFT_t2;
EOF
for model in Uncontrolled_trains_instance Controlled_trains_instance; do
    lpsactionrename --renamefile=out/rename.ren "out/$model.lps" "out/${model}_renamed.lps"
    lps2lts "out/${model}_renamed.lps" "out/${model}_renamed.aut"
    lps2lts "out/${model}_unfolded.lps" "out/${model}_unfolded.aut"
    result=$(ltscompare -q -ebisim "out/${model}_renamed.aut" "out/${model}_unfolded.aut")
    echo "$model bisimilar to ${model}_unfolded: $result"
done

# The idiomatic (component-based) translations. Their property is stated over
# the observation action at(t, p) instead of check_one_train_per_segment(b),
# so they use a different formula file.
for model in idiomatic_at_uncontrolled_instance idiomatic_at_controlled_instance \
             idiomatic_controller_controlled_instance; do
    mcrl22lps "mcrl2/idiomatic/$model.mcrl2" "out/$model.lps"
    lps2pbes --formula=mcrl2/properties/one_train_per_segment_at.mcf "out/$model.lps" "out/$model.pbes"
    result=$(pbessolve "out/$model.pbes")
    echo "$model: $result"
done

# Compare each idiomatic translation with the direct translation of the same
# scheme up to strong bisimulation. Both use MOVE_RIGHT(t) and MOVE_LEFT(t), so
# no renaming is needed. Only the observation actions differ, so those are
# hidden on both sides. They become tau self-loops, which strong bisimulation
# still compares, so a state that can observe in one model must also be able
# to in the other. Comparing with the unfolded versions as well would add
# nothing: bisimilarity is transitive and they were compared above.
for pair in idiomatic_at_uncontrolled_instance:Uncontrolled_trains_instance \
            idiomatic_at_controlled_instance:Controlled_trains_instance \
            idiomatic_controller_controlled_instance:Controlled_trains_instance; do
    idiomatic=${pair%%:*}
    direct=${pair#*:}
    lps2lts "out/$idiomatic.lps" "out/$idiomatic.aut"
    lps2lts "out/$direct.lps" "out/$direct.aut"
    ltsconvert --tau=at "out/$idiomatic.aut" "out/${idiomatic}_hidden.aut"
    ltsconvert --tau=check_one_train_per_segment "out/$direct.aut" "out/${direct}_hidden.aut"
    result=$(ltscompare -q -ebisim "out/${idiomatic}_hidden.aut" "out/${direct}_hidden.aut")
    echo "$idiomatic bisimilar to $direct: $result"
done

# The monitor version. The monitor keeps a copy of all positions and reports
# check_one_train_per_segment(b) like the direct translation, so it uses the
# same formula file. Its visible actions are the same as in the direct
# translation, so the two are compared without renaming or hiding.
model=idiomatic_monitor_controlled_instance
mcrl22lps "mcrl2/idiomatic/$model.mcrl2" "out/$model.lps"
lps2pbes --formula=mcrl2/properties/one_train_per_segment_check.mcf "out/$model.lps" "out/$model.pbes"
result=$(pbessolve "out/$model.pbes")
echo "$model: $result"
lps2lts "out/$model.lps" "out/$model.aut"
result=$(ltscompare -q -ebisim "out/$model.aut" "out/Controlled_trains_instance.aut")
echo "$model bisimilar to Controlled_trains_instance: $result"
