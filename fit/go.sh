#!/usr/bin/env bash
# go.sh: starts one fit of PHerc0332 by the team's recipe, on one card, in its own tmux window.  Part of TurnLinks, MIT licence.
#
#   bash go.sh ARM SEED CARD STORE [RAYS]
#
# ARM    its settings are in FIT/arms/ARM (settings.py)      SEED   1 or 2
# CARD   the number of the graphics card, from 0             STORE  the object store of this run: a copy for every run
# RAYS   a folder winding_inference, for the arms that have one
#
# The fit writes into FIT/runs/ARM_sSEED and FIT/logs/ARM_sSEED.log. What was started, and when, stands in FIT/logs/commands.txt.
set -euo pipefail
[ $# -ge 4 ] || { sed -n '2,10s/^# \{0,1\}//p' "$0"; exit 2; }
FIT=${FIT:-$HOME/fit}
ARM=$1 SEED=$2 CARD=$3 STORE=$(readlink -f "$4") RAYS=${5:+$(readlink -f "$5")}
RUN=${ARM}_s$SEED
CACHE=/media/djosey/nvme4/spiral_0332/store_m1121/cache_wc21 # setup.sh makes this folder, and says why it has this name

die() { echo "go.sh: $*" >&2; exit 1; }
[ -d "$CACHE" ] || die "there is no folder $CACHE: setup.sh makes it"
[ -d "$FIT/arms/$ARM" ] || die "there are no settings in $FIT/arms/$ARM: settings.py makes them"
[ -f "$STORE" ] || die "there is no store $STORE" # the runner would take a fresh copy of the team's store instead, and say nothing
[ -z "$RAYS" ] || [ -f "$RAYS/manifest.json" ] || die "there are no rays in $RAYS"
[ ! -e "$FIT/runs/$RUN" ] || die "$FIT/runs/$RUN is there already"
mkdir -p "$FIT/runs" "$FIT/logs"

C="CACHE=$CACHE PYTHONUNBUFFERED=1 CUDA_VISIBLE_DEVICES=$CARD OMP_NUM_THREADS=${OMP_NUM_THREADS:-12} bash $FIT/run_arm.sh fit"
C="$C --data $FIT/data --src $FIT/src --villa $FIT/villa --lasagna $FIT/las --out $FIT/runs/$RUN --seeds $SEED --prefix $ARM"
C="$C --settings $FIT/arms/$ARM --store $STORE --author turnlinks --last-only${RAYS:+ --rays $RAYS}"
echo "$(date -u +%FT%TZ) $C" >> "$FIT/logs/commands.txt"
tmux new-session -d -s "$RUN" "$C 2>&1 | tee $FIT/logs/$RUN.log"
echo "$RUN has begun on card $CARD. To look at it: tmux attach -t $RUN, or tail -f $FIT/logs/$RUN.log"
