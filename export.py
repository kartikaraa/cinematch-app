"""Export sampel user dari dataset Letterboxd (Hugging Face) ke data/ratings.csv (hemat memori)."""
from pathlib import Path
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq
from huggingface_hub import hf_hub_download

# ---------- pengaturan ----------
HF_REPO_ID      = "titouann/letterboxd-140M-movies-ratings-2026"
HF_RATINGS_FILE = "data/ratings.parquet"
APP_DIR         = Path(__file__).resolve().parent   # folder tempat export.py berada
N_USERS         = 50
MIN_LIKED       = 3
POS_THRESHOLD   = 4.0
HASH_MOD        = 100      # ambil ~1/100 user dulu (kecilkan angka ini kalau hasilnya kurang dari N_USERS)
BATCH_SIZE      = 2_000_000
SEED            = 42
# --------------------------------

catalog = pd.read_csv(APP_DIR / "model_artifacts" / "film_catalog.csv")
slug_arr = pa.array(catalog["film_slug"].astype(str).unique())

path = hf_hub_download(HF_REPO_ID, HF_RATINGS_FILE, repo_type="dataset")
pf = pq.ParquetFile(path)
print("Total baris ratings:", f"{pf.metadata.num_rows:,}")

parts, seen = [], 0
for batch in pf.iter_batches(batch_size=BATCH_SIZE, columns=["user_id", "film_slug", "rating"]):
    seen += batch.num_rows
    tbl = pa.Table.from_batches([batch])
    tbl = tbl.filter(pc.is_in(tbl["film_slug"], value_set=slug_arr))   # hanya film katalog
    df = tbl.to_pandas()
    if df.empty:
        continue
    h = pd.util.hash_pandas_object(df["user_id"], index=False)
    parts.append(df[(h % HASH_MOD) == 0])                              # sampel user per batch
    print(f"  diproses {seen:,} baris", end="\r")

df = pd.concat(parts, ignore_index=True)
df["rating"] = pd.to_numeric(df["rating"], errors="coerce")
df = df.dropna(subset=["rating"])
print(f"\nBaris sampel: {len(df):,} | user: {df['user_id'].nunique():,}")

liked = df[df["rating"] >= POS_THRESHOLD].groupby("user_id").size()
eligible = liked[liked >= MIN_LIKED].index.to_series()
if eligible.empty:
    raise SystemExit("Tidak ada user yang memenuhi syarat. Kecilkan HASH_MOD atau MIN_LIKED.")
chosen = eligible.sample(min(N_USERS, len(eligible)), random_state=SEED)

out = df[df["user_id"].isin(chosen)][["user_id", "film_slug", "rating"]]
dest = APP_DIR / "data" / "ratings.csv"
dest.parent.mkdir(parents=True, exist_ok=True)
out.to_csv(dest, index=False)
print(f"Tersimpan: {dest} | {out['user_id'].nunique()} user, {len(out):,} baris")