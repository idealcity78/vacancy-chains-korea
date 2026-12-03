"""Supplementary tables S2-S14 of paper 2, numbered in the order of first citation in the main text, built from the output files (no typed-in numbers).

  S2  data construction and validation (Table 1 of earlier drafts)       paper2_tables.t1_note()
  S3  destinations of old-core out-movers by age                         paper2_tables.t3_shares()
  S4  age composition of old-core out-movers by destination              partB/flows_age.txt (section 1)
  S5  supply-location panel, every migration outcome; register-census     partB/flows_supply_models.csv,
      periods                                                             replication/data/paper2 (flows_supply_panel)
  S6  supply-location panel by age                                        partB/flows_age_models.csv
  S7  housing-site district split, all periods and register-census        partB/hd_supply_models.csv
  S8  old-core employment and employment controls                         replication/data/paper2 (emp_supply)
  S9  allocation of moves within a neighborhood (three allocations)       partB/alloc_robust (allocation_robust.py)
  S10 in-movers to the new-town zones and move-in years                   partB/zone_event.txt
  S11 event-study coefficients, every outcome                             partB/zone_event.csv
  S12 pooled move-in effects by age, on old-core jobs and by city         replication/data/paper2, partB/emp_supply.txt,
                                                                          partB/zone_event.txt
  S13 old-core population and aging of innovation-city hosts (DiD)        partB/partB_event_pop.csv, partB_pooled.csv,
                                                                          partB_event_age.csv, partB_did.txt
  S14 every distinct regression with all terms                            replication/data/paper2 (models.csv,
                                                                          python_estimates.csv)
Output: outputs/paper2/supplement_tables.md
Run with ArcGIS Pro Python:  propy.bat code\\04_partB\\paper2_supplement_tables.py
"""
import os
import re
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))          # paper2_tables (Tables S2 and S3)
import paths

sys.stdout.reconfigure(encoding="utf-8")
O = paths.OUTPUTS
B = os.path.join(O, "partB")
OUT = os.path.join(O, "paper2")
REP = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "replication", "data", "paper2")
STARS = "\\* p < 0.1, \\*\\* p < 0.05, \\*\\*\\* p < 0.01."
SE = "Standard errors clustered by city in parentheses."

Y = {"out_new": "Old core → new land", "out_zone": "Old core → new towns", "out_rest": "Old core → rest of city",
     "out_inside": "Old core → within city, total", "out_outside": "Old core → outside city, total",
     "out_same_do": "Old core → same province", "out_metro": "Old core → adjacent metropolitan city",
     "out_capital": "Old core → capital region", "out_far": "Old core → elsewhere or unknown",
     "out_all": "Old-core out-moves, total", "in_inside": "Rest of city → old core",
     "in_outside": "Outside city → old core", "net_old": "Old-core net migration", "y_net": "Old-core net migration",
     "sg_out": "City out-migration", "sg_in": "City in-migration", "sg_net": "City net migration",
     "y_h_ub": "Old-core net migration − H (zero natural increase)",
     "y_h_v2": "Old-core net migration − H (both)", "y_net_h_ub": "Old-core net migration − H (zero natural increase)",
     "y_net_h_ub2": "Old-core net migration − H (old-core dong only)",
     "y_net_h_v": "Old-core net migration − H (expected natural increase)",
     "y_net_h_v2": "Old-core net migration − H (both)",
     "g_emp_old": "Old-core employment growth (%/yr)", "g_comm_old": "Old-core commercial employment growth (%/yr)",
     "rel_comm_old": "Old-core commerce relative to city commerce (pp/yr)", "g_old": "Old-core population growth (%/yr)",
     "l_emp_old": "Log old-core employment", "l_comm_old": "Log old-core commercial employment",
     "l_comm_rel": "Log old-core share of city commercial employment",
     "lpop": "Log old-core block population", "share65": "Share aged 65 and over (pp)"}
TERM = {"s_old": "Old core", "s_zone": "New towns", "s_b1": "0–0.5 km", "s_b2": "0.5–2 km", "s_b3": "2–5 km",
        "s_b4": "> 5 km", "g_manuf": "City manufacturing employment growth (%/yr)",
        "g_emp": "City employment growth (%/yr)", "s_hd_near": "≤ 2 km, in districts", "s_nh_near": "≤ 2 km, elsewhere",
        "s_hd_far": "> 2 km, in districts", "s_nh_far": "> 2 km, elsewhere", "post": "Post move-in",
        "tp": "Treated × 2015 and later", "tp_0_3": "Treated × post, 0–3 km from the zone",
        "tp_3_6": "Treated × post, 3–6 km", "tp_6p": "Treated × post, 6 km or more", "Intercept": "Constant"}
