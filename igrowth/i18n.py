"""Minimal i18n: JSON message catalogs in igrowth/locales/<lang>.json.

Missing keys fall back to English, so a partial translation never breaks a report.
Add a language by copying en.json to <code>.json and translating the values.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

LOCALE_DIR = Path(__file__).with_name("locales")
DEFAULT = "en"
RTL = {"ar", "fa", "he", "ur"}
_DECIMAL = {"en": ".", "hi": ".", "ja": "."}
_THOUSANDS = {"en": ",", "hi": ",", "ja": ",", "fr": " ", "ru": " ", "ar": ","}


@lru_cache(maxsize=None)
def _catalog(lang: str) -> dict[str, str]:
    p = LOCALE_DIR / f"{lang}.json"
    return json.loads(p.read_text("utf-8")) if p.exists() else {}


def available() -> list[str]:
    return sorted(p.stem for p in LOCALE_DIR.glob("*.json"))


def normalize(lang: str | None) -> str:
    code = (lang or DEFAULT).strip().lower().replace("_", "-").split("-")[0]
    return code if (LOCALE_DIR / f"{code}.json").exists() else DEFAULT


def t(key: str, lang: str = DEFAULT, **kw: Any) -> str:
    lang = normalize(lang)
    s = _catalog(lang).get(key) or _catalog(DEFAULT).get(key) or key
    try:
        return s.format(**kw)
    except (KeyError, IndexError, ValueError):
        return s


def fmt_num(x: Any, lang: str = DEFAULT, digits: int = 1) -> str:
    if x is None:
        return "–"
    if not isinstance(x, (int, float)):
        return str(x)
    lang = normalize(lang)
    if float(x).is_integer() and abs(x) >= 100:
        digits = 0
    s = f"{x:,.{digits}f}"
    dec = _DECIMAL.get(lang, ",")
    tho = _THOUSANDS.get(lang, ".")
    return s.replace(",", "\0").replace(".", dec).replace("\0", tho)
