"""Inferensi cold-start dari embedding film, tanpa training model BPR ulang.

Sama dengan fungsi cold_start_recommend() pada notebook Enhanced.
"""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import pandas as pd


class ColdStartBPR:
    def __init__(self, catalog: pd.DataFrame, root: Path):
        emb_path = root/'model_artifacts'/'item_embeddings.npy'
        self.q = np.asarray(np.load(emb_path), dtype=np.float64)
        self.catalog = catalog
        if self.q.ndim != 2 or len(self.q) != len(catalog):
            raise ValueError(f'Jumlah embedding ({len(self.q)}) dan katalog ({len(catalog)}) berbeda.')
        if not np.isfinite(self.q).all():
            raise ValueError('Embedding mengandung NaN/Inf.')
        self.slug_to_index = dict(zip(catalog['film_slug'].tolist(), catalog['film_index'].tolist()))
        reference = root/'model_artifacts'/'film_catalog.csv'
        if reference.is_file():
            ref = pd.read_csv(reference).sort_values('film_index').reset_index(drop=True)
            if len(ref) != len(catalog) or ref['film_slug'].astype(str).tolist() != catalog['film_slug'].tolist():
                raise ValueError('film_catalog.csv dan catalog_app.parquet memiliki urutan film berbeda.')
        manifest = root/'model_artifacts'/'manifest.json'
        data = json.loads(manifest.read_text(encoding='utf-8')) if manifest.exists() else {}
        self.method = data.get('cold_start_strategy_selected_on_validation','adapted_embedding')
        if self.method not in ('adapted_embedding','mean_embedding'):
            raise ValueError(f'Strategi cold-start tidak dikenal: {self.method}')
        self.trained_sampler = data.get('sampling_selected_on_validation','adaptive')

    def recommend(self, favorite_slugs: list[str], k: int = 10, seed: int = 42,
                  steps: int = 100, lr: float = .05, reg: float = .001,
                  exclude_slugs: list[str] | None = None) -> pd.DataFrame:
        """exclude_slugs: film yang tidak boleh direkomendasikan (mis. seluruh riwayat train user)."""
        slugs = list(dict.fromkeys(favorite_slugs))
        missing = set(slugs)-set(self.slug_to_index)
        if missing:
            raise ValueError(f'Film favorit tidak tercantum dalam model: {sorted(missing)[:3]}')
        liked = np.array(sorted([self.slug_to_index[s] for s in slugs]),dtype=np.int64)
        if len(liked) < 1 or len(liked) >= len(self.q):
            raise ValueError('Perlu film favorit dan kandidat rekomendasi.')
        p = self.q[liked].mean(axis=0).copy()
        if self.method == 'adapted_embedding':
            rng = np.random.default_rng(seed)
            available = np.setdiff1d(np.arange(len(self.q)),liked,assume_unique=True)
            for _ in range(steps):
                sampled = rng.choice(available,size=len(liked),replace=True)
                delta = self.q[liked]-self.q[sampled]
                z = np.clip(delta@p,-50,50)
                coeff = 1.0/(1.0+np.exp(z))
                grad = -(coeff[:,None]*delta).mean(axis=0)+2*reg*p
                p -= lr*grad
        scores = self.q@p
        scores[liked] = -np.inf
        if exclude_slugs:
            ex = np.array([self.slug_to_index[x] for x in set(exclude_slugs) if x in self.slug_to_index],dtype=np.int64)
            scores[ex] = -np.inf
        n = min(k,int(np.isfinite(scores).sum()))
        top = np.argsort(-scores,kind='stable')[:n]
        return self.catalog.iloc[top].assign(score=scores[top],rank=range(1,n+1)).reset_index(drop=True)


def demo_recommend(catalog: pd.DataFrame, selected: list[str], k: int = 10) -> pd.DataFrame:
    """Hanya untuk mode contoh, diberi label di UI; tidak diklaim sebagai BPR."""
    out = catalog[~catalog.film_slug.isin(selected)].copy()
    return out.sort_values(['mean_rating','num_ratings'],ascending=False,na_position='last').head(k).reset_index(drop=True)