"""tl_collect.py with a small stand-in for GitHub: marks from issues, as the page in the browser writes them, come out as one
file that the other programs read; pull requests, other scrolls and broken files are left out."""

import http.server
import json
import os
import sys
import tempfile
import threading

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE + "/../src")
import tl_collect
from tl_marks import collections


def marks(um, *some, **about):
    points = lambda p, w: {str(k + 1): dict(p=q, wind_a=None if w is None else w[k]) for k, q in enumerate(p)}
    found = {str(k + 1): dict(name=name, metadata=about, points=points(p, w)) for k, (name, p, w) in enumerate(some)}
    return "```json\n" + json.dumps(dict(vc_pointcollections_json_version="1", voxel_size_um=um, collections=found)) + "\n```"


ISSUES = [
    dict(number=7, title="Marks for PHerc0332 (1)", user=dict(login="ann"), html_url="https://x/7", body="Two marks.\n\n" + marks(4.8, ("counted", [[100, 200, 300], [110, 200, 300], [120, 200, 300]], [3, 4, 5]), all_round=True, part_of="counted as x", other="no")),
    dict(number=3, title="Marks for PHerc0332 (2)", user=dict(login="ben"), html_url="https://x/3", body="Hello\n" + marks(2.4, ("one sheet", [[10, 20, 30], [11, 21, 31]], None), ("one point", [[1, 2, 3]], None), ("broken", [[1, 2], [3, 4]], None))),
    dict(number=4, title="Marks for PHerc0332 (1)", user=dict(login="eve"), html_url="https://x/4", body='```json\n{"collections": [1, 2]}\n```\n```json\nnothing\n```'),
    dict(number=5, title="Marks for PHerc0139 (1)", user=dict(login="ann"), html_url="https://x/5", body=marks(2.4, ("another scroll", [[1, 2, 3], [4, 5, 6]], None))),
    dict(number=6, title="PHerc0332: a pull request", user=dict(login="bob"), html_url="https://x/6", pull_request={}, body=marks(2.4, ("not this", [[1, 2, 3], [4, 5, 6]], None))),
]


class GitHub(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        data = json.dumps(ISSUES if self.path.startswith("/repos/some/where/issues?state=open") else []).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *_):
        pass


def main():
    server = http.server.HTTPServer(("127.0.0.1", 0), GitHub)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    found = tl_collect.issues("some/where", f"http://127.0.0.1:{server.server_port}")
    assert len(found) == 4, len(found)
    out, told = tl_collect.collect(found, "PHerc0332")
    names = [c["name"] for c in out["collections"].values()]
    assert names == ["#3 ben: one sheet", "#7 ann: counted"] and len(told) == 3, (names, told)
    about = [c["metadata"] for c in out["collections"].values()]
    assert set(about[0]) == {"winding_is_absolute", "source"} and about[1]["all_round"] is True and about[1]["part_of"] == "#7 ann: counted as x" and "other" not in about[1], about
    with tempfile.TemporaryDirectory() as folder:
        with open(folder + "/marks.json", "w") as f:
            json.dump(out, f)
        one, two = collections(folder + "/marks.json", None, 4.8)
    assert np.allclose(one[0], (np.array([[30, 20, 10], [31, 21, 11]]) + 0.5) / 2 - 0.5) and not one[1].any()
    assert np.allclose(two[0], [[300, 200, 100], [300, 200, 110], [300, 200, 120]], atol=1e-3) and list(two[1]) == [3, 4, 5]
    server.shutdown()
    print("test_collect: ok, two marks from three issues, in the voxels of the first")


if __name__ == "__main__":
    main()
