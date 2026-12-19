"""Parallel version (processes): python parallel.py input.csv outdir -p 4 [--mem] [--phases]

Phase 1 (parallel over record chunks): grade records, per-student partial
        sums (whole numbers), per-worker grade counters (no locks).
Phase 2 (parallel over student id ranges): add the partial sums of all
        workers, compute GPA, group students by class.
Phase 3 (parallel over classes): sort + rank each class.
A phase can only start when the one before it has finished (dependencies).
Data reaches the workers by fork (read-only, copy-on-write); results go back
through shared memory (RawArray) or small returned lists.
"""
import sys, time, argparse, multiprocessing as mp
from array import array
from common import *

G = {}   # globals set before the pool is created; the forked workers inherit them


def _mv(raw, fmt):
    """View a shared RawArray as a typed memoryview ('i' = 4-byte ints, 'B' = bytes)."""
    return memoryview(raw).cast("B").cast(fmt)


def phase1(k):
    """Worker k: process record chunk k. Returns its grade counters."""
    d, p, S = G["d"], G["p"], G["S"]
    n = len(d["sid"])
    lo, hi = k * n // p, (k + 1) * n // p            # this worker's records: lo..hi-1
    num = array("i", bytes(4 * (S + 1)))             # partial sums of THIS worker only
    den = array("i", bytes(4 * (S + 1)))
    scls = bytearray(S + 1)
    dist = [0] * ((NCOURSES + 1) * 9)                # this worker's own grade counters (no lock needed)
    gp, gi = MARK_GP, MARK_GIDX
    # slices of the arrays: each worker copies only its own 1/p of the data
    mvs = [d[x][lo:hi] for x in ("sid", "cls", "course", "cr", "marks")]
    for s, cl, co, c, m in zip(*mvs):
        num[s] += gp[m] * c                          # partial grade points x credits for student s
        den[s] += c                                  # partial credits for student s
        scls[s] = cl
        dist[co * 9 + gi[m]] += 1
    # copy the partial sums into row k of the shared arrays (other workers use other rows)
    base = k * (S + 1)
    _mv(G["NUM"], "i")[base:base + S + 1] = memoryview(num)
    _mv(G["DEN"], "i")[base:base + S + 1] = memoryview(den)
    _mv(G["CLS"], "B")[base:base + S + 1] = memoryview(scls)
    return dist


