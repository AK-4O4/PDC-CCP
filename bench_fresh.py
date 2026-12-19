"""Fair benchmark with a NEW program start for every run: python3 bench_fresh.py input.csv [runs]

Every measurement is a separate process (python3 serial.py / parallel.py ...), so one run cannot
influence the next (memory left over, heap size, forks from a bigger parent).
The 5 runs of all configurations are interleaved (serial, 1, 2, 4, 8, 16 workers, then again), so
a slow moment of the laptop hits every configuration in the same way.
Timing = processing phase only (same timer as in serial.py / parallel.py). Median of the runs.
16 workers = more workers than the 8 physical cores (oversubscription test).
Writes results_fresh.json, speedup_fresh.png, efficiency_fresh.png."""
import sys, re, json, statistics, subprocess, time

inp = sys.argv[1]
RUNS = int(sys.argv[2]) if len(sys.argv) > 2 else 5
WORKERS = [1, 2, 4, 8, 16]
configs = [("serial", None)] + [("par", p) for p in WORKERS]
times = {c: [] for c in configs}
phases = {c: [] for c in configs}


def one_run(kind, p):
    cmd = ["python3", "serial.py" if kind == "serial" else "parallel.py", inp, "out_fresh", "--nowrite"]
    if p:
        cmd += ["-p", str(p), "--phases"]
    out = subprocess.run(cmd, capture_output=True, text=True, check=True).stdout
    t = float(re.search(r"processing time:\s*([0-9.]+) s", out).group(1))
    ph = None
    m = re.search(r"phases \(s\): (.*)", out)
    if m:
        ph = {kv.split("=")[0]: float(kv.split("=")[1]) for kv in m.group(1).split(", ")}
    return t, ph


for r in range(RUNS):
    for c in configs:
        t, ph = one_run(*c)
        times[c].append(t); phases[c].append(ph)
        print(f"run {r + 1}/{RUNS}  {c[0]} {c[1] or ''}: {t:.3f} s", flush=True)

ts = statistics.median(times[("serial", None)])
res = {"serial_runs": times[("serial", None)], "serial_median": ts, "table": {}, "runs": {}, "phases": {}}
for p in WORKERS:
    runs = times[("par", p)]
    tp = statistics.median(runs)
    sp = ts / tp
    res["runs"][p] = runs
    res["table"][p] = {"median_s": tp, "speedup": sp, "efficiency": sp / p,
                       "karp_flatt": (((1 / sp) - (1 / p)) / (1 - 1 / p)) if p > 1 else None}
    res["phases"][p] = {k: statistics.median(x[k] for x in phases[("par", p)]) for k in phases[("par", p)][0]}
json.dump(res, open("results_fresh.json", "w"), indent=1)

print("\nserial runs:", [round(x, 3) for x in res["serial_runs"]], " median", round(ts, 3))
print("workers | median s | speedup | efficiency | serial fraction f | all runs")
for p in WORKERS:
    e = res["table"][p]
    f = "-" if e["karp_flatt"] is None else f"{e['karp_flatt']:.2f}"
    print(f"{p:>7} | {e['median_s']:.3f} | {e['speedup']:.2f} | {e['efficiency']:.2f} | {f} | {[round(x, 3) for x in res['runs'][p]]}")
print("median time of each part (s):")
for p in WORKERS:
    print(f"  p={p}", {k: round(v, 3) for k, v in res["phases"][p].items()})

import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
sp = [res["table"][p]["speedup"] for p in WORKERS]; ef = [res["table"][p]["efficiency"] for p in WORKERS]
plt.figure(figsize=(5, 3.5)); plt.plot(WORKERS, sp, "o-", label="measured"); plt.plot(WORKERS, WORKERS, "--", label="ideal")
plt.axvline(8, color="gray", ls=":", label="8 physical cores"); plt.xlabel("workers (p)"); plt.ylabel("speedup S(p)")
plt.xticks(WORKERS); plt.legend(); plt.grid(alpha=.3); plt.title("Speedup (new process for every run)"); plt.tight_layout(); plt.savefig("speedup_fresh.png", dpi=150)
plt.figure(figsize=(5, 3.5)); plt.plot(WORKERS, ef, "o-"); plt.axhline(1, ls="--", c="gray"); plt.axvline(8, color="gray", ls=":")
plt.xlabel("workers (p)"); plt.ylabel("efficiency E(p)"); plt.xticks(WORKERS); plt.grid(alpha=.3); plt.title("Efficiency"); plt.tight_layout(); plt.savefig("efficiency_fresh.png", dpi=150)
