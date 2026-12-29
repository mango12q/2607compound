# -*- coding: utf-8 -*-
"""Read the red CHR curve from the paper Figure 2 (panel c) and compare it
with the reproduced annual CHR time series.

The paper's composite figure (pdf_extract/fig2_gen.png) has a clean dark-red
line inside a pale-red band.  Axis ticks were located from the pixels:
    x = 1885 + 17 * (year - 1983)          # frame 1885..2564 maps 1983..2023
    CHR = (708.5 - y) / 169.84             # ticks 0.0 .. 3.2 every 0.8
This is a diagnostic only; it does not modify any production product.
"""
import json
import os

import numpy as np
import xarray as xr
from PIL import Image

BASE = r"D:\2607compound"
GEN = os.path.join(BASE, "pdf_extract", "fig2_gen.png")
OUT_JSON = os.path.join(BASE, "logs", "_paper_fig2c_redigitized.json")


def extract_paper_curve(years):
    im = np.array(Image.open(GEN).convert("RGB")).astype(int)
    r, g, b = im[:, :, 0], im[:, :, 1], im[:, :, 2]
    # Dark red line only: pale-red shading has R-G~83 and is rejected.
    mask = (r - g > 120) & (g - b < 60) & (r > 150) & (g < 120)
    out = {}
    for year in years:
        x = 1885 + (int(year) - 1983) * 17
        strip = mask[105:735, max(1885, x - 2):min(2564, x + 3)]
        ys, _ = np.nonzero(strip)
        if len(ys) == 0:
            raise RuntimeError(f"no red line pixels for {year}")
        out[int(year)] = round((708.5 - (float(np.median(ys)) + 105)) / 169.84, 3)
    return out


def reproduced_curve():
    base = os.path.join(BASE, "results", "intermediate")
    comp = xr.open_dataset(os.path.join(base, "annual_compound_days.nc"))["compound_mhw_thw"]
    std = xr.open_dataset(os.path.join(base, "annual_standalone_days.nc"))["standalone_thw"]
    comp = comp.sel(lat=slice(30, 72), lon=slice(-15, 45))
    std = std.sel(lat=slice(30, 72), lon=slice(-15, 45))
    w = np.cos(np.deg2rad(comp.lat))
    chr_ts = ((comp * w).sum(("lat", "lon")) / (std * w).sum(("lat", "lon"))).values
    return comp.time.values.astype(int), chr_ts.astype(float)


def main():
    years, ours = reproduced_curve()
    paper = extract_paper_curve(years)
    json.dump(paper, open(OUT_JSON, "w", encoding="utf-8"), indent=1)
    p = np.array([paper[int(y)] for y in years])
    q = np.asarray(ours)
    print("overall: RMSE=%.3f MAE=%.3f r=%.3f" % (
        np.sqrt(np.mean((q - p) ** 2)), np.mean(np.abs(q - p)), np.corrcoef(q, p)[0, 1]))
    for lo, hi in [(1983, 1999), (2003, 2023)]:
        m = (years >= lo) & (years <= hi)
        print("%d-%d: ours mean=%.3f paper mean=%.3f RMSE=%.3f r=%.3f" % (
            lo, hi, q[m].mean(), p[m].mean(), np.sqrt(np.mean((q[m] - p[m]) ** 2)),
            np.corrcoef(q[m], p[m])[0, 1]))
    for y, qq, pp in zip(years, q, p):
        print("%d ours=%.3f paper=%.3f diff=%+.3f" % (y, qq, pp, qq - pp))


if __name__ == "__main__":
    main()
