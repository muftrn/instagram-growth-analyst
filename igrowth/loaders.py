"""Load Instagram post data from many sources into one normalized model.

Supported inputs
----------------
* CSV / TSV exports (Meta Business Suite, Instagram Professional Dashboard,
  third-party tools, or the bundled template). Header names are matched
  case-insensitively against aliases in several languages.
* JSON: a list of post objects, ``{"posts": [...]}``, ``{"data": [...]}``,
  raw Instagram Graph API media objects (with nested ``insights``), or the
  output of ``igrowth fetch``.
* The official Instagram "Download your information" export (JSON format):
  pass the export folder or ``posts_1.json`` / ``reels.json``. That export has
  no reach/like counts, so only cadence, format and caption analysis work.
"""
from __future__ import annotations

import csv
import io
import json
import re
import unicodedata
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

METRICS = (
    "likes", "comments", "saves", "shares", "reach", "views",
    "follows", "profile_visits", "duration", "avg_watch",
)


@dataclass
class Post:
    id: str
    timestamp: datetime | None = None
    media_type: str = "UNKNOWN"  # REEL, CAROUSEL, IMAGE, STORY, UNKNOWN
    caption: str = ""
    url: str = ""
    likes: float | None = None
    comments: float | None = None
    saves: float | None = None
    shares: float | None = None
    reach: float | None = None
    views: float | None = None
    follows: float | None = None
    profile_visits: float | None = None
    duration: float | None = None  # seconds
    avg_watch: float | None = None  # seconds

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["timestamp"] = self.timestamp.isoformat() if self.timestamp else None
        return d


@dataclass
class Profile:
    username: str = ""
    followers: float | None = None
    following: float | None = None
    niche: str = ""
    language: str = ""
    goal: str = ""
    timezone: str = ""
    bio: str = ""
    follower_history: list[tuple[datetime, float]] = field(default_factory=list)


# --------------------------------------------------------------------------
# Parsing helpers
# --------------------------------------------------------------------------

def norm_key(s: Any) -> str:
    """Lower-case, accent-preserving key with punctuation and spaces removed."""
    s = unicodedata.normalize("NFKC", str(s)).casefold()
    return re.sub(r"[\W_]+", "", s)


_NUM_RE = re.compile(r"^([+-]?[\d.,]+)(k|bin|b|mn|mio|mil|m)?$")
_SUFFIX = {"k": 1e3, "b": 1e3, "bin": 1e3, "mil": 1e3, "m": 1e6, "mn": 1e6, "mio": 1e6}


def parse_number(v: Any) -> float | None:
    """Parse '1,234', '1.234', '1,5K', '2.3M', '12%' etc. Returns None if empty.

    Note: 'B' is read as Turkish 'bin' (thousand), never billion — Instagram
    post metrics never reach billions.
    """
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().replace(" ", "").replace(" ", "").replace(" ", "")
    s = s.rstrip("%").casefold()
    if s in ("", "-", "--", "n/a", "na", "null", "none", "nan"):
        return None
    m = _NUM_RE.match(s)
    if not m:
        return None
    num, suf = m.groups()
    if "," in num and "." in num:
        if num.rfind(",") > num.rfind("."):
            num = num.replace(".", "").replace(",", ".")
        else:
            num = num.replace(",", "")
    elif "," in num:
        if not suf and re.fullmatch(r"\d{1,3}(,\d{3})+", num):
            num = num.replace(",", "")
        else:
            num = num.replace(",", ".")
    elif "." in num:
        if not suf and re.fullmatch(r"\d{1,3}(\.\d{3})+", num):
            num = num.replace(".", "")
    try:
        return float(num) * _SUFFIX.get(suf or "", 1.0)
    except ValueError:
        return None


_DATE_FORMATS = (
    "%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%S.%f%z",
    "%m/%d/%Y %H:%M", "%m/%d/%Y %H:%M:%S", "%m/%d/%Y %I:%M %p", "%m/%d/%Y",
    "%d/%m/%Y %H:%M", "%d/%m/%Y %H:%M:%S", "%d/%m/%Y",
    "%d.%m.%Y %H:%M", "%d.%m.%Y %H:%M:%S", "%d.%m.%Y",
    "%Y/%m/%d %H:%M", "%Y/%m/%d",
    "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d",
)


