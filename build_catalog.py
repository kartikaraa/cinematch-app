"""Gabungkan katalog film yang persis mengikuti indeks model BPR dengan metadata UI.

Jalankan dari folder aplikasi setelah hasil training disalin ke model_artifacts/:
    python build_catalog.py

Input:
    model_artifacts/film_catalog.csv   (ekspor notebook BPR; sumber film_index dan film_slug)
    data/films.parquet                  (metadata Letterboxd)
    data/films_full.parquet             (poster dan sinopsis)
Output:
    data/catalog_app.parquet            (ringan; dapat di-commit ke GitHub)
    data/catalog_build_report.json      (laporan pencocokan)

Tidak menggunakan ratings.parquet; tidak mengubah urutan embedding model.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.dataset as ds
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent


def as_list(value):
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return []
    if isinstance(value, np.ndarray):
        value = value.tolist()
    if isinstance(value, (list, tuple)):
        return [str(v).strip() for v in value if v is not None and str(v).strip()]
    if isinstance(value, str):
        v = value.strip()
        if not v:
            return []
        if v.startswith('['):
            try:
                decoded = json.loads(v)
                if isinstance(decoded, list):
                    return as_list(decoded)
            except json.JSONDecodeError:
                pass
        return [v]
    return []


def nonempty(v):
    if v is None:
        return ''
    if isinstance(v, float) and np.isnan(v):
        return ''
    return str(v).strip()


def poster_url(v):
    s = nonempty(v)
    return s if s.startswith(('https://', 'http://')) else ''


def extract_letterboxd_slug(url):
    s = nonempty(url)
    if not s:
        return None
    try:
        path = urlsplit(s).path if '://' in s else s
    except ValueError:
        return None
    m = re.search(r'/film/([^/?#]+)', path, flags=re.I)
    return unquote(m.group(1)).lower() if m else None


def key_title_year(title, year):
    s = re.sub(r'\s+', ' ', nonempty(title)).casefold()
    try:
        y = int(float(year))
    except (TypeError, ValueError):
        return None
    return (s, y) if s and 1800 <= y <= 2200 else None


def load_model_catalog(path):
    if not path.is_file():
        raise FileNotFoundError(f'Katalog model belum ditemukan: {path}. Salin film_catalog.csv hasil notebook dulu.')
    df = pd.read_csv(path, dtype={'film_slug': str})
    required = {'film_index', 'film_slug', 'title'}
    if missing := required - set(df.columns):
        raise ValueError(f'Kolom wajib katalog model hilang: {sorted(missing)}')
    df['film_index'] = pd.to_numeric(df['film_index'], errors='raise').astype(int)
    df['film_slug'] = df['film_slug'].astype(str).str.strip()
    df = df.sort_values('film_index').reset_index(drop=True)
    if df['film_index'].duplicated().any() or df['film_slug'].duplicated().any():
        raise ValueError('film_index / film_slug duplikat pada katalog model.')
    if not np.array_equal(df['film_index'].to_numpy(), np.arange(len(df))):
        raise ValueError('film_index harus persis berurutan dari 0 sampai n_items-1.')
    if df['film_slug'].str.lower().duplicated().any():
        raise ValueError('film_slug duplikat setelah normalisasi huruf.')
    return df


def enrich_from_films(base, films_path):
    if not films_path.is_file():
        raise FileNotFoundError(f'Metadata Letterboxd tidak ditemukan: {films_path}')
    dataset = ds.dataset(str(films_path), format='parquet')
    fields = ['film_slug', 'title', 'year', 'genres', 'directors', 'runtime_minutes',
              'num_ratings', 'mean_rating', 'tmdb_id', 'imdb_id']
    cols = [c for c in fields if c in dataset.schema.names]
    if 'film_slug' not in cols:
        raise ValueError('films.parquet harus memiliki film_slug.')
    selected = pa.array(base['film_slug'].tolist(), type=pa.string())
    table = dataset.to_table(columns=cols, filter=ds.field('film_slug').isin(selected))
    info = table.to_pandas()
    if info['film_slug'].duplicated().any():
        raise ValueError('films.parquet memiliki film_slug duplikat dalam katalog model.')
    combined = base.set_index('film_slug')
    info = info.set_index('film_slug')
    for col in cols:
        if col == 'film_slug':
            continue
        # Prioritas metadata penuh dari films.parquet, fallback metadata ekspor notebook.
        if col in combined.columns:
            combined[col] = info[col].combine_first(combined[col])
        else:
            combined[col] = info[col]
    return combined.reset_index(), len(info)


def read_full_matches(full_path, wanted):
    if not full_path.is_file():
        raise FileNotFoundError(f'Metadata poster tidak ditemukan: {full_path}')
    file = pq.ParquetFile(full_path)
    requested = ['url', 'title', 'year', 'poster_url', 'synopsis', 'cast', 'directors']
    cols = [c for c in requested if c in file.schema_arrow.names]
    if 'url' not in cols:
        raise ValueError('films_full.parquet harus memiliki kolom url untuk pencocokan film.')

    wanted_by_slug = {s.lower(): s for s in wanted['film_slug']}
    unique_keys = {}
    duplicate_keys = set()
    for r in wanted[['film_slug', 'title', 'year']].itertuples(index=False):
        k = key_title_year(r.title, r.year)
        if k in unique_keys:
            duplicate_keys.add(k)
        elif k is not None:
            unique_keys[k] = r.film_slug
    for k in duplicate_keys:
        unique_keys.pop(k, None)

    direct, possible_fallback, ambiguous_keys = {}, {}, set()
    n_read = 0
    for batch in file.iter_batches(batch_size=4096, columns=cols):
        for record in batch.to_pylist():
            n_read += 1
            slug_key = extract_letterboxd_slug(record.get('url'))
            if slug_key in wanted_by_slug:
                slug = wanted_by_slug[slug_key]
                match = direct
            else:
                k = key_title_year(record.get('title'), record.get('year'))
                if k not in unique_keys:
                    continue
                slug = unique_keys[k]
                if k in ambiguous_keys:
                    continue
                if k in possible_fallback:
                    ambiguous_keys.add(k)
                    possible_fallback.pop(k, None)
                    continue
                possible_fallback[k] = record
                continue
            old = match.get(slug)
            completeness = lambda d: (2 if poster_url(d.get('poster_url')) else 0) + (1 if nonempty(d.get('synopsis')) else 0)
            if old is None or completeness(record) > completeness(old):
                match[slug] = record

    results = {}
    for slug, record in direct.items():
        results[slug] = (record, 'url_slug')
    for k, record in possible_fallback.items():
        slug = unique_keys[k]
        if slug not in results:
            results[slug] = (record, 'title_year')
    return results, n_read


def build(model_catalog, films, full, output, report_path):
    base = load_model_catalog(model_catalog)
    n_model = len(base)
    items = model_catalog.parent / 'item_embeddings.npy'
    if items.exists():
        n_emb = np.load(items, mmap_mode='r').shape[0]
        if n_emb != n_model:
            raise ValueError(f'Embedding memiliki {n_emb} film, tetapi katalog model {n_model}.')
    base, n_films_matched = enrich_from_films(base, films)
    matches, n_scanned = read_full_matches(full, base)

    base['poster_url'] = base['film_slug'].map(lambda slug: poster_url(matches.get(slug, ({}, ''))[0].get('poster_url')))
    base['synopsis'] = base['film_slug'].map(lambda slug: nonempty(matches.get(slug, ({}, ''))[0].get('synopsis')))
    base['cast'] = base['film_slug'].map(lambda slug: as_list(matches.get(slug, ({}, ''))[0].get('cast')))
    base['source_match'] = base['film_slug'].map(lambda slug: matches.get(slug, ({}, 'none'))[1])
    for col in ['genres', 'directors']:
        if col not in base:
            base[col] = [[] for _ in range(n_model)]
        base[col] = base[col].map(as_list)
    if 'year' not in base:
        base['year'] = pd.NA
    base['year'] = pd.to_numeric(base['year'], errors='coerce').astype('Int64')
    for col in ['mean_rating', 'num_ratings']:
        if col not in base:
            base[col] = pd.NA
        base[col] = pd.to_numeric(base[col], errors='coerce')

    columns = ['film_index', 'film_slug', 'title', 'year', 'genres', 'directors',
               'cast', 'synopsis', 'poster_url', 'mean_rating', 'num_ratings']
    for extra in ('runtime_minutes', 'tmdb_id', 'imdb_id'):
        if extra in base.columns:
            columns.append(extra)
    columns.append('source_match')
    result = base.sort_values('film_index')[columns].reset_index(drop=True)
    assert len(result) == n_model and result['film_slug'].is_unique
    assert result['film_index'].tolist() == list(range(n_model))

    output.parent.mkdir(parents=True, exist_ok=True)
    result.to_parquet(output, index=False, compression='zstd')
    report = {
        'model_films': n_model,
        'metadata_films_matched': int(n_films_matched),
        'full_records_scanned': int(n_scanned),
        'url_slug_matches': int((result['source_match'] == 'url_slug').sum()),
        'title_year_matches': int((result['source_match'] == 'title_year').sum()),
        'poster_available': int(result['poster_url'].ne('').sum()),
        'synopsis_available': int(result['synopsis'].ne('').sum()),
        'poster_missing': int(result['poster_url'].eq('').sum()),
        'output_mb': round(output.stat().st_size / 1024 / 1024, 3),
    }
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'Katalog aplikasi: {output}')
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return result, report


def main():
    p = argparse.ArgumentParser(description='Gabungkan katalog BPR dan metadata film lokal.')
    p.add_argument('--model-catalog', type=Path, default=ROOT / 'model_artifacts/film_catalog.csv')
    p.add_argument('--films', type=Path, default=ROOT / 'data/films.parquet')
    p.add_argument('--films-full', type=Path, default=ROOT / 'data/films_full.parquet')
    p.add_argument('--out', type=Path, default=ROOT / 'data/catalog_app.parquet')
    p.add_argument('--report', type=Path, default=ROOT / 'data/catalog_build_report.json')
    args = p.parse_args()
    build(args.model_catalog, args.films, args.films_full, args.out, args.report)


if __name__ == '__main__':
    main()
