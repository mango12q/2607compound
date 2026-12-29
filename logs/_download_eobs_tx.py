"""Resumable parallel range download of E-OBS 0.25deg tx (v34.0e).
Only writes data/E-OBS/tx_ens_mean_0.25deg_reg_v34.0e.nc and temporary .part files.
"""
import os, sys, time, requests
from concurrent.futures import ThreadPoolExecutor, as_completed

URL = "https://knmi-ecad-assets-prd.s3.amazonaws.com/ensembles/data/Grid_0.25deg_reg_ensemble/tx_ens_mean_0.25deg_reg_v34.0e.nc"
OUT = r"D:\2607compound\data\E-OBS\tx_ens_mean_0.25deg_reg_v34.0e.nc"
N = 8

def total_size():
    r = requests.head(URL, timeout=30)
    r.raise_for_status()
    return int(r.headers["content-length"])

def fetch_part(i, start, end, total):
    part = OUT + f".part{i}"
    expected = end - start + 1
    if os.path.exists(part) and os.path.getsize(part) == expected:
        return i, expected
    for attempt in range(30):
        try:
            have = os.path.getsize(part) if os.path.exists(part) else 0
            if have > expected:
                os.remove(part); have = 0
            if have == expected:
                return i, expected
            hdr = {"Range": f"bytes={start + have}-{end}"}
            with requests.get(URL, headers=hdr, stream=True, timeout=(30, 120)) as r:
                if r.status_code != 206:
                    raise RuntimeError(f"HTTP {r.status_code}")
                with open(part, "ab") as fh:
                    for chunk in r.iter_content(1024 * 512):
                        if chunk:
                            fh.write(chunk)
            if os.path.getsize(part) == expected:
                return i, expected
            print(f"part {i} short {os.path.getsize(part)}/{expected}; retry", flush=True)
        except Exception as e:
            print(f"part {i} attempt {attempt+1} error: {type(e).__name__}: {e}", flush=True)
            time.sleep(min(30, 2 * (attempt + 1)))
    raise RuntimeError(f"part {i} failed")

def main():
    total = total_size()
    print("total bytes", total, flush=True)
    size = (total + N - 1) // N
    jobs = []
    for i in range(N):
        start = i * size
        end = min(total - 1, (i + 1) * size - 1)
        jobs.append((i, start, end))
    with ThreadPoolExecutor(max_workers=N) as ex:
        futs = [ex.submit(fetch_part, i, s, e, total) for i, s, e in jobs]
        for fut in as_completed(futs):
            print("done", fut.result(), flush=True)
    with open(OUT + ".download", "wb") as out:
        for i, s, e in jobs:
            with open(OUT + f".part{i}", "rb") as fh:
                while True:
                    b = fh.read(8 * 1024 * 1024)
                    if not b:
                        break
                    out.write(b)
    if os.path.getsize(OUT + ".download") != total:
        raise SystemExit("size mismatch")
    os.replace(OUT + ".download", OUT)
    print("saved", OUT, os.path.getsize(OUT), flush=True)
    for i, s, e in jobs:
        try:
            os.remove(OUT + f".part{i}")
        except OSError:
            pass

if __name__ == "__main__":
    main()
