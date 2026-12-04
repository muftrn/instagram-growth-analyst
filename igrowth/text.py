"""Caption analysis that works across the languages creators publish in."""
from __future__ import annotations

import re
from typing import Any

HASHTAG_RE = re.compile(r"#([^\s#@.,!?;:()\[\]{}\"'“”‘’«»<>/\\|]+)")
MENTION_RE = re.compile(r"@([A-Za-z0-9_.]+)")
URL_RE = re.compile(r"https?://\S+|www\.\S+")
TOKEN_SPLIT_RE = re.compile(r"[\s.,!?¿¡;:()\[\]{}\"“”‘’'«»…\-–—/\\|*+=<>~`^%&$€£₺#@0-9،؟।]+")

STOPWORDS: dict[str, set[str]] = {
    "en": set("the and you your this that with for are is to of in it my on how what from have all more just can "
              "will about when not but was they them our out get like".split()),
    "tr": set("ve bir bu da de için ile çok ne mi mı gibi daha ama en sen ben var yok her olan nasıl bunu şu kadar "
              "sonra değil hiç diye ki o bi şey artık bence".split()),
    "es": set("el la los las de que y en un una para con por es tu mi más como pero lo del al se no este esta muy "
              "también hay".split()),
    "pt": set("o a os as de que e em um uma para com por é você seu sua mais como mas do da no na não isso muito "
              "também tem".split()),
    "fr": set("le la les de des et en un une pour avec est vous tu que qui pas plus dans sur ce cette mais du au "
              "très aussi".split()),
    "de": set("der die das und ist du ich nicht mit für ein eine auf den dem zu es sie wie auch mehr dein aber "
              "von sehr hier".split()),
    "it": set("il lo la gli le di che e è un una per con non sono più come ma del della questo molto anche tu ti "
              "ho".split()),
    "id": set("yang dan di ini itu untuk dengan aku kamu tidak ada dari ke juga bisa akan sudah saya kita apa "
              "jadi lebih banget nya".split()),
}
ALL_STOPWORDS = set().union(*STOPWORDS.values()) | {"https", "http", "www", "com", "link", "bio"}

_CHAR_BONUS = {
    "tr": "ığşİĞŞ", "es": "ñ¿¡", "pt": "ãõ", "de": "äß", "fr": "œêè", "it": "ìò",
}

_SCRIPTS = (
    ("ar", 0x0600, 0x06FF), ("ar", 0x0750, 0x077F), ("ru", 0x0400, 0x04FF), ("hi", 0x0900, 0x097F),
    ("ja", 0x3040, 0x30FF), ("zh", 0x4E00, 0x9FFF), ("ko", 0xAC00, 0xD7AF), ("th", 0x0E00, 0x0E7F),
    ("he", 0x0590, 0x05FF), ("bn", 0x0980, 0x09FF),
)

# Calls to action in the languages most used on Instagram. Prefix match, case-insensitive.
CTA_KEYWORDS: dict[str, list[str]] = {
    "en": ["comment", "save this", "save it", "save for", "share this", "share with", "send this", "send to",
           "follow", "link in bio", "tag a", "tag your", "tag someone", "dm me", "dm us", "subscribe",
           "turn on notifications", "let me know", "drop a", "tell me", "click", "shop now"],
    "tr": ["yorum", "kaydet", "paylaş", "takip et", "takipte kal", "biyografi", "bio'da", "biyodaki",
           "etiketle", "dm", "gönder", "yaz bakalım", "yazın", "söyle", "beğen", "kaçırma", "tıkla"],
    "es": ["comenta", "guarda", "comparte", "sígueme", "sigue", "link en la bio", "enlace en la bio",
           "etiqueta", "envía", "manda", "dime", "cuéntame"],
    "pt": ["comente", "comenta", "salve", "salva", "compartilhe", "siga", "segue", "link na bio",
           "marque", "envia", "manda", "me conta"],
    "fr": ["commente", "enregistre", "sauvegarde", "partage", "abonne", "lien en bio", "identifie",
           "envoie", "dis-moi", "dites-moi"],
    "de": ["kommentier", "speicher", "teile", "folge", "link in bio", "markiere", "schick", "sag mir",
           "schreib"],
    "it": ["commenta", "salva", "condividi", "segui", "link in bio", "tagga", "invia", "dimmi", "scrivi"],
    "id": ["komen", "simpan", "bagikan", "share", "ikuti", "follow", "link di bio", "tag", "kirim"],
    "ar": ["علق", "اكتب", "احفظ", "شارك", "تابع", "الرابط في البايو", "منشن", "أرسل"],
    "hi": ["कमेंट", "सेव", "शेयर", "फॉलो", "लिंक बायो", "टैग", "बताओ", "बताएं"],
    "ru": ["комментар", "напиши", "сохрани", "поделись", "подпишись", "ссылка в био", "отметь", "отправь"],
    "ja": ["コメント", "保存", "シェア", "フォロー", "プロフィールのリンク", "教えて"],
}


