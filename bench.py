"""Benchmark: python bench.py input.csv   (writes results.json, speedup.png, efficiency.png)
Loads input once, times ONLY the processing phase, 5 runs per configuration, median."""
import sys, json, statistics, subprocess, os, shutil
from common import *
from serial import process_serial
from parallel import process_parallel

RUNS, WORKERS = 5, [1, 2, 4, 8]
d = load_input(sys.argv[1])
N = len(d["sid"])
res = {"N": N, "serial_runs": [], "par_runs": {}, "par_phases": {}, "diff": {}}

S, gpa, ranked, dist, t = process_serial(d)
write_outputs("out_serial", S, gpa, ranked, dist)
res["serial_runs"] = [t["total"]] + [process_serial(d)[4]["total"] for _ in range(RUNS - 1)]
res["serial_phases"] = t
for p in WORKERS:
    runs, phs = [], []
    for i in range(RUNS):
        ph = {}
        S, g, r, ds, tp = process_parallel(d, p, ph)
        runs.append(tp); phs.append(ph)
        if i == 0:
            write_outputs(f"out_p{p}", S, g, r, ds)
    res["par_runs"][p] = runs
    res["par_phases"][p] = {k: statistics.median(x[k] for x in phs) for k in phs[0]}   # median time of each part
    # verify with diff: no output means identical
    out = subprocess.run(["diff", "-r", "out_serial", f"out_p{p}"], capture_output=True, text=True)
    res["diff"][p] = "identical (diff printed nothing)" if out.returncode == 0 and not out.stdout else "DIFFERENT"
ts = statistics.median(res["serial_runs"])
res["serial_median"] = ts
res["table"] = {}
for p in WORKERS:
    tp = statistics.median(res["par_runs"][p])
    sp = ts / tp
    ef = sp / p
    karp = ((1 / sp) - (1 / p)) / (1 - 1 / p) if p > 1 else None   # Karp-Flatt serial fraction
    res["table"][p] = {"median_s": tp, "speedup": sp, "efficiency": ef, "karp_flatt": karp}
json.dump(res, open("results.json", "w"), indent=1)

import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
ps = WORKERS
sp = [res["table"][p]["speedup"] for p in ps]; ef = [res["table"][p]["efficiency"] for p in ps]
plt.figure(figsize=(5, 3.5)); plt.plot(ps, sp, "o-", label="measured"); plt.plot(ps, ps, "--", label="ideal")
plt.xlabel("workers (p)"); plt.ylabel("speedup S(p)"); plt.xticks(ps); plt.legend(); plt.grid(alpha=.3)
plt.title(f"Speedup (N={N:,})"); plt.tight_layout(); plt.savefig("speedup.png", dpi=150)
plt.figure(figsize=(5, 3.5)); plt.plot(ps, ef, "o-"); plt.axhline(1, ls="--", c="gray")
plt.xlabel("workers (p)"); plt.ylabel("efficiency E(p)"); plt.xticks(ps); plt.grid(alpha=.3)
plt.title("Efficiency"); plt.tight_layout(); plt.savefig("efficiency.png", dpi=150)
print(json.dumps(res["table"], indent=1))
print("all 5 runs (s): serial", [round(x, 3) for x in res["serial_runs"]])
for p in WORKERS:
    print(f"  p={p}", [round(x, 3) for x in res["par_runs"][p]])
print("median time of each part (s):")
for p in WORKERS:
    print(f"  p={p}", {k: round(v, 3) for k, v in res["par_phases"][p].items()})
ov = res["table"][1]["median_s"] - ts
print(f"overhead = T(1) - serial = {ov:.3f} s; model T(p) = serial/p + overhead:",
      {p: round(ts / p + ov, 3) for p in WORKERS})
print(res["diff"]); print("serial median", ts, res["serial_phases"])