def parse_datetime(v: Any) -> datetime | None:
    if v is None or v == "":
        return None
    if isinstance(v, datetime):
        return v
    if isinstance(v, (int, float)) or (isinstance(v, str) and re.fullmatch(r"\d{9,13}", v.strip())):
        x = float(v)
        if x > 1e12:  # milliseconds
            x /= 1000
        return datetime.fromtimestamp(x, tz=timezone.utc)
    s = str(v).strip()
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        pass
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    return None


def normalize_media_type(*values: Any) -> str:
    s = " ".join(str(x) for x in values if x).casefold()
    if not s:
        return "UNKNOWN"
    if "story" in s or "stories" in s or "hikaye" in s or "historia" in s:
        return "STORY"
    if "reel" in s or "clips" in s:
        return "REEL"
    if any(k in s for k in ("carousel", "album", "sidecar", "karusel", "carrusel", "carrossel", "carosello", "atlıkarınca")):
        return "CAROUSEL"
    if "video" in s:
        return "REEL"
    if any(k in s for k in ("image", "photo", "foto", "picture", "resim", "görsel", "imagen", "imagem", "bild", "post", "gönderi")):
        return "IMAGE"
    return "UNKNOWN"


def fix_mojibake(s: str) -> str:
    """Instagram's JSON export stores UTF-8 bytes as latin-1 escapes."""
    try:
        return s.encode("latin-1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return s


# --------------------------------------------------------------------------
# Column aliases (priority order matters: first alias that yields a value wins)
# --------------------------------------------------------------------------

_ALIASES: dict[str, list[str]] = {
    "id": ["id", "post id", "media id", "gönderi kimliği", "gönderi id", "id de la publicación",
           "id da publicação", "id de la publication", "beitrags-id", "shortcode"],
    "timestamp": ["timestamp", "publish time", "published at", "published", "created_time", "created at",
                  "creation_timestamp", "taken_at", "date", "time", "yayınlanma zamanı", "yayınlanma saati",
                  "yayın tarihi", "tarih", "hora de publicación", "fecha de publicación", "fecha",
                  "horário de publicação", "data de publicação", "data", "heure de publication",
                  "date de publication", "veröffentlichungszeit", "veröffentlichungsdatum", "datum",
                  "ora di pubblicazione", "waktu publikasi", "время публикации"],
    "media_type": ["media_type", "post type", "type", "format", "media type", "content type", "gönderi türü",
                   "gönderi tipi", "tür", "içerik türü", "tipo de publicación", "tipo de publicação", "tipo",
                   "type de publication", "beitragstyp", "tipo di post", "jenis postingan"],
    "product": ["media_product_type", "product type", "ürün türü"],
    "caption": ["caption", "description", "text", "title", "açıklama", "altyazı", "alt yazı", "metin",
                "descripción", "descrição", "légende", "beschreibung", "descrizione", "deskripsi", "описание"],
    "url": ["permalink", "url", "link", "post link", "kalıcı bağlantı", "bağlantı", "enlace permanente",
            "link permanente", "lien permanent"],
    "likes": ["likes", "like_count", "like count", "beğenmeler", "beğeniler", "beğenme", "beğeni",
              "me gusta", "curtidas", "j'aime", "mentions j'aime", "gefällt mir", "mi piace", "suka",
              "отметки нравится"],
    "comments": ["comments", "comments_count", "comment count", "yorumlar", "yorum", "comentarios",
                 "comentários", "commentaires", "kommentare", "commenti", "komentar", "комментарии"],
    "saves": ["saves", "saved", "kaydetmeler", "kaydetme", "kaydedilenler", "kaydedilme", "guardados",
              "veces guardado", "salvamentos", "enregistrements", "gespeichert", "salvataggi", "disimpan",
              "сохранения"],
    "shares": ["shares", "share count", "paylaşımlar", "paylaşım", "paylaşmalar", "compartidos",
               "veces compartido", "compartilhamentos", "partages", "geteilt", "condivisioni", "dibagikan",
               "репосты"],
    "reach": ["reach", "accounts reached", "erişim", "erişilen hesaplar", "alcance", "cuentas alcanzadas",
              "contas alcançadas", "couverture", "comptes touchés", "reichweite", "copertura",
              "jangkauan", "охват"],
    "views": ["views", "plays", "video views", "impressions", "görüntülemeler", "görüntüleme",
              "gösterimler", "oynatmalar", "visualizaciones", "reproducciones", "impresiones",
              "visualizações", "reproduções", "impressões", "vues", "aufrufe", "impressionen",
              "visualizzazioni", "tayangan", "просмотры"],
    "follows": ["follows", "new followers", "follows gained", "takipler", "takip", "yeni takipçiler",
                "seguimientos", "nuevos seguidores", "novos seguidores", "abonnements", "neue follower",
                "nuovi follower", "pengikut baru", "подписки"],
    "profile_visits": ["profile visits", "profile_visits", "profile activity", "profil ziyaretleri",
                       "visitas al perfil", "visitas ao perfil", "visites du profil", "profilaufrufe",
                       "visite al profilo", "kunjungan profil"],
    "duration": ["duration (sec)", "duration", "length", "süre (sn)", "süre", "duración (s)", "duración",
                 "duração (s)", "duração", "durée (s)", "durée", "dauer (sek.)", "dauer", "durata"],
    "avg_watch": ["average watch time", "avg watch time", "avg_watch", "average watch time (sec)",
                  "ortalama izlenme süresi", "ortalama izleme süresi", "tiempo de reproducción promedio",
                  "tempo médio de visualização", "durée moyenne de visionnage",
                  "durchschnittliche wiedergabedauer"],
}
_ALIAS_NORM = {f: [norm_key(a) for a in al] for f, al in _ALIASES.items()}


def _flatten_graph(rec: dict[str, Any]) -> dict[str, Any]:
    """Flatten Graph API ``insights`` and convert ms watch time to seconds."""
    rec = dict(rec)
    ins = rec.pop("insights", None)
    if isinstance(ins, dict):
        ins = ins.get("data")
    if isinstance(ins, list):
        for item in ins:
            if not isinstance(item, dict) or "name" not in item:
                continue
            val = item.get("value")
            if val is None and item.get("values"):
                val = item["values"][0].get("value")
            if val is None and isinstance(item.get("total_value"), dict):
                val = item["total_value"].get("value")
            rec.setdefault(item["name"], val)
    ms = rec.pop("ig_reels_avg_watch_time", None)
    if ms is not None and "avg_watch" not in rec:
        n = parse_number(ms)
        rec["avg_watch"] = n / 1000 if n is not None else None
    return rec


def record_to_post(rec: dict[str, Any], idx: int = 0) -> Post:
    rec = _flatten_graph(rec)
    nrec: dict[str, Any] = {}
    for k, v in rec.items():
        nrec.setdefault(norm_key(k), v)

    def pick(fld: str, parser=None):
        for alias in _ALIAS_NORM[fld]:
            if alias in nrec:
                v = nrec[alias]
                if v is None or v == "":
                    continue
                pv = parser(v) if parser else str(v).strip()
                if pv is not None and pv != "":
                    return pv
        return None

    post = Post(
        id=str(pick("id") or f"post-{idx + 1}"),
        timestamp=pick("timestamp", parse_datetime),
        media_type=normalize_media_type(pick("media_type"), pick("product")),
        caption=pick("caption") or "",
        url=pick("url") or "",
    )
    for m in METRICS:
        setattr(post, m, pick(m, parse_number))
    return post


# --------------------------------------------------------------------------
# File readers
# --------------------------------------------------------------------------

def _decode(raw: bytes) -> str:
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16")
    for enc in ("utf-8-sig", "cp1254", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def read_csv_records(path: Path) -> list[dict[str, Any]]:
    text = _decode(path.read_bytes())
    sample = text[:4096]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
        delim = dialect.delimiter
    except csv.Error:
        delim = "\t" if path.suffix.lower() == ".tsv" else ","
    reader = csv.DictReader(io.StringIO(text), delimiter=delim)
    return [r for r in reader if any((v or "").strip() for v in r.values() if isinstance(v, str))]


def _ig_export_items(items: Iterable[dict], default_type: str) -> list[Post]:
    posts = []
    for i, it in enumerate(items):
        if not isinstance(it, dict):
            continue
        media = it.get("media") or []
        first = media[0] if media and isinstance(media[0], dict) else {}
        ts = it.get("creation_timestamp") or first.get("creation_timestamp")
        title = fix_mojibake(it.get("title") or first.get("title") or "")
        mtype = default_type
        if default_type == "IMAGE":
            if len(media) > 1:
                mtype = "CAROUSEL"
            elif str(first.get("uri", "")).lower().endswith((".mp4", ".mov")):
                mtype = "REEL"
        uri = str(first.get("uri", ""))
        posts.append(Post(id=uri or f"{default_type.lower()}-{i + 1}", timestamp=parse_datetime(ts),
                          media_type=mtype, caption=title))
    return posts


def _from_json(data: Any, name: str = "") -> list[Post]:
    if isinstance(data, dict):
        if "ig_reels_media" in data:
            return _ig_export_items(data["ig_reels_media"], "REEL")
        if "ig_stories" in data:
            return _ig_export_items(data["ig_stories"], "STORY")
        for key in ("posts", "data", "media", "items"):
            if isinstance(data.get(key), list):
                return _from_json(data[key], name)
        return []
    if isinstance(data, list):
        if data and isinstance(data[0], dict) and isinstance(data[0].get("media"), list) \
                and "creation_timestamp" in json.dumps(data[0])[:2000]:
            default = "STORY" if "stor" in name.lower() else ("REEL" if "reel" in name.lower() else "IMAGE")
            return _ig_export_items(data, default)
        return [record_to_post(r, i) for i, r in enumerate(data) if isinstance(r, dict)]
    return []


def load_posts(path: str | Path) -> list[Post]:
    """Load posts from a CSV/TSV/JSON file or an Instagram export folder."""
    p = Path(path)
    if p.is_dir():
        files = sorted(p.rglob("posts_*.json")) + sorted(p.rglob("reels.json")) + sorted(p.rglob("stories.json"))
        if not files:
            files = sorted(p.glob("*.json")) + sorted(p.glob("*.csv"))
        posts: list[Post] = []
        for f in files:
            posts.extend(load_posts(f))
        return _dedupe(posts)
    if not p.exists():
        raise FileNotFoundError(p)
    suffix = p.suffix.lower()
    if suffix in (".csv", ".tsv", ".txt"):
        posts = [record_to_post(r, i) for i, r in enumerate(read_csv_records(p))]
    elif suffix == ".json":
        posts = _from_json(json.loads(_decode(p.read_bytes())), p.name)
    elif suffix in (".xlsx", ".xls"):
        raise ValueError("Excel files are not read directly: save the sheet as CSV (UTF-8) and retry.")
    else:
        raise ValueError(f"Unsupported file type: {p.suffix}")
    return _dedupe(posts)


def _dedupe(posts: list[Post]) -> list[Post]:
    seen: dict[str, Post] = {}
    for post in posts:
        seen.setdefault(post.id, post)
    return list(seen.values())


def load_profile(path: str | Path | None) -> Profile:
    if not path:
        return Profile()
    data = json.loads(_decode(Path(path).read_bytes()))
    hist = []
    for h in data.get("follower_history", []) or []:
        d = parse_datetime(h.get("date"))
        n = parse_number(h.get("followers"))
        if d and n is not None:
            hist.append((d, n))
    hist.sort(key=lambda x: x[0].replace(tzinfo=None))
    return Profile(
        username=str(data.get("username", "")).lstrip("@"),
        followers=parse_number(data.get("followers") or data.get("followers_count")),
        following=parse_number(data.get("following") or data.get("follows_count")),
        niche=str(data.get("niche", "")),
        language=str(data.get("language", "")),
        goal=str(data.get("goal", "")),
        timezone=str(data.get("timezone", "")),
        bio=str(data.get("bio") or data.get("biography") or ""),
        follower_history=hist,
    )
