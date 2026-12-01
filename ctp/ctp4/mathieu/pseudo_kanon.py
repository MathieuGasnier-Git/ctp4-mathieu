# CTP 4 - Exercise 3: pseudonymisation is not anonymisation
import hashlib
import hmac
import os
import re
from pathlib import Path

import pandas as pd
import psycopg2

KIT_DIR = Path(os.environ.get("SHOPFAST_KIT_DIR", Path.home() / "Desktop/CTP 4/shopfast-kit"))
SECRET = os.environ["SHOPFAST_HMAC_SECRET"]

c = pd.read_csv(KIT_DIR / "data" / "customers.csv", dtype=str).drop_duplicates()

# drop customers already erased (Ex 4), so every number below matches the live database
con = psycopg2.connect(host="localhost", port=int(os.environ.get("SHOPFAST_PG_PORT", "5432")),
                        dbname="shopfast", user="shopfast_admin", password="shopfast_admin")
cur = con.cursor()
cur.execute("select customer_id from raw.customers")
live_ids = {row[0] for row in cur.fetchall()}
con.close()
c = c[c["customer_id"].isin(live_ids)]

c["email"] = c["email"].str.strip().str.lower()
c = c[c["email"].notna()]

# ---------- Part A ----------
c["email_sha256"] = c["email"].map(lambda e: hashlib.sha256(e.encode()).hexdigest())
# TODO A1: HMAC with a secret key instead of a plain hash
c["email_hmac"] = c["email"].map(lambda e: hmac.new(SECRET.encode(), e.encode(), hashlib.sha256).hexdigest())

leaked = pd.read_csv(KIT_DIR / "data" / "marketing_campaign_export.csv", dtype=str)
lookup = {hashlib.sha256(e.strip().lower().encode()).hexdigest(): e for e in leaked["email"].dropna()}
reid_plain = c["email_sha256"].map(lookup).notna().sum()
print(f"Part A - re-identified with a list of {len(lookup)} emails: plain SHA-256 = {reid_plain}")

# TODO A2: same attack on email_hmac
reid_hmac = c["email_hmac"].map(lookup).notna().sum()
print(f"Part A - re-identified with the same list, keyed HMAC = {reid_hmac}")

# ---------- Part B ----------
c["birth_year"] = c["birth_date"].map(lambda v: int(re.search(r"(\d{4})", str(v)).group(1)) if re.search(r"(\d{4})", str(v)) else None)

qi = ["postal_code", "birth_year", "loyalty_tier"]
k = c.groupby(qi)["customer_id"].transform("count")
print(f"Part B - {int((k == 1).sum())} of {len(c)} rows are unique (k=1) on {qi}")

# TODO B1: generalise - postal code -> department, birth year -> decade
c["department"] = c["postal_code"].str.zfill(5).str[:2]
c["birth_decade"] = (c["birth_year"] // 10) * 10
qi = ["department", "birth_decade", "loyalty_tier"]
k = c.groupby(qi)["customer_id"].transform("count")
print(f"Part B - {int((k == 1).sum())} of {len(c)} rows are unique (k=1) on {qi}")

# TODO B2: generalise more - country instead of department
qi = ["country", "birth_decade", "loyalty_tier"]
k = c.groupby(qi)["customer_id"].transform("count")
print(f"Part B - {int((k == 1).sum())} of {len(c)} rows are unique (k=1) on {qi}")
print(f"Part B - {int((k >= 5).sum())} of {len(c)} rows already have k>=5 on {qi}")

# TODO B3: suppress rows with k < 5
before = len(c)
c = c[k >= 5]
print(f"Part B - removed {before - len(c)} of {before} rows with k<5, {len(c)} rows remain")

c[["country", "birth_decade", "loyalty_tier"]].to_csv("kanon_safe_export.csv", index=False)
