"""How much do the results depend on splitting each 읍면동 move over the parts of its 읍면동 by where residents live?

flows_old_core_mdis.py splits every move between two 읍면동 over old / zone / new / rest at both ends in
proportion to residents (population weights). That assumes movers live where residents live. In a 읍면동 that holds
both old core and new apartments, in-movers more likely fill the new units, so population weights put too many
in-moves on the old core and too few on new land. Two checks:

  pure     the old-core end of a move must lie in a "pure" 읍면동, where one part holds >= 80 % of the residents
           (PURE): moves out of a part need a pure origin, moves into the old core a pure destination; the other
           end is split as before. In a pure old-core 읍면동 there is little new land, so the split there hardly
           matters and moves into new housing next door are rarely hidden inside the 읍면동. Rates use the
           old-core residents of pure 읍면동 as denominator.
  growth   "growth first": within each 읍면동, in-moves first go to the parts whose residents grew (annual change on
           the 100 m grid, SGIS 2020 행정동 through dong_xwalk.csv weights) up to that growth, and out-moves first
           come from the parts that lost residents up to that loss; the rest of the moves is split by residents as
           before. This treats all net growth of a part as inter-읍면동 moves (no natural change, no moves inside the
           읍면동), so it errs the other way and, with the population weights, brackets the allocation.
           2011-2015 has no growth interval (2010 census -> 2015 register break) and keeps population weights.
  base     the published allocation, rebuilt here as a check of the code (must equal outputs/flows).

Outputs (outputs/partB/alloc_robust/)
  {base,pure,growth}/mdis_old_core_flows.csv, mdis_old_core_pop.csv   same layout as outputs/flows
  allocation_robust.txt, allocation_robust_models.csv
Run with ArcGIS Pro Python:  propy.bat code\\04_partB\\allocation_robust.py   ("models" skips the rebuild)
"""
import os
import sqlite3
import sys

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

HERE = os.path.dirname(os.path.abspath(__file__))
CODE = os.path.dirname(HERE)
for p in (CODE, os.path.join(CODE, "02_grid"), os.path.join(CODE, "05_flows"), HERE):
    sys.path.insert(0, p)
import paths

sys.stdout.reconfigure(encoding="utf-8")
GRID = os.path.join(paths.WORK, "grid100")
MDIS = os.path.join(paths.WORK, "flows", "mdis")
OUT = os.path.join(paths.OUTPUTS, "partB", "alloc_robust")
PURE = 0.8
PARTS = ["old", "zone", "new", "rest"]
VARIANTS = ["base", "pure", "growth"]
INTERVALS = [(2000, 2005), (2005, 2010), (2015, 2019), (2019, 2020), (2020, 2021), (2021, 2022), (2022, 2023),
             (2023, 2024)]


def interval(y):
    if y <= 2005:
        return (2000, 2005)
    if y <= 2010:
        return (2005, 2010)
    if y <= 2015:
        return None
    if y <= 2019:
        return (2015, 2019)
    return (min(y, 2024) - 1, min(y, 2024))


def growth_2020():
    """Annual change of residents by part per SGIS 2020 행정동 for each interval, and residents at its end."""
    from dong_class import dong_raster, sgis
    a = np.load(os.path.join(GRID, "l1_2009.npz"))
    x0, y0 = int(a["x0"]), int(a["y0"])
    shape = a["urb"].shape
    zone = np.load(os.path.join(GRID, "newcity_zone.npz"))["zone"] > 0
    h00 = sgis("house", 2000, shape, na=0)
    old = ((a["urb"] >= 50) & (h00 >= 5) & ~zone).ravel()
    did, codes = dong_raster(x0, y0, *shape)
    lab = did.ravel().astype(np.int64)
    k = len(codes) + 1
    idx = [c for c, _ in codes]
    pops = {y: sgis("pop", y, shape).ravel().astype(np.float64) for y in sorted({y for i in INTERVALS for y in i})}
    by = lambda w: np.bincount(lab, weights=w, minlength=k)[1:]
    out = {}
    for t0, t1 in INTERVALS:
        new = ((h00 < 5) & (sgis("house", t1, shape, na=0) >= 5) & ~zone).ravel()
        n = t1 - t0
        d = {"old": by((pops[t1] - pops[t0]) * old) / n, "zone": by((pops[t1] - pops[t0]) * zone.ravel()) / n,
             "new": by((pops[t1] - pops[t0]) * new) / n}
        d["rest"] = by(pops[t1] - pops[t0]) / n - d["old"] - d["zone"] - d["new"]
        d["P"] = by(pops[t1])
        out[(t0, t1)] = pd.DataFrame(d, index=idx)
        print("growth", t0, t1, flush=True)
    return out


