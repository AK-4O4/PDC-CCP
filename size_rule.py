"""Size rule: python size_rule.py --reg 235133 [--start N]
Start at N=(d+1)*200000; while serial processing time < 2 s add 1,000,000."""
import argparse, os
from generate import generate
from common import load_input
from serial import process_serial

ap = argparse.ArgumentParser()
ap.add_argument("--reg", default="235133"); ap.add_argument("--start", type=int)
ap.add_argument("--out", default="input.csv")
a = ap.parse_args()
n = a.start or (int(a.reg[-1]) + 1) * 200000
while True:
    generate(a.out, a.reg, n)
    d = load_input(a.out)
    t = min(process_serial(d)[4]["total"] for _ in range(1))
    print(f"N={n}  serial processing time = {t:.3f} s", flush=True)
    del d
    if t >= 2.0:
        print("FINAL N =", n); break
    n += 1_000_000
