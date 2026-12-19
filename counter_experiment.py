"""Shows why per-worker counters beat shared locked counters (4 processes, 100k increments each)."""
import multiprocessing as mp, time
ctx = mp.get_context("fork")
SH = {}
M = 100_000
def locked(_):
    arr, lock = SH["arr"], SH["lock"]
    for i in range(M):
        with lock:
            arr[i % 360] += 1
def local(_):
    c = [0] * 360
    for i in range(M):
        c[i % 360] += 1
    return c
if __name__ == "__main__":
    arr = SH["arr"] = ctx.RawArray("i", 360); lock = SH["lock"] = ctx.Lock()
    t = time.perf_counter()
    with ctx.Pool(4) as p: p.map(locked, range(4))
    t_lock = time.perf_counter() - t
    t = time.perf_counter()
    with ctx.Pool(4) as p: parts = p.map(local, range(4))
    tot = [sum(x) for x in zip(*parts)]
    t_local = time.perf_counter() - t
    print(f"shared counters + lock: {t_lock:.3f} s | separate counters + merge: {t_local:.3f} s | ratio {t_lock/t_local:.1f}x")
    assert list(arr) == tot
