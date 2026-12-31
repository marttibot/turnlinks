"""parts.py VOLUME [HOW MANY] : the addresses of the parts of a scroll, all of them or some spread over its height"""
import json, sys, urllib.request
parts = json.load(urllib.request.urlopen("https://github.com/marttibot/turnlinks-data/raw/main/slabs/parts.json"))[sys.argv[1]]
parts = [p[3] for p in sorted(parts, key=lambda p: p[1])]
n = int(sys.argv[2]) if len(sys.argv) > 2 else len(parts)
print(" ".join(parts if n >= len(parts) else [parts[int((k + 0.5) * len(parts) / n)] for k in range(n)]))
