# config.py

import os

API_KEY = "c01dg2976j"

LASTFM_API_KEY = "75009eb3a36fc7e933cc16815c1aed90"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

FPCALC_WINDOWS = os.path.join(
    BASE_DIR,
    "fpcalc.exe"
)

HEADERS = {
    "User-Agent": "MusicIdentifier/1.0"
}

GENEROS = [
    "Rock",
    "Metal",
    "Pop",
    "Hip Hop",
    "Jazz",
    "Blues",
    "Country",
    "Electronic",
    "R&B",
    "Latin",
    "Reggae",
    "Indie",
    "Soul",
    "Gospel",
    "Classical",
    "Dance",
]