"""Baca katalog versi aplikasi. Urutan film_index selalu dipertahankan."""
from __future__ import annotations

import ast
from collections.abc import Mapping
import json
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent



def as_list(value) -> list[str]:
    """Ubah metadata film menjadi daftar nama."""
    if value is None:
        return []

    if isinstance(value, np.ndarray):
        value = value.tolist()

    if isinstance(value, Mapping):
        name = value.get("name") or value.get("title")
        return [str(name).strip()] if name else []

    if isinstance(value, (list, tuple, set)):
        items = []
        for v in value:
            items.extend(as_list(v))
        return list(dict.fromkeys(items))

    if isinstance(value, str):
        text = value.strip()

        if not text or text.lower() in {
            "nan", "none", "null", "[]", "{}"
        }:
            return []

        if text[0] in "[{(":
            for parser in (json.loads, ast.literal_eval):
                try:
                    return as_list(parser(text))
                except (ValueError, SyntaxError, TypeError):
                    pass
        return [text]
    return []


def prepare_catalog(df: pd.DataFrame, *, demo: bool = False) -> pd.DataFrame:
    df = df.copy()
    if demo:
        df = df.rename(columns={'id':'film_slug','rating':'mean_rating',
                                'poster':'poster_url','n_ratings':'num_ratings'})
        df.insert(0,'film_index',range(len(df)))
    required = {'film_index', 'film_slug', 'title'}
    if missing := required-set(df.columns):
        raise ValueError(f'Kolom katalog kurang: {sorted(missing)}')
    df['film_index'] = pd.to_numeric(df['film_index'],errors='raise').astype(int)
    df = df.sort_values('film_index').reset_index(drop=True)
    if df['film_index'].tolist() != list(range(len(df))):
        raise ValueError('film_index tidak berurutan 0..N-1 sesuai embedding model.')
    if df['film_slug'].isna().any() or df['film_slug'].duplicated().any():
        raise ValueError('film_slug harus terisi dan unik.')
    for c in ['genres','directors','cast']:
        if c not in df:
            df[c] = [[] for _ in range(len(df))]
        df[c] = df[c].map(as_list)
    for c in ['synopsis','poster_url']:
        if c not in df:
            df[c] = ''
        df[c] = df[c].fillna('').astype(str)
    df['title'] = df['title'].fillna('').astype(str)
    for c in ['year','mean_rating','num_ratings']:
        if c not in df:
            df[c] = np.nan
        df[c] = pd.to_numeric(df[c],errors='coerce')
    df['film_slug'] = df['film_slug'].astype(str)
    return df


def load_catalog(root: Path = ROOT) -> tuple[pd.DataFrame, bool]:
    path = root/'data'/'catalog_app.parquet'
    if path.is_file():
        return prepare_catalog(pd.read_parquet(path)), False
    sample = root/'data'/'films_sample.json'
    if sample.is_file():
        return prepare_catalog(pd.DataFrame(json.loads(sample.read_text(encoding='utf-8'))), demo=True), True
    raise FileNotFoundError('data/catalog_app.parquet belum ada. Jalankan build_catalog.py atau salin hasilnya.')
