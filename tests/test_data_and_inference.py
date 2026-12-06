import json
from pathlib import Path
import numpy as np
import pandas as pd
from catalog import prepare_catalog
from bpr import ColdStartBPR, demo_recommend


def test_sample_catalog_loads():
    src=Path(__file__).parents[1]/'data'/'films_sample.json'
    raw=json.loads(src.read_text(encoding='utf-8'))
    df=prepare_catalog(pd.DataFrame(raw),demo=True)
    assert len(df)==41 and df.film_slug.is_unique
    assert df.film_index.tolist()==list(range(len(df)))
    assert df['genres'].map(lambda gs:isinstance(gs,list)).all()
    assert len(demo_recommend(df,df.film_slug.tolist()[:3]))==10


def test_coldstart_can_use_more_than_five_favorites(tmp_path):
    src=Path(__file__).parents[1]/'data'/'films_sample.json'
    df=prepare_catalog(pd.DataFrame(json.loads(src.read_text(encoding='utf-8'))),demo=True)
    (tmp_path/'model_artifacts').mkdir()
    np.save(tmp_path/'model_artifacts'/'item_embeddings.npy',np.random.default_rng(123).normal(size=(len(df),16)).astype('float32'))
    (tmp_path/'model_artifacts'/'manifest.json').write_text(json.dumps({'cold_start_strategy_selected_on_validation':'adapted_embedding','sampling_selected_on_validation':'adaptive'}))
    m=ColdStartBPR(df,tmp_path)
    selected=df.film_slug.tolist()[:9]
    rec=m.recommend(selected,k=10)
    assert len(rec)==10 and not set(rec.film_slug).intersection(selected)
    assert rec['film_slug'].is_unique
    assert rec.film_index.isin(range(len(df))).all()
    assert m.recommend(selected,k=10).film_slug.tolist()==rec.film_slug.tolist()


def test_mismatch_detected(tmp_path):
    src=Path(__file__).parents[1]/'data'/'films_sample.json'
    df=prepare_catalog(pd.DataFrame(json.loads(src.read_text(encoding='utf-8'))),demo=True)
    (tmp_path/'model_artifacts').mkdir()
    np.save(tmp_path/'model_artifacts'/'item_embeddings.npy',np.zeros((len(df)-1,16),dtype='float32'))
    try:
        ColdStartBPR(df,tmp_path)
    except ValueError as e:
        assert 'Jumlah embedding' in str(e)
    else:
        raise AssertionError('Expected mismatch error')
