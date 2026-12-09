#!/bin/sh
# Checks the vending machine on both sides: the mCRL2 properties on vm02.mcrl2
# and the LTL assertions in Vending_machine.rsl, which carry the same names.
set -e
cd "$(dirname "$0")"
mkdir -p out

# mCRL2
mcrl22lps -q vm02.mcrl2 out/vm02.lps
for p in vm02a vm02b vm02c vm02d; do
    lps2pbes -q -f $p.mcf out/vm02.lps out/$p.pbes
    echo "$p (mCRL2): $(pbes2bool -q out/$p.pbes)"
done

# The RSL* rules written back to mCRL2, compared with vm02
lps2lts -q out/vm02.lps out/vm02.lts
mcrl22lps -q Vending_machine.mcrl2 out/Vending_machine.lps
lps2lts -q out/Vending_machine.lps out/Vending_machine.lts
echo "Vending_machine.mcrl2 vs vm02 (strong bisimilarity): $(ltscompare -q -ebisim out/Vending_machine.lts out/vm02.lts)"

# The linear process of vm02 as text: one enumerated state variable per
# process (-a -w) and one summand per combination of steps (-n), 23 in all
mcrl22lps -q -a -w -n vm02.mcrl2 | lpspp >out/vm02_lps.txt

# RSL*: the toolchain on PATH, otherwise the Docker image in RSLSTAR_IMAGE
if command -v rslst >/dev/null 2>&1; then
    tool() { "$@"; }
else
    image=${RSLSTAR_IMAGE:-rslstar}
    tool() { docker run -i --rm --platform linux/amd64 -v "$PWD":/work -w /work "$image" "$@"; }
fi

if tool rslst typecheck Vending_machine.rsl >out/rslst_typecheck.log 2>&1; then
    result=OK
else
    result=FAILED
fi
echo "Vending_machine.rsl (type check): $result"

# Translate to nuXmv and check all LTL assertions. nuXmv reports them in the
# order of the LTLSPEC lines, which carry the assertion names.
tool Transpiler check Vending_machine.rsl --unfold --keep-generated >out/transpiler.log 2>&1 || true
mv Vending_machine.smv out/
printf 'read_model -i out/Vending_machine.smv\ngo\ncheck_ltlspec\nquit\n' |
    tool nuXmv -int >out/nuxmv.log 2>&1
grep -oE '^LTLSPEC NAME [A-Za-z0-9_]+' out/Vending_machine.smv | cut -d' ' -f3 >out/names.txt
grep -oE 'is (true|false)$' out/nuxmv.log | cut -d' ' -f2 >out/verdicts.txt
paste -d' ' out/names.txt out/verdicts.txt | while read -r name verdict; do
    echo "$name (RSL*): $verdict"
done
