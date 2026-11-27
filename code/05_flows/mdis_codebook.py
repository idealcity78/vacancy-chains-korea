"""Reference tables for the MDIS 국내인구이동통계 microdata (2001-2025): code list and observed values.

The download holds the data only (no layout or code file), so this script documents what the records contain:
  1. mdis_dong_codes.csv   every 10-digit 행정기관코드 in the MDIS records (전입지 or 전출지), with the name, creation and
                           abolition date from 행정안전부 KIKcd_H (말소코드 포함), the years it appears in MDIS and the
                           number of moving households in and out
  2. mdis_values.csv       for each year and each coded field (전입사유, 세대주관계, 성별 of the first mover), the
                           count of records per value; plus age range and persons per record
Both go to data_work/flows/mdis/codebook/. The description of the fields is docs/mdis_codebook.md.

Inputs  data_work/flows/mdis/records/{year}.parquet (build_mdis_db.py), moves_mdis.sqlite (codes table),
        data_raw/admin_codes/mois_jscode*/extract/*/KIKcd_H*.xlsx
Run with ArcGIS Pro Python:  propy.bat code\\05_flows\\mdis_codebook.py
"""
import glob
import os
import sqlite3
import sys

import pandas as pd
import pyarrow.parquet as pq

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths

sys.stdout.reconfigure(encoding="utf-8")
MDIS = os.path.join(paths.WORK, "flows", "mdis")
OUT = os.path.join(MDIS, "codebook")
KIK = glob.glob(os.path.join(paths.RAW, "admin_codes", "mois_jscode*", "extract", "*", "KIKcd_H*.xlsx"))
YEARS = range(2001, 2026)
CODED = {"reason": "전입사유", "rel1": "세대주관계(전입자 1)", "sex1": "성별(전입자 1)"}


def codes():
    if len(KIK) != 1:
        raise SystemExit(f"expected one KIKcd_H xlsx, found {KIK}")
    h = pd.read_excel(KIK[0], dtype=str)
    h.columns = ["cd", "sido", "sgg", "emd", "created", "abolished"]
    con = sqlite3.connect(os.path.join(MDIS, "moves_mdis.sqlite"))
    c = pd.read_sql("SELECT cd, first_year, last_year, hh_in, hh_out FROM codes", con)
    yrs = pd.read_sql("SELECT year, in_cd AS cd FROM flows_dong UNION SELECT year, out_cd FROM flows_dong", con)
    con.close()
    c["years_seen"] = c.cd.map(yrs.groupby("cd").year.nunique())
    d = c.merge(h, on="cd", how="left")
    d["sgg_cd"] = d.cd.str[:5]
    return d[["cd", "sgg_cd", "sido", "sgg", "emd", "created", "abolished", "first_year", "last_year", "years_seen",
              "hh_in", "hh_out"]].sort_values("cd")


def values():
    rows = []
    for y in YEARS:
        t = pq.read_table(os.path.join(MDIS, "records", f"{y}.parquet"),
                          columns=["reason", "sex1", "age1"] + [f"rel{i}" for i in range(1, 11)]).to_pandas()
        for f, label in CODED.items():
            for v, n in t[f].value_counts(dropna=False).sort_index().items():
                rows.append([y, f, label, "" if pd.isna(v) else int(v), int(n)])
        persons = t[[f"rel{i}" for i in range(1, 11)]].notna().sum(axis=1)
        for v, n in persons.value_counts().sort_index().items():
            rows.append([y, "persons", "전입자 수(신고 1건당)", int(v), int(n)])
        a = t.age1.dropna()
        rows += [[y, "age1", "만나이(전입자 1) 최솟값", "min", int(a.min())],
                 [y, "age1", "만나이(전입자 1) 최댓값", "max", int(a.max())],
                 [y, "age1", "만나이(전입자 1) 결측", "missing", int(t.age1.isna().sum())]]
        print(y, len(t))
    return pd.DataFrame(rows, columns=["year", "field", "label", "value", "records"])


def main():
    os.makedirs(OUT, exist_ok=True)
    d = codes()
    d.to_csv(os.path.join(OUT, "mdis_dong_codes.csv"), index=False, encoding="utf-8-sig")
    print(f"codes: {len(d)}, without a KIKcd_H name: {int(d.emd.isna().sum())}")
    v = values()
    v.to_csv(os.path.join(OUT, "mdis_values.csv"), index=False, encoding="utf-8-sig")


if __name__ == "__main__":
    main()
