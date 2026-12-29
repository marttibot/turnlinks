#!/usr/bin/env bash
# go.sh: starts one fit of PHerc0332 by the team's recipe, on one card, in its own tmux window.  Part of TurnLinks, MIT licence.
#
#   bash go.sh ARM SEED CARD STORE [RAYS]
#
# ARM    its settings are in FIT/arms/ARM (settings.py)     SEED   1 or 2
# CARD   the number of the graphics card; the first is 0    STORE  the store of the arm, for NTW that of the team: the run gets a copy of it
# RAYS   a folder winding_inference; all arms but NTW need one
#
# Only one fit at a time runs on a card. The next one waits in its window until the one before has ended, well or not, and begins by itself.
# go.sh ends at once. How the fit is doing, FIT/logs/ARM_sSEED.log says: at the end stand a line with TSCORE and "run_main ARM done", or
# "run_main: ..." with the log to look into. All that the fit makes is in FIT/runs/ARM_sSEED, and what was started in FIT/logs/commands.txt.
set -euo pipefail
[ $# -ge 4 ] || { sed -n '2,12s/^# \{0,1\}//p' "$0"; exit 2; }
FIT=${FIT:-$HOME/fit}
ARM=$1 SEED=$2 CARD=$3 STORE=$(readlink -f "$4") RAYS=${5:+$(readlink -f "$5")}
RUN=${ARM}_s$SEED
SETTINGS=$FIT/arms/$ARM/overrides_Va_${RUN}_10k.json
COPY=$FIT/stores/$RUN.vcobj
LOG=$FIT/logs/$RUN.log
LOCK=$FIT/logs/card$CARD.lock
CACHE=/media/djosey/nvme4/spiral_0332/store_m1121/cache_wc21 # setup.sh makes this folder, and says why it has this name

die() { echo "go.sh: $*" >&2; exit 1; }
for p in "$FIT" "$STORE" ${RAYS:+"$RAYS"}; do [[ $p =~ ^/[A-Za-z0-9._/+-]+$ ]] || die "a path must be absolute and have only letters, digits and . _ / + - in it: $p"; done
[ -d "$CACHE" ] || die "there is no folder $CACHE: setup.sh makes it"
[ -f "$SETTINGS" ] || die "there is no $SETTINGS: settings.py makes it, for the seeds 1 and 2"
[ -f "$STORE" ] || die "there is no store $STORE" # the runner would take a copy of the team's store instead, and say nothing
[ "$STORE" != "$COPY" ] || die "$STORE is the name of the copy for this run: give the store of the arm"
if grep -q '"input_use_winding_inference": true' "$SETTINGS"; then
  [ -f "$RAYS/manifest.json" ] || die "$ARM needs rays: a folder winding_inference as the fifth argument"
else
  [ -z "$RAYS" ] || die "the settings of $ARM do not use rays: leave out the fifth argument"
fi
USED=$(nvidia-smi -i "$CARD" --query-gpu=memory.used --format=csv,noheader,nounits 2> /dev/null) || die "there is no graphics card $CARD here. nvidia-smi -L lists them"
[ ! -e "$FIT/runs/$RUN" ] || die "$FIT/runs/$RUN is there already: put it aside first"
! tmux has-session -t "=$RUN" 2> /dev/null || die "$RUN is waiting or running already: tmux attach -t $RUN"
mkdir -p "$FIT/runs" "$FIT/logs" "$FIT/stores"
if flock -n "$LOCK" true; then # no other fit from here is on this card
  [ "$USED" -lt 4000 ] || die "something else uses $USED MB of card $CARD, and a fit needs up to 25,000"
fi

C="CACHE=$CACHE PYTHONUNBUFFERED=1 CUDA_VISIBLE_DEVICES=$CARD OMP_NUM_THREADS=${OMP_NUM_THREADS:-12} bash $FIT/run_arm.sh fit"
C="$C --data $FIT/data --src $FIT/src --villa $FIT/villa --lasagna $FIT/las --out $FIT/runs/$RUN --seeds $SEED --prefix $ARM"
C="$C --settings $FIT/arms/$ARM --store $COPY --author turnlinks --last-only${RAYS:+ --rays $RAYS}"
C="cp $STORE $COPY && $C"
echo "$(date -u +%FT%TZ) $C" >> "$FIT/logs/commands.txt"
tmux new-session -d -s "$RUN" bash -c "{ flock -n $LOCK true || echo \"\$(date) $RUN waits until card $CARD is free\"; flock -o $LOCK bash -c '$C'; } 2>&1 | tee $LOG"
echo "$RUN is in its window. How it is doing: tail -f $LOG"