def phase2(k):
    """Worker k: students lo..hi-1. Add the p partial sums, make GPAs, group by class."""
    p, S = G["p"], G["S"]
    lo, hi = 1 + k * S // p, 1 + (k + 1) * S // p     # student ids lo..hi-1
    nm, dn, cm = _mv(G["NUM"], "i"), _mv(G["DEN"], "i"), _mv(G["CLS"], "B")
    gpa_part = array("i")
    cls_sids = {c: [] for c in range(1, NCLASSES + 1)}   # student ids per class
    cls_gpas = {c: [] for c in range(1, NCLASSES + 1)}   # their GPAs (same order)
    BLOCK = 20000                    # small blocks keep memory low
    for b0 in range(lo, hi, BLOCK):
        b1 = min(b0 + BLOCK, hi)
        # row w of the shared arrays holds the partial sums of worker w
        rn = [nm[w * (S + 1) + b0: w * (S + 1) + b1].tolist() for w in range(p)]
        rd = [dn[w * (S + 1) + b0: w * (S + 1) + b1].tolist() for w in range(p)]
        rc = [cm[w * (S + 1) + b0: w * (S + 1) + b1].tolist() for w in range(p)]
        if p == 1:
            tn, td, tc = rn[0], rd[0], rc[0]
        else:
            tn = list(map(sum, zip(*rn)))    # total grade points x credits per student
            td = list(map(sum, zip(*rd)))    # total credits per student
            tc = list(map(max, zip(*rc)))    # class id (only workers that saw the student wrote it, others left 0)
        g = [(2 * n + d) // (2 * d) for n, d in zip(tn, td)]   # GPA x100, round half up, whole numbers
        gpa_part.extend(g)
        for s, c, x in zip(range(b0, b1), tc, g):
            cls_sids[c].append(s)
            cls_gpas[c].append(x)
    _mv(G["GPA"], "i")[lo:hi] = memoryview(gpa_part)      # GPAs go to shared memory for the output files
    return cls_sids, cls_gpas


def phase3(item):
    """Worker: sort one class by GPA (high first) then student id, and give ranks."""
    c, sids, gpas = item
    keys = [((400 - g) << 24) | s for s, g in zip(sids, gpas)]   # same key as rank_class() in common.py
    keys.sort()
    out_s, out_r = array("i"), array("i")
    prev, r, pos = -1, 0, 0
    for k in keys:
        pos += 1
        g = k >> 24
        if g != prev:                # new GPA value: rank = position (ties share, next skipped)
            r = pos
            prev = g
        out_s.append(k & 0xFFFFFF)
        out_r.append(r)
    return c, out_s, out_r


def process_parallel(d, p, ph=None):
    """Run the 3 phases with p worker processes. ph: optional dict that receives the time of each part."""
    S = len(d["sid"]) // 5
    t0 = time.perf_counter()                 # timer starts: creating processes is part of the time
    G.update(d=d, p=p, S=S)
    ctx = mp.get_context("fork")             # fork: workers share the read-only input data
    G["NUM"] = ctx.RawArray("i", p * (S + 1))    # shared memory: one row of partial sums per worker
    G["DEN"] = ctx.RawArray("i", p * (S + 1))
    G["CLS"] = ctx.RawArray("B", p * (S + 1))
    G["GPA"] = ctx.RawArray("i", S + 1)          # final GPAs
    pool = ctx.Pool(p)
    ta = time.perf_counter()
    try:
        dists = pool.map(phase1, range(p), chunksize=1)      # Phase 1; map returns when ALL workers are done
        dist = [sum(x) for x in zip(*dists)]                 # add the p counter lists (360 numbers each)
        tb = time.perf_counter()
        parts = pool.map(phase2, range(p), chunksize=1)      # Phase 2 (needs all of Phase 1)
        by_s = {c: [] for c in range(1, NCLASSES + 1)}
        by_g = {c: [] for c in range(1, NCLASSES + 1)}
        for ps, pg in parts:                                 # join the per-class lists of all workers
            for c in range(1, NCLASSES + 1):
                by_s[c].extend(ps[c]); by_g[c].extend(pg[c])
        tc = time.perf_counter()
        res = pool.map(phase3, [(c, by_s[c], by_g[c]) for c in by_s if by_s[c]], chunksize=1)  # Phase 3 (needs all GPAs)
        ranked = {c: (s, r) for c, s, r in res}
        t = time.perf_counter() - t0         # timer stops: all results calculated, files not yet written
        if ph is not None:
            ph.update(setup=ta - t0, phase1=tb - ta, phase2=tc - tb, phase3=t0 + t - tc, total=t)
    finally:
        pool.terminate(); pool.join()
    gpa = _mv(G["GPA"], "i")
    return S, gpa, ranked, dist, t


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("input"); ap.add_argument("outdir")
    ap.add_argument("-p", type=int, default=4)
    ap.add_argument("--mem", action="store_true", help="report peak memory (psutil)")
    ap.add_argument("--nowrite", action="store_true", help="do not write output files (used by bench_fresh.py)")
    ap.add_argument("--phases", action="store_true", help="print time of setup, phase 1, 2, 3")
    a = ap.parse_args()
    mon = None
    if a.mem:
        import threading, psutil
        peak = {"rss": 0, "pss": 0}; stop = threading.Event()
        def watch():
            # every 50 ms add up the memory of this process and all its children
            me = psutil.Process()
            while not stop.is_set():
                procs = [me] + me.children(recursive=True)
                rss = pss = 0
                for q in procs:
                    try:
                        mi = q.memory_full_info(); rss += mi.rss; pss += getattr(mi, "pss", mi.rss)
                    except psutil.Error:
                        pass
                peak["rss"] = max(peak["rss"], rss); peak["pss"] = max(peak["pss"], pss)
                time.sleep(0.05)
        mon = threading.Thread(target=watch, daemon=True); mon.start()
    d = load_input(a.input)
    ph = {} if a.phases else None
    S, gpa, ranked, dist, t = process_parallel(d, a.p, ph)
    print(f"N={len(d['sid'])} workers={a.p} processing time: {t:.3f} s")
    if ph:
        print("phases (s): " + ", ".join(f"{k}={v:.3f}" for k, v in ph.items()))
    if not a.nowrite:
        write_outputs(a.outdir, S, gpa, ranked, dist)
    if mon:
        stop.set(); mon.join()
        print(f"peak memory: sum of RSS of all processes = {peak['rss']/2**20:.0f} MB, "
              f"sum of PSS (shared pages counted once) = {peak['pss']/2**20:.0f} MB")
