import requests
import streamlit as st

API_BASE = "https://movie-recommendation-gxza.onrender.com" or "http://127.0.0.1:8000"
TMDB_IMG = "https://image.tmdb.org/t/p/w500"

st.set_page_config(page_title="Movie Recommender", page_icon="🎬", layout="wide")

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Bebas+Neue&family=Poppins:wght@400;500;600;700&display=swap');

html, body, [class*="css"] { font-family: 'Poppins', sans-serif; }

.stApp {
    background: radial-gradient(circle at top left, #1a0000 0%, #050505 55%, #000000 100%);
}

.block-container { padding-top: 1.5rem; padding-bottom: 2rem; max-width: 1400px; }

.hero-title {
    font-family: 'Bebas Neue', 'Poppins', sans-serif;
    font-size: 3.4rem;
    font-weight: 700;
    letter-spacing: 2px;
    background: linear-gradient(90deg, #e50914, #ff4d4d, #ffd166);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    margin-bottom: 0;
    text-shadow: 0 0 18px rgba(229, 9, 20, 0.35);
}

.hero-subtitle {
    color: #b3b3b3;
    font-size: 0.95rem;
    margin-top: -6px;
}

.small-muted { color:#a3a3a3; font-size: 0.92rem; }

.movie-title {
    font-size: 0.92rem;
    font-weight: 600;
    color: #f5f5f1;
    line-height: 1.2rem;
    height: 2.4rem;
    overflow: hidden;
    margin-top: 6px;
}

.poster-wrap {
    border-radius: 10px;
    overflow: hidden;
    border: 1px solid rgba(255, 209, 102, 0.08);
    transition: transform 0.25s ease, box-shadow 0.25s ease, border-color 0.25s ease;
    box-shadow: 0 6px 16px rgba(0, 0, 0, 0.6);
}
.poster-wrap:hover {
    transform: translateY(-6px) scale(1.03);
    border-color: rgba(229, 9, 20, 0.6);
    box-shadow: 0 12px 28px rgba(229, 9, 20, 0.35);
}

.card {
    border: 1px solid rgba(255, 209, 102, 0.12);
    border-radius: 18px;
    padding: 18px;
    background: linear-gradient(145deg, rgba(40,0,0,0.55), rgba(10,10,10,0.65));
    backdrop-filter: blur(6px);
}

div.stButton > button {
    border-radius: 8px;
    border: 1px solid rgba(229, 9, 20, 0.55);
    background: rgba(229, 9, 20, 0.08);
    color: #ffd166;
    font-weight: 600;
    letter-spacing: 0.5px;
    transition: all 0.2s ease;
}
div.stButton > button:hover {
    background: linear-gradient(90deg, #e50914, #ffb703);
    color: #0a0a0a;
    border-color: transparent;
    box-shadow: 0 0 14px rgba(229, 9, 20, 0.45);
}

section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #1a0000 0%, #050505 100%);
    border-right: 1px solid rgba(255, 209, 102, 0.08);
}

input, textarea, .stSelectbox div[data-baseweb="select"] {
    border-radius: 8px !important;
}

hr { border-color: rgba(255, 209, 102, 0.12) !important; }
</style>
""",
    unsafe_allow_html=True,
)

if "view" not in st.session_state:
    st.session_state.view = "home"
if "selected_tmdb_id" not in st.session_state:
    st.session_state.selected_tmdb_id = None

qp_view = st.query_params.get("view")
qp_id = st.query_params.get("id")
if qp_view in ("home", "details"):
    st.session_state.view = qp_view
if qp_id:
    try:
        st.session_state.selected_tmdb_id = int(qp_id)
        st.session_state.view = "details"
    except:
        pass


def goto_home():
    st.session_state.view = "home"
    st.query_params["view"] = "home"
    if "id" in st.query_params:
        del st.query_params["id"]
    st.rerun()


def goto_details(tmdb_id: int):
    st.session_state.view = "details"
    st.session_state.selected_tmdb_id = int(tmdb_id)
    st.query_params["view"] = "details"
    st.query_params["id"] = str(int(tmdb_id))
    st.rerun()


@st.cache_data(ttl=30)
def api_get_json(path: str, params: dict | None = None):
    try:
        r = requests.get(f"{API_BASE}{path}", params=params, timeout=25)
        if r.status_code >= 400:
            return None, f"HTTP {r.status_code}: {r.text[:300]}"
        return r.json(), None
    except Exception as e:
        return None, f"Request failed: {e}"


def normalize_cards(items):
    """
    Make sure every card dict has a usable tmdb_id, title and poster_url,
    regardless of which key names the backend used (tmdb_id/id/movie_id,
    poster_url/poster_path, title/name). This is what was making "Open"
    do nothing on the category / genre recommendation grids.
    """
    cards = []
    for m in items or []:
        if not isinstance(m, dict):
            continue

        tmdb_id = m.get("tmdb_id") or m.get("id") or m.get("movie_id")
        if not tmdb_id:
            continue
        try:
            tmdb_id = int(tmdb_id)
        except (TypeError, ValueError):
            continue

        title = m.get("title") or m.get("name") or "Untitled"

        poster = m.get("poster_url")
        if not poster:
            poster_path = m.get("poster_path")
            if poster_path:
                poster = (
                    poster_path
                    if str(poster_path).startswith("http")
                    else f"{TMDB_IMG}{poster_path}"
                )

        cards.append({"tmdb_id": tmdb_id, "title": title, "poster_url": poster})

    return cards


def poster_grid(cards, cols=6, key_prefix="grid"):
    if not cards:
        st.info("No movies to show.")
        return

    rows = (len(cards) + cols - 1) // cols
    idx = 0
    for r in range(rows):
        colset = st.columns(cols)
        for c in range(cols):
            if idx >= len(cards):
                break
            m = cards[idx]
            idx += 1

            tmdb_id = m.get("tmdb_id")
            title = m.get("title", "Untitled")
            poster = m.get("poster_url")

            with colset[c]:
                if poster:
                    st.markdown("<div class='poster-wrap'>", unsafe_allow_html=True)
                    st.image(poster, use_container_width=True)
                    st.markdown("</div>", unsafe_allow_html=True)
                else:
                    st.write("🖼️ No poster")

                if tmdb_id:
                    if st.button("Open", key=f"{key_prefix}_{r}_{c}_{idx}_{tmdb_id}"):
                        goto_details(tmdb_id)
                else:
                    st.button(
                        "Open",
                        key=f"{key_prefix}_{r}_{c}_{idx}_na",
                        disabled=True,
                    )

                st.markdown(
                    f"<div class='movie-title'>{title}</div>", unsafe_allow_html=True
                )


def to_cards_from_tfidf_items(tfidf_items):
    cards = []
    for x in tfidf_items or []:
        tmdb = x.get("tmdb") or {}
        if tmdb.get("tmdb_id"):
            cards.append(
                {
                    "tmdb_id": tmdb["tmdb_id"],
                    "title": tmdb.get("title") or x.get("title") or "Untitled",
                    "poster_url": tmdb.get("poster_url"),
                }
            )
    return cards


def parse_tmdb_search_to_cards(data, keyword: str, limit: int = 24):
    keyword_l = keyword.strip().lower()

    if isinstance(data, dict) and "results" in data:
        raw = data.get("results") or []
        raw_items = []
        for m in raw:
            title = (m.get("title") or "").strip()
            tmdb_id = m.get("id")
            poster_path = m.get("poster_path")
            if not title or not tmdb_id:
                continue
            raw_items.append(
                {
                    "tmdb_id": int(tmdb_id),
                    "title": title,
                    "poster_url": f"{TMDB_IMG}{poster_path}" if poster_path else None,
                    "release_date": m.get("release_date", ""),
                }
            )

    elif isinstance(data, list):
        raw_items = normalize_cards(data)
        for x, src in zip(raw_items, data):
            x["release_date"] = src.get("release_date", "")
    else:
        return [], []

    matched = [x for x in raw_items if keyword_l in x["title"].lower()]

    final_list = matched if matched else raw_items

    suggestions = []
    for x in final_list[:10]:
        year = (x.get("release_date") or "")[:4]
        label = f"{x['title']} ({year})" if year else x["title"]
        suggestions.append((label, x["tmdb_id"]))

    cards = [
        {"tmdb_id": x["tmdb_id"], "title": x["title"], "poster_url": x["poster_url"]}
        for x in final_list[:limit]
    ]
    return suggestions, cards


with st.sidebar:
    st.markdown("## 🎬 Menu")
    if st.button("🏠 Home"):
        goto_home()

    st.markdown("---")
    st.markdown("### 🏠 Home Feed (only home)")
    home_category = st.selectbox(
        "Category",
        ["trending", "popular", "top_rated", "now_playing", "upcoming"],
        index=0,
    )
    grid_cols = st.slider("Grid columns", 4, 8, 6)

st.markdown("<div class='hero-title'>CINEMATCH</div>", unsafe_allow_html=True)
st.markdown(
    "<div class='hero-subtitle'>Type a keyword → get suggestions & matches → open a movie → see details + smart recommendations</div>",
    unsafe_allow_html=True,
)
st.divider()

if st.session_state.view == "home":
    typed = st.text_input(
        "Search by movie title (keyword)", placeholder="Type: avenger, batman, love..."
    )

    st.divider()

    if typed.strip():
        if len(typed.strip()) < 2:
            st.caption("Type at least 2 characters for suggestions.")
        else:
            data, err = api_get_json("/tmdb/search", params={"query": typed.strip()})

            if err or data is None:
                st.error(f"Search failed: {err}")
            else:
                suggestions, cards = parse_tmdb_search_to_cards(
                    data, typed.strip(), limit=24
                )

                if suggestions:
                    labels = ["-- Select a movie --"] + [s[0] for s in suggestions]
                    selected = st.selectbox("Suggestions", labels, index=0)

                    if selected != "-- Select a movie --":
                        label_to_id = {s[0]: s[1] for s in suggestions}
                        goto_details(label_to_id[selected])
                else:
                    st.info("No suggestions found. Try another keyword.")

                st.markdown("### Results")
                poster_grid(cards, cols=grid_cols, key_prefix="search_results")

        st.stop()

    st.markdown(f"### 🏠 Home — {home_category.replace('_',' ').title()}")

    home_cards_raw, err = api_get_json(
        "/home", params={"category": home_category, "limit": 24}
    )
    if err or not home_cards_raw:
        st.error(f"Home feed failed: {err or 'Unknown error'}")
        st.stop()

    home_cards = normalize_cards(home_cards_raw)
    poster_grid(home_cards, cols=grid_cols, key_prefix="home_feed")

elif st.session_state.view == "details":
    tmdb_id = st.session_state.selected_tmdb_id
    if not tmdb_id:
        st.warning("No movie selected.")
        if st.button("← Back to Home"):
            goto_home()
        st.stop()

    a, b = st.columns([3, 1])
    with a:
        st.markdown("### 📄 Movie Details")
    with b:
        if st.button("← Back to Home"):
            goto_home()

    data, err = api_get_json(f"/movie/id/{tmdb_id}")
    if err or not data:
        st.error(f"Could not load details: {err or 'Unknown error'}")
        st.stop()

    left, right = st.columns([1, 2.4], gap="large")

    with left:
        st.markdown("<div class='card'>", unsafe_allow_html=True)
        if data.get("poster_url"):
            st.image(data["poster_url"], use_container_width=True)
        else:
            st.write("🖼️ No poster")
        st.markdown("</div>", unsafe_allow_html=True)

    with right:
        st.markdown("<div class='card'>", unsafe_allow_html=True)
        st.markdown(f"## {data.get('title','')}")
        release = data.get("release_date") or "-"
        genres = ", ".join([g["name"] for g in data.get("genres", [])]) or "-"
        st.markdown(
            f"<div class='small-muted'>Release: {release}</div>", unsafe_allow_html=True
        )
        st.markdown(
            f"<div class='small-muted'>Genres: {genres}</div>", unsafe_allow_html=True
        )
        st.markdown("---")
        st.markdown("### Overview")
        st.write(data.get("overview") or "No overview available.")
        st.markdown("</div>", unsafe_allow_html=True)

    if data.get("backdrop_url"):
        st.markdown("#### Backdrop")
        st.image(data["backdrop_url"], use_container_width=True)

    st.divider()
    st.markdown("### ✅ Recommendations")

    title = (data.get("title") or "").strip()
    if title:
        bundle, err2 = api_get_json(
            "/movie/search",
            params={"query": title, "tfidf_top_n": 12, "genre_limit": 12},
        )

        if not err2 and bundle:
            st.markdown("#### 🔎 Similar Movies (TF-IDF)")
            poster_grid(
                to_cards_from_tfidf_items(bundle.get("tfidf_recommendations")),
                cols=grid_cols,
                key_prefix="details_tfidf",
            )

            st.markdown("#### 🎭 More Like This (Genre)")
            poster_grid(
                normalize_cards(bundle.get("genre_recommendations", [])),
                cols=grid_cols,
                key_prefix="details_genre",
            )
        else:
            st.info("Showing Genre recommendations (fallback).")
            genre_only, err3 = api_get_json(
                "/recommend/genre", params={"tmdb_id": tmdb_id, "limit": 18}
            )
            if not err3 and genre_only:
                poster_grid(
                    normalize_cards(genre_only),
                    cols=grid_cols,
                    key_prefix="details_genre_fallback",
                )
            else:
                st.warning("No recommendations available right now.")
    else:
        st.warning("No title available to compute recommendations.")