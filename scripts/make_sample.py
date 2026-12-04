"""Regenerate the fictional demo dataset in examples/ (deterministic, seed 7)."""
import csv
import json
import random
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
rng = random.Random(7)
TOPICS = [
    ("5 dakikada kahvaltı: {n} pratik tarif", "#kahvaltı #pratiktarif #kolaytarifler", 1.6),
    ("Ekmeği bayatlatmamanın {n} yolu", "#mutfakipuçları #israfetme", 1.4),
    ("Bugün ne pişirsem?", "#yemek #akşamyemeği #tarif #lezzet #mutfak #evyemekleri #yemektarifleri #food #foodie #instafood #yummy #delicious", 0.6),
    ("Annemin mercimek çorbası tarifi", "#çorba #mercimekçorbası", 1.2),
    ("Mutfak alışverişinde {n} para tasarrufu taktiği", "#tasarruf #mutfakipuçları", 1.8),
    ("Hafta sonu brunch masam", "#brunch #hafta sonu #sofra", 0.8),
    ("Quick {n}-minute dinner idea", "#easyrecipes #dinnerideas", 1.1),
]
CTAS = ["Kaydet, sonra lazım olur!", "Bunu bir arkadaşına gönder.", "Sen hangisini denersin? Yorumlara yaz.", "", "", ""]
rows = []
start = datetime(2026, 8, 3, 9, 0)
t = start
for i in range(42):
    t += timedelta(days=rng.choice([1, 2, 2, 3, 3, 4]) if i != 20 else 13)
    t = t.replace(hour=rng.choice([8, 12, 13, 17, 18, 19, 20, 21]))
    topic, tags, quality = rng.choice(TOPICS)
    fmt = rng.choices(["Instagram reel", "Instagram carousel", "Instagram image"], [3, 4, 3])[0]
    evening = 18 <= t.hour < 22
    cta = rng.choice(CTAS)
    q = quality * (1.35 if fmt == "Instagram carousel" else 1) * (1.2 if evening else 1) * (1.15 if cta else 1)
    q *= 1 + i / 80  # slow upward trend
    reach = int((5200 if fmt == "Instagram reel" else 2300) * rng.uniform(0.6, 1.5) * (q ** 0.5))
    likes = int(reach * 0.045 * q * rng.uniform(0.7, 1.3))
    comments = int(reach * 0.003 * q * rng.uniform(0.5, 1.5))
    saves = int(reach * (0.012 if fmt == "Instagram carousel" else 0.005) * q * rng.uniform(0.6, 1.4))
    shares = int(reach * 0.004 * q * rng.uniform(0.5, 1.5))
    dur = rng.choice([14, 22, 35, 48]) if fmt == "Instagram reel" else ""
    caption = topic.format(n=rng.choice([3, 5, 7])) + "\n\n" + ("Detaylar kaydırınca. " if fmt == "Instagram carousel" else "") + cta + "\n\n" + tags
    rows.append({
        "Post ID": f"18{rng.randrange(10**15, 10**16)}",
        "Description": caption.strip(),
        "Duration (sec)": dur,
        "Publish time": t.strftime("%m/%d/%Y %H:%M"),
        "Permalink": f"https://www.instagram.com/p/demo{i:03d}/",
        "Post type": fmt,
        "Date": "Lifetime",
        "Views": int(reach * rng.uniform(1.3, 2.2)),
        "Reach": reach,
        "Likes": likes,
        "Shares": shares,
        "Follows": int(reach * 0.0012 * q * rng.uniform(0.3, 1.7)),
        "Comments": comments,
        "Saves": saves,
        "Average watch time (sec)": round(dur * rng.uniform(0.2, 0.55), 1) if dur else "",
    })
with open(ROOT / "examples" / "sample_posts.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
profile = {
    "username": "demo.mutfak",
    "followers": 12400,
    "niche": "pratik ev yemekleri / practical home cooking",
    "language": "tr",
    "goal": "takipçi artışı ve marka iş birlikleri",
    "timezone": "Europe/Istanbul",
    "bio": "Pratik tarifler 🍳 | Yeni tarif her gün",
    "follower_history": [
        {"date": "2026-08-01", "followers": 11650},
        {"date": "2026-09-01", "followers": 11890},
        {"date": "2026-10-01", "followers": 12150},
        {"date": "2026-11-01", "followers": 12400},
    ],
}
(ROOT / "examples" / "sample_profile.json").write_text(json.dumps(profile, ensure_ascii=False, indent=2), "utf-8")
print(len(rows), "posts written")
