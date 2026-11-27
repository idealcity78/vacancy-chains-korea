# Codebook: estimation data

Each file `paper2/frames/{model id}.csv` holds the data of one regression, exactly as passed to the estimator
(rows with missing values in the model variables are dropped by the estimator, in Python and in R alike).
`models.csv` gives the formula, the standard-error type, N, R² and (for clustered errors) the number of clusters of each model; `python_estimates.csv` the
published estimates (coefficient, standard error, p-value, N); they generate Supplementary Table S11. All files are UTF-8; group and unit names are in Korean.

Units are the non-capital provincial cities and counties with at least 1,000 old-core residents (Sejong excluded).
The old core is 2009 urban land (L1 land cover ≥ 50 percent of the 100 m cell) that already held at least five
dwellings in 2000, outside the innovation and enterprise city zones. Migration counts come from the MDIS microdata
2001–2025; moves within one neighbourhood (*eup/myeon/dong*) are not observed in any year.

## Identifiers and fixed effects

| Variable | Meaning |
|---|---|
| `SG_ID` | Unit identifier (fixed effect) |
| `rp`, `ry` | Region × period and region × year cells (fixed effects; eight non-capital regions) |
| `block` | 500 m block of old-core cells (fixed effect, `partB_did_*`) |
| `oa` | SGIS census block (*jipgyegu*) code (fixed effect, `partB_did_*`) |
| `year` | Year (fixed effect, `partB_did_*`) |
| `cluster_id` | Cluster for standard errors (the unit) |
| `w_` | WLS weight: block population in 2005 (`partB_did_*`, weighted model) |

## Supply-location panel (`flows_supply_panel_*`, `same_dong_bound_vital_*`, `emp_supply_*`, `flows_age_*`; Tables 3–4, Sections 4.2–4.3)

Unit × period panel, four periods (2000–05, 2005–10, 2015–19, 2019–24; migration years 2001–05, 2006–10, 2016–19,
2020–24), 123 units, 492 unit-periods.

| Variable | Meaning |
|---|---|
| `s_old`, `s_zone` | Added dwellings inside the old core / inside the new-town zones, percent of the unit's dwellings at the start, per year |
| `s_b1` … `s_b4` | Added dwellings elsewhere, 0–0.5, 0.5–2, 2–5 and more than 5 km from the main old core (same unit) |
| `out_new`, `out_zone`, `out_rest` | Old core → new residential land / new-town zone / rest of the same unit, movers per 1,000 old-core residents at the start, per year |
| `out_inside`, `out_all` | Sum of the three; `out_all` = `out_inside` + `out_outside` |
| `out_outside` | Old core → outside the unit; split into `out_same_do` (same province), `out_metro` (metropolitan city), `out_capital` (capital region), `out_far` (elsewhere or unknown) |
| `in_inside`, `in_outside` | Into the old core from the rest of the unit / from outside it |
| `net_old` | Old-core net migration (in minus out) |
| `sg_in`, `sg_out`, `sg_net` | Moves across the unit boundary per 1,000 unit residents at the start |
| `y_net` | `net_old` (same as above) in the bound models |
| `y_net_h_ub`, `y_net_h_ub2` | `net_old` minus the upper bound of hidden same-neighbourhood moves (natural change assumed ≥ 0 on new land, ≤ 0 in the old core; `2` = neighbourhoods that also hold old core) |
| `y_net_h_v`, `y_net_h_v2` | The same with expected natural increase subtracted (local age structure, national survival and child–woman ratios) |
| `s_hd_near`, `s_nh_near`, `s_hd_far`, `s_nh_far` | `hd_supply_panel_*` (Table 4, Panel D): the dwellings of `s_b1` + `s_b2` (within 2 km) and `s_b3` + `s_b4` (beyond 2 km) split into those added inside housing-site districts (`hd`) and elsewhere (`nh`) |
| `y_h_ub`, `y_h_v2` | `hd_supply_panel_*`: as `y_net_h_ub` and `y_net_h_v2` |
| `g_old` | Old-core population growth (percent per year, log) |
| `g_emp_old`, `g_comm_old` | Old-core employees / commerce employees (retail, accommodation, food), growth percent per year (log) |
| `rel_comm_old` | `g_comm_old` minus the unit's commerce employee growth (points per year) |
| `g_manuf`, `g_emp` | Unit manufacturing / all employee growth (percent per year), demand controls |

In `flows_age_*` the outcome columns (`net_old`, `out_new`, `out_zone`, `out_outside`, `out_capital`) hold the movers
of one age band (0–14, 15–24, 25–39, 40–64, 65+; see `models.csv` order and `code/04_partB/flows_age.py`), still per
1,000 old-core residents of all ages, so the band coefficients add up to the all-age coefficient. `net_a*`, `zone_a*`
are old-core net migration and old core → zone moves by age band in the new-town models.

## New-town event study (`zone_event_study_*`, `emp_supply_*`, `flows_age_*`; Table 5, Section 4.4)

Unit × year panel 2001–2025: 10 treated units (innovation or enterprise city with move-in) and 110 comparison units.

| Variable | Meaning |
|---|---|
| outcome columns | As in the supply panel, per year; denominators fixed at 2005 (old-core residents; unit residents for `sg_*`) |
| `em8` … `em2`, `e0` … `e8` | Event-time indicators k = −8 (binned) … 8 (binned), k = −1 omitted; move-in onset = first year the zone's in-movers reach 25 percent of their 2013–2025 peak |
| `post` | 1 for treated units from the onset year |
| `l_emp_old`, `l_comm_old` | Log old-core employees / commerce employees (SGIS grid, 2000, 2005, 2010, 2015, 2019, 2020, 2024) |
| `l_comm_rel` | `l_comm_old` minus log unit commerce employees |

Models without `cluster_id` are the one-treated-unit estimates (classical standard errors, not reported in the
paper). Permutation tests: `perm/{script}_controls.csv` is the comparison units' panel, `perm/{script}_draws.csv`
the 1,000 placebo assignments (draw, unit, onset year) made by the Python script, `perm/python_perm.csv` the
reported coefficient and permutation p.

## Innovation-city DiD (`partB_did_*`; Section 5.4)

| Variable | Meaning |
|---|---|
| `lpop` | Log population of a 500 m block of old core (SGIS grid 2000, 2005, 2010, 2015, 2019–2024; blocks with ≥ 100 residents in 2005) |
| `share65` | Share of residents aged 65+ in an old-core census block (percent; 2000, 2005, 2010, 2015, 2019, 2020, 2022, 2024) |
| `tr_{year}` | Treated (nine innovation-city hosts) × year, 2005 omitted |
| `tp` | Treated × (year ≥ 2015) |
| `tp_0_3`, `tp_3_6`, `tp_6p` | `tp` for blocks 0–3, 3–6 and more than 6 km from the innovation city |

## Sources

Migration: Statistics Korea MDIS (aggregated here; the microdata cannot be redistributed). Grid statistics and census-block tables: Statistics Korea (SGIS). Land cover: Ministry of Environment. Vacancy: KOSIS. New-town zones: V-World. Housing-site districts: Housing Site Information System. Full list: Supplementary Table S1 of the paper.
