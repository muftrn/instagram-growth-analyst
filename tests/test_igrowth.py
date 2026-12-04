import json
import re
import shutil
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from igrowth import i18n
from igrowth.cli import main
from igrowth.graph_api import _parse_insights, flatten
from igrowth.loaders import (Post, load_posts, load_profile, normalize_media_type, parse_datetime,
                             parse_number, record_to_post)
from igrowth.metrics import analyze, get_tz
from igrowth.recommend import recommend
from igrowth.report import to_html, to_markdown
from igrowth.text import analyze_caption, detect_language, has_cta

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "examples" / "sample_posts.csv"
PROFILE = ROOT / "examples" / "sample_profile.json"


class ParsingTests(unittest.TestCase):
    def test_numbers(self):
        cases = {"1,234": 1234, "1.234": 1234, "1,5": 1.5, "2.5": 2.5, "1.234,5": 1234.5, "1,234.5": 1234.5,
                 "12K": 12000, "1,2 B": 1200, "2.3M": 2_300_000, "15%": 15, "": None, "-": None, None: None, 7: 7}
        for raw, want in cases.items():
            self.assertEqual(parse_number(raw), want, raw)

    def test_dates(self):
        self.assertEqual(parse_datetime("11/03/2026 19:30"), datetime(2026, 11, 3, 19, 30))
        self.assertEqual(parse_datetime("25/03/2026 19:30"), datetime(2026, 3, 25, 19, 30))
        self.assertEqual(parse_datetime("03.11.2026 19:30"), datetime(2026, 11, 3, 19, 30))
        self.assertIsNotNone(parse_datetime("2026-11-03T16:30:00+0000").tzinfo)
        self.assertEqual(parse_datetime(1762187400).year, 2025)
        self.assertIsNone(parse_datetime("Lifetime"))

    def test_media_types(self):
        self.assertEqual(normalize_media_type("VIDEO", "REELS"), "REEL")
        self.assertEqual(normalize_media_type("CAROUSEL_ALBUM", "FEED"), "CAROUSEL")
        self.assertEqual(normalize_media_type("IMAGE"), "IMAGE")
        self.assertEqual(normalize_media_type("Instagram reel"), "REEL")
        self.assertEqual(normalize_media_type("Hikaye"), "STORY")

    def test_multilingual_headers(self):
        p = record_to_post({"Gönderi kimliği": "x1", "Yayınlanma zamanı": "03.11.2026 19:30", "Erişim": "1.234",
                            "Beğenmeler": "50", "Kaydetmeler": "7", "Açıklama": "Merhaba"})
        self.assertEqual((p.id, p.reach, p.likes, p.saves, p.caption), ("x1", 1234, 50, 7, "Merhaba"))
        p = record_to_post({"Alcance": "900", "Me gusta": "40", "Fecha de publicación": "2026-11-03 10:00"})
        self.assertEqual((p.reach, p.likes), (900, 40))

    def test_date_column_fallback(self):
        p = record_to_post({"Publish time": "", "Date": "Lifetime", "Created at": "2026-11-03 10:00"})
        self.assertEqual(p.timestamp, datetime(2026, 11, 3, 10, 0))

    def test_graph_api_shapes(self):
        p = record_to_post({"id": "1", "media_type": "VIDEO", "media_product_type": "REELS", "like_count": 10,
                            "comments_count": 2, "insights": {"data": [
                                {"name": "reach", "values": [{"value": 500}]},
                                {"name": "saved", "values": [{"value": 9}]},
                                {"name": "ig_reels_avg_watch_time", "values": [{"value": 4500}]}]}})
        self.assertEqual((p.media_type, p.likes, p.reach, p.saves, p.avg_watch), ("REEL", 10, 500, 9, 4.5))
        ins = _parse_insights({"data": [{"name": "shares", "values": [{"value": 3}]},
                                        {"name": "views", "total_value": {"value": 99}}]})
        rec = flatten({"id": "2", "like_count": 5, "media_type": "IMAGE"}, ins)
        self.assertEqual((rec["likes"], rec["shares"], rec["views"]), (5, 3, 99))

    def test_instagram_export_folder(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            d = tmp / "your_instagram_activity" / "content"
            d.mkdir(parents=True)
            posts = [{"media": [{"uri": "media/posts/a.jpg", "creation_timestamp": 1762187400,
                                 "title": "GÃ¼zel gÃ¼n #test"}]},
                     {"media": [{"uri": "a.jpg"}, {"uri": "b.jpg"}], "creation_timestamp": 1762273800, "title": "x"}]
            (d / "posts_1.json").write_text(json.dumps(posts), "utf-8")
            (d / "reels.json").write_text(json.dumps({"ig_reels_media": [
                {"media": [{"uri": "r.mp4", "creation_timestamp": 1762360200, "title": "reel"}]}]}), "utf-8")
            loaded = load_posts(tmp)
            self.assertEqual(sorted(p.media_type for p in loaded), ["CAROUSEL", "IMAGE", "REEL"])
            self.assertIn("Güzel gün", [p.caption for p in loaded][0] + [p.caption for p in loaded][1])
        finally:
            shutil.rmtree(tmp)


class TextTests(unittest.TestCase):
    def test_caption_features(self):
        c = analyze_caption("Do you make this mistake?\nSave this for later 👇\n#cooking #EasyRecipes @friend")
        self.assertEqual(c["hashtags"], ["cooking", "easyrecipes"])
        self.assertTrue(c["hook_question"] and c["has_cta"])
        self.assertEqual(c["mentions"], 1)
        self.assertGreaterEqual(c["emoji"], 1)

    def test_cta_languages(self):
        for s in ("Kaydet, sonra lazım olur", "Guarda este post", "Salve para depois", "Enregistre ce post",
                  "Speicher dir das", "احفظ المنشور", "इसे सेव करें", "Сохрани себе", "Simpan dulu ya", "保存してね"):
            self.assertTrue(has_cta(s), s)
        self.assertFalse(has_cta("Admin panel update"))

    def test_language_detection(self):
        cases = {"tr": "Bugün çok güzel bir gün, ne dersiniz? Akşam için tarif geliyor", "en": "This is how you make the best coffee at home",
                 "es": "Esta es la mejor receta para la cena, más fácil que nunca", "pt": "Essa é a receita mais fácil para você fazer em casa",
                 "de": "Das ist das beste Rezept für dich und es ist sehr einfach", "ar": "هذه أفضل وصفة للعشاء",
                 "ru": "Это лучший рецепт для ужина", "hi": "यह रात के खाने की सबसे अच्छी रेसिपी है",
                 "ja": "これは最高のレシピです", "id": "Ini resep yang paling enak untuk kamu coba di rumah"}
        for want, text in cases.items():
            self.assertEqual(detect_language(text), want, text)


class AnalysisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = analyze(load_posts(SAMPLE), load_profile(PROFILE), tz="Europe/Istanbul")

    def test_summary(self):
        s = self.res["summary"]
        self.assertEqual(s["posts"], 42)
        self.assertEqual(s["basis"], "reach")
        self.assertTrue(0 <= self.res["score"]["total"] <= 100)
        self.assertEqual(set(self.res["formats"]), {"REEL", "CAROUSEL", "IMAGE"})

    def test_json_serializable(self):
        json.dumps(self.res, ensure_ascii=False)

    def test_recommendations_cite_evidence(self):
        recs = recommend(self.res, "en")
        self.assertTrue(recs)
        for r in recs:
            self.assertNotIn("{", r["title"] + r["body"], r["id"])

    def test_reports_all_languages(self):
        for lang in i18n.available():
            recs = recommend(self.res, lang)
            md, html = to_markdown(self.res, recs, lang), to_html(self.res, recs, lang)
            self.assertIn("|", md)
            self.assertIn(f'lang="{lang}"', html)
        self.assertIn('dir="rtl"', to_html(self.res, [], "ar"))

    def test_minimal_data(self):
        posts = [Post(id=str(i), caption="hi", likes=10 + i) for i in range(3)]
        res = analyze(posts)
        self.assertEqual(res["summary"]["basis"], "engagement")
        self.assertIn("low_data", [r["id"] for r in recommend(res)])

    def test_timezones(self):
        self.assertIsNotNone(get_tz("+03:00"))
        self.assertIsNotNone(get_tz("Europe/Istanbul"))
        with self.assertRaises(ValueError):
            get_tz("Mars/Olympus")


class LocaleTests(unittest.TestCase):
    def test_all_locales_complete(self):
        en = json.loads((i18n.LOCALE_DIR / "en.json").read_text("utf-8"))
        ph = {k: set(re.findall(r"{(\w+)}", v)) for k, v in en.items()}
        for f in i18n.LOCALE_DIR.glob("*.json"):
            data = json.loads(f.read_text("utf-8"))
            self.assertEqual(set(data), set(en), f.name)
            for k, v in data.items():
                self.assertEqual(set(re.findall(r"{(\w+)}", v)), ph[k], f"{f.name}:{k}")

    def test_number_format(self):
        self.assertEqual(i18n.fmt_num(12345.6, "en"), "12,345.6")
        self.assertEqual(i18n.fmt_num(12345.6, "tr"), "12.345,6")
        self.assertEqual(i18n.fmt_num(None, "tr"), "–")


class WizardTests(unittest.TestCase):
    def test_wizard_demo_and_drag_path(self):
        import builtins
        import webbrowser
        from unittest import mock
        from igrowth import wizard
        tmp = Path(tempfile.mkdtemp())
        answers = iter(["﻿2", "", "1", f'"{SAMPLE}"', "12400", "tr", "", "0"])
        try:
            with mock.patch.object(wizard, "ROOT", tmp), mock.patch.object(wizard, "DATA", tmp / "data"),                     mock.patch.object(builtins, "input", lambda *_: next(answers)),                     mock.patch.object(webbrowser, "open", lambda *a, **k: True), mock.patch("builtins.print"):
                self.assertEqual(wizard.main("tr"), 0)
            self.assertEqual(len(list((tmp / "reports").glob("*/report.html"))), 1)
        finally:
            shutil.rmtree(tmp)

    def test_clean_path(self):
        from igrowth.wizard import _clean_path
        self.assertEqual(_clean_path(" '/a b/c.csv' "), Path("/a b/c.csv"))
        self.assertEqual(_clean_path("& 'C:/x/y.csv'"), Path("C:/x/y.csv"))


class RepoTests(unittest.TestCase):
    def test_skill_copies_in_sync(self):
        src = (ROOT / "skills" / "instagram-growth-analyst" / "SKILL.md").read_text("utf-8")
        for d in (".claude", ".agents", ".agent"):
            copy = ROOT / d / "skills" / "instagram-growth-analyst" / "SKILL.md"
            self.assertEqual(copy.read_text("utf-8"), src, f"{d}: run python scripts/sync_skills.py")

    def test_cli_end_to_end(self):
        out = Path(tempfile.mkdtemp())
        try:
            rc = main(["analyze", "--posts", str(SAMPLE), "--profile", str(PROFILE), "--lang", "es",
                       "--tz", "+03:00", "--out", str(out)])
            self.assertEqual(rc, 0)
            self.assertTrue((out / "report.html").exists() and (out / "report.md").exists())
            data = json.loads((out / "analysis.json").read_text("utf-8"))
            self.assertEqual(data["report_language"], "es")
            self.assertEqual(main(["prompt", "content-audit"]), 0)
        finally:
            shutil.rmtree(out)


if __name__ == "__main__":
    unittest.main()
