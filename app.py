"""Cinematch | aplikasi rekomendasi film dari BPR-MF Letterboxd."""
from __future__ import annotations
import html
from pathlib import Path
from urllib.parse import urlsplit

import pandas as pd
import streamlit as st

import re
import json
import requests
from io import BytesIO
from PIL import Image, ImageOps

from bpr import ColdStartBPR, demo_recommend
from catalog import load_catalog
from styles import CSS

ROOT = Path(__file__).resolve().parent
NAV = ('Rekomendasi','Jelajah','Favorit','Watchlist','Tentang Model')
PAGE_SIZE = 15
RATING_FILES = ('ratings.csv','ratings.parquet','interactions.csv','interactions.parquet','reviews.csv')
FAV_FROM_USER_MAX = 10   # maks. film favorit yang diambil dari satu pengguna dataset
FAV_MIN_RATING = 4.0     # rating minimal agar dianggap "disukai" (juga ambang relevan di test)
EVAL_TEST_RATIO = 0.2    # porsi riwayat user yang disembunyikan sebagai test
EVAL_SEED = 42

st.set_page_config(page_title='Cinematch', page_icon='🎞️', layout='wide', initial_sidebar_state='collapsed')
st.markdown(CSS, unsafe_allow_html=True)
st.markdown("""
<style>
.cm-film-poster{position:relative}
.cm-poster-fallback{position:absolute;inset:0;width:100%;height:100%;box-sizing:border-box}
.cm-poster-background{position:absolute;inset:0;background-position:center;background-size:cover;background-repeat:no-repeat}
.eval-favorites{list-style:none;padding:0;margin:.25rem 0 .75rem}
.eval-favorites li{display:flex;align-items:flex-start;justify-content:space-between;gap:.5rem;
  padding:.42rem 0;border-bottom:1px solid var(--line);font-size:.84rem;line-height:1.35}
.eval-favorites li:last-child{border-bottom:0}
.eval-favorites-scroll{max-height:13rem;overflow-y:auto;padding-right:.35rem;
  scrollbar-width:thin;scrollbar-color:var(--line) transparent}
.eval-favorite-rating{flex-shrink:0;color:var(--wine);font-size:.8rem;font-weight:650}
.st-key-eval_recommendation_table th.col_heading,
.st-key-eval_recommendation_table th.col_heading *{
  color:var(--muted) !important;text-align:center !important;justify-content:center !important}
.st-key-eval_recommendation_table th.col_heading{background-color:var(--surface) !important}
.cm-rank{position:absolute;top:8px;left:8px;z-index:2;min-width:28px;height:28px;
  padding:0 8px;border-radius:14px;background:#71343D;color:#fff;font-weight:700;
  font-size:.85rem;display:flex;align-items:center;justify-content:center;
  box-shadow:0 2px 6px rgba(0,0,0,.35)}
.cm-score{position:absolute;top:8px;right:8px;z-index:2;display:inline-flex;align-items:center;gap:6px;
  box-sizing:border-box;height:28px;margin:0;padding:0 11px;
  border-radius:999px;background:rgba(113,52,61,.12);border:1px solid rgba(113,52,61,.28);
  font-size:.78rem;color:#fff}
.cm-score b{color:#fff;font-size:.92rem;font-weight:700}
[data-testid="stBaseButton-primary"],button[kind="primary"]{color:#fff !important}
[data-testid="stBaseButton-primary"] p,button[kind="primary"] p{color:#fff !important}
</style>
""", unsafe_allow_html=True)

@st.cache_data(show_spinner=False)
def catalog_data():
    return load_catalog(ROOT)

@st.cache_data(show_spinner=False)
def dataset_ratings():
    """Rating pengguna dataset -> kolom user, film_slug, rating. None bila file tidak ditemukan."""
    data_dir = ROOT/'data'
    path = next((data_dir/n for n in RATING_FILES if (data_dir/n).is_file()), None)
    if path is None:
        return None
    raw = pd.read_parquet(path) if path.suffix == '.parquet' else pd.read_csv(path)
    cols = {c.lower(): c for c in raw.columns}
    pick = lambda *names: next((cols[n] for n in names if n in cols), None)
    ucol = pick('user_id','user','username','userid')
    fcol = pick('film_slug','slug','film_index')
    rcol = pick('rating','score')
    if not (ucol and fcol and rcol):
        return None
    cat, _ = catalog_data()
    out = raw[[ucol,fcol,rcol]].rename(columns={ucol:'user',fcol:'film',rcol:'rating'}).dropna()
    if fcol.lower() == 'film_index':
        out['film_slug'] = out['film'].map(dict(zip(cat['film_index'],cat['film_slug'])))
    else:
        out['film_slug'] = out['film'].astype(str)
    out['rating'] = pd.to_numeric(out['rating'], errors='coerce')
    out = out.dropna(subset=['film_slug','rating'])
    out = out[out['film_slug'].isin(set(cat['film_slug']))]
    return out[['user','film_slug','rating']]


