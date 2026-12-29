"""serve_marks.py: our pages may read the one file, also before it is there and after it has been saved again; other pages, other files and
other names of this computer get nothing."""

import http.client
import json
import os
import sys
import tempfile
import threading
import urllib.parse

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import serve_marks

NAME = "my fibres #2.json"
PATH = "/" + urllib.parse.quote(NAME)


def main():
    with tempfile.TemporaryDirectory() as folder:
        file = os.path.join(folder, NAME)
        server = serve_marks.serve(file, 0)
        port = server.server_address[1]
        threading.Thread(target=server.serve_forever, daemon=True).start()

        def ask(path=PATH, method="GET", origin=serve_marks.SITE, **more):
            c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
            c.request(method, path, headers={"Origin": origin, **{k.replace("_", "-"): v for k, v in more.items()}})
            r = c.getresponse()
            return r.status, r.read().decode(), r.headers.get("Access-Control-Allow-Origin"), r.headers

        assert ask()[0] == 404, "the file is not there yet"
        for text in ({"collections": {}}, {"collections": {"1": {"name": "a mark"}}}):
            with open(file, "w") as f:
                json.dump(text, f)
            status, body, may, head = ask()
            assert status == 200 and json.loads(body) == text and may == serve_marks.SITE and head["Cache-Control"] == "no-store", (status, body, may)
        assert ask(origin="http://localhost:8000")[2] == "http://localhost:8000"
        assert ask(origin="https://example.org")[2] is None, "another page must not read it"
        assert ask("/other.json")[0] == 404 and ask("/")[0] == 404 and ask(Host="example.org")[0] == 403
        status, body, may, head = ask(method="OPTIONS", Access_Control_Request_Method="GET", Access_Control_Request_Private_Network="true")
        assert status == 204 and may == serve_marks.SITE and head["Access-Control-Allow-Private-Network"] == "true", dict(head)
        assert ask(method="OPTIONS", origin="https://example.org", Access_Control_Request_Private_Network="true")[3]["Access-Control-Allow-Private-Network"] is None
        for page in ("https://example.org/a/", "https://example.org/a/?x=1#5,6,7"):  # what the page finds there leads to the file, and the place stays
            u = urllib.parse.urlsplit(serve_marks.address(server, page))
            marks = urllib.parse.parse_qs(u.query)["marks"][0]
            assert ask(urllib.parse.urlsplit(marks).path)[0] == 200 and u.fragment == urllib.parse.urlsplit(page).fragment, marks
        server.shutdown()
        server.server_close()
    print("test_serve_marks: ok")


if __name__ == "__main__":
    main()
