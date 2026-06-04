from __future__ import annotations

import re
import unicodedata


_BRACKET_SEPARATORS = {
    "(",
    ")",
    "（",
    "）",
    "[",
    "]",
    "［",
    "］",
    "{",
    "}",
    "｛",
    "｝",
    "<",
    ">",
    "《",
    "》",
    "【",
    "】",
    "「",
    "」",
    "『",
    "』",
}

_SYMBOL_SEPARATORS = {
    "￥",
    "¥",
    "$",
    "€",
    "£",
    "®",
    "™",
    "°",
}


def normalize_title(title: str) -> str:
    s = unicodedata.normalize("NFKC", title).lower()
    out = []
    prev_ascii_alpha = False
    prev_ascii_digit = False
    for ch in s:
        if ch.isspace():
            out.append(" ")
            prev_ascii_alpha = False
            prev_ascii_digit = False
            continue
        if ch in _BRACKET_SEPARATORS:
            out.append(" ")
            prev_ascii_alpha = False
            prev_ascii_digit = False
            continue
        if ch in _SYMBOL_SEPARATORS:
            out.append(" ")
            prev_ascii_alpha = False
            prev_ascii_digit = False
            continue
        if unicodedata.category(ch).startswith("P"):
            out.append(" ")
            prev_ascii_alpha = False
            prev_ascii_digit = False
            continue
        ascii_alpha = ch.isascii() and ch.isalpha()
        ascii_digit = ch.isascii() and ch.isdigit()
        if (prev_ascii_alpha and ascii_digit) or (prev_ascii_digit and ascii_alpha):
            out.append(" ")
        out.append(ch)
        prev_ascii_alpha = ascii_alpha
        prev_ascii_digit = ascii_digit
    return re.sub(r"\s+", " ", "".join(out)).strip()


def tokenize(text: str) -> set[str]:
    return {t for t in text.split() if t}