def _kw_pattern(kw: str) -> re.Pattern:
    if kw.isascii():
        tail = r"\b" if len(kw) <= 3 else ""
        return re.compile(r"(?<![\w])" + re.escape(kw) + tail, re.IGNORECASE)
    return re.compile(re.escape(kw), re.IGNORECASE)


_CTA_PATTERNS = [_kw_pattern(k) for kws in CTA_KEYWORDS.values() for k in kws]


def count_emoji(s: str) -> int:
    n = 0
    for ch in s:
        o = ord(ch)
        if 0x1F000 <= o <= 0x1FAFF or 0x2600 <= o <= 0x27BF:
            n += 1
    return n


def clean_text(s: str) -> str:
    s = URL_RE.sub(" ", s)
    s = HASHTAG_RE.sub(" ", s)
    s = MENTION_RE.sub(" ", s)
    return s


def tokens(s: str) -> list[str]:
    out = []
    for tok in TOKEN_SPLIT_RE.split(clean_text(s).casefold()):
        if tok and any(ch.isalpha() for ch in tok):
            out.append(tok)
    return out


def detect_language(text: str) -> str:
    """Tiny, dependency-free language guess. Returns an ISO 639-1 code or 'und'."""
    s = clean_text(text or "")
    script_counts: dict[str, int] = {}
    latin = 0
    for ch in s:
        o = ord(ch)
        if ch.isascii():
            if ch.isalpha():
                latin += 1
            continue
        for code, lo, hi in _SCRIPTS:
            if lo <= o <= hi:
                script_counts[code] = script_counts.get(code, 0) + 1
                break
        else:
            if ch.isalpha():
                latin += 1
    total = latin + sum(script_counts.values())
    if total < 3:
        return "und"
    if script_counts:
        code, n = max(script_counts.items(), key=lambda x: x[1])
        if n / total >= 0.3:
            if code == "zh" and script_counts.get("ja"):
                return "ja"
            return code
    toks = tokens(s)
    scores = {lang: sum(1 for t in toks if t in words) for lang, words in STOPWORDS.items()}
    for lang, chars in _CHAR_BONUS.items():
        scores[lang] += 2 * sum(s.count(c) for c in chars)
    best = max(scores.items(), key=lambda x: x[1])
    if best[1] >= 2:
        return best[0]
    return "en" if latin >= 3 and best[1] == 0 and len(toks) >= 3 else (best[0] if best[1] else "und")


def hook_of(caption: str) -> str:
    for line in (caption or "").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            if len(line) > 150:
                cut = re.split(r"(?<=[.!?。！？])\s", line, maxsplit=1)[0]
                return cut[:150]
            return line
    return ""


def has_cta(caption: str) -> bool:
    return any(p.search(caption or "") for p in _CTA_PATTERNS)


def analyze_caption(caption: str) -> dict[str, Any]:
    caption = caption or ""
    hook = hook_of(caption)
    words = tokens(caption)
    hashtags = [h.casefold() for h in HASHTAG_RE.findall(caption)]
    return {
        "chars": len(caption),
        "words": len(words),
        "hashtags": hashtags,
        "hashtag_count": len(hashtags),
        "mentions": len(MENTION_RE.findall(caption)),
        "emoji": count_emoji(caption),
        "hook": hook,
        "hook_words": len(tokens(hook)),
        "hook_question": any(q in hook for q in "?¿؟？"),
        "hook_number": bool(re.search(r"\d", hook)),
        "has_cta": has_cta(caption),
        "language": detect_language(caption),
        "keywords": [w for w in words if len(w) >= 4 and w not in ALL_STOPWORDS],
    }