for k in range(2, 9):
    TERM[f"em{k}"] = f"k = −{k}" if k < 8 else "k ≤ −8"
for k in range(0, 9):
    TERM[f"e{k}"] = f"k = +{k}" if 0 < k < 8 else ("k = 0" if k == 0 else "k ≥ +8")
for y in (2000, 2010, 2015, 2019, 2020, 2021, 2022, 2023, 2024):
    TERM[f"tr_{y}"] = f"Treated × {y}"
AGE = {"pers": "All ages", "a00_14": "0–14", "a15_24": "15–24", "a25_39": "25–39", "a40_64": "40–64", "a65p": "65+"}
CITY = {"김천시": "Gimcheon", "나주시": "Naju", "서귀포시": "Seogwipo", "완주군": "Wanju", "원주시": "Wonju",
        "음성군": "Eumseong", "전주시": "Jeonju", "진주시": "Jinju", "진천군": "Jincheon", "충주시": "Chungju"}
SUPPLY = ["s_old", "s_zone", "s_b1", "s_b2", "s_b3", "s_b4"]


def md(header, rows):
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def minus(s):
    return str(s).replace("-", "−")


def stars(p):
    return "" if pd.isna(p) else "***" if p < .01 else "**" if p < .05 else "*" if p < .1 else ""


def cs(c, s, p, d=2):
    return minus(f"{c:+.{d}f}{stars(p)} ({s:.{d}f})")


