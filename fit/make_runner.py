#!/usr/bin/env python3
"""The team's runner of its fit FR20, changed so that it runs other inputs by the same recipe.  Part of TurnLinks, MIT licence.

    python3 make_runner.py run_main.sh run_arm.sh

run_main.sh is the team's: fr20/scripts/run_main.sh of its data set of PHerc0332. setup.sh fetches it and calls this program. So the
original is not in this repository. What we change stands here, and nothing else changes:

  --settings DIR  take overrides_Va_* and overrides_Vb_* from DIR, not from fr20/inputs
  --store FILE    run on this store, not on a fresh copy of wc21/m1121seam22_wc21.vcobj
  --rays DIR      name DIR as winding_inference in the input manifest
  --last-only     score the model after 25,000 steps only, not the one after 10,000 as well
  CACHE=DIR       (environment) one cache for all runs, with the packed normals
  a check of a scored model that fails (verify_held.py) ends the run; in the original its text went into an echo that always succeeds
  and the original keeps the folder of the 51 lines in a variable LINES. If it writes to a terminal, bash puts the height of the window there,
  and the lines are missing in the score. So we switch that off (our own runs had not this line: they wrote into a pipe, where nothing happens)

If the original is another one than ours of December 2026 (sha256 911a70da...), a text below is not found, and nothing is written."""

import sys

CHANGES = [  # a text of the original, what stands there afterwards, how often it is there
    ("set -euo pipefail\n", "set -euo pipefail\nshopt -u checkwinsize\n", 1),
    ("P=FR20 AUTHOR=${USER:-replay}", "P=FR20 AUTHOR=${USER:-replay} SET= ST= RAYS= LAST=", 1),
    (
        "  --author) AUTHOR=$2; shift 2;; *)",
        (
            '  --author) AUTHOR=$2; shift 2;; --settings) SET=$(readlink -f "$2"); shift 2;; --store) ST=$(readlink -f "$2"); shift 2;; '
            '--rays) RAYS=$(readlink -f "$2"); shift 2;; --last-only) LAST=1; shift;; *)'
        ),
        1,
    ),
    ("MAINF=$DATA/fr20;", "MAINF=$DATA/fr20; SET=${SET:-$MAINF/inputs};", 1),
    ("$MAINF/inputs/overrides_", "$SET/overrides_", 5),
    ('"$DATA/umbilicus/umbilicus.json" "$MAN" <<\'PYEOF\'', '"$DATA/umbilicus/umbilicus.json" "$MAN" "$RAYS" <<\'PYEOF\'', 1),
    ("d['lasagna']['manifest'] = sys.argv[4]", "d['lasagna']['manifest'] = sys.argv[4]\nif sys.argv[5]: d['winding_inference'] = sys.argv[5]", 1),
    ("  STORE=$OUT/m1121seam22_wc21_run.vcobj\n", "  STORE=${ST:-$OUT/m1121seam22_wc21_run.vcobj}\n", 1),
    (
        '    echo "$(date) TSCORE $T $("$PY" "$SCR/verify_held.py" "$(rundir "$T")/checkpoint_fitted.ckpt" "$R" "$N")"',
        (
            '    local V; V=$("$PY" "$SCR/verify_held.py" "$(rundir "$T")/checkpoint_fitted.ckpt" "$R" "$N") || die "check of $H failed: $V"\n'
            '    echo "$(date) TSCORE $T $V"'
        ),
        1,
    ),
    ('--cache "$OUT/cache"', '--cache "${CACHE:-$OUT/cache}"', 1),
    ('overrides_$A.json"; held "$A"\n', 'overrides_$A.json"; [ -n "$LAST" ] || held "$A"\n', 1),
]


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    with open(sys.argv[1]) as f:
        text = f.read()
    for old, new, times in CHANGES:
        if text.count(old) != times:
            sys.exit(f"{sys.argv[1]} is not the run_main.sh that we know: {text.count(old)} times instead of {times}: {old.strip()}")
        text = text.replace(old, new)
    with open(sys.argv[2], "w") as f:
        f.write(text)


if __name__ == "__main__":
    main()
