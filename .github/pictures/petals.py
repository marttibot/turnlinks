"""petals.py RUN FLAT SRC TODO : a strip of four windings whose lengths are still wrong after flattening (a fan, near a crushed core) would be left out of the picture;
it is laid flat winding by winding instead, and TODO gets the numbers of these windings"""
import sys, json, glob, os, shutil, subprocess
RUN, F, T, TODO = sys.argv[1:5]; err = lambda d: d.get('flattened', {}).get('length_error_after', [0])[0]
for m in sorted(glob.glob(F + '/strips/*/meta.json')):
    d = json.load(open(m)); n = os.path.basename(os.path.dirname(m)); ids = sorted(d['component_winding_ids'])
    if err(d) <= .1 or len(ids) < 2: continue
    for p in [subprocess.Popen([sys.executable, T + '/flatten.py', RUN + '/surfaces', F, f'--turns={k}:{k + 1}']) for k in ids]: p.wait()
    got = []
    for k in ids:
        p = f'{F}/windings/w{k:+04d}'
        if not os.path.exists(p + '/meta.json'): print(f'w{k:+04d} has not become flat'); continue
        q = json.load(open(p + '/meta.json')); q['component_winding_ids'] = [k]; json.dump(q, open(p + '/meta.json', 'w'), indent=1); got.append(k); print(f'petals: w{k:+04d} instead of {n} (lengths wrong by {err(d):.1%}): {err(q):.1%}', flush=True)
    if not got: continue
    shutil.rmtree(f'{F}/strips/{n}'); [shutil.move(f'{F}/windings/w{k:+04d}', f'{F}/strips/w{k:+04d}') for k in got]; old = open(TODO).read().split(); open(TODO, 'w').write('\n'.join(old + [str(k) for k in got if str(k) not in old]) + '\n')