def lines(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read().splitlines()


MO = pd.read_csv(os.path.join(REP, "models.csv"))
ES = pd.read_csv(os.path.join(REP, "python_estimates.csv"))


def est(mid, term):
    r = ES[(ES.id == mid) & (ES.term == term)].iloc[0]
    return r.coef, r.se, r.p


def mid(script, k):
    return f"{script}_{k:03d}"


def s_valid():
    """Table S2: data construction and validation (Table 1 of earlier drafts), from paper2_tables.t1_note()."""
    import paper2_tables
    table, note = paper2_tables.t1_note()
    return "### Table S2. Data construction and validation\n\n" + table + "\n" + note + "\n"


def s_age():
    """Table S3: destinations of old-core out-movers by age (Panel A of Table 3 in earlier drafts)."""
    import paper2_tables
    return ("### Table S3. Destinations of old-core out-movers by age (%)\n\n" + paper2_tables.t3_shares() + "\n"
            + paper2_tables.NOTE_AGE_SHARES + "\n")


def s2():
    L = lines(os.path.join(B, "flows_age.txt"))
    dest = {"신규개발지": "New residential land", "혁신·기업도시": "New towns", "시군 기타": "Rest of city",
            "도 내 타시군": "Same province", "인접 광역시": "Adjacent metropolitan city", "수도권": "Capital region",
            "기타": "Elsewhere", "전체": "All destinations"}
    rows = []
    for per, lab in [("2001-2005", "2001–05"), ("2011-2015", "2011–15"), ("2021-2025", "2021–25")]:
        i = next(k for k, l in enumerate(L) if l.strip() == per)
        for l in L[i + 3:i + 3 + len(dest)]:
            t = l.split()
            name = " ".join(t[:-5])
            rows.append([lab if name == "신규개발지" else "", dest[name]] + t[-5:])
    return ("### Table S4. Age composition of old-core out-movers by destination (%)\n\n"
            + md(["Period", "Destination", "0–14", "15–24", "25–39", "40–64", "65+"], rows)
            + "\n\n*Notes.* Share of each age group among the old-core out-movers to each destination (rows sum to 100), "
              "moves between old-core neighborhoods excluded; movers of unknown age are left out. Old cores of 124 "
              "non-capital cities and counties. Source: Statistics Korea, internal migration microdata.\n")


def supply_table(get, outcomes, terms=SUPPLY):
    return [[Y[y]] + [cs(*get(y, t)) for t in terms] for y in outcomes]


def s3():
    f = pd.read_csv(os.path.join(B, "flows_supply_models.csv"))
    g = lambda y, t: tuple(f[(f.y == y) & (f.term == t)][["coef", "se", "p"]].iloc[0])
    ys = list(f.y.drop_duplicates())
    rows = supply_table(g, ys)
    rows.insert(ys.index("out_far") + 1, [Y["out_all"]] + [cs(*est(mid("flows_supply_panel", 18), t)) for t in SUPPLY])
    n = int(f.n.iloc[0])
    reg = {mid("flows_supply_panel", k): MO.loc[MO.id == mid("flows_supply_panel", k)].formula.iloc[0].split(" ~")[0]
           for k in range(31, 37)}
    rows_b = [[Y[y]] + [cs(*est(i, t)) for t in SUPPLY] for i, y in reg.items()]
    nb = int(MO.loc[MO.id == mid("flows_supply_panel", 31), "nobs"].iloc[0])
    head = ["Outcome"] + [TERM[t] for t in SUPPLY]
    return ("### Table S5. Supply-location panel: every migration outcome\n\n"
            f"Panel A. All periods ({n} city-periods)\n\n" + md(head, rows)
            + f"\n\nPanel B. Register-census periods only (2015–19, 2019–24; {nb} city-periods)\n\n" + md(head, rows_b)
            + "\n\n*Notes.* Coefficients of Eq. (1): migration per 1,000 old-core residents a year (city flows per 1,000 "
              "city residents) for one percentage point of the city's housing stock added per year in each location; "
              "city and region-by-period fixed effects. The old-core out-moves within and outside the city add up to the "
              "total, so a coefficient near zero on the total means that supply changed destinations rather than the "
              "number of movers. Moves within a neighborhood are not observed (Section 3.2.3). Migration years per "
              "period: 2001–05, 2006–10, 2016–19 and 2020–24. " + SE + " " + STARS + "\n")


def s4():
    a = pd.read_csv(os.path.join(B, "flows_age_models.csv"))
    head = ["Age"] + [TERM[t] for t in SUPPLY]
    parts = []
    for i, y in enumerate(a.y.drop_duplicates()):
        rows = []
        for age in AGE:
            r = a[(a.y == y) & (a.age == age)].set_index("term")
            rows.append([AGE[age]] + [cs(r.at[t, "coef"], r.at[t, "se"], r.at[t, "p"]) for t in SUPPLY])
        parts.append(f"Panel {'ABCDE'[i]}. {Y[y]}\n\n" + md(head, rows))
    return ("### Table S6. Supply-location panel by age of the movers\n\n" + "\n\n".join(parts)
            + "\n\n*Notes.* Movers of each age group per 1,000 old-core residents of all ages a year, so that the "
              "coefficients of the five age groups add up to the all-ages coefficient (age is not available on the "
              "grid). Model and sample as in Table S5, Panel A. " + SE + " " + STARS + "\n")


def s5():
    h = pd.read_csv(os.path.join(B, "hd_supply_models.csv"))
    sh = h[h["sample"] == "share"]
    terms = ["s_hd_near", "s_nh_near", "s_hd_far", "s_nh_far"]
    head = ["Outcome"] + [TERM[t] for t in terms] + ["Equal ≤ 2 km: p"]
    parts = []
    for i, (smp, lab) in enumerate([("전 기간", "All periods"), ("등록센서스 기간만 (2015-19, 2019-24)",
                                                                 "Register-census periods only (2015–19, 2019–24)")]):
        rows = []
        for y in h[h["sample"] == smp].y.drop_duplicates():
            r = h[(h["sample"] == smp) & (h.y == y)].set_index("term")
            rows.append([Y[y]] + [cs(r.at[t, "coef"], r.at[t, "se"], r.at[t, "p"]) for t in terms]
                        + [f"{r.at['diff_near', 'p']:.3f}"])
        parts.append(f"Panel {'AB'[i]}. {lab}\n\n" + md(head, rows))
    shares = "; ".join(f"{p.replace('-', '–')} {c:.0%}" for p, c in zip(sh.y, sh.coef))
    return ("### Table S7. Supply-location panel with new housing split by housing-site districts\n\n"
            + "\n\n".join(parts)
            + "\n\n*Notes.* The housing added outside the old core and the new towns is split by whether the cell lies "
              "in a housing-site district (any of the 1,199 districts, whatever its start date) and by distance to the "
              "main old core; the four parts add up to the distance bands of Table S5. Old-core and new-town supply "
              "are included in every model. Districts held the following share of this supply: " + shares + ". The "
              "last column tests the equality of the two coefficients within 2 km. " + SE + " " + STARS + "\n")


def s6():
    head = ["Outcome"] + [TERM[t] for t in SUPPLY]
    rows_a = [[Y[MO.loc[MO.id == mid('emp_supply', k)].formula.iloc[0].split(' ~')[0]]]
              + [cs(*est(mid("emp_supply", k), t)) for t in SUPPLY] for k in (1, 2, 3)]
    rows_b = []
    for k in range(4, 22):
        i = mid("emp_supply", k)
        f = MO.loc[MO.id == i].formula.iloc[0]
        y = f.split(" ~")[0]
        ctrl = "g_manuf" if "g_manuf" in f else "g_emp" if "g_emp" in f else None
        lab = Y[y] if ctrl is None else f"  + {TERM[ctrl].lower()}"
        rows_b.append([lab] + [cs(*est(i, t)) for t in SUPPLY] + [cs(*est(i, ctrl)) if ctrl else ""])
    n_a = int(MO.loc[MO.id == mid("emp_supply", 1), "nobs"].iloc[0])
    c_a = int(re.search(r"A\. 원도심 일자리 \(시군 (\d+)", "\n".join(lines(os.path.join(B, "emp_supply.txt")))).group(1))
    return ("### Table S8. Old-core employment and controls for local labor demand\n\n"
            f"Panel A. Old-core employment on supply location ({n_a} city-periods, {c_a} cities)\n\n" + md(head, rows_a)
            + "\n\nPanel B. Supply-location coefficients without and with a control for city employment growth\n\n"
            + md(head + ["Control"], rows_b)
            + "\n\n*Notes.* Employment on the 100 m grid is split into commerce (wholesale and retail, accommodation "
              "and food) and manufacturing with the industry shares of the surrounding 1 km cell; Panel A uses the "
              "cities with at least 100 commercial employees in the old core, which include the five non-capital "
              "metropolitan cities and Ulju County, places that are not origins in the migration analyses. Panel B adds the growth of city "
              "manufacturing employment, which follows plants and industrial land rather than housing, or of all city "
              "employment, which partly follows new housing and therefore over-controls. Model as in Table S5. "
              + SE + " " + STARS + "\n")


def s7():
    L = lines(os.path.join(B, "zone_event.txt"))
    i = next(k for k, l in enumerate(L) if l.startswith("year"))
    years = L[i].split()[1:]
    rows = []
    for l in L[i + 2:]:
        t = l.split()
        if not t or t[0] not in CITY:
            break
        rows.append([CITY[t[0]]] + [f"{int(x):,}" for x in t[1:]])
    onset = dict(re.findall(r"(\S+?) (\d{4})", re.search(r"입주 시작 연도.*?: (.*)", "\n".join(L)).group(1)))
    for r in rows:
        k = next(c for c, e in CITY.items() if e == r[0])
        r.insert(1, onset[k])
    return ("### Table S10. In-movers to the new-town zones by year and the start of move-in\n\n"
            + md(["City", "Move-in"] + years, rows)
            + "\n\n*Notes.* Persons moving into the innovation or enterprise city zone a year, from the rest of the city "
              "and from outside it. Move-in starts in the first year in which in-movers reach a quarter of their "
              "2013–2025 maximum. Enterprise-city zones without residents (Haenam, Yeongam and Taean) are dropped from "
              "the event study. Source: Statistics Korea, internal migration microdata.\n")


def s8():
    z = pd.read_csv(os.path.join(B, "zone_event.csv"))
    ys = list(z.y.drop_duplicates())
    rows = []
    for k in sorted(z.k.unique()):
        lab = {-8: "≤ −8", 8: "≥ +8"}.get(k, minus(f"{k:+d}") if k else "0")
        rows.append([lab] + [cs(*z[(z.y == y) & (z.k == k)][["coef", "se", "p"]].iloc[0]) for y in ys])
        if k == -2:
            rows.append(["−1"] + ["reference"] * len(ys))
    labs = {"out_zone": "→ new town", "out_new": "→ new land", "out_rest": "→ rest of city", "out_outside": "→ outside city",
            "out_capital": "→ capital region", "in_outside": "Outside city →", "net_old": "Old-core net",
            "sg_in": "City in", "sg_out": "City out", "sg_net": "City net"}
    return ("### Table S11. Event study of new-town move-in: event-time coefficients for every outcome\n\n"
            + md(["Year relative to move-in"] + [labs[y] for y in ys], rows)
            + "\n\n*Notes.* Event-time coefficients relative to the year before move-in, with city and region-by-year "
              "fixed effects; ten treated and 110 comparison cities and counties, 2001–2025. Old-core flows per 1,000 "
              "old-core residents of 2005 a year; city flows (last three columns) per 1,000 city residents of 2005. "
              "Endpoints are binned. " + SE + " " + STARS + "\n")


def s9():
    rows_a = []
    for k, age in zip(range(31, 36), ["0–14", "15–24", "25–39", "40–64", "65+"]):
        rows_a.append([age, cs(*est(mid("flows_age", k + 5), "post")), cs(*est(mid("flows_age", k), "post"))])
    E = "\n".join(lines(os.path.join(B, "emp_supply.txt")))
    perm = dict(re.findall(r"(l_\w+)\s+[+-][\d.]+ \(군집 SE [\d.]+\**\)\s+순열 p=([\d.]+)", E))
    rows_b = []
    for k in (22, 23, 24):
        i = mid("emp_supply", k)
        y = MO.loc[MO.id == i].formula.iloc[0].split(" ~")[0]
        c, s, p = est(i, "post")
        rows_b.append([Y[y], cs(c, s, p, 3), "< 0.001" if float(perm[y]) < 0.001 else perm[y]])
    L = lines(os.path.join(B, "zone_event.txt"))
    i = next(k for k, l in enumerate(L) if l.startswith("== 시군별 통합 DiD"))
    cols = L[i + 1].split()
    rows_c = []
    for l in L[i + 2:]:
        t = l.split()
        if not t or t[0] not in CITY:
            break
        rows_c.append([CITY[t[0]]] + [minus(f"{float(x):+.1f}") for x in t[1:]])
    labs = {"out_zone": "Old core → new town", "out_new": "Old core → new land", "out_outside": "Old core → outside city",
            "in_outside": "Outside city → old core", "net_old": "Old-core net", "sg_net": "City net"}
    n_c = int(MO.loc[MO.id == mid("zone_event_study", 21), "nobs"].iloc[0])
    return ("### Table S12. Pooled effects of new-town move-in by age, on old-core employment and by city\n\n"
            "Panel A. By age of the movers (per 1,000 old-core residents of all ages a year)\n\n"
            + md(["Age", "Old core → new town", "Old-core net migration"], rows_a)
            + "\n\nPanel B. Old-core employment (log points)\n\n"
            + md(["Outcome", "Post move-in", "Permutation p"], rows_b)
            + f"\n\nPanel C. By city: each treated city against all comparison cities ({n_c:,} city-years)\n\n"
            + md(["City"] + [labs[c] for c in cols], rows_c)
            + "\n\n*Notes.* Pooled post-move-in coefficients of the event-study panel (city and region-by-year fixed "
              "effects). Panel A: the coefficients of the age groups add up to the all-ages coefficient of Table 4. "
              "Panel B: permutation p-values as in Table 4. Panel C: one treated city per model, so standard errors "
              "are not used and only size and sign are compared (Supplementary Table S14 gives them). "
              + SE + " " + STARS + "\n")


def s10():
    ev = pd.read_csv(os.path.join(B, "partB_event_pop.csv"))
    models = list(ev.model.drop_duplicates())
    names = {models[0]: "All comparison cities", models[1]: "All comparison, weighted by 2005 population",
             models[2]: "Matched comparison cities"}
    yrs = sorted(ev.year.unique())
    rows_a = []
    for y in yrs:
        if y == 2005:
            rows_a.append(["2005"] + ["reference"] * len(models))
            continue
        rows_a.append([str(y)] + [cs(*ev[(ev.model == m) & (ev.year == y)][["coef", "se", "p"]].iloc[0], 4) for m in models])
    po = pd.read_csv(os.path.join(B, "partB_pooled.csv"))
    comp = {"전체 비교군": "All comparison cities", "짝지은 비교군": "Matched comparison cities",
            "거리대": "All comparison cities"}
    rows_b = [[comp[r.model], TERM[r.term], cs(r.coef, r.se, r.p, 4), f"{int(r.n):,}"]
              for r in po[po.y == "lpop"].itertuples()]
    a8 = tuple(po[po.y == "share65"][["coef", "se", "p"]].iloc[0])
    ag = pd.read_csv(os.path.join(B, "partB_event_age.csv"))
    rows_c = [[str(r.year), "reference" if r.year == 2005 else cs(r.coef, r.se, r.p, 3)] for r in ag.itertuples()]
    D = "\n".join(lines(os.path.join(B, "partB_did.txt")))
    nb, ntr = re.search(r"블록 \(2005년 100명 이상, 전 연도 인구 있음\): ([\d,]+)개, 처치 (\d+)", D).groups()
    return ("### Table S13. Old-core population and aging in the hosts of innovation cities: difference-in-differences\n\n"
            f"Panel A. Log old-core block population, treated × year (2005 = reference; {nb} blocks, {ntr} in treated cities)\n\n"
            + md(["Year"] + [names[m] for m in models], rows_a)
            + "\n\nPanel B. Pooled effects (post = 2015 and later)\n\n" + md(["Comparison", "Term", "Coefficient (s.e.)", "N"], rows_b)
            + "\n\nPanel C. Share of residents aged 65 and over in old-core census blocks, treated × year (pp)\n\n"
            + md(["Year", "Coefficient (s.e.)"], rows_c)
            + f"\n\nPooled effect on the share aged 65 and over (post = 2015 and later): {cs(*a8, 3)}.\n\n"
              "*Notes.* Treated: the old cores of the nine non-metropolitan cities and counties hosting an innovation "
              "city; comparison: the old cores of non-capital cities and counties without an innovation or enterprise "
              "city. Here the old core is the 2009 urban land (at least 50% built-up) minus the zones and a 500 m band "
              "around them, aggregated to 500 m blocks with at least 100 residents in 2005 (Panels A and B) or to "
              "census output areas with at least 50 residents in 2005 (Panel C). Block (output area) and year fixed "
              "effects; standard errors clustered by city. Matched comparison: the 25 cities and counties closest to "
              "the treated ones in 2005 population, 2000–2005 change and city or county status. " + STARS + "\n")


# ---------- Table S14: every distinct regression ----------
def where(i):
    sc, k = i.rsplit("_", 1)
    k = int(k)
    f = MO.loc[MO.id == i].formula.iloc[0]
    y = f.split(" ~")[0]
    if sc == "flows_supply_panel":
        if k <= 15 or k == 18:
            return "S5-A", Y[y], "All periods"
        return "S5-B", Y[y], "Register-census periods"
    if sc == "same_dong_bound_vital":
        return ("Table 3-B" if k <= 5 else "Table 3-C"), Y[y], "All periods" if k <= 5 else "Register-census periods"
    if sc == "hd_supply_panel":
        return "S7-" + ("A" if k <= 7 else "B"), Y[y], "All periods" if k <= 7 else "Register-census periods"
    if sc == "flows_age":
        if k <= 30:
            yy = ["net_old", "out_new", "out_zone", "out_outside", "out_capital"][(k - 1) // 6]
            return "S6", Y[yy], f"Age {list(AGE.values())[(k - 1) % 6]}"
        return "S12-A", ("Old-core net migration" if k <= 35 else "Old core → new town"), \
            f"Age {['0–14', '15–24', '25–39', '40–64', '65+'][(k - 31) % 5]}"
    if sc == "emp_supply":
        if k <= 3:
            return "S8-A", Y[y], "All periods"
        if k <= 21:
            ctrl = "+ manufacturing growth" if "g_manuf" in f else "+ employment growth" if "g_emp" in f else "No control"
            return "S8-B", Y[y], ctrl
        return "S12-B", Y[y], "Ten treated, 110 comparison cities"
    if sc == "zone_event_study":
        if k <= 10:
            return "S11", Y[y], "Event study"
        if k <= 20:
            return "Table 4", Y[y], "Pooled"
        return "S12-C", Y[y], list(CITY.values())[(k - 21) // 6]
    if sc == "partB_did":
        lab = {1: "Event study, all comparison", 2: "Event study, weighted", 3: "Event study, matched comparison",
               4: "Pooled, all comparison", 5: "Pooled, matched comparison", 6: "Pooled by distance to the zone",
               7: "Event study", 8: "Pooled"}[k]
        return ("S13-C" if k >= 7 else "S13-A" if k <= 3 else "S13-B"), Y[y], lab
    raise KeyError(i)


def fe(formula):
    out = []
    for pat, lab in [(r"C\(SG_ID\)", "city"), (r"C\(rp\)", "region × period"), (r"C\(ry\)", "region × year"),
                     (r"C\(block\)", "block"), (r"C\(oa\)", "output area"), (r"C\(year\)", "year")]:
        if re.search(pat, formula):
            out.append(lab)
    return ", ".join(out)


def s11():
    sig = (ES.assign(c=ES.coef.round(9).astype(str) + "/" + ES.se.round(9).astype(str)).sort_values(["id", "term"])
           .groupby("id").apply(lambda g: "|".join(g.term + ":" + g.c)))
    order = ["Table 3-B", "Table 3-C", "Table 4", "S5-A", "S5-B", "S6", "S7-A", "S7-B", "S8-A", "S8-B", "S11", "S12-A",
             "S12-B", "S12-C", "S13-A", "S13-B", "S13-C"]
    mo = MO.assign(sig=MO.id.map(sig) + MO.nobs.astype(str), w=[where(i) for i in MO.id])
    # a model fitted by several scripts is listed once, under the table that reports it first
    mo = mo.assign(r=[order.index(w[0]) for w in mo.w]).sort_values(["r", "id"], kind="stable")
    keep = mo.drop_duplicates("sig")
    also = mo[mo.duplicated("sig")].groupby("sig").id.apply(list)
    rows = []
    for _, m in keep.iterrows():
        first = True
        dup = also.get(m.sig, [])
        for _, t in ES[ES.id == m.id].iterrows():
            if t.term == "Intercept":
                continue
            head = [m.w[0], m.w[1], m.w[2]] if first else ["", "", ""]
            tail = ([f"{int(m.nobs):,}", f"{m.r2:.3f}", fe(m.formula), "–" if pd.isna(m.n_clusters) else f"{int(m.n_clusters)}",
                     ", ".join(dup) or "–"] if first else ["", "", "", "", ""])
            rows.append(head + [TERM[t.term], cs(t.coef, t.se, t.p, 3)] + tail)
            first = False
    n_all, n_keep = len(mo), len(keep)
    return ("### Table S14. Full estimates of every regression\n\n"
            + md(["Table", "Outcome", "Sample or model", "Term", "Coefficient (s.e.)", "N", "R²", "Fixed effects",
                  "Clusters", "Same model also estimated as"], rows)
            + f"\n\n*Notes.* {n_keep} distinct regressions; the analysis scripts fit {n_all}, because {n_all - n_keep} are "
              "the same model re-estimated, as a baseline, by another script (listed in the last column by their "
              "replication-package identifiers). Each block of rows is one model; its first row gives the table where "
              "its main terms are reported, N, R², the fixed effects and the number of city clusters. Standard errors "
              "are clustered by city, except in the city-by-city models of Table S12, Panel C, which hold one treated "
              "city each and report classical standard errors. Constants are omitted. Coefficients to three decimals. "
              + STARS + "\n")


# ---------- Table S9: allocation of moves within a neighborhood ----------
ALLOC = {"base": "Population weights", "growth": "Growth first", "pure": "Pure neighborhoods"}
MEASURE = {"new": "Old core → new land (%)", "capital": "Old core → capital region (%)",
           "child_newzone": "Age 0–14 → new land or new towns (%)", "youth_newzone": "Age 15–24 → new land or new towns (%)",
           "youth_capital": "Age 15–24 → capital region (%)", "net_per_1000": "Old-core net migration per 1,000",
           "net_new_per_1000": "Old-core net migration with new land per 1,000"}
ALLOC_Y = {"net_old": "Old-core net migration", "net_old_ub": "Old-core net migration − H (zero natural increase)",
           "net_old_ub2": "Old-core net migration − H (old-core dong only)"}


def s12():
    A = os.path.join(B, "alloc_robust")
    sh = pd.read_csv(os.path.join(A, "allocation_robust_shares.csv"))
    rows_a = []
    for m, lab in MEASURE.items():
        for p in sorted(sh.period.unique()):
            g = sh[(sh.measure == m) & (sh.period == p)].set_index("variant").value
            rows_a.append([lab if p == sh.period.min() else "", f"{p[:4]}–{p[7:]}"] +
                          [minus(f"{g[v]:.1f}") for v in ALLOC])
    flag = lambda m, v: int(sh[(sh.measure == m) & (sh.variant == v)].value.sum())
    n_per = sh.period.nunique()
    mo = pd.read_csv(os.path.join(A, "allocation_robust_models.csv"))
    rows_b = []
    for smp, slab in [("전 기간", "All periods"), ("등록센서스", "Register-census periods")]:
        for v in ALLOC:
            for y, ylab in ALLOC_Y.items():
                g = mo[(mo.variant == v) & (mo["sample"] == smp) & (mo.y == y)].set_index("term")
                if g.empty:
                    continue
                rows_b.append([slab, ALLOC[v], ylab] + [cs(g.coef[t], g.se[t], g.p[t]) for t in SUPPLY] +
                              [f"{int(g.n.iloc[0]):,}"])
    txt = "\n".join(lines(os.path.join(A, "allocation_robust.txt")))
    kept = re.search(r"순수 표본에 남은 비중: ([\d.]+)%", txt).group(1)
    oldp = re.search(r"순수 읍면동 비중\(2021-25 평균\): ([\d.]+)%", txt).group(1)
    return ("### Table S9. Sensitivity to the allocation of moves within a neighborhood\n\n"
            "Panel A. Old-core out-movers by destination and age, and old-core net migration\n\n"
            + md(["Measure", "Period"] + list(ALLOC.values()), rows_a)
            + "\n\nPanel B. Supply-location panel: old-core net migration on the location of new housing\n\n"
            + md(["Sample", "Allocation", "Outcome"] + [TERM[t] for t in SUPPLY] + ["N"], rows_b)
            + "\n\n*Notes.* Population weights: the allocation of the main text, in which a move is split over the parts "
              "of its origin and destination neighborhoods in proportion to their residents. Growth first: within each "
              "neighborhood, in-moves go first to the parts whose grid population grew, up to that growth, and out-moves "
              "come first from the parts that lost population, up to that loss; the remaining moves are split by "
              "residents. Because it treats all net change of a part as moves between neighborhoods, ignoring natural "
              "change and moves within the neighborhood, it errs in the opposite direction to population weights; its old-core net migration also absorbs the "
              "natural decrease of the old core and marks a bound, not an estimate of the level. The "
              "2011–15 period has no grid interval (field census in 2010, register census in 2015) and keeps population "
              "weights. Pure neighborhoods: only moves whose old-core end lies in a neighborhood where one part holds at "
              f"least 80% of the residents ({kept}% of the old-core out-moves; {oldp}% of old-core residents in "
              "2021–25); rates per 1,000 old-core residents of these neighborhoods, and city-periods with fewer than 500 "
              f"such residents are dropped. New land is the largest single destination of old-core out-movers in "
              f"{flag('new_rank1', 'base')}, {flag('new_rank1', 'growth')} and {flag('new_rank1', 'pure')} of the "
              f"{n_per} periods under the three allocations; the share of children aged 0–14 who move to new land or new "
              f"towns is the highest of the five age groups in {flag('child_newzone_highest', 'base')}, "
              f"{flag('child_newzone_highest', 'growth')} and {flag('child_newzone_highest', 'pure')} periods, the share "
              f"of those aged 15–24 who move to new land or new "
              f"towns is the lowest of the five age groups in {flag('youth_newzone_lowest', 'base')}, "
              f"{flag('youth_newzone_lowest', 'growth')} and {flag('youth_newzone_lowest', 'pure')} periods, and their "
              f"share moving to the capital region the highest in {flag('youth_capital_highest', 'base')}, "
              f"{flag('youth_capital_highest', 'growth')} and {flag('youth_capital_highest', 'pure')}. Panel B: Eq. (1) "
              "with city and region-by-period fixed effects; H is the bound of Section 3.2.3, recomputed for each "
              "allocation (not defined for pure neighborhoods). These models are not part of Table S14. " + SE + " "
              + STARS + "\n")


def main():
    os.makedirs(OUT, exist_ok=True)
    t = "\n\n".join([s_valid(), s_age(), s2(), s3(), s4(), s5(), s6(), s12(), s7(), s8(), s9(), s10(), s11()]) + "\n"
    with open(os.path.join(OUT, "supplement_tables.md"), "w", encoding="utf-8") as fh:
        fh.write(t)
    print(t[:3000])
    print(f"... {len(t):,} characters")


if __name__ == "__main__":
    main()
