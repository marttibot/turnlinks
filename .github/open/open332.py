"""open332.py VC3D [ITS ARGUMENTS ...] -- FOLDER [FOLDER ...] : do the surfaces in these folders come into the real VC3D as docs/DATA.md says (Import from Folder, a new UUID namespace, no
binding), are they bound to the scan that they name, and does VC3D show them where they are?"""
import json, os, sys, tempfile, time, uuid
import numpy as np, tifffile
sys.path[:0] = ["tests", "src"]
from in_vc3d import Program, surface
cut = sys.argv.index("--"); vc3d, folders = sys.argv[1:cut], sys.argv[cut + 1:]
home = tempfile.mkdtemp(); os.environ.update(HOME=home, XDG_CACHE_HOME=home + "/.cache", XDG_CONFIG_HOME=home + "/.config", XDG_DATA_HOME=home + "/.local/share")
import tl_vc3d
program = Program("VC3D", [*vc3d, "--agent-bridge"], env=dict(os.environ, QT_QPA_PLATFORM="offscreen")); bridge = None
while bridge is None:
    try: bridge = tl_vc3d.Bridge()
    except tl_vc3d.Nobody:
        assert program.run.poll() is None; time.sleep(1)
print("VC3D", bridge.about, flush=True)
bridge.ask("catalog.list_samples", refresh=True)
bridge.wait(bridge.ask("catalog.open_sample", sampleId="PHerc0332")["jobId"], 900)
state = bridge.ask("state.get"); print("volumes", state["volume"]["volumeIds"], flush=True)
one = next(v for v in state["volume"]["volumeIds"] if "20251211183505" in v); bridge.ask("volume.select", volumeId=one); print("chosen", bridge.ask("state.get")["volume"]["id"], flush=True)
os.makedirs("shots/open", exist_ok=True)
for folder in folders:
    t = time.time(); there = sorted(n for n in os.listdir(folder) if os.path.isdir(f"{folder}/{n}"))
    r = bridge.wait(bridge.ask("objects.import", kind="surface", path=os.path.abspath(folder), tags=[os.path.basename(folder)], uuidNamespace=str(uuid.uuid4()))["jobId"], 1800)
    r = r.get("result", r)
    print(folder, len(there), "folders;", {k: (len(v) if isinstance(v, list) else v) for k, v in r.items()}, "problems:", json.dumps(r.get("problems"))[:600], f"{time.time() - t:.0f} s", flush=True)
    names = {}
    for s in bridge.ask("segments.list")["segments"]: names.setdefault(s["name"], []).append(s)
    print("in VC3D now:", len(names), "names; missing:", [n for n in there if n not in names][:10], flush=True)
    for n in [n for n in ("w+012", "w+012b", "w+012_gap", "w+040") if n in there]:
        s = names[n][-1]; bridge.ask("segments.activate", segmentId=s["id"]) if True else None
        x, meta = surface(bridge, s["id"], tempfile.mkdtemp()); own = np.stack([tifffile.imread(f"{folder}/{n}/{c}.tif") for c in "xyz"], -1).astype(float); own = np.where(own[..., 2:] > 0, own, np.nan)
        same = x.shape == own.shape and np.nanmax(np.abs(x - own)) < 0.01 and np.array_equal(np.isfinite(x), np.isfinite(own))
        mid = own[np.isfinite(own[..., 0])]; mid = mid[len(mid) // 2]
        for v in ("xy plane",): bridge.ask("viewer.center_on_point", viewer=v, point=dict(zip("xyz", map(float, mid))))
        time.sleep(8); shot = os.path.abspath(f"shots/open/{os.path.basename(folder)}_{n}.png"); bridge.ask("screenshot.capture", filePath=shot)
        print(f"{'ok  ' if same else 'FAIL'}  {n}: bound {s.get('bound')}, {meta.get('coordinates')}, {np.isfinite(x[..., 0]).sum():,} points, the same as in the file: {same}", flush=True)
program.run.terminate()