def code_growth(sh, gr):
    """Annual change of residents by part per (year, cd) from the 2020 행정동 changes."""
    xw = pd.read_csv(os.path.join(MDIS, "dong_xwalk.csv"), dtype={"cd": str, "adm_cd2020": str})
    xw = xw.merge(sh[["year", "cd", "pop"]], on=["year", "cd"], how="left")
    rows = []
    for y, g in xw.groupby("year"):
        iv = interval(int(y))
        if iv is None:
            continue
        t = gr[iv].reindex(g.adm_cd2020)
        frac = np.divide((g["pop"].fillna(0) * g.pop_w).values, t.P.values, out=np.zeros(len(g)),
                         where=t.P.values > 0).clip(0, 1)
        r = pd.DataFrame({p: t[p].fillna(0).values * frac for p in PARTS})
        r["year"], r["cd"] = y, g.cd.values
        rows.append(r.groupby(["year", "cd"], as_index=False)[PARTS].sum())
    return pd.concat(rows, ignore_index=True)


def growth_shares(sh, cg, con):
    """Destination (in-move) and origin (out-move) shares under growth first."""
    io = pd.read_sql("SELECT year, in_cd cd, SUM(pers) n FROM flows_dong WHERE in_cd <> out_cd GROUP BY year, in_cd",
                     con)
    oo = pd.read_sql("SELECT year, out_cd cd, SUM(pers) n FROM flows_dong WHERE in_cd <> out_cd GROUP BY year, out_cd",
                     con)
    res = {}
    for side, mv, sign in [("d", io, 1), ("o", oo, -1)]:
        s = sh.merge(cg, on=["year", "cd"], how="left", suffixes=("", "_g")).merge(mv, on=["year", "cd"], how="left")
        g = np.column_stack([(sign * s[f"{p}_g"].fillna(0)).clip(lower=0) for p in PARTS])
        n = s.n.fillna(0).values
        tot = g.sum(axis=1)
        c = np.divide(n, tot, out=np.zeros(len(s)), where=tot > 0).clip(max=1)
        first = g * c[:, None]
        left = np.divide(n - first.sum(axis=1), n, out=np.ones(len(s)), where=n > 0)
        base = s[PARTS].values
        w = np.divide(first, n[:, None], out=np.zeros_like(first), where=n[:, None] > 0) + base * left[:, None]
        t = s.copy()
        t[PARTS] = np.where(np.isfinite(w), w, base)
        res[side] = t[sh.columns]
    return res["o"], res["d"]