@st.cache_data(show_spinner=False)
def eligible_users():
    r = dataset_ratings()
    if r is None:
        return []
    n_liked = r[r['rating'] >= FAV_MIN_RATING].groupby('user').size()
    return sorted(n_liked[n_liked >= 3].index.tolist(), key=str)


def user_favorites(user) -> list[str]:
    r = dataset_ratings()
    if r is None:
        return []
    d = r[(r['user'] == user) & (r['rating'] >= FAV_MIN_RATING)]
    d = d.sort_values('rating', ascending=False, kind='stable')
    return d['film_slug'].drop_duplicates().head(FAV_FROM_USER_MAX).tolist()


def user_eval_split(user):
    """Bagi riwayat satu user: 80% train, 20% test (acak, seed tetap)."""
    r = dataset_ratings()
    d = r[r['user'] == user].drop_duplicates('film_slug')
    test = d.sample(frac=EVAL_TEST_RATIO, random_state=EVAL_SEED)
    train = d.drop(test.index)
    return train, test


@st.cache_resource(show_spinner=False)
def load_model(bpr_stamp: float = 0.0):
    # bpr_stamp = waktu modifikasi bpr.py, supaya cache model dibuang otomatis saat bpr.py berubah
    cat, demo = catalog_data()
    emb_file = ROOT/'model_artifacts'/'item_embeddings.npy'
    if demo or not emb_file.exists():
        return None
    return ColdStartBPR(cat,ROOT)

try:
    films, demo = catalog_data()
    model = load_model((ROOT/'bpr.py').stat().st_mtime)
except Exception as e:
    st.error(f'Data katalog atau model gagal dibaca: {e}')
    st.stop()

slugs = films['film_slug'].tolist()
by_slug = films.set_index('film_slug',drop=False)
ss = st.session_state
ss.setdefault('favorites',set())
ss.setdefault('watchlist',set())
ss.setdefault('setup_done',False)
ss.setdefault('editing',False)
ss.setdefault('nav','Rekomendasi')
ss.setdefault('explore_count',PAGE_SIZE)


def display_title(f):
    title = str(f["title"]).strip()
    title = re.sub(
        r"(?:\s*\((?:18|19|20|21)\d{2}\))+\s*$",
        "",
        title,
    ).strip()

    year = friendly_year(f["year"])

    return f"{title} ({year})" if year else title


def title_with_year(slug):
    if slug not in by_slug.index:
        return slug

    return display_title(by_slug.loc[slug])


def toggle(kind: str, slug: str):
    current = set(ss[kind])
    if slug in current:
        current.remove(slug)
    else:
        current.add(slug)
    ss[kind] = current


def start_edit():
    ss.editing = True
    ss.fav_input = [s for s in slugs if s in ss.favorites]
    ss.nav = 'Rekomendasi'


def use_dataset_user():
    user = ss.get('dataset_user')
    if user is None:
        return
    favs = user_favorites(user)
    if len(favs) >= 3:
        ss.fav_input = favs


def finish_setup():
    choices = set(ss.get('fav_input',[]))
    if len(choices) >= 3:
        ss.favorites = choices
        ss.setup_done = True
        ss.editing = False


def friendly_year(v) -> str:
    return str(int(v)) if pd.notna(v) and 1800 < float(v) < 2200 else ''



