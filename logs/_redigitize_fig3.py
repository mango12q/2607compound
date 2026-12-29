"""Re-digitize central dark-blue lines from paper Fig. 3 using exact plot-box boundaries.
Separates dark blue central line from light blue uncertainty band. Fits PR log axis via FAR/PR identity.
"""
import json, numpy as np
from PIL import Image
ROOT = r'D:\2607compound'
im = np.array(Image.open(ROOT + r'\pdf_extract\fig3_p05.png').convert('RGB')).astype(int)
# plot interior borders (inclusive pixel centers of axes)
BOX = {'a': (96.5, 497.5, 27.0, 347.5), 'b': (857.5, 1257.5, 27.0, 347.5),
       'c': (96.5, 497.5, 475.5, 796.0), 'd': (857.5, 1257.5, 475.5, 796.0)}

def line_ys(panel, x):
    xl, xr, yt, yb = BOX[panel]
    xs = sorted(set(int(round(x + d)) for d in (-1, 0, 1) if xl < x + d < xr))
    pts = []
    for xx in xs:
        col = im[int(yt)+1:int(yb), xx]
        sel = (col[:, 0] < 90) & (col[:, 1] < 90) & (col[:, 2] > 150)
        pts.extend((np.where(sel)[0] + int(yt) + 1).tolist())
    if not pts:
        return None
    pts = np.array(pts)
    # line is contiguous except when steep; midpoint of min/max represents central trajectory
    return float(np.median(pts)), float(pts.min()), float(pts.max()), len(pts)

# x mappings: a/b xlim (-5,105) (auto margins on data 0..100); c/d xlim (0,100)
def xpos(panel, t):
    xl, xr, yt, yb = BOX[panel]
    if panel in 'ab':
        tmin, tmax = -5.0, 105.0
    else:
        tmin, tmax = 0.0, 100.0
    return xl + (t - tmin) / (tmax - tmin) * (xr - xl)

raw = {p: {} for p in 'abcd'}
for p in 'abcd':
    for t in range(0, 101):
        r = line_ys(p, xpos(p, t))
        if r is not None:
            raw[p][t] = r

# a/c FAR: ylim (-0.05, 1.05) (default margin on [0,1])
def far(panel, y):
    xl, xr, yt, yb = BOX[panel]
    y1 = yt + (0.05 / 1.1) * (yb - yt)
    y0 = y1 + (1.0 / 1.1) * (yb - yt)
    return (y0 - y) / (y0 - y1)

out = {}
for p in 'ac':
    out[p] = {t: {'far': float(far(p, raw[p][t][0])), 'ymin': raw[p][t][1], 'ymax': raw[p][t][2], 'n': raw[p][t][3]} for t in raw[p]}
# PR log calibration: fit y = alpha + beta*log10(1/(1-FAR_paired)) across thresholds where FAR in (0.02,0.98)
# use panels b paired with a, d with c.
for pp, fp in [('b', 'a'), ('d', 'c')]:
    xs, ys = [], []
    for t in range(5, 101):
        if t in raw[pp] and t in out[fp]:
            f = out[fp][t]['far']
            if 0.03 < f < 0.985:
                y = raw[pp][t][0]
                xs.append(np.log10(1.0 / (1.0 - f)))
                ys.append(y)
    if len(xs) > 5:
        beta, alpha = np.polyfit(xs, ys, 1)
        # robust refit clip residuals
        pred = alpha + beta * np.array(xs)
        resid = np.array(ys) - pred
        keep = np.abs(resid) < max(4, 2*np.std(resid))
        beta, alpha = np.polyfit(np.array(xs)[keep], np.array(ys)[keep], 1)
    else:
        alpha, beta = 335.0, -108.0
    print(f'calib {pp}: y = {alpha:.2f} + ({beta:.2f}) * log10(1/(1-FAR)); nfit={len(xs)} resid std={np.std(np.array(ys)-(alpha+beta*np.array(xs))):.2f} px')
    out[pp] = {t: {'pr': float(10 ** ((raw[pp][t][0] - alpha) / beta)), 'y': raw[pp][t][0], 'n': raw[pp][t][3]} for t in raw[pp]}
# save compact per-threshold table
tbl = {}
for t in range(101):
    row = {}
    if t in out['a']: row['aFAR'] = round(out['a'][t]['far'], 4)
    if t in out['b']: row['bPR'] = round(out['b'][t]['pr'], 3)
    if t in out['c']: row['cFAR'] = round(out['c'][t]['far'], 4)
    if t in out['d']: row['dPR'] = round(out['d'][t]['pr'], 3)
    tbl[t] = row
json.dump({'raw': raw, 'table': tbl}, open(ROOT + r'\logs\_paper_fig3_redigitized.json', 'w'), ensure_ascii=False, indent=1)
for t in [0,1,2,3,5,10,15,20,25,30,35,40,45,50,55,60,62,65,68,70,72,75,78,80,82,85,88,90,92,95,98,100]:
    print(t, tbl[t])