def year_flows(con, y, sho, shd, pure=False):
    """flows_old_core_mdis.year_flows with separate origin and destination shares and the pure filter."""
    from flows_old_core_mdis import DO, SIDO_NOW, VALS, outside
    f = pd.read_sql(f"SELECT out_cd, in_cd, {', '.join('SUM(' + v + ') ' + v for v in VALS)} FROM flows_dong "
                    f"WHERE year = {y} AND in_cd <> out_cd GROUP BY out_cd, in_cd", con)
    o = sho[sho.year == y].set_index("cd").add_prefix("o_").reindex(f.out_cd)
    d = shd[shd.year == y].set_index("cd").add_prefix("d_").reindex(f.in_cd)
    f = pd.concat([f.reset_index(drop=True), o.reset_index(drop=True), d.reset_index(drop=True)], axis=1)
    f["o_sido"] = f.o_sido.fillna(f.out_cd.str[:2].replace(SIDO_NOW))
    f["d_sido"] = f.d_sido.fillna(f.in_cd.str[:2].replace(SIDO_NOW))
    f[["o_SG_ID", "d_SG_ID"]] = f[["o_SG_ID", "d_SG_ID"]].fillna(0).astype(int)
    op = f.o_pure.fillna(False).astype(bool) if pure else pd.Series(True, index=f.index)
    dp = f.d_pure.fillna(False).astype(bool) if pure else pd.Series(True, index=f.index)
    rows = []
    sel = f.o_sido.isin(DO) & (f.o_SG_ID > 0)
    same = f.d_SG_ID == f.o_SG_ID
    inside = f[sel & same & op]
    inside_d = f[sel & same & dp]
    ex = f[sel & ~same & op]
    cls = [outside(a, b, c > 0) for a, b, c in zip(ex.o_sido, ex.d_sido, ex.d_SG_ID)]
    for po in PARTS:
        for pd_ in PARTS:
            # the old-core end decides: moves into the old core need a pure destination, all others a pure origin
            src = inside_d if pd_ == "old" and po != "old" else inside
            ww = (src[f"o_{po}"] * src[f"d_{pd_}"]).values[:, None]
            rows.append(pd.DataFrame(src[VALS].values * ww, columns=VALS).assign(
                SG_ID=src.o_SG_ID.values, sido=src.o_sido.values, side="out", part=po, other=pd_))
        rows.append(pd.DataFrame(ex[VALS].values * ex[f"o_{po}"].values[:, None], columns=VALS).assign(
            SG_ID=ex.o_SG_ID.values, sido=ex.o_sido.values, side="out", part=po, other=cls))
    inn = f[f.d_sido.isin(DO) & (f.d_SG_ID > 0) & ~same & dp]
    cls = [outside(b, a, c > 0) for a, b, c in zip(inn.o_sido, inn.d_sido, inn.o_SG_ID)]
    for pd_ in PARTS:
        rows.append(pd.DataFrame(inn[VALS].values * inn[f"d_{pd_}"].values[:, None], columns=VALS).assign(
            SG_ID=inn.d_SG_ID.values, sido=inn.d_sido.values, side="in", part=pd_, other=cls))
    r = pd.concat(rows, ignore_index=True)
    r = r.groupby(["SG_ID", "sido", "side", "part", "other"], as_index=False)[VALS].sum()
    r.insert(0, "year", y)
    return r


def build():
    from flows_old_core_mdis import DO, VALS, shares
    sh = shares()
    sh["pure"] = sh[PARTS].max(axis=1) >= PURE
    names = sh[sh.SG_ID > 0].groupby("SG_ID").sigun.agg(lambda s: s.mode().iat[0])
    con = sqlite3.connect(os.path.join(MDIS, "moves_mdis.sqlite"))
    only = [a[5:] for a in sys.argv[1:] if a.startswith("only=")]
    gro = grd = None
    if not only or "growth" in only:
        gro, grd = growth_shares(sh, code_growth(sh, growth_2020()), con)
    spec = {"base": (sh, sh, False), "pure": (sh, sh, True), "growth": (gro, grd, False)}
    for v, (so, sd, pure) in spec.items():
        if only and v not in only:
            continue
        os.makedirs(os.path.join(OUT, v), exist_ok=True)
        res = [year_flows(con, int(y), so, sd, pure) for y in sorted(sh.year.unique())]
        r = pd.concat(res, ignore_index=True)
        r.insert(2, "sigun", r.SG_ID.map(names))
        r.insert(4, "do", r.sido.map(DO))
        r = r.drop(columns="sido")
        r[VALS] = r[VALS].round(2)
        r.to_csv(os.path.join(OUT, v, "mdis_old_core_flows.csv"), index=False, encoding="utf-8-sig")
        sp = sh[sh.sido.isin(DO) & (sh.SG_ID > 0) & (sh.pure | (not pure))].copy()
        for p in PARTS:
            sp[p] = sp[p] * sp["pop"]
        sp.groupby(["year", "SG_ID"])[PARTS].sum().round().reset_index().to_csv(
            os.path.join(OUT, v, "mdis_old_core_pop.csv"), index=False, encoding="utf-8-sig")
        print(v, "done", flush=True)


