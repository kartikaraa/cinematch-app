
CSS = '''
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Manrope:wght@400;500;600;700;800&display=swap');

/* HEADER */
.brand {
    font-family: 'Manrope', Arial, sans-serif;
    font-size: 1.8rem;
    font-weight: 800;
    letter-spacing: -0.065em;
    line-height: 1.5;
    white-space: nowrap;
    color: #282724;
    padding: .3rem 0;
}

/* NAVBAR */
[data-testid="stSegmentedControl"] {
    width: 100% !important;
    margin-left: auto !important;
}

[data-testid="stSegmentedControl"] [role="radiogroup"] {
    display: flex !important;
    justify-content: flex-end !important;
    gap: .2rem !important;
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
}

[data-testid="stSegmentedControl"] button {
    background: transparent !important;
    border: none !important;
    border-bottom: 2px solid transparent !important;
    border-radius: 0 !important;
    box-shadow: none !important;
    padding: .5rem .65rem !important;
    font-size: .84rem !important;
}

[data-testid="stSegmentedControl"] button[aria-pressed="true"],
[data-testid="stSegmentedControl"] button[aria-checked="true"],
[data-testid="stSegmentedControl"] button[data-state="active"] {
    border-bottom: 2px solid #71343D !important;
    background: transparent !important;
    color: #71343D !important;
    font-weight: 700 !important;
}

/* KARTU FILM */
.poster-title {
    font-family: 'Inter', Arial, sans-serif !important;
    font-size: .89rem;
    font-weight: 650;
    line-height: 1.4;
    min-height: 2.8em;
    margin: .65rem 0 .65rem;
    letter-spacing: -.015em;

    display: -webkit-box;
    -webkit-box-orient: vertical;
    -webkit-line-clamp: 2;
    overflow: hidden;
}

/* TOMBOL FAVORIT DAN WATCHLIST */
.stButton button[kind="secondary"] {
    min-height: 2.25rem !important;
    width: 100% !important;
    border: 1px solid #D4C8B9 !important;
    border-radius: 6px !important;
    background: transparent !important;
    color: #71343D !important;
    box-shadow: none !important;
    font-weight: 600 !important;
}

.stButton button[kind="secondary"]:hover {
    background: #EDE3D7 !important;
    border-color: #71343D !important;
}

/* TOMBOL DETAIL */
[data-testid="stPopover"] > button {
    min-height: 2.25rem !important;
    width: 100% !important;
    padding: .2rem .4rem !important;
    border: 1px solid #D4C8B9 !important;
    border-radius: 6px !important;
    background: transparent !important;
    color: #71343D !important;
    font-size: .78rem !important;
}

[data-testid="stPopover"] > button:hover {
    background: #EDE3D7 !important;
    border-color: #71343D !important;
}

/* CARD WRAPPER */
.film-card {
  display: flex;
  flex-direction: column;
  gap: 0.2rem;
  min-height: 100%;
}

/* POSTER */
[data-testid="stImage"] img {
  display: block !important;
  width: 100% !important;
  aspect-ratio: 2 / 3 !important;
  object-fit: cover !important;
  border-radius: 8px !important;
}

/* JUDUL FILM */
.poster-title {
  font-family: 'Inter', Arial, sans-serif !important;
  font-size: 0.88rem;
  font-weight: 650;
  line-height: 1.35;
  min-height: 2.5em;
  margin: 0.65rem 0 0.55rem;
  letter-spacing: -0.01em;

  display: -webkit-box;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
  overflow: hidden;
}

/* KOLOM TOMBOL */
div[data-testid="column"] .stButton,
div[data-testid="column"] [data-testid="stPopover"] {
  width: 100%;
}

/* TOMBOL FAVORIT & WATCHLIST */
.stButton button[kind="secondary"] {
  min-height: 2.1rem !important;
  height: 2.1rem !important;
  padding: 0 !important;
  border: 1px solid #D7CBBB !important;
  border-radius: 7px !important;
  background: #F8F2E8 !important;
  color: #6F3340 !important;
  box-shadow: none !important;
  font-weight: 600 !important;
  font-size: 0.88rem !important;
}

.stButton button[kind="secondary"]:hover {
  background: #EFE4D6 !important;
  border-color: #6F3340 !important;
}

/* TOMBOL DETAIL */
[data-testid="stPopover"] > button {
  min-height: 2.1rem !important;
  height: 2.1rem !important;
  width: 100% !important;
  padding: 0 0.7rem !important;
  border: 1px solid #D7CBBB !important;
  border-radius: 7px !important;
  background: #F8F2E8 !important;
  color: #4B433D !important;
  font-size: 0.83rem !important;
  font-weight: 500 !important;
  box-shadow: none !important;
  white-space: nowrap !important;
}

[data-testid="stPopover"] > button:hover {
  background: #EFE4D6 !important;
  border-color: #6F3340 !important;
  color: #6F3340 !important;
}

/* SUPAYA KARTU TIDAK TERLIHAT TERLALU JARANG */
[data-testid="stVerticalBlock"] > div:has(.film-card) {
  padding-bottom: 0.4rem;
}

/* MOBILE / LAYAR KECIL */
@media (max-width: 1100px) {
  .poster-title {
    font-size: 0.84rem;
  }
}


/* AREA POSTER DAN JUDUL */
.cm-film-visual {
    width: 100%;
}

.cm-film-poster {
    width: 100%;
    aspect-ratio: 2 / 3;
    border-radius: 8px;
    overflow: hidden;
    background: #E5DBCD;
}

.cm-film-poster img {
    display: block;
    width: 100%;
    height: 100%;
    object-fit: cover;
}

.cm-placeholder {
    width: 100%;
    height: 100%;
    padding: 16px;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    text-align: center;
    gap: 8px;
    background: #E5DBCD;
}

.cm-placeholder span {
    font-family: 'Manrope', sans-serif;
    font-size: .7rem;
    font-weight: 800;
    letter-spacing: .12em;
    color: #756B60;
}

.cm-placeholder small {
    font-size: .72rem;
    color: #8B8073;
}

/* TINGGI JUDUL SAMA UNTUK SEMUA FILM */
.cm-film-title {
    height: 3.05rem;
    margin-top: 10px;
    font-family: 'Inter', sans-serif;
    font-size: .86rem;
    font-weight: 600;
    line-height: 1.45rem;
    color: #282724;

    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
}

/* JARAK DALAM KARTU */
[class*="st-key-cm_card_"] [data-testid="stVerticalBlock"] {
    gap: .35rem !important;
}

/* JARAK ANTARTOMBOL */
[class*="st-key-cm_actions_"] [data-testid="stHorizontalBlock"] {
    gap: .4rem !important;
}

/* SEMUA TOMBOL KARTU */
[class*="st-key-cm_actions_"] button {
    width: 100% !important;
    height: 2.15rem !important;
    min-height: 2.15rem !important;
    padding: 0 !important;

    border: 1px solid #D4C8B9 !important;
    border-radius: 6px !important;
    background: #F8F2E8 !important;
    color: #71343D !important;

    font-size: .95rem !important;
    font-weight: 600 !important;
    white-space: nowrap !important;
    box-shadow: none !important;
}

[class*="st-key-cm_actions_"] button:hover {
    background: #EDE3D7 !important;
    border-color: #71343D !important;
}

/* POPOVER DETAIL */
[class*="st-key-cm_actions_"] [data-testid="stPopover"] {
    width: 100%;
}

[class*="st-key-cm_actions_"] [data-testid="stPopover"] button {
    font-size: .9rem !important;
}


:root {
  --cream: #F5EEE2;
  --ink: #282724;
  --muted: #746D64;
  --wine: #71343D;
  --line: #D9CFC0;
  --surface: #FAF6EF;
}

.stApp {
  background: var(--cream);
  color: var(--ink);
}

html, body, [data-testid="stAppViewContainer"],
input, button, textarea, [data-testid="stMarkdownContainer"] {
  font-family: 'Inter', Arial, sans-serif !important;
}

[data-testid="stHeader"] {
  background: transparent !important;
}

[data-testid="stToolbar"],
[data-testid="stSidebar"],
[data-testid="collapsedControl"] {
  display: none !important;
}

.block-container {
  max-width: 1240px;
  padding-top: 1.4rem;
  padding-bottom: 4rem;
}

/* Heading */
h1, h2, h3 {
  font-family: 'Manrope', Arial, sans-serif !important;
  font-weight: 750 !important;
  letter-spacing: -.045em !important;
  color: var(--ink) !important;
}

h1 {
  font-size: clamp(1.75rem, 3vw, 2.18rem) !important;
  line-height: 1.27 !important;
}

h2 {
  font-size: 1.42rem !important;
}

h3 {
  font-size: 1.12rem !important;
}

p, label {
  color: var(--ink);
}

[data-testid="stCaptionContainer"] {
  color: var(--muted) !important;
}

/* Brand */
.brand {
  font-family: 'Manrope', Arial, sans-serif;
  font-size: 1.72rem;
  line-height: 1.48;
  font-weight: 800;
  letter-spacing: -.065em;
  padding: .42rem .10rem;
  white-space: nowrap;
  overflow: visible;
  color: var(--ink);
}

/* Navbar */
[data-testid="stSegmentedControl"] {
  margin-left: auto !important;
  width: max-content !important;
  max-width: 100%;
}

[data-testid="stSegmentedControl"] > div {
  margin-left: auto !important;
  justify-content: flex-end !important;
}

[data-testid="stSegmentedControl"] button {
  font-size: .86rem !important;
  border: 0 !important;
  border-radius: 0 !important;
  background: transparent !important;
  color: var(--muted) !important;
  box-shadow: none !important;
  padding: .55rem .72rem !important;
}

[data-testid="stSegmentedControl"] button[aria-pressed="true"],
[data-testid="stSegmentedControl"] button[data-state="active"] {
  border-bottom: 2px solid var(--wine) !important;
  color: var(--wine) !important;
  font-weight: 700 !important;
}

hr {
  border-color: var(--line) !important;
  margin: .8rem 0 1.6rem !important;
}

/* Buttons */
.stButton button,
[data-testid="stPopover"] > button,
[data-testid="stLinkButton"] a {
  border: 1px solid var(--line) !important;
  border-radius: 7px !important;
  background: var(--surface) !important;
  box-shadow: none !important;
  color: var(--ink) !important;
  font-weight: 550 !important;
}

.stButton button[kind="primary"] {
  background: var(--wine) !important;
  border-color: var(--wine) !important;
  color: #fff !important;
}

.stButton button:hover,
[data-testid="stPopover"] > button:hover {
  border-color: var(--wine) !important;
  color: var(--wine) !important;
}

.stButton button[kind="primary"]:hover {
  color: #fff !important;
  filter: brightness(1.08);
}

.stButton button[kind="tertiary"] {
  min-height: 2rem !important;
  padding: .22rem .3rem !important;
  background: transparent !important;
  border: 0 !important;
  color: var(--muted) !important;
  font-weight: 600 !important;
}

/* Posters */
.cm-film-visual {
  width: 100%;
}

.cm-film-poster {
  width: 100%;
  aspect-ratio: 2 / 3;
  overflow: hidden;
  border-radius: 7px;
  background: #E4D9C9;
}

.cm-film-poster img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.cm-film-title {
  height: 3.05rem;
  margin-top: 10px;
  font-size: .86rem;
  font-weight: 600;
  line-height: 1.45rem;
  color: var(--ink);
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

[data-testid="stImage"] img {
  display: block !important;
  width: 100% !important;
  aspect-ratio: 2 / 3 !important;
  object-fit: cover !important;
  border-radius: 7px !important;
}

.poster-empty {
  aspect-ratio: 2 / 3;
  background: #E4D9C9;
  width: 100%;
  border-radius: 7px;
  border: 1px solid #D7C8B6;
  padding: 1rem;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  gap: .65rem;
  color: #60594F;
}

.poster-empty small {
  font-size: .61rem;
  letter-spacing: .12em;
  color: #8A7D6C;
  font-weight: 700;
}

.poster-empty span {
  font-family: 'Manrope', Arial, sans-serif;
  font-size: .88rem;
  font-weight: 700;
  line-height: 1.3;
}

/* Film information */
.poster-title {
  font-size: .9rem;
  font-weight: 650;
  line-height: 1.38;
  letter-spacing: -.015em;
  margin: .58rem 0 .16rem;
  display: -webkit-box;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
  overflow: hidden;
  min-height: 2.54em;
}

.poster-year {
  color: var(--muted);
  font-size: .77rem;
  line-height: 1.4;
  margin-bottom: .45rem;
}

/* Card actions */
[data-testid="stPopover"] > button {
  min-height: 2rem !important;
  padding: .2rem .1rem !important;
  background: transparent !important;
  border: 0 !important;
  font-size: .79rem !important;
  color: var(--wine) !important;
}

[data-testid="stPopover"] > button:hover,
.stButton button[kind="tertiary"]:hover {
  color: var(--wine) !important;
  background: rgba(113,52,61,.06) !important;
}

/* Inputs */
[data-testid="stTextInput"] input,
[data-testid="stMultiSelect"] div[data-baseweb="select"] {
  border-radius: 7px !important;
}

/* Metrics */
[data-testid="stMetricValue"] {
  font-family: 'Manrope', Arial, sans-serif !important;
  font-size: 1.65rem !important;
  letter-spacing: -.04em !important;
}

[data-testid="stMetricLabel"] {
  color: var(--muted) !important;
}

[data-testid="stDataFrame"],
[data-testid="stAlert"] {
  border-radius: 7px !important;
}

@media (max-width: 800px) {
  .block-container {
    padding-top: .55rem;
    padding-left: 1.1rem;
    padding-right: 1.1rem;
  }

  .brand {
    font-size: 1.48rem;
  }

  [data-testid="stSegmentedControl"] button {
    padding: .35rem .42rem !important;
    font-size: .7rem !important;
  }
}
</style>
'''
