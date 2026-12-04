"""Interactive, no-command launcher: double-click baslat.bat / start.bat / start.sh."""
from __future__ import annotations

import json
import sys
import time
import webbrowser
from datetime import datetime
from pathlib import Path

from .i18n import available, normalize
from .loaders import load_posts, load_profile
from .metrics import analyze
from .recommend import recommend
from .report import to_html, to_markdown

ROOT = Path.cwd()
DATA = ROOT / "data"
EXAMPLES = Path(__file__).resolve().parent.parent / "examples"

UI = {
    "tr": {
        "title": "Instagram Büyüme Analizi",
        "menu": "\n1) Kendi verimi analiz et\n2) Örnek veriyle dene\n3) Veriyi nasıl alırım?\n0) Çıkış\nSeçim: ",
        "found": "data klasöründe bulunan dosyalar:",
        "pick": "Numara yazın ya da dosyayı/klasörü bu pencereye sürükleyip Enter'a basın: ",
        "drag": "Dosyayı veya klasörü bu pencereye sürükleyip Enter'a basın\n(Meta Business Suite CSV'si, Instagram indirme klasörü ya da JSON): ",
        "notfound": "Bulunamadı: {p}",
        "followers": "Takipçi sayınız (boş geçebilirsiniz): ",
        "lang": "Rapor dili [{langs}] (Enter = tr): ",
        "working": "Analiz ediliyor...",
        "done": "Hazır! Puan: {score}/100 — rapor tarayıcıda açılıyor:\n{path}",
        "nodata": "Dosyada gönderi bulunamadı.",
        "error": "Hata: {e}",
        "help": ("\nVeri almanın en kolay yolu:\n"
                 " 1. business.facebook.com → İstatistikler → İçerik\n"
                 " 2. Instagram'ı seçin, son 90 günü seçin\n"
                 " 3. 'Verileri dışa aktar' → CSV\n"
                 " 4. İnen dosyayı 'data' klasörüne koyun ya da 1. seçenekte sürükleyin.\n"
                 "Ayrıntılar: docs/DATA_SOURCES.md"),
        "again": "\nAna menüye dönmek için Enter...",
    },
    "en": {
        "title": "Instagram Growth Analyst",
        "menu": "\n1) Analyze my data\n2) Try with sample data\n3) How do I get my data?\n0) Exit\nChoice: ",
        "found": "Files found in the data folder:",
        "pick": "Type a number, or drag a file/folder into this window and press Enter: ",
        "drag": "Drag your file or folder into this window and press Enter\n(Meta Business Suite CSV, Instagram download folder or JSON): ",
        "notfound": "Not found: {p}",
        "followers": "Your follower count (optional, press Enter to skip): ",
        "lang": "Report language [{langs}] (Enter = en): ",
        "working": "Analyzing...",
        "done": "Done! Score: {score}/100 — opening the report in your browser:\n{path}",
        "nodata": "No posts found in that file.",
        "error": "Error: {e}",
        "help": ("\nEasiest way to get your data:\n"
                 " 1. business.facebook.com → Insights → Content\n"
                 " 2. Pick Instagram and the last 90 days\n"
                 " 3. 'Export data' → CSV\n"
                 " 4. Put the file in the 'data' folder or drag it in with option 1.\n"
                 "Details: docs/DATA_SOURCES.md"),
        "again": "\nPress Enter to return to the menu...",
    },
}


def _local_offset() -> str:
    off = -(time.altzone if time.daylight and time.localtime().tm_isdst else time.timezone)
    sign = "+" if off >= 0 else "-"
    off = abs(off)
    return f"{sign}{off // 3600:02d}:{off % 3600 // 60:02d}"


def _clean_path(s: str) -> Path:
    s = s.strip().strip('"').strip("'").strip()
    if s.startswith("& "):  # PowerShell drag-and-drop prefix
        s = s[2:].strip().strip("'").strip('"')
    return Path(s.replace("\\ ", " ")).expanduser()


def _candidates() -> list[Path]:
    if not DATA.is_dir():
        return []
    files = [p for p in sorted(DATA.iterdir()) if p.suffix.lower() in (".csv", ".tsv", ".json") or p.is_dir()]
    return [p for p in files if p.name != "profile.json"]


def _run(ui: dict, posts_path: Path, profile_path: Path | None, followers: float | None, lang: str) -> None:
    print(ui["working"])
    posts = load_posts(posts_path)
    if not posts:
        print(ui["nodata"])
        return
    profile = load_profile(profile_path) if profile_path and profile_path.exists() else load_profile(None)
    if followers:
        profile.followers = followers
    res = analyze(posts, profile, tz=profile.timezone or _local_offset())
    recs = recommend(res, lang)
    res["recommendations"], res["report_language"] = recs, lang
    out = ROOT / "reports" / datetime.now().strftime("%Y-%m-%d_%H%M")
    out.mkdir(parents=True, exist_ok=True)
    (out / "analysis.json").write_text(json.dumps(res, ensure_ascii=False, indent=2, default=str), "utf-8")
    (out / "report.md").write_text(to_markdown(res, recs, lang), "utf-8")
    html = out / "report.html"
    html.write_text(to_html(res, recs, lang), "utf-8")
    print(ui["done"].format(score=res["score"]["total"], path=html))
    webbrowser.open(html.resolve().as_uri())


def _ask(prompt: str) -> str:
    return input(prompt).replace("﻿", "").strip()


def main(ui_lang: str = "en") -> int:
    ui = UI.get(ui_lang, UI["en"])
    print("=" * 44 + f"\n  {ui['title']}\n" + "=" * 44)
    while True:
        try:
            choice = _ask(ui["menu"])
        except (EOFError, KeyboardInterrupt):
            return 0
        try:
            if choice == "0":
                return 0
            if choice == "3":
                print(ui["help"])
            elif choice == "2":
                _run(ui, EXAMPLES / "sample_posts.csv", EXAMPLES / "sample_profile.json", None, ui_lang)
            elif choice == "1":
                files = _candidates()
                if files:
                    print(ui["found"])
                    for i, f in enumerate(files, 1):
                        print(f"  {i}) {f.name}")
                    ans = _ask(ui["pick"])
                    path = files[int(ans) - 1] if ans.isdigit() and 0 < int(ans) <= len(files) else _clean_path(ans)
                else:
                    path = _clean_path(_ask(ui["drag"]))
                if not path.exists():
                    print(ui["notfound"].format(p=path))
                    continue
                profile = DATA / "profile.json"
                followers = None
                if not profile.exists():
                    f = _ask(ui["followers"]).replace(".", "").replace(",", "")
                    followers = float(f) if f.isdigit() else None
                lang = _ask(ui["lang"].format(langs=", ".join(available()))) or ui_lang
                _run(ui, path, profile, followers, normalize(lang))
            else:
                continue
        except (EOFError, KeyboardInterrupt):
            return 0
        except Exception as e:  # keep the window alive for non-technical users
            print(ui["error"].format(e=e))
        try:
            input(ui["again"])
        except (EOFError, KeyboardInterrupt):
            return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "en"))
