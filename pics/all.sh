set -e
mkdir -p out w && curl -sSfL --retry 8 -o o.zip https://github.com/marttibot/turnlinks-data/raw/main/PHerc0257_best_windings.zip && unzip -q -o o.zip -d w
V=https://dl.ash2txt.org/community-uploads/forrest/volcomp/PHerc0257/volumes; N=$V/20261223202814-9.362um-1.2m-113keV-vctomo-pag1000-masked.zarr; O=$V/20250821151750-9.362um-1.2m-113keV-masked.zarr
R=pics/PHerc0257.json
draw() { # name, place in the old volume, horizontal direction, half
  C=$(python -c "import sys; sys.path.insert(0, 'src'); import two_scans as t; print(','.join('%.2f' % v for v in t.moved([$2], t.matrix(t.read('$R'), False))))")
  python pics/plane.py $N $1_new.png $C $3 0,0,1 $4
  python pics/figure.py w $R $1_new.png out/$1.png $2 $3 $4 9.362
}
draw fb 3820,2611,17600 0.05,0.9987,0 165 &
draw fa 2492,2508,17560 0.663,0.7486,0 165 &
draw fc 2510,2530,17560 0.663,0.7486,0 165 &
wait
