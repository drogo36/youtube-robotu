"""Sıralama Shorts'u ("En çılgın 6 ...") — tamamen kendi çizdiğimiz kartlarla, telifsiz.

Bilinen formül: 6 madde, iki satırlık başlık ve renkli anahtar kelimeler, karışık gösterim sırası
(önce #2, sonra atlayarak, #1 en sonda). Her bilgi Wikipedia'dan doğrulanır.
"""
import json
import random
import shutil
from datetime import datetime

import requests
from PIL import ImageDraw

from . import config, db, quiz, writer
from .log import log

W, H = quiz.W, quiz.H
UA = {"User-Agent": "RespawnReportBot/1.0 (https://github.com/drogo36/youtube-robotu; robot@users.noreply.github.com)"}
KEY_COLORS = [(0, 229, 204), (255, 70, 90), (120, 200, 255)]


def _wiki_intro(title):
    try:
        r = requests.get("https://en.wikipedia.org/w/api.php", headers=UA, timeout=20, params={
            "action": "query", "prop": "extracts", "exintro": 1, "explaintext": 1, "redirects": 1,
            "titles": title, "format": "json"})
        page = next(iter(r.json().get("query", {}).get("pages", {}).values()), {})
        return (page.get("extract") or "").strip()[:1800]
    except Exception as e:
        log.warning(f"Wikipedia okunamadı ({title}): {e}")
        return ""


def _order(n):
    """#2 ile aç, ortada zıpla, #1'i sona sakla."""
    middle = list(range(3, n + 1))
    random.shuffle(middle)
    return [2] + middle + [1]


# ----------------------------------------------------------------------------- çizim
def _header(im, d, data):
    """İki satırlık başlık; anahtar kelimeler renkli."""
    keys = [k.lower() for k in data.get("keywords", [])]
    y = 150
    for line in data["header_lines"][:2]:
        words = line.upper().split()
        size = 84
        f = quiz._font(size)
        while f.getlength(" ".join(words)) > 980 and size > 44:
            size -= 4
            f = quiz._font(size)
        x = (W - f.getlength(" ".join(words))) / 2
        for w in words:
            col = (255, 255, 255)
            for i, k in enumerate(keys):
                if w.lower().strip("!?.,") in k.split():
                    col = KEY_COLORS[i % len(KEY_COLORS)]
            d.text((x, y), w, font=f, fill=col, stroke_width=7, stroke_fill=(15, 8, 35))
            x += f.getlength(w + " ")
        y += size + 22


