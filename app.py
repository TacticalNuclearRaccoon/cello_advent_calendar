"""Cello Advent Calendar — a Streamlit app.

Repo layout expected:
    app.py
    calendar.csv
    books/
        <book_folder>/
            cover.jpg          (any of .jpg/.jpeg/.png/.webp, named "cover")
            <exercise images>
"""

import csv
import os
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import streamlit as st

BASE_DIR = Path(__file__).parent
BOOKS_DIR = BASE_DIR / "books"
CALENDAR_FILE = BASE_DIR / "calendar.csv"
TZ = ZoneInfo("Europe/Paris")  # servers (e.g. Streamlit Cloud) run in UTC
YEAR = 2026
N_DAYS = 24
IMG_EXT = {".jpg", ".jpeg", ".png", ".webp"}

st.set_page_config(page_title="Cello Advent Calendar", page_icon="🎻", layout="wide")


# ---------- data ----------
@st.cache_data
def load_calendar() -> dict[int, dict]:
    """Read calendar.csv -> {day: row}."""
    with CALENDAR_FILE.open(newline="", encoding="utf-8") as f:
        return {int(row["day"]): row for row in csv.DictReader(f)}


@st.cache_data
def find_cover(book: str) -> Path | None:
    book_dir = BOOKS_DIR / book
    for p in sorted(book_dir.iterdir()):
        if "cover" in p.stem.lower() and p.suffix.lower() in IMG_EXT:
            return p
    return None


# ---------- dates ----------
def today() -> date:
    # Set ADVENT_TODAY=2026-12-10 to test how the app behaves on another day
    override = os.environ.get("ADVENT_TODAY")
    if override:
        return date.fromisoformat(override)
    return datetime.now(TZ).date()


def last_unlocked_day(d: date) -> int:
    if d < date(YEAR, 12, 1):
        return 0
    if d > date(YEAR, 12, N_DAYS):
        return N_DAYS
    return d.day


# ---------- state ----------
calendar = load_calendar()
max_day = last_unlocked_day(today())


def select_day(d: int) -> None:
    st.session_state.day = d
    st.query_params["day"] = str(d)


if "day" not in st.session_state:
    # Allow direct links like ?day=3, but never to a locked day
    qp = st.query_params.get("day", "")
    st.session_state.day = int(qp) if qp.isdigit() and 1 <= int(qp) <= max_day else max_day

# ---------- UI ----------
st.title("🎻 Cello Advent Calendar")

if max_day == 0:
    st.info("Patience! The first door opens on December 1st. 🎄")
    st.stop()

with st.expander("📅 All days", expanded=False):
    cols_per_row = 6
    for start in range(1, N_DAYS + 1, cols_per_row):
        cols = st.columns(cols_per_row)
        for col, d in zip(cols, range(start, start + cols_per_row)):
            locked = d > max_day
            col.button(
                f"🔒 {d}" if locked else str(d),
                key=f"btn_{d}",
                disabled=locked,
                type="primary" if d == st.session_state.day else "secondary",
                on_click=select_day,
                args=(d,),
                use_container_width=True,
            )

day = st.session_state.day
entry = calendar.get(day)

label = "Today" if day == max_day and max_day == today().day else f"December {day}"
st.header(f"{label} — Day {day}")

if entry is None:
    st.warning(f"No exercise configured for day {day} in calendar.csv.")
    st.stop()

book = entry["book"]
book_title = entry.get("book_title") or book
cover_col, exercise_col = st.columns([1, 3])

with cover_col:
    cover = find_cover(book)
    if cover:
        st.image(str(cover), caption=book_title)
    else:
        st.caption(f"(no cover found in books/{book})")

with exercise_col:
    st.subheader(book_title)
    # Several images for one day: separate them with ";" in the CSV
    for name in entry["exercise"].split(";"):
        path = BOOKS_DIR / book / name.strip()
        if path.exists():
            st.image(str(path))
        else:
            st.error(f"Missing image: books/{book}/{name.strip()}")
    if entry.get("notes"):
        st.markdown(f"**Tip:** {entry['notes']}")

# Previous / next navigation
prev_col, _, next_col = st.columns([1, 4, 1])
prev_col.button("← Previous", disabled=day <= 1, on_click=select_day, args=(day - 1,))
next_col.button("Next →", disabled=day >= max_day, on_click=select_day, args=(day + 1,))
