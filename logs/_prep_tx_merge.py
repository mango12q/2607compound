"""Prepare an E-OBS daily-maximum (tx) file on the exact tg grid/time for sensitivity testing.
Reads data/E-OBS/tx_ens_mean_0.25deg_reg_v34.0e.nc, writes
results/intermediate/_sensitivity/EOBS_tx_1983_2023.nc with variable T2m.
The production tg file is never modified.
"""
import os, time
import numpy as np
import xarray as xr

SRC = r"D:\2607compound\data\E-OBS\tx_ens_mean_0.25deg_reg_v34.0e.nc"
TG = r"D:\2607compound\data\E-OBS\EOBS_tg_1983_2023.nc"
OUTDIR = r"D:\2607compound\results\intermediate\_sensitivity"
OUT = os.path.join(OUTDIR, "EOBS_tx_1983_2023.nc")

def main():
    os.makedirs(OUTDIR, exist_ok=True)
    t0 = time.time()
    src = xr.open_dataset(SRC)
    print("SOURCE", src, flush=True)
    vname = "tx" if "tx" in src.data_vars else list(src.data_vars)[0]
    da = src[vname]
    # Make sure the time axis is decoded to datetime
    if not np.issubdtype(da.time.dtype, np.datetime64):
        da = xr.decode_cf(da.to_dataset(name=vname))[vname]
    da = da.sel(time=slice("1983-01-01", "2023-12-31")).load()
    da = da.rename({"latitude": "lat", "longitude": "lon"})
    print("selected", da.shape, da.time.values[0], da.time.values[-1], vname, flush=True)
    tg = xr.open_dataset(TG, decode_times=False)
    # grid identity check
    print("lat maxdiff", float(np.nanmax(np.abs(da.lat.values - tg.lat.values))),
          "lon maxdiff", float(np.nanmax(np.abs(da.lon.values - tg.lon.values))), flush=True)
    assert da.sizes["lat"] == tg.sizes["lat"] and da.sizes["lon"] == tg.sizes["lon"]
    assert np.allclose(da.lat.values, tg.lat.values, atol=1e-6)
    assert np.allclose(da.lon.values, tg.lon.values, atol=1e-6)
    out = da.rename("T2m").to_dataset()
    out["T2m"].attrs.update({
        "long_name": "daily maximum temperature at 2m (E-OBS tx ensemble mean)",
        "units": "degC",
        "sensitivity_note": "E-OBS tx v34.0e, subset 1983-2023, used only for tg-vs-tx sensitivity",
    })
    out.attrs["source_file"] = os.path.basename(SRC)
    out.attrs["eobs_variable"] = vname
    enc = {"T2m": {"dtype": "int16", "scale_factor": np.float32(0.01),
                   "add_offset": np.float32(0.0), "_FillValue": np.int16(-9999),
                   "zlib": True, "complevel": 1, "shuffle": True,
                   "chunksizes": (365, 34, 78)}}
    tmp = OUT + ".tmp"
    if os.path.exists(tmp):
        os.remove(tmp)
    out.to_netcdf(tmp, encoding=enc)
    os.replace(tmp, OUT)
    print("saved", OUT, os.path.getsize(OUT), "elapsed", round(time.time() - t0, 1), flush=True)
    chk = xr.open_dataset(OUT)
    print(chk, flush=True)
    print("finite", int(np.isfinite(chk["T2m"].isel(time=0).values).sum()), flush=True)
    chk.close(); src.close(); tg.close()

if __name__ == "__main__":
    main()