@st.cache_data(ttl=21600, max_entries=500, show_spinner=False)
def fetch_poster(url: str) -> bytes | None:
    """Ambil poster dan periksa apakah gambar valid."""
    if not url.startswith(("https://", "http://")):
        return None

    try:
        response = requests.get(
            url,
            timeout=(2, 6),
            headers={
                "User-Agent": "Mozilla/5.0 (compatible; CineMatch/1.0)",
                "Accept": "image/avif,image/webp,image/png,image/jpeg,image/*",
            },
        )
        response.raise_for_status()

        content_type = response.headers.get(
            "Content-Type", ""
        ).lower()

        if not content_type.startswith("image/"):
            return None

        if len(response.content) > 8 * 1024 * 1024:
            return None

        with Image.open(BytesIO(response.content)) as original:
            cropped = ImageOps.fit(
                ImageOps.exif_transpose(original).convert("RGB"),
                (400, 600),
                method=Image.Resampling.LANCZOS,
            )

            output = BytesIO()
            cropped.save(
                output,
                format="JPEG",
                quality=84,
            )

        return output.getvalue()

    except (requests.RequestException, OSError, ValueError):
        return None



def film_visual(f: pd.Series, rank: int | None = None, score: float | None = None):
    raw_url = f.get("poster_url")

    url = (
        str(raw_url).strip()
        if raw_url is not None and pd.notna(raw_url)
        else ""
    )

    if url.startswith("//"):
        url = "https:" + url

    title = html.escape(display_title(f))
    if url.startswith(("https://", "http://")):
        poster_html = (
            f'<div class="poster-empty cm-poster-fallback"><span>{title}</span></div>'
            f'<div class="cm-poster-background" '
            f'style="background-image:url(&quot;{html.escape(url, quote=True)}&quot;)"></div>'
        )
    else:
        poster_html = (
            '<div class="poster-empty">'
            f'<span>{title}</span>'
            '</div>'
        )

    rank_html = f'<div class="cm-rank">{int(rank)}</div>' if rank else ''
    score_html = ''
    if score is not None and pd.notna(score):
        score_html = f'<div class="cm-score"><span>Skor</span><b>{float(score):.2f}</b></div>'
    title_html = (
        f'<div class="cm-film-title" style="min-height: 3.2rem;">'
        f'{title}</div>'
    )
    st.markdown(
        f"""
        <div class="cm-film-visual">
            <div class="cm-film-poster">
                {rank_html}{poster_html}{score_html}
            </div>
            {title_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def poster(f: pd.Series):
    raw_url = f.get("poster_url", "")
    url = str(raw_url).strip() if pd.notna(raw_url) else ""

    if url.startswith("//"):
        url = "https:" + url

    image = fetch_poster(url) if url else None

    if image:
        st.image(
            image,
            width="stretch",
        )
    else:
        safe_title = html.escape(str(f["title"]))

        st.markdown(
            f'<div class="poster-empty">'
            f'<span>{safe_title}</span>'
            f'</div>',
            unsafe_allow_html=True,
        )


def detail(f: pd.Series, key: str):
    with st.popover("ⓘ", width="stretch"):
        st.markdown(f'### {html.escape(display_title(f))}')
        subtitle = ""
        if pd.notna(f["mean_rating"]):
            subtitle = f'★ {float(f["mean_rating"]):.2f}'

        if subtitle:
            st.caption(subtitle)

        genres = f.get("genres", [])
        if genres:
            st.write(", ".join(genres[:5]))

        directors = f.get("directors", [])
        if directors:
            st.write(
                "Sutradara: " + ", ".join(directors[:3])
            )

        cast = f.get("cast", [])
        if cast:
            st.write(
                "Pemeran: " + ", ".join(cast[:5])
            )

        synopsis = str(
            f.get("synopsis") or ""
        ).strip()

        if synopsis and synopsis.lower() not in {
            "nan", "none"
        }:
            st.write(synopsis)

def film_card(f: pd.Series, context: str, rank: int | None = None, score: float | None = None):
    slug = str(f["film_slug"])

    with st.container(key=f"cm_card_{context}_{slug}"):

        film_visual(f, rank, score)

        with st.container(
            key=f"cm_actions_{context}_{slug}"
        ):
            a, b, c = st.columns(
                3,
                gap="small",
            )

            with a:
                is_favorite = slug in ss.favorites

                st.button(
                    "♥" if is_favorite else "♡",
                    key=f"f_{context}_{slug}",
                    on_click=toggle,
                    args=("favorites", slug),
                    type="secondary",
                    width="stretch",
                    help=(
                        "Hapus dari Favorit"
                        if is_favorite
                        else "Tambah ke Favorit"
                    ),
                )

            with b:
                is_watchlisted = slug in ss.watchlist

                st.button(
                    "✓" if is_watchlisted else "+",
                    key=f"w_{context}_{slug}",
                    on_click=toggle,
                    args=("watchlist", slug),
                    type="secondary",
                    width="stretch",
                    help=(
                        "Hapus dari Watchlist"
                        if is_watchlisted
                        else "Tambah ke Watchlist"
                    ),
                )

            with c:
                detail(f, f"{context}_{slug}")


def grid(
    df: pd.DataFrame,
    context: str,
    count: int = 10,
    numbered: bool = False,
):
    df = df.head(count)

    if df.empty:
        st.caption("Belum ada film untuk ditampilkan.")
        return

    for start in range(0, len(df), 5):
        cols = st.columns(5, gap="medium")

        batch = df.iloc[start:start + 5]

        for i, (col, (_, f)) in enumerate(zip(cols, batch.iterrows())):
            with col:
                film_card(f, context,
                          rank=start + i + 1 if numbered else None,
                          score=f['score'] if numbered and 'score' in f.index else None)


def recommendation_page():
    if ss.setup_done and len(ss.favorites) < 3:
        ss.setup_done = False
        ss.fav_input = [s for s in slugs if s in ss.favorites]
    if len(ss.favorites) < 3 or not ss.setup_done or ss.editing:
        st.title('Film favoritmu')
        st.caption('Pilih minimal 3 film yang kamu suka')
        if 'fav_input' not in ss:
            ss.fav_input = [s for s in slugs if s in ss.favorites]
        users = eligible_users()
        if users:
            with st.expander('Atau pakai preferensi pengguna dari dataset'):
                u1,u2 = st.columns([3,1],vertical_alignment='bottom')
                with u1:
                    st.selectbox('Pengguna dataset',users,index=None,key='dataset_user',
                                 placeholder='Pilih atau ketik ID pengguna...')
                with u2:
                    st.button('Pakai preferensi',on_click=use_dataset_user,width='stretch',
                              disabled=ss.get('dataset_user') is None)
                st.caption(f'Mengambil sampai {FAV_FROM_USER_MAX} film dengan rating ≥ {FAV_MIN_RATING:g} '
                           'dari pengguna tersebut. Kamu masih bisa menambah atau menghapus film setelahnya.')
        selected = st.multiselect('Cari film', options=slugs,
                                  format_func=title_with_year,key='fav_input',
                                  placeholder='Ketik judul film...')
        st.caption(f'{len(selected)} film dipilih')
        a,b = st.columns([1,4])
        with a:
            st.button('Lihat Rekomendasi' if not ss.setup_done else 'Simpan Preferensi',
                      type='primary',width='stretch',disabled=len(selected)<3,
                      on_click=finish_setup)
        if ss.setup_done:
            with b:
                if st.button('Batal'):
                    ss.editing=False
                    st.rerun()
        return

    head, change = st.columns([4,1],vertical_alignment='center')
    with head:
        st.title('Rekomendasi untukmu')
        st.caption('Berdasarkan film yang kamu sukai. Skor = nilai kecocokan dari model (makin tinggi makin cocok)')
    with change:
        st.button('Ubah Preferensi',on_click=start_edit,width='stretch')
    if demo:
        st.caption('Mode contoh: menggunakan katalog contoh dan urutan rating, belum menggunakan BPR.')
        recs = demo_recommend(films,list(ss.favorites),k=10)
    elif model is None:
        st.warning('Model belum tersedia. Salin `item_embeddings.npy` dan `manifest.json` ke folder `model_artifacts/`.')
        return
    else:
        if model.trained_sampler != 'adaptive':
            st.caption(f"Model aktif menurut manifest: {model.trained_sampler}.")
        try:
            recs = model.recommend(sorted(ss.favorites),k=10)
        except ValueError as e:
            st.error(f'Rekomendasi tidak dapat dihitung: {e}')
            return
    grid(recs,'rec',10,numbered=True)
    

def eval_section():
    st.subheader('Contoh evaluasi satu pengguna')
    if demo or model is None:
        st.warning('Halaman ini membutuhkan model BPR yang aktif (bukan mode contoh).')
        return
    users = eligible_users()
    if not users:
        st.info('File `data/ratings.csv` belum tersedia atau formatnya belum terbaca.')
        return

    description_col, user_col, favorites_col = st.columns(
        [4.5, 3.5, 1.9],
        gap='medium',
        vertical_alignment='top',
    )
    with description_col:
        st.caption(
            'Simulasi untuk satu pengguna dataset: sebagian riwayatnya '
            'disembunyikan (test), lalu dicek apakah rekomendasi berhasil menemukannya.'
        )
    with user_col:
        user = st.selectbox('Pengguna dataset', users, key='eval_user')
    with favorites_col:
        n_fav = st.selectbox('Film favorit dipakai', (3,5,10), index=1, key='eval_nfav')

    train, test = user_eval_split(user)
    relevant = set(test.loc[test['rating'] >= FAV_MIN_RATING, 'film_slug'])
    fav = train[train['rating'] >= FAV_MIN_RATING].sort_values('rating', ascending=False, kind='stable')
    fav_slugs = fav['film_slug'].head(n_fav).tolist()
    if len(fav_slugs) < 3:
        st.warning('Film favorit di data train user ini kurang dari 3. Coba pilih pengguna lain.')
        return
    if not relevant:
        st.warning(f'User ini tidak punya film dengan rating ≥ {FAV_MIN_RATING:g} di test. Coba pengguna lain.')
        return

    try:
        recs = model.recommend(fav_slugs, k=10, exclude_slugs=train['film_slug'].tolist())
    except ValueError as e:
        st.error(f'Rekomendasi tidak dapat dihitung: {e}')
        return

    hits = int(recs['film_slug'].isin(relevant).sum())
    test_rating = dict(zip(test['film_slug'], test['rating']))
    table = pd.DataFrame({
        'Ranking': recs['rank'],
        'Film': [display_title(r) for _, r in recs.iterrows()],
        'Skor': recs['score'].round(4),
        'Rating test': recs['film_slug'].map(test_rating).map(
            lambda v: f'{v:g}' if pd.notna(v) else '\u2010'
        ),
        'Relevan?': recs['film_slug'].isin(relevant).map({True: 'Ya', False: 'Tidak'}),
    })

    st.markdown(f'**Contoh Top-{len(recs)} Rekomendasi (User {user})**')
    left, right = st.columns([2,5], gap='medium')
    with left:
        with st.container(border=True):
            st.markdown('**Profil pengguna**')
            st.caption(
                f'Train: {len(train)} · Test: {len(test)} · '
                f'Relevan: {len(relevant)} (rating ≥ {FAV_MIN_RATING:g})'
            )
            st.markdown('**Favorit yang dipakai model**')
            favorite_items = ''.join(
                '<li>'
                f'<span>{html.escape(title_with_year(row["film_slug"]))}</span>'
                f'<span class="eval-favorite-rating">★ {row["rating"]:g}</span>'
                '</li>'
                for _, row in fav.head(n_fav).iterrows()
            )
            favorite_list_class = (
                'eval-favorites eval-favorites-scroll'
                if n_fav == 10
                else 'eval-favorites'
            )
            st.markdown(
                f'<ul class="{favorite_list_class}">{favorite_items}</ul>',
                unsafe_allow_html=True,
            )
            st.metric('Hit', f'{hits} / {len(recs)}')
            m1, m2 = st.columns(2)
            m1.metric(f'Precision@{len(recs)}', f'{hits/len(recs):.2f}')
            m2.metric(f'Recall@{len(recs)}', f'{hits/len(relevant):.2f}')
    with right:
        hl = lambda row: ['background-color: rgba(113,52,61,.22)' if row['Relevan?'] == 'Ya' else '' for _ in row]
        styled_table = (
            table.style
            .apply(hl, axis=1)
            .format({'Skor': '{:.3f}'})
            .hide(axis='index')
            .set_table_styles([
                {
                    'selector': 'th.col_heading',
                    'props': [
                        ('font-size', '.78rem'),
                        ('font-weight', '500'),
                        ('color', 'var(--muted)'),
                        ('background-color', 'var(--surface)'),
                        ('text-align', 'center !important'),
                        ('padding', '.45rem .55rem'),
                        ('white-space', 'nowrap'),
                    ],
                },
                {
                    'selector': 'td',
                    'props': [
                        ('font-size', '.82rem'),
                        ('padding', '.42rem .55rem'),
                    ],
                },
            ])
        )
        with st.container(key='eval_recommendation_table'):
            st.table(styled_table)
        st.caption('"Ya" berarti film itu ada di test set user dengan rating ≥ '
                   f'{FAV_MIN_RATING:g}. Film yang ada di data train tidak ikut direkomendasikan. '
                   f'Pembagian train/test acak (seed {EVAL_SEED}).')


def explore_page():
    st.title("Jelajah Film")

    search_col, genre_col = st.columns(
        [3, 1],
        gap="medium",
        vertical_alignment="bottom",
    )

    with search_col:
        selected_slug = st.selectbox(
            "Cari film",
            options=sorted(
                slugs,
                key=lambda s: title_with_year(s).casefold(),
            ),
            index=None,
            format_func=title_with_year,
            placeholder="Ketik judul film...",
            key="explore_selected",
            label_visibility="collapsed",
        )

    with genre_col:
        all_genres = sorted({
            g for row in films["genres"] for g in row
        })

        genre = st.selectbox(
            "Genre",
            ["Semua genre"] + all_genres,
            label_visibility="collapsed",
        )

    if selected_slug is None:
        subset = films
    else:
        subset = films[
            films["film_slug"] == selected_slug
        ]

    if genre != "Semua genre":
        subset = subset[
            subset["genres"].map(
                lambda gs: genre in gs
            )
        ]

    st.caption(f"{len(subset):,} film")

    grid(
        subset,
        "explore",
        ss.explore_count,
    )

    if len(subset) > ss.explore_count:
        if st.button("Tampilkan lagi"):
            ss.explore_count += PAGE_SIZE
            st.rerun()


def saved_page(name: str, key: str):
    st.title(name)
    chosen = films[films['film_slug'].isin(ss[key])].sort_values('title')
    if chosen.empty:
        st.caption('Belum ada film yang disimpan.')
    else:
        st.caption(f'{len(chosen)} film')
        grid(chosen,key,max(len(chosen),1))
    if key == 'favorites' and len(ss.favorites) < 3:
        st.caption('Pilih minimal 3 film favorit agar rekomendasi bisa dihitung.')



def about_page():
    st.title("Tentang Model")
    st.caption(
        "Cara kerja dan hasil evaluasi rekomendasi Cinematch."
    )

    manifest_path = (
        ROOT / "model_artifacts" / "manifest.json"
    )

    manifest = (
        json.loads(
            manifest_path.read_text(encoding="utf-8")
        )
        if manifest_path.exists()
        else {}
    )

    chosen = str(
        manifest.get(
            "sampling_selected_on_validation",
            "adaptive",
        )
    ).lower()

    configs = manifest.get("configs", {})
    cfg = configs.get(chosen, {})

    epochs = manifest.get("selected_epoch", {})
    epoch = (
        epochs.get(chosen, "-")
        if isinstance(epochs, dict)
        else epochs
    )

    # A. Data dan training
    st.subheader("Data dan pelatihan")

    dataset = [
        ("Sumber data", "Letterboxd"),
        (
            "Pengguna training",
            f"{manifest['n_users']:,}"
            if manifest.get("n_users")
            else "-",
        ),
        ("Film dalam model", f"{len(films):,}"),
        (
            "Metode",
            "BPR-MF Rank-Adaptive"
            if chosen == "adaptive"
            else "BPR-MF Uniform",
        ),
        (
            "Rating positif untuk training",
            f"≥ {float(cfg['train_threshold']):g}"
            if "train_threshold" in cfg
            else "-",
        ),
        (
            "Rating relevan untuk evaluasi",
            f"≥ {float(manifest.get('ground_truth_positive_threshold', 4.0)):g}",
        ),
    ]

    st.dataframe(
        pd.DataFrame(
            dataset,
            columns=["Komponen", "Keterangan"],
        ),
        hide_index=True,
        width="stretch",
    )

    with st.expander("Konfigurasi training"):
        specs = [
            (
                "Dimensi embedding",
                cfg.get(
                    "dim",
                    manifest.get("selected_dim", "-"),
                ),
            ),
            ("Learning rate", cfg.get("lr", "-")),
            ("Regularisasi", cfg.get("reg", "-")),
            (
                "Rank lambda",
                cfg.get("rank_lambda", "-")
                if chosen == "adaptive"
                else "-",
            ),
            ("Epoch final", epoch),
            (
                "Pemisahan data",
                "Holdout per pengguna: test 20%, "
                "validation 10% dari train",
            ),
        ]

        specs_df = pd.DataFrame(
            specs,
            columns=["Parameter", "Nilai"],
        )
        specs_df["Nilai"] = specs_df["Nilai"].map(str)
        st.dataframe(
            specs_df,
            hide_index=True,
            width="stretch",
        )

    # B. Evaluasi test
    test_path = (
        ROOT / "model_artifacts" / "test_metrics.csv"
    )

    if test_path.exists():
        try:
            metrics = pd.read_csv(
                test_path,
                index_col=0,
            )

            metrics.index = metrics.index.astype(str)

            def find_metric(keyword):
                match = metrics.loc[
                    metrics.index.str.contains(
                        keyword,
                        case=False,
                        regex=False,
                    )
                ]
                return match.iloc[0] if len(match) else None

            adaptive = find_metric("adaptive")
            uniform = find_metric("uniform")
            popularity = find_metric("popularity")

            st.subheader("Hasil evaluasi")

            if adaptive is not None:
                a, b = st.columns(2)

                a.metric(
                    "Recall@10",
                    f"{adaptive['Recall@10']:.4f}",
                )

                b.metric(
                    "NDCG@10",
                    f"{adaptive['NDCG@10']:.4f}",
                )

                st.caption(
                    "Test pengguna dengan histori "
                    "interaksi pada training."
                )

            rows = []

            for name, item in [
                ("Popularity", popularity),
                ("BPR Uniform", uniform),
                ("BPR Rank-Adaptive", adaptive),
            ]:
                if item is not None:
                    rows.append({
                        "Model": name,
                        "NDCG@10": float(
                            item["NDCG@10"]
                        ),
                    })

            if rows:
                st.markdown(
                    "**Perbandingan NDCG@10**"
                )

                st.bar_chart(
                    pd.DataFrame(rows).set_index("Model"),
                    horizontal=True,
                    color="#71343D",
                )

        except (KeyError, ValueError, TypeError) as exc:
            st.warning(
                f"File metrik test perlu diperiksa: {exc}"
            )

    else:
        st.caption(
            "File test_metrics.csv belum tersedia."
        )

    # C. Evaluasi pengguna baru
    cold_path = (
        ROOT / "model_artifacts" / "cold_start_metrics.csv"
    )

    if cold_path.exists():
        try:
            cold = pd.read_csv(cold_path)

            expected = {
                "split",
                "favorites",
                "method",
                "NDCG@10",
            }

            if expected.issubset(cold.columns):
                sub = cold[
                    (cold["split"] == "test")
                    & (
                        cold["method"].isin([
                            "adapted_embedding",
                            "mean_embedding",
                            "popularity",
                        ])
                    )
                ]

                pivot = sub.pivot_table(
                    index="favorites",
                    columns="method",
                    values="NDCG@10",
                    aggfunc="mean",
                )

                if len(pivot):
                    st.subheader("Pengguna baru")

                    pivot = (
                        pivot.rename(columns={
                            "adapted_embedding": "BPR adaptasi",
                            "mean_embedding": "BPR rata-rata",
                            "popularity": "Popularity",
                        })
                        .reset_index()
                        .rename(columns={
                            "favorites": "Film favorit"
                        })
                    )

                    st.dataframe(
                        pivot.round(4),
                        hide_index=True,
                        width="stretch",
                    )

                    st.caption(
                        "Pengujian terpisah menggunakan 3 dan 5 film favorit. Hanya diuji pada satu seed."
                    )

        except (ValueError, KeyError) as exc:
            st.warning(
                f"File evaluasi pengguna baru "
                f"perlu diperiksa: {exc}"
            )

    eval_section()


# Header horizontal
brand_col, spacer_col, nav_col = st.columns(
    [2, 3, 5],
    gap="small",
    vertical_alignment="center",
)

with brand_col:
    st.markdown(
        '<div class="brand">Cinematch</div>',
        unsafe_allow_html=True,
    )

with nav_col:
    st.segmented_control(
        "Navigasi",
        NAV,
        key="nav",
        label_visibility="collapsed",
        width="stretch",
    )

st.divider()

if ss.nav == 'Rekomendasi':
    recommendation_page()
elif ss.nav == 'Jelajah':
    explore_page()
elif ss.nav == 'Favorit':
    saved_page('Film Favorit','favorites')
elif ss.nav == 'Watchlist':
    saved_page('Watchlist','watchlist')
else:
    about_page()