"""read.py [--reversed] ... : `sheetwalk read ...`, which says every few minutes how fast it goes. --reversed: the network sees the layers in
reverse order, as sheetwalk's own --control does, but without reading the ink a second time; what shows then is no ink."""
import sys
import threading
import time

from sheetwalk import cli, ink, reading

plain, count, lock, start = ink.read, [0], threading.Lock(), time.time()
back = "--reversed" in sys.argv
if back:
    sys.argv.remove("--reversed")


def read(network, layers, *more, **also):
    out = plain(network, layers[::-1] if back else layers, *more, **also)
    with lock:
        count[0] += 1
        if count[0] in (5, 20, 50) or count[0] % 200 == 0:
            print(f"   {count[0]} blocks, {(time.time() - start) / count[0]:.2f} s each", flush=True)
    return out


ink.read = read
reading.STRIP = 7.6e7  # half a strip gets pixels as large as those of the whole one (count.py)
cli.main()
