# Vacancy chains without backfill: new peripheral housing and old-core decline in Korea's shrinking cities

Code and regression data for the paper of this title: where the residents who leave the old cores of Korea's
non-capital cities and counties go, who they are, whether peripheral housing supply accelerates old-core decline,
and what the opening of the government-built innovation and enterprise cities did to the old cores (2001–2025).

## Quick replication of the regressions

The folder `replication/` re-estimates every regression of the paper in R, without the raw data or ArcGIS:
212 estimations (186 distinct models) behind Tables 3–4 and Supplementary Tables S5–S8 and S10–S13, and the two permutation
tests with the same 1,000 placebo draws; Supplementary Table S14 lists every term.

```
replication/
├─ data/
│  ├─ CODEBOOK.md            variables of the estimation data
│  └─ paper2/                models.csv, python_estimates.csv, frames/{model}.csv, perm/
├─ R/                        replicate_lib.R, 02_replicate_paper2.R, renv.lock
├─ output/                   R estimates and the comparison with the Python estimates
├─ export_model_frames.py    writes data/paper2/ while the analysis scripts run
└─ run_all.py                runs the whole analysis (needs the analysis data of the replication package)
```

With R 4.4 and the packages in `replication/R/renv.lock` (`fixest`, `data.table`):

```
Rscript replication/R/02_replicate_paper2.R
```

Result (`replication/output/paper2_r_vs_python.md`): 212 models and 1,173 terms; every coefficient and standard
error agrees with the Python estimate, the largest difference being 2.8e-8, and the permutation p-values agree for
all 13 outcomes.

## Full pipeline

The analysis data (aggregates of the raw data to cities, counties, neighborhoods and census blocks) are distributed
with the replication package, whose `run_all.py` reproduces every table, figure and number of the paper from them
without the raw data or ArcGIS. From the raw data (not redistributable; see *Data*), the scripts run in this order
with ArcGIS Pro 3.3 (`arcpy`) and Python 3.11:

| Step | Folder | Scripts |
|---|---|---|
| 1 | `code/00_data` | download and file the raw data |
| 2 | `code/01_landcover` | land-cover maps |
| 3 | `code/02_grid` | 100 m national grid: land cover, SGIS statistics, housing-site districts, new-town zones, unit boundaries |
| 4 | `code/05_flows` | MDIS migration microdata: database (`build_mdis_db.py`, `check_mdis_db.py`), neighborhood codes and boundaries by year (`dong_class.py`, `dong_xwalk.py`), old-core flows (`flows_old_core_mdis.py`) |
| 5 | `code/04_partB` | `supply_panel.py`, `flows_supply_panel.py`, `same_dong_bound.py`, `same_dong_bound_vital.py`, `hd_supply_panel.py`, `zone_event_study.py`, `emp_supply.py`, `flows_age.py`, `partB_did.py`, `old_core_housing.py`, `supply_decomp.py`, `allocation_robust.py` |
| 6 | `code/04_partB` | outputs: `paper2_tables.py`, `paper2_supplement_tables.py`, `paper2_figures.py`, `paper2_fig1.py`, `paper2_numbers_check.py` |

`code/03_partA/oa_aging.py` places the census blocks on the grid. Every analysis script also has a `models` mode that
starts from the saved aggregates and needs neither the raw data nor `arcpy`. `paper2_numbers_check.py` re-reads every
number of the manuscript from the output files.

## Table and figure numbers

The tables and supplementary tables carry the manuscript numbers. Figure files carry the manuscript numbers as well:
`fig1_case_cities` (`paper2_fig1.py`), `fig2_destinations`, `fig3_age_paths`, `fig4_bound`, `fig5_zone_event`
(`paper2_figures.py`).

## Data

All sources are listed in Supplementary Table S1 of the paper. Main sources: MDIS internal-migration microdata,
2001–2025 (Statistics Korea); published internal-migration statistics and the register-based housing census
(KOSIS); administrative codes of neighborhoods (Ministry of the Interior and Safety); neighborhood boundaries
2000–2025 (open collection admdongkor); SGIS census boundaries, 100 m grid statistics and census-block tables
(Statistics Korea); national land-cover maps (Ministry of Environment); new-town zones (V-World); housing-site
district files (Housing Site Information System).

Raw data are not included. Most can be obtained free of charge from the producers (KOSIS through its open API, SGIS
and MDIS after registration). The MDIS microdata may not be redistributed; the replication data contain only
aggregates. API keys are read from files outside the repository and are never stored here.

## License

Code: MIT (see `LICENSE`). Derived data remain subject to the terms of their sources.
