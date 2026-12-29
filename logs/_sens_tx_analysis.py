"""tg vs tx sensitivity: rebuild Phase 2/3 annual fields from tx THW events and
re-plot Fig.1 (a-m) and Fig.2 (a-d) into results/figures/sensitivity_tx/.
Production intermediate products are never overwritten.
Usage: python -X utf8 logs/_sens_tx_analysis.py <tx_thw_events.csv>
"""
import os, sys, json, time,gc
import numpy as np
import pandas as pd
import xarray as xr

ROOT = r"D:\2607compound"
sys.path.insert(0, os.path.join(ROOT, "python"))
from config import INTERMEDIATE_DIR, TABLES_DIR, EOBS_MERGED_FILE
import compound_events, calc_chr
import fig_jkl_mhw_envelope as fe

SENS = os.path.join(INTERMEDIATE_DIR, "_sensitivity")
SENS_FIG = os.path.join(ROOT, "results", "figures", "sensitivity_tx")
os.makedirs(SENS, exist_ok=True); os.makedirs(SENS_FIG, exist_ok=True)

def main(thw_path):
    t0 = time.time()
    pairs = pd.read_csv(os.path.join(INTERMEDIATE_DIR, "coastal_pairs.csv"))
    mhw = pd.read_csv(os.path.join(INTERMEDIATE_DIR, "mhw_events_R_global.csv"))
    thw = pd.read_csv(thw_path)
    eobs = xr.open_dataset(EOBS_MERGED_FILE)
    time_coord = eobs["T2m"].time
    lat_coord = eobs["T2m"].lat
    lon_coord = eobs["T2m"].lon
    print(f"loaded mhw={len(mhw):,} thw={len(thw):,} pairs={len(pairs)} elapsed={time.time()-t0:.1f}s", flush=True)

    comp_df = compound_events.identify_compound_events(mhw, thw, pairs, time_coord)
    print("compound segments", len(comp_df), "elapsed", round(time.time()-t0,1), flush=True)
    comp_daily = compound_events.compound_events_to_daily(comp_df, time_coord, lat_coord, lon_coord)
    ann_comp = calc_chr.calc_annual_days(comp_daily)
    ann_comp.to_netcdf(os.path.join(SENS, "annual_compound_days.nc"))
    print("annual compound saved", round(time.time()-t0,1), flush=True)
    del comp_daily, comp_df; gc.collect()

    std_daily = compound_events.calc_standalone_days(thw, mhw, pairs, time_coord, lat_coord, lon_coord)
    ann_std = calc_chr.calc_annual_days(std_daily)
    ann_std.to_netcdf(os.path.join(SENS, "annual_standalone_days.nc"))
    print("annual standalone saved", round(time.time()-t0,1), flush=True)

    # all THW day field = compound OR standalone
    # ann_comp > 0 and ann_std > 0 are disjoint at daily level -> annual sum
    ann_thw = (ann_comp + ann_std).astype(np.int16)
    ann_thw.name = "compound_mhw_thw"
    ann_thw.attrs["units"] = "days/year"
    ann_thw.to_netcdf(os.path.join(SENS, "annual_thw_days.nc"))
    print("annual thw saved", round(time.time()-t0,1), flush=True)
    del std_daily; gc.collect()

    # Yearly region means for Fig1 j-l candidates (THW days, compound co-exceed days)
    regions = {"j": (30,47,5,42), "k": (53,66,10,30), "l": (30,72,-15,45)}
    cand = {}
    for key,(la0,la1,lo0,lo1) in regions.items():
        row = {}
        for tag, da in [("thw", ann_thw), ("compound", ann_comp), ("standalone", ann_std)]:
            sub = da.sel(lat=slice(la0,la1), lon=slice(lo0,lo1))
            w = np.cos(np.deg2rad(sub.lat))
            valid = sub.max("time") > 0
            ts = sub.where(valid).weighted(w).mean(("lat","lon")).values
            row[tag] = [round(float(v),2) for v in ts]
        cand[key] = row
    with open(os.path.join(SENS, "regional_days_candidates_tx.json"), "w", encoding="utf-8") as fh:
        json.dump(cand, fh, indent=2, ensure_ascii=False)

    # Fig1 j-l main definition: MHW envelope days, with tx THW events
    thw_g = {k: g[["event_start","event_end"]].values.tolist() for k,g in thw.groupby(["lat","lon"])}
    mhw_g = {k: g[["event_start","event_end"]].values.tolist() for k,g in mhw.groupby(["lat","lon"])}
    years = np.arange(1983, 2024)
    out = {}
    paper = json.load(open(os.path.join(ROOT, "logs", "_paper_fig1jkl_redigitized.json")))
    for (lbl,name,(la0,la1),(lo0,lo1)) in fe.REGIONS:
        ts, n = fe.regional_envelope_series(thw_g, mhw_g, pairs, la0,la1,lo0,lo1)
        out[f"fig1{lbl}_{name.split()[0].lower()}"] = {"years":[int(y) for y in years],
            "values":[round(float(v),2) for v in ts], "n_pairs":n}
        p = np.array([paper[lbl][str(y)] for y in range(1983,2024)])
        print(f"ENVELOPE {lbl} n={n} RMSE={np.sqrt(np.mean((ts-p)**2)):.2f} MAE={np.mean(np.abs(ts-p)):.2f} corr={np.corrcoef(ts,p)[0,1]:.3f}", flush=True)
        for y in (2003,2018,2019,2020,2021,2022,2023):
            print(f"  {y}: ours={ts[y-1983]:.1f} paper={paper[lbl][str(y)]:.1f}", flush=True)
    env_json = os.path.join(SENS, "fig_jkl_envelope_tx.json")
    with open(env_json, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)

    # CHR summary
    c_sel = ann_comp.sel(lat=slice(30,72), lon=slice(-15,45))
    s_sel = ann_std.sel(lat=slice(30,72), lon=slice(-15,45))
    w = np.cos(np.deg2rad(c_sel.lat))
    chr_ts = ((c_sel * w).sum(("lat","lon")) / (s_sel * w).sum(("lat","lon")))
    print("TX CHR Europe yearly:", flush=True)
    for y,v in zip(chr_ts.time.values, chr_ts.values):
        print(f"  {int(y)} {float(v):.4f}", flush=True)

    # Re-plot sensitivity figures with patched data directories only (do not touch production)
    import matplotlib
    matplotlib.use("Agg")
    import fig1_compound_spatial as f1
    import fig2_chr as f2
    f1.INTERMEDIATE_DIR = SENS
    p1 = f1.plot_figure1(SENS_FIG, env_path=env_json)
    print("saved", p1, flush=True)
    f2.INTERMEDIATE_DIR = SENS
    p2 = f2.plot_figure2(SENS_FIG)
    print("saved", p2, flush=True)
    print("DONE elapsed", round(time.time()-t0,1), flush=True)
    eobs.close()

if __name__ == "__main__":
    main(sys.argv[1])
