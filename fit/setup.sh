#!/usr/bin/env bash
# setup.sh: puts all that the team's published spiral fit of PHerc0332 needs onto a bare Ubuntu 24.04 with an NVIDIA card and its driver.
# Part of TurnLinks, MIT licence.
#
#   bash setup.sh          into the folder FIT (environment variable, default ~/fit): a new one, an absolute path without spaces
#   bash setup.sh fitter   only the fitter with its Python, and in FIT/bin the program that fills a store: for the fit of another scroll,
#                          with the inputs that turnlinks.py fit-inputs writes. Without this word later on, the rest comes as well
#
#   FIT/villa       the team's fitter, github.com/ScrollPrize/villa at 0bddf2757, with its Python
#   FIT/data        from the team's data set: the settings and results of the fit FR20, its store, umbilicus, what the scorer reads
#   FIT/src         the team's frozen scorer
#   FIT/las         the public surface normals of the scan
#   FIT/run_arm.sh  the team's runner, changed by make_runner.py
#
# Administrator rights (sudo) are needed for the packages and for one folder outside of FIT, see pack_ below.
# Every step leaves a mark in FIT/done and a log in FIT/logs. If one fails: look into its log, and start setup.sh again. It goes on from there.
# It changes and removes only what it has made itself. The two folders that it makes have a file .turnlinks in them.
set -uo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
FIT=${FIT:-$HOME/fit}
CACHE=/media/djosey/nvme4/spiral_0332/store_m1121/cache_wc21
NORMALS=$CACHE/lasagna/sha256-201c45c6e54a2ffd77b58fcf541322e4fc5cb031313326dc8d5254d19e5f2521/normals_g4/meta.json

die() { echo "setup.sh: $*" >&2; exit 1; }
[[ $FIT =~ ^/[A-Za-z0-9._/+-]+$ ]] || die "FIT must be an absolute path and have only letters, digits and . _ / + - in it, not: $FIT"
[ -e "$FIT/.turnlinks" ] || [ -z "$(ls -A "$FIT" 2> /dev/null)" ] || die "$FIT is not empty, and setup.sh has not made it. Take a new folder: export FIT=/a/new/folder"
[ ! -e $CACHE ] || [ -e $CACHE/.turnlinks ] || [ -e $NORMALS ] ||
  die "there is a folder $CACHE already. setup.sh has not made it and leaves it alone, but the normals would have to go into it. Rename it, if you can do without it"
mkdir -p "$FIT"/{done,logs,data,las,bin} && touch "$FIT/.turnlinks" && cd "$FIT" || exit 1
SUDO=
[ "$(id -u)" = 0 ] || SUDO=sudo
TEAM=https://dl.ash2txt.org/datasets/spiral_datasets/PHerc0332/20251211183505
OPEN=vesuvius-challenge-open-data # the open data of the challenge, a bucket of S3
# uv with all that it fetches goes into FIT, too
export PATH=$FIT/bin:$PATH UV_UNMANAGED_INSTALL=$FIT/bin UV_CACHE_DIR=$FIT/uv/cache UV_PYTHON_INSTALL_DIR=$FIT/uv/python

step() { # NAME: calls the function NAME_ if it has no mark yet
  [ -f "done/$1" ] && { echo "$(date +%T) $1: was done"; return 0; }
  echo "$(date +%T) $1: begins"
  if "$1_" > "logs/setup_$1.log" 2>&1; then touch "done/$1"; echo "$(date +%T) $1: done"; else echo "$(date +%T) $1: FAILED, see $FIT/logs/setup_$1.log"; return 1; fi
}

packages_() { # the first two lines: what the C++ modules of the fitter are built with
  $SUDO apt-get update && $SUDO env DEBIAN_FRONTEND=noninteractive apt-get install -y build-essential cmake ninja-build pkg-config git libboost-dev libconcurrentqueue-dev nlohmann-json3-dev \
    libsqlite3-dev libssl-dev libcurl4-openssl-dev zlib1g-dev libblosc-dev libblosc2-dev liblz4-dev libzstd-dev libopencv-dev libtiff-dev libpng-dev libjpeg-dev python3-dev \
    python3-venv curl aria2 zstd unzip tmux
}
uv_() { curl -LsSf https://astral.sh/uv/install.sh | sh && uv python install --no-bin 3.14; }
s5cmd_() { curl -LsSf https://github.com/peak/s5cmd/releases/download/v2.3.0/s5cmd_2.3.0_Linux-64bit.tar.gz | tar xz -C bin s5cmd && s5cmd version; }

villa_() { # under another name until it is complete
  [ ! -e villa ] || { echo "there is a folder $FIT/villa that setup.sh has not made: put it elsewhere"; return 1; }
  rm -rf villa.part
  git clone --filter=blob:none --no-checkout https://github.com/ScrollPrize/villa villa.part && git -C villa.part checkout -q 0bddf2757 &&
    git -C villa.part log -1 --format='%H %cd' && mv villa.part villa
}
python_() { # without the group cuda: only a program that we do not call needs it, and torch comes in its CUDA version all the same
  (cd villa/spiral-fitting && uv sync --no-group cuda) &&
    villa/spiral-fitting/.venv/bin/python -c 'import torch; print(torch.__version__, torch.cuda.is_available(), torch.cuda.device_count()); import vc_object_store, vc_spiral, triton' &&
    rm -rf uv/cache # 10 GB that nobody needs any more
}

get() { aria2c -q -c -x 12 -s 12 -k 16M --max-tries=20 --retry-wait=5 -d "data/$(dirname "$1")" -o "$(basename "$1")" "$TEAM/$1"; }
tree() { # every file below a folder of the data set, from the listings of the server
  curl -sSf "$TEAM/$1/" | grep -o 'href="[^"?]*"' | sed 's/href="//;s/"$//' | grep -v '^\.\./\?$\|^/\|^http' | while read -r f; do
    case $f in */) tree "$1/${f%/}" ;; *) echo "$1/$f" ;; esac
  done
}
ingest_() { # uv sync does not build it
  cmake -S villa/vc_object_store -B ingest.part -G Ninja -DCMAKE_BUILD_TYPE=Release -DVC_OBJECT_STORE_BUILD_TESTS=OFF -DVC_OBJECT_STORE_BUILD_SERVER=OFF &&
    cmake --build ingest.part --target vc_object_ingest && cp ingest.part/bin/vc_object_ingest bin/ && rm -rf ingest.part
}

