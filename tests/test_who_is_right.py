#!/usr/bin/env python3
"""who_is_right.py on three small lines of marks: the steps and the two sides are counted as they should be"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "eval"))
import who_is_right as R  # noqa: E402


def main():
    nan = np.nan
    lines = [("a", None, np.arange(1, 5)), ("b", None, np.arange(1, 4)), ("c", None, np.array([1, 2, 4]))]
    ours = [np.array([10.0, 11, 13, 14]), np.array([5.0, 6, 7]), np.array([1.0, 2, 4])]
    theirs = [np.array([20.0, 21, 22, 23]), np.array([15.0, nan, 16]), np.array([8.0, 9, 10])]
    assert dict(R.steps(lines, ours)) == {1: 5, 2: 1} and dict(R.steps(lines, theirs)) == {1: 4}
    d = R.differ(lines, ours, theirs, 2)
    # line a: 2-3 (and with it 1-3 and 2-4) ours is wrong; line b: 1-3 they are wrong; line c: 2-4 they are wrong
    assert (d["more"]["pairs"], d["more"]["ours"], d["more"]["theirs"], d["more"]["lines"]) == (5, 2, 3, 3), d
    assert d["less"]["pairs"] == 0 and abs(d["share"][0] - 0.4) < 1e-9 and d["share"][1] <= 0.4 <= d["share"][2], d
    print("who_is_right: ok")


if __name__ == "__main__":
    main()
