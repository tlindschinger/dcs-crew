#!/usr/bin/env bash
# Runs every DCSCrew offline test (test/common, test/mosquito, test/huey, test/mi8, test/oh6,
# test/gazelle) and prints a PASS/FAIL summary. Offline stand-ins only - nothing here runs DCS.
# Use: bash test/run_all.sh [common] [mosquito] [huey] [mi8] [oh6] [gazelle]   (default: all six)
# A test counts as FAIL when it exits non-zero, prints a FAIL line or a Python
# traceback, or prints "SOME FAILED". Per-test logs go to $LOGDIR (default: a temp folder).
# JOBS=n runs n tests at the same time (default 4).
TOP="$(cd "$(dirname "$0")" && pwd)" || exit 2
LOGDIR=${LOGDIR:-$(mktemp -d)}; mkdir -p "$LOGDIR" || exit 2
JOBS=${JOBS:-4}
SUITES=${*:-common mosquito huey mi8 oh6 gazelle}
EXTRA="magvar.py run.py steer.py ballistics.py dropcue.py impact.py"

run_one() {   # suite test -> writes $LOGDIR/<suite>__<test>.{log,res}
    local s=$1 t=$2 log="$LOGDIR/$1__${2%.py}.log" start rc secs np nf tb some res
    start=$(date +%s)
    (cd "$TOP/$s" && timeout 1800 python3 "$t") > "$log" 2>&1; rc=$?
    secs=$(( $(date +%s) - start ))
    np=$(grep -cE '^ *PASS\b' "$log"); nf=$(grep -cE '^ *FAIL\b' "$log")
    tb=$(grep -c '^Traceback' "$log"); some=$(grep -c 'SOME FAILED' "$log")
    if [ $rc -ne 0 ] || [ "$nf" -gt 0 ] || [ "$tb" -gt 0 ] || [ "$some" -gt 0 ]; then res=FAIL; else res=PASS; fi
    printf '%-34s %-4s  %4d pass  %3d fail  rc=%d  %4ds\n' "$s/$t" "$res" "$np" "$nf" "$rc" "$secs" > "${log%.log}.res"
    if [ $res = FAIL ]; then grep -E '^ *FAIL\b|^Traceback|Error' "$log" | head -n 5 | sed 's/^/      /' >> "${log%.log}.res"; fi
    cat "${log%.log}.res"
}

LIST=()
for s in $SUITES; do
    [ -d "$TOP/$s" ] || { echo "no suite $s"; exit 2; }
    for t in $(cd "$TOP/$s" && ls *_test.py 2>/dev/null; cd "$TOP/$s" && for x in $EXTRA; do [ -f "$x" ] && echo "$x"; done); do
        LIST+=("$s $t")
    done
done

running=0
for item in "${LIST[@]}"; do
    run_one $item &
    running=$((running + 1))
    if [ $running -ge "$JOBS" ]; then wait -n; running=$((running - 1)); fi
done
wait

echo
echo "== Summary (logs in $LOGDIR)"
total_fail=0; n=0; np_all=0
for item in "${LIST[@]}"; do
    set -- $item
    r="$LOGDIR/$1__${2%.py}.res"
    head -n 1 "$r"
    n=$((n + 1))
    grep -q ' FAIL ' <(head -n 1 "$r") && total_fail=$((total_fail + 1))
    np_all=$((np_all + $(grep -cE '^ *PASS\b' "$LOGDIR/$1__${2%.py}.log")))
done
echo "$np_all PASS checks in $n test files"
if [ $total_fail -eq 0 ]; then echo "ALL $n TESTS PASS"; exit 0
else echo "$total_fail OF $n TESTS FAILED"; exit 1; fi