files_() {
  local d f
  {
    for d in fr20 umbilicus anchors slice_lines eval/frozen_s1_scorer; do tree $d; done
    printf '%s\n' README.md wc21/README.md wc21/SHA256SUMS repro/compare_scores.py eval/DEPENDENCIES.md eval/holdout.json eval/frozen_source_s1_f327248db2c1f694.tar.zst
  } | sort -u > files.txt
  [ "$(wc -l < files.txt)" -ge 186 ] || { echo "a listing is not complete"; return 1; } # so many there were in December 2026
  while read -r f; do get "$f" || return 1; done < files.txt
}
store_() { get wc21/m1121seam22_wc21.vcobj; } # 21 GB
sums_() { (cd data/fr20 && sha256sum -c --quiet SHA256SUMS) && (cd data/wc21 && grep 'm1121seam22_wc21.vcobj$' SHA256SUMS | sha256sum -c); }
scorer_() { mkdir -p src && tar --zstd -xf data/eval/frozen_source_s1_f327248db2c1f694.tar.zst -C src && ls src/work; }

normals_() { # of the channel cos only the description is needed, the fit does not read it
  local g n level f name=PHerc0332-20251211183505-lasagna-20260724 folder=PHerc0332/representations/predictions/lasagna/20251211183505-lasagna-20260419180421-L2
  local web=https://$OPEN.s3.amazonaws.com/$folder
  curl -sSf -o las/$name.lasagna.json $web/$name.lasagna.json || return 1
  for g in cos:3 grad_mag:4 nx:4 ny:4; do
    n=${name}_${g%:*}.ome.zarr level=${g#*:}
    mkdir -p "las/$n/$level"
    for f in .zattrs .zgroup .zarray zarr.json; do curl -sSf -o "las/$n/$f" "$web/$n/$f" 2> /dev/null || rm -f "las/$n/$f"; done
    [ ${g%:*} = cos ] || s5cmd --no-sign-request --numworkers 200 cp "s3://$OPEN/$folder/$n/$level/*" "las/$n/$level/" > /dev/null || return 1
  done
}
# The store says with which normals its links were made: by the name of the folder in which they lay on the team's workstation. When the base
# fit (NTW) begins, it compares this name with that of its own normals. If they differ, it holds all links for old and makes them again, which
# takes hours. So the normals must lie in a folder of the same name here. link.py writes the name into the new links, as in the old ones.
pack_() {
  [ ! -e $NORMALS ] || { echo "they are there already"; return 0; }
  [ -e $CACHE ] || { $SUDO mkdir -p $CACHE && $SUDO chown "$(id -u):$(id -g)" $CACHE && touch $CACHE/.turnlinks; } || return 1
  villa/spiral-fitting/.venv/bin/python villa/spiral-fitting/pack_resident_pools.py las/*.lasagna.json --cache $CACHE --what normals
}
runner_() { python3 "$HERE/make_runner.py" data/fr20/scripts/run_main.sh run_arm.sh && bash -n run_arm.sh; }

nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader || { echo "there is no NVIDIA driver here"; exit 1; }
{ step packages && step uv && step s5cmd; } || exit 1
if [ "${1:-}" = fitter ]; then
  { step villa && step python && step ingest; } || exit 1
  echo "ready: $FIT, $(du -sh "$FIT" | cut -f1). Now, with the folder that turnlinks.py fit-inputs has written:"
  echo "cd $FIT/villa/spiral-fitting && PATH=$FIT/bin:\$PATH bash /THE/FOLDER/run_fit.sh"
  exit
fi
step files & step normals & step store & # side by side with the next line
step villa && step python
wait
for n in files normals store villa python; do [ -f done/$n ] || { echo "$n is not complete: start setup.sh again"; exit 1; }; done
{ step sums && step scorer && step pack && step runner; } || exit 1
echo "ready: $FIT, $(du -sh "$FIT" | cut -f1)"
