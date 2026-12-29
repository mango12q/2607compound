# results/figures 目录说明

2026-11-17 整理（第二十九批）：根目录只保留**当前口径的交付图**，其余按性质归入子目录。

## 根目录（交付图，png + pdf 各一）

| 文件 | 对应 | 产出脚本 |
|---|---|---|
| `fig1_compound_spatial.*` | 论文图1（a–m） | `python figures.py` |
| `fig2_chr.*` | 论文图2（a–d） | `python figures.py` |
| `fig3_attribution_v12w50.*` | 论文图3（主口径 `_v12w50`） | `python fig3_attribution.py --tag _v12w50` |
| `fig4_return_period_v12w50.*` | 论文图4（主口径 `_v12w50`，需 `gev --mapping emp`） | `python fig4_return_period.py --tag _v12w50` |
| `fig5_sst_trend.*` | 论文图5 | `python fig5_sst_trend.py` |
| `fig6_wbt.*` | 论文图6（域已定稿：地中海 100 km 缓冲、剔黑海，1637 格点） | `python fig6_wbt.py` |
| `figS1_paper_annual_maps.*` | 论文版 Supplementary Fig. S1 | `python figS1_annual_maps.py` |
| `figS2_jkl_mhw_envelope.*` | 本项目补充图（图1j–l 的 MHW 包络数据源） | `python fig_jkl_mhw_envelope.py` |

## 子目录（非交付）

| 目录 | 内容 |
|---|---|
| `_calib/` | 旧 tag / 历史口径的图3、图4 成品（`_p0chk/_v4/_v5/_v6/_v7/_v8/_v10/_v12w60/_x3` 等），仅作口径对照 |
| `_sweep/` | 图3 阈值扫描诊断图（`fig3_attribution_sweep_*.png`，17 张） |
| `_demo/` | 版式自检与流程验证图（`fig4_return_period_demo.*`、`fig5/fig6_*_synthetic_demo.*`、`fig7_p0_validation*.png`），**不是结果** |
| `_archive/` | 已弃用口径的历史存档（`*_pyEvents.pdf`、`fig1_compound_spatial_exceedance_backup.*`、`fig6_wbt_medBS_1952cells_bak.*`、`figS1_jkl_maxcell.*`） |

## 脚本输出约定

- `fig3_attribution.py`：`--tag _v12w50` 写根目录，其它 tag 写 `_calib/`。
- `fig4_return_period.py`：`--tag _v12w50` 写根目录；`--demo` 写 `_demo/`；其它 tag 写 `_calib/`。
- `fig5_sst_trend.py --synthetic`、`fig6_wbt.py --stats <合成json>` 写 `_demo/`。
- `phase6_cesm.py` 的 `fig3_attribution_sweep*` 写 `_sweep/`，`fig7_p0_validation.png` 写 `_demo/`。
- `figures.py` 调用的 `plot_figure1_jkl_maxcell` 写 `_archive/`。

引用这些图时请写完整相对路径（如 `results/figures/_calib/fig4_return_period_v7.png`），避免误把诊断图当交付图。