def stars(p):
    return "***" if p < 0.01 else "**" if p < 0.05 else "*" if p < 0.1 else ""


def main():
    if "models" not in sys.argv[1:]:
        build()
    import flows_supply_panel as fsp
    import same_dong_bound as sdb
    lines, mrows = [], []

    def say(s=""):
        print(s)
        lines.append(s)

    per = lambda y: f"{(y - 1) // 5 * 5 + 1}-{(y - 1) // 5 * 5 + 5}"
    pub_dir = os.path.join(paths.OUTPUTS, "flows")
    # the replication package carries no rebuilt base: it equals the published flows (checked when it is rebuilt)
    vdir = lambda v: os.path.join(OUT, v) if v != "base" or os.path.isdir(os.path.join(OUT, v)) else pub_dir
    pub = pd.read_csv(os.path.join(pub_dir, "mdis_old_core_flows.csv"))
    reb = pd.read_csv(os.path.join(vdir("base"), "mdis_old_core_flows.csv"))
    key = ["year", "SG_ID", "side", "part", "other"]
    dif = pub.groupby(key).pers.sum().sub(reb.groupby(key).pers.sum(), fill_value=0).abs().max()
    say(f"재구성 점검 (base = 게재 배분): 행 {len(pub):,} / {len(reb):,}, 키별 pers 최대 차이 {dif:.2f}")
    OUTS = ("same_do", "metro", "capital", "elsewhere", "unknown")
    gr_ = pd.read_csv(os.path.join(OUT, "growth", "mdis_old_core_flows.csv"))
    sgf = lambda r: pd.concat([r[r.side == "in"].groupby(["SG_ID", "year"]).pers.sum(),
                               r[(r.side == "out") & r.other.isin(OUTS)].groupby(["SG_ID", "year"]).pers.sum()],
                              axis=1).fillna(0)
    say(f"시군 경계를 넘는 전입·전출(시군 단위 흐름): base와 growth의 시군-연도별 최대 차이 "
        f"{(sgf(pub) - sgf(gr_)).abs().max().max():.2f}명\n")

    fl = {v: pd.read_csv(os.path.join(vdir(v), "mdis_old_core_flows.csv")) for v in VARIANTS}
    pop = {v: pd.read_csv(os.path.join(vdir(v), "mdis_old_core_pop.csv")) for v in VARIANTS}
    o_all = fl["base"][(fl["base"].side == "out") & (fl["base"].part == "old") & (fl["base"].other != "old")]
    o_pure = fl["pure"][(fl["pure"].side == "out") & (fl["pure"].part == "old") & (fl["pure"].other != "old")]
    say(f"순수 읍면동 기준: 한 부분이 주민의 {PURE:.0%} 이상")
    say(f"  원도심 전출(원도심끼리 제외) 가운데 순수 표본에 남은 비중: {o_pure.pers.sum() / o_all.pers.sum():.1%}")
    say(f"  원도심 인구 가운데 순수 읍면동 비중(2021-25 평균): "
        f"{pop['pure'][pop['pure'].year > 2020].old.sum() / pop['base'][pop['base'].year > 2020].old.sum():.1%}\n")

    # H1: destination shares; H2/H3: children to new + zone, youth to the capital region
    say("H1 원도심 전출 행선지 비중 (원도심끼리 제외, %)")
    order = ["zone", "new", "rest", "same_do", "metro", "capital", "elsewhere", "unknown"]
    for v in VARIANTS:
        r = fl[v][(fl[v].side == "out") & (fl[v].part == "old") & (fl[v].other != "old")]
        t = r.assign(period=r.year.map(per)).pivot_table(index="period", columns="other", values="pers",
                                                        aggfunc="sum")
        t = t[[c for c in order if c in t]]
        say(f"-- {v}")
        say((t.div(t.sum(axis=1), axis=0) * 100).round(1).to_string())
    say("\nH2·H3 연령별 (원도심끼리 제외, %): 0-14세 -> 신규지+신도시, 15-24세 -> 신규지+신도시, 15-24세 -> 수도권")
    for v in VARIANTS:
        r = fl[v][(fl[v].side == "out") & (fl[v].part == "old") & (fl[v].other != "old")]
        r = r.assign(period=r.year.map(per))
        tot = r.groupby("period")[["a00_14", "a15_24"]].sum()
        nz = r[r.other.isin(["new", "zone"])].groupby("period")[["a00_14", "a15_24"]].sum()
        cap = r[r.other == "capital"].groupby("period").a15_24.sum()
        say(f"-- {v}")
        say(pd.DataFrame({"child_new": nz.a00_14 / tot.a00_14 * 100, "youth_new": nz.a15_24 / tot.a15_24 * 100,
                          "youth_capital": cap / tot.a15_24 * 100}).round(1).to_string())

    # compact table for Supplementary Table S12
    srows = []
    A = ["a00_14", "a15_24", "a25_39", "a40_64", "a65p"]
    for v in VARIANTS:
        r = fl[v][(fl[v].side == "out") & (fl[v].part == "old") & (fl[v].other != "old")]
        r = r.assign(period=r.year.map(per))
        tot = r.groupby("period")[["pers"] + A].sum()
        by = lambda m: r[m].groupby("period")[["pers"] + A].sum().reindex(tot.index, fill_value=0) / tot * 100
        nz, cap, new = by(r.other.isin(["new", "zone"])), by(r.other == "capital"), by(r.other == "new")
        dest = r.groupby(["period", "other"]).pers.sum().unstack()
        for p in tot.index:
            srows += [[v, p, "new", new.loc[p, "pers"]], [v, p, "capital", cap.loc[p, "pers"]],
                      [v, p, "new_rank1", float(dest.loc[p].idxmax() == "new")],
                      [v, p, "child_newzone", nz.loc[p, "a00_14"]], [v, p, "youth_newzone", nz.loc[p, "a15_24"]],
                      [v, p, "child_newzone_highest", float(nz.loc[p, A].idxmax() == "a00_14")],
                      [v, p, "youth_newzone_lowest", float(nz.loc[p, A].idxmin() == "a15_24")],
                      [v, p, "youth_capital", cap.loc[p, "a15_24"]],
                      [v, p, "youth_capital_highest", float(cap.loc[p, A].idxmax() == "a15_24")]]
    shares_ = pd.DataFrame(srows, columns=["variant", "period", "measure", "value"])

    say("\nH1 원도심 순이동 (연평균, 명): 전체, 같은 시군 신규지 상대, 수도권 상대; 천 명당")
    for v in VARIANTS:
        r = fl[v].assign(period=fl[v].year.map(per))
        out = r[(r.side == "out") & (r.part == "old") & (r.other != "old")]
        inn = pd.concat([r[(r.side == "out") & (r.other == "old") & (r.part != "old")].assign(src=lambda d: d.part),
                         r[(r.side == "in") & (r.part == "old")].assign(src=lambda d: d.other)])
        net = (inn.groupby(["period", "src"]).pers.sum()
               .sub(out.assign(src=out.other).groupby(["period", "src"]).pers.sum(), fill_value=0)).unstack() / 5
        op = pop[v].assign(period=pop[v].year.map(per)).groupby(["period", "year"]).old.sum().groupby("period").mean()
        for p in net.index:
            shares_.loc[len(shares_)] = [v, p, "net_per_1000", net.sum(axis=1)[p] / op[p] * 1000]
            shares_.loc[len(shares_)] = [v, p, "net_new_per_1000", net["new"][p] / op[p] * 1000]
            shares_.loc[len(shares_)] = [v, p, "net_capital_per_1000", net["capital"][p] / op[p] * 1000]
        say(f"-- {v}")
        say(pd.DataFrame({"net_total": net.sum(axis=1).round(0), "net_new": net["new"].round(0),
                          "net_capital": net["capital"].round(0),
                          "per_1000": (net.sum(axis=1) / op * 1000).round(1)}).to_string())

    # H4: supply panel on each allocation
    sp = pd.read_csv(os.path.join(paths.OUTPUTS, "partB", "supply_panel.csv"))
    sp = sp[(sp.defn == "new") & (sp.sigun != "세종시")]
    grid = pd.read_csv(os.path.join(paths.OUTPUTS, "partB", "same_dong_bound_grid.csv"))
    first = {k: min(v) for k, v in fsp.MDIS_YEARS.items()}
    say("\nH4 공급 위치 패널 (시군 FE + 권역x기간 FE, 시군 군집). 천 명당 연. 계수(표준오차)")
    for v in VARIANTS:
        fsp.FLOWS = sdb.FLOWS = vdir(v)
        f = fsp.flow_panel()
        df = sp.merge(f, on=["SG_ID", "period"], how="inner")
        if v == "pure":
            pb, pp = (pop[x].set_index(["year", "SG_ID"]).old for x in ("base", "pure"))
            ratio = [pp.get((first[p], i), 0) / pb.get((first[p], i), np.nan) for p, i in zip(df.period, df.SG_ID)]
            df["den"] = df.old_pop0 * np.array(ratio)
            df = df[df.den >= 500]
        else:
            df["den"] = df.old_pop0
        k = 1000 / df.den
        ys = {"net_old": df.net_old * k, "out_new": df.out_new * k, "in_outside": df.in_outside * k,
              "out_outside": df.out_outside * k}
        if v != "pure":
            d = grid.merge(f[["SG_ID", "period", "net_old"]].merge(sdb.new_flows(), on=["SG_ID", "period"],
                                                                     how="left"), on=["SG_ID", "period"])
            d["net_new"] = d.net_new.fillna(0)
            d["r_old"] = d.old1 - d.old0 - d.n * d.net_old
            d["r_new"] = d.new1 - d.new0 - d.n * d.net_new
            share = np.where(d.new1 - d.new0 > 0, (d.dnew_mixed / (d.new1 - d.new0)).clip(0, 1), 0)
            d["h_ub"] = np.minimum(d.r_new.clip(lower=0), (-d.r_old).clip(lower=0))
            d["h_ub2"] = np.minimum((d.r_new * share).clip(lower=0), (-d.r_old).clip(lower=0))
            df = df.merge(d[["SG_ID", "period", "n", "h_ub", "h_ub2"]], on=["SG_ID", "period"], how="left")
            k = 1000 / df.den
            ys = {y: s.values for y, s in ys.items()}
            ys["net_old_ub"] = ((df.net_old - df.h_ub / df.n) * k).values
            ys["net_old_ub2"] = ((df.net_old - df.h_ub2 / df.n) * k).values
        say(f"\n-- {v}: 시군 {df.SG_ID.nunique()}, 시군-기간 {len(df)}")
        for sample, g0 in [("전 기간", df), ("등록센서스", df[df.t0 >= 2015])]:
            tab = {}
            for y, s in ys.items():
                g = g0.assign(yy=np.asarray(s)[g0.index.map(df.index.get_loc)]).dropna(subset=["yy"])
                m = smf.ols(f"yy ~ {fsp.S} + C(SG_ID) + C(rp)", data=g).fit(cov_type="cluster",
                                                                            cov_kwds={"groups": g.SG_ID})
                tab[y] = {t: f"{m.params[t]:+.2f}{stars(m.pvalues[t])} ({m.bse[t]:.2f})"
                          for t in ["s_zone", "s_b1", "s_b2", "s_b3"]}
                for t in ["s_old", "s_zone", "s_b1", "s_b2", "s_b3", "s_b4"]:
                    mrows.append([v, sample, y, t, m.params[t], m.bse[t], m.pvalues[t], int(m.nobs)])
            say(f"   [{sample}]")
            say(pd.DataFrame(tab).T.to_string())
    shares_.to_csv(os.path.join(OUT, "allocation_robust_shares.csv"), index=False, encoding="utf-8-sig")
    pd.DataFrame(mrows, columns=["variant", "sample", "y", "term", "coef", "se", "p", "n"]).to_csv(
        os.path.join(OUT, "allocation_robust_models.csv"), index=False, encoding="utf-8-sig")
    with open(os.path.join(OUT, "allocation_robust.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