def card(data, theme, path, shown, current=None):
    """shown: şimdiye kadar açıklanan sıralar; current: şu an anlatılan madde."""
    im = quiz._bg(theme, (current or {}).get("rank", 0) + 7)
    d = ImageDraw.Draw(im, "RGBA")
    _header(im, d, data)
    if current:
        d.rounded_rectangle((60, 400, W - 60, 1150), radius=60, fill=(255, 255, 255, 235))
        e = quiz._emojis(current.get("emoji", ""), 1) or ["⭐"]
        quiz._paste_row(im, e, 610, 250)
        d.ellipse((90, 430, 290, 630), fill=(255, 214, 0))
        quiz._text(d, (190, 530), f"#{current['rank']}", 92, fill=(30, 10, 40), stroke=0)
        for k, line in enumerate(quiz._wrap(current["name"].upper(), 74, 880)):
            quiz._text(d, (W // 2, 820 + k * 84), line, 74, fill=(30, 10, 40), stroke=0)
        for k, line in enumerate(quiz._wrap(current.get("screen_fact", ""), 50, 900)[:2]):
            quiz._text(d, (W // 2, 1010 + k * 62), line, 50, fill=(90, 40, 140), stroke=0)
    else:
        quiz._paste_row(im, ["🏆"], 700, 300)
        quiz._text(d, (W // 2, 960), f"TOP {len(data['items'])}", 110, fill=(255, 214, 0))
    # sıralama listesi: açılan yerler dolar, kalanlar "?" — izleyici #1'i görmek için bekler
    n = len(data["items"])
    top = 1200
    for r in range(1, n + 1):
        y = top + (r - 1) * 92
        item = next((it for it in data["items"] if it["rank"] == r and r in shown), None)
        hot = current and current["rank"] == r
        d.rounded_rectangle((90, y, W - 90, y + 78), radius=30,
                            fill=(255, 214, 0, 240) if hot else (15, 8, 35, 170))
        label = f"{r}.  {item['name'].upper()}" if item else f"{r}.  ?"
        f = quiz._font(46)
        while f.getlength(label) > 860:
            label = label[:-2]
        d.text((130, y + 39), label, font=f, anchor="lm", fill=(30, 10, 40) if hot else (255, 255, 255))
    quiz._brand(d)
    im.save(path)


# ----------------------------------------------------------------------------- senaryo
def write():
    lang = writer.LANG_NAME.get(config.LANGUAGE, "English")
    from . import season, trends, office
    used = ", ".join(quiz._used_answers()[-60:]) or "none"
    plan = writer._json(writer.ask_claude(f"""Plan a viral "ranking" YouTube Short for this audience: {config.COUNTRY_PROFILE}
{trends.local_pulse()}{office.strategy_brief()}
{season.WINTER_PROMPT if season.active() else ""}
Rank 6 REAL things that this audience finds fascinating (e.g. "most insane animals", "scariest places on Earth",
"craziest world records", "most legendary football goals" is NOT allowed because we have no footage; choose things
explainable with one emoji and one fact). Avoid these recent items: {used}.
Each item must be an existing English Wikipedia article. The ranking is our own opinion of how mind-blowing it is.
Reply ONLY with JSON: {{"theme_en": "...", "header_lines": ["line 1 in {lang}", "line 2 in {lang}"],
"keywords": ["1-2 key words from the header that tell the topic instantly"],
"items": [{{"wiki": "exact English Wikipedia title", "name": "short name in {lang}", "emoji": "1 single emoji"}}] x6}}""",
                                          1500, None))
    items = []
    for it in plan.get("items", [])[:7]:
        text = _wiki_intro(it.get("wiki", ""))
        if len(text) > 200:
            it["source"] = text
            items.append(it)
    if len(items) < 5:
        raise ValueError("yeterli doğrulanmış madde yok")
    items = items[:6]
    facts = "\n\n".join(f"[{i}] {it['wiki']}: {it['source']}" for i, it in enumerate(items))
    data = writer._json(writer.ask_claude(f"""Write the script of a ranking Short in {lang} (natural, for teens).
!!! Every spoken line, screen_fact, title and description MUST be in {lang}{" (Devanagari script)" if config.LANGUAGE == "hi" else ""}.
Topic: {plan.get('theme_en')}. Items with their Wikipedia text (use ONLY facts from this text, never add numbers,
dates or claims that are not in it):
{facts}

Rank them 1-6 (1 = most mind-blowing). For each item write a spoken line (max 15 words, fast and punchy) that starts with
"Number N" in {lang} and gives its single most surprising fact, and a screen_fact (max 7 words).
Reply ONLY with JSON: {{"intro_line": "spoken hook, max 12 words, promise that number 1 is unbelievable",
"items": [{{"index": 0, "rank": 1, "line": "...", "screen_fact": "..."}}] (one per item, ranks 1..{len(items)} unique),
"outro_line": "spoken, max 14 words: ask which should be number 1 and to comment",
"title": "in {lang}, max 50 chars, a ranking title with a curiosity hook and 1 emoji, e.g. 'Ranking The Most Insane Animals On Earth 🤯', then ' #shorts' + 1 hashtag", "description": "2 sentences in {lang} + 8 hashtags",
"tags": ["12 search tags"]}}""", 2500, None))
    ranked = []
    for x in data.get("items", []):
        try:
            base = items[int(x["index"])]
        except Exception:
            continue
        ranked.append({**base, "rank": int(x["rank"]), "line": x.get("line", ""), "screen_fact": x.get("screen_fact", "")})
    ranks = sorted(r["rank"] for r in ranked)
    if len(ranked) < 5 or ranks != list(range(1, len(ranked) + 1)):
        raise ValueError("sıralama tutarsız")
    data["items"] = ranked
    data["header_lines"] = [str(x) for x in plan.get("header_lines", [])][:2] or [plan.get("theme_en", "TOP 6")]
    data["keywords"] = plan.get("keywords", [])
    data["title"] = str(data.get("title", "")).strip()[:95] or " ".join(data["header_lines"])[:85]
    if "#shorts" not in data["title"].lower():
        data["title"] = (data["title"][:85] + " #shorts").strip()
    data["tags"] = [str(t) for t in (data.get("tags") or [])][:15]
    data["format"] = "rank"
    return data


def build(data, work, out_path):
    from . import season
    themes = season.WINTER_THEMES if season.active() == "winter" else quiz.THEMES
    theme = random.choice(themes)
    segs, shown = [], set()
    n = 0

    def spoken(text, draw, pad):
        nonlocal n
        n += 1
        mp3, s = quiz._say(text, work, f"v{n}")
        png, wav = work / f"c{n}.png", work / f"a{n}.wav"
        draw(png)
        quiz._fit(mp3, s + pad, wav)
        segs.append((png, round(s + pad, 2), wav))

    spoken(data["intro_line"], lambda p: card(data, theme, p, set()), 0.2)
    by_rank = {it["rank"]: it for it in data["items"]}
    for r in _order(len(data["items"])):
        it = by_rank[r]
        shown.add(r)
        spoken(it["line"], lambda p, it=it, s=set(shown): card(data, theme, p, s, it), 0.45)
    spoken(data["outro_line"], lambda p: card(data, theme, p, set(by_rank)), 0.6)
    quiz.concat(segs, work, out_path)
    season.snow(out_path)
    log.info(f"Sıralama videosu hazır: {out_path.name} ({sum(s for _, s, _ in segs):.1f} sn)")


def make(upload=True):
    from .pipeline import youtube_upload, _slug, _cleanup_outputs
    from . import office
    log.info("Format: Sıralama (Top 6)")
    data = write()
    log.info(f"Başlık: {data['title']}")
    stamp = datetime.now().strftime("%Y%m%d_%H%M")
    work = config.WORK / f"rank_{stamp}"
    work.mkdir(parents=True, exist_ok=True)
    try:
        out = config.OUTPUT / f"{stamp}_{_slug(data['title'])}.mp4"
        build(data, work, out)
        slim = {k: v for k, v in data.items() if k != "items"}
        slim["items"] = [{k: v for k, v in it.items() if k != "source"} for it in data["items"]]
        out.with_suffix(".json").write_text(json.dumps(slim, ensure_ascii=False, indent=2), encoding="utf-8")
        vid = youtube_upload(out, data) if upload else None
        db.mark_seen([f"quiz:{it['wiki']}" for it in data["items"]])
        db.add_video("rank", f"rank:{stamp}", data["title"], out, vid, "yuklendi" if vid else "uretildi")
        if vid:
            office.record_video(data, vid, {"title": data["title"], "topic": "rank"})
        return out
    finally:
        shutil.rmtree(work, ignore_errors=True)
        _cleanup_outputs()
