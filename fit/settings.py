#!/usr/bin/env python3
"""The settings of one arm: the four settings files that the team has published for its fit FR20, with a few changes.  Part of TurnLinks,
MIT licence.

    python3 settings.py ARM CHANGES.json FR20_INPUTS OUT

ARM          the name of the arm; it goes into the names of the files, and go.sh asks for it
CHANGES.json what the arm changes: settings/T.json and the others
FR20_INPUTS  FIT/data/fr20/inputs
OUT          a folder for the four files: seeds 1 and 2, each with 10,000 steps from the start and with the steps from there to 25,000"""

import json
import os
import sys


def main():
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    arm, changes, source, out = sys.argv[1:]
    with open(changes) as f:
        changes = json.load(f)
    os.makedirs(out, exist_ok=True)
    for stage, steps in (("Va", "10k"), ("Vb", "25k")):
        for seed in (1, 2):
            with open(f"{source}/overrides_{stage}_FR20_s{seed}_{steps}.json") as f:
                settings = json.load(f)
            with open(f"{out}/overrides_{stage}_{arm}_s{seed}_{steps}.json", "w") as f:
                json.dump({**settings, **changes}, f, indent=1)
    print(arm, changes)


if __name__ == "__main__":
    main()
