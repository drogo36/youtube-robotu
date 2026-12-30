"""Etkileşimli Shorts: "Emojiden oyunu tahmin et" ve "Hangisini seçerdin?".

Görüntülerin tamamı burada sıfırdan çizilir (renkli zemin, emoji, yazı, geri sayım): telif riski yoktur.
İzleyici durdurup düşünür, yorumda puanını yazar, tekrar izler -> Shorts algoritmasının en sevdiği sinyaller.
"""
import json
import random
import re
import shutil
import subprocess
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from . import config, db, voice, writer
from .log import log

W, H = 1080, 1920
EMOJI_FONT = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
THEMES = [((255, 61, 127), (122, 44, 255)), ((0, 198, 255), (0, 114, 255)), ((255, 154, 0), (255, 60, 60)),
          ((0, 214, 143), (0, 122, 204)), ((180, 0, 255), (255, 0, 140)), ((255, 200, 0), (255, 94, 0))]


# ----------------------------------------------------------------------------- çizim
def _font(size):
    from .visuals import font
    return font(size)


def _emoji_ok():
    try:
        from fontTools.ttLib import TTFont
        return set(TTFont(EMOJI_FONT).getBestCmap().keys())
    except Exception:
        return None


_CMAP = None


def _emojis(text, limit=4):
    """Yalnızca fontta bulunan tek kod noktalı emojiler (ZWJ, renk tonu vb. atılır)."""
    global _CMAP
    if _CMAP is None:
        _CMAP = _emoji_ok() or set()
    out = []
    for ch in str(text):
        cp = ord(ch)
        if cp in (0x200D, 0xFE0F, 0xFE0E) or 0x1F3FB <= cp <= 0x1F3FF or ch.isspace():
            continue
        if cp < 0x2100:
            continue
        if _CMAP and cp not in _CMAP:
            continue
        out.append(ch)
    return out[:limit]


def _emoji_img(ch, size):
    f = ImageFont.truetype(EMOJI_FONT, 109)
    im = Image.new("RGBA", (136, 128), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((0, 0), ch, font=f, embedded_color=True)
    im = im.crop(im.getbbox() or (0, 0, 136, 128))
    r = size / max(im.size)
    return im.resize((max(1, int(im.width * r)), max(1, int(im.height * r))), Image.LANCZOS)


def _bg(theme, seed=0):
    a, b = theme
    strip = Image.new("RGB", (1, 256))
    for y in range(256):
        t = y / 255
        strip.putpixel((0, y), tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(3)))
    im = strip.resize((W, H), Image.BILINEAR)
    d = ImageDraw.Draw(im, "RGBA")
    rnd = random.Random(seed)
    for _ in range(14):   # yumuşak "bokeh" daireleri
        r = rnd.randint(60, 220)
        x, y = rnd.randint(-100, W), rnd.randint(-100, H)
        d.ellipse((x, y, x + r, y + r), fill=(255, 255, 255, rnd.randint(18, 40)))
    return im


def _text(d, xy, txt, size, fill=(255, 255, 255), anchor="mm", stroke=8, max_w=980):
    f = _font(size)
    while f.getlength(txt) > max_w and size > 30:
        size -= 4
        f = _font(size)
    d.text(xy, txt, font=f, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=(20, 10, 40))


def _wrap(txt, size, max_w=900):
    f = _font(size)
    words, lines, cur = str(txt).split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if f.getlength(t) <= max_w:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines[:3]


def _pill(d, cx, cy, txt, size, bg=(20, 10, 40, 200), fg=(255, 255, 255)):
    f = _font(size)
    w = f.getlength(txt) + 70
    d.rounded_rectangle((cx - w / 2, cy - size * 0.85, cx + w / 2, cy + size * 0.85), radius=size, fill=bg)
    d.text((cx, cy), txt, font=f, fill=fg, anchor="mm")


def _paste_row(im, chars, cy, size, gap=40):
    imgs = [_emoji_img(c, size) for c in chars]
    total = sum(i.width for i in imgs) + gap * (len(imgs) - 1)
    x = (W - total) // 2
    for i in imgs:
        im.paste(i, (x, int(cy - i.height / 2)), i)
        x += i.width + gap


def _brand(d):
    _text(d, (W // 2, H - 110), config.CHANNEL_NAME.upper(), 40, fill=(255, 255, 255), stroke=4)


def card_intro(data, theme, path):
    im = _bg(theme, 1)
    d = ImageDraw.Draw(im, "RGBA")
    _paste_row(im, _emojis(data.get("intro_emojis") or "🎮🤔", 3) or ["🎮"], 620, 260)
    for k, line in enumerate(_wrap(data["screen_title"], 120)):
        _text(d, (W // 2, 950 + k * 140), line.upper(), 120)
    _pill(d, W // 2, 1330, data["screen_subtitle"].upper(), 56, bg=(255, 230, 0, 235), fg=(30, 10, 40))
    _brand(d)
    im.save(path)


def card_emoji_q(data, i, item, theme, path, count=None, reveal=False):
    im = _bg(theme, i + 10)
    d = ImageDraw.Draw(im, "RGBA")
    lv = (data.get("levels") or ["EASY", "MEDIUM", "HARD", "EXPERT", "IMPOSSIBLE"])
    _pill(d, W // 2, 230, f"{i + 1}/{len(data['items'])} • {lv[min(i, len(lv) - 1)].upper()}", 54)
    d.rounded_rectangle((70, 480, W - 70, 1060), radius=60, fill=(255, 255, 255, 235))
    _paste_row(im, item["chars"], 770, 230 if len(item["chars"]) <= 3 else 190)
    if reveal:
        for k, line in enumerate(_wrap(item["answer"].upper(), 104)):
            _text(d, (W // 2, 1260 + k * 120), line, 104, fill=(255, 255, 255))
        _paste_row(im, ["✅"], 1560, 150)
    else:
        _text(d, (W // 2, 1230), data.get("screen_question", "?").upper(), 72, stroke=6)
        if count is not None:
            d.ellipse((W // 2 - 140, 1360, W // 2 + 140, 1640), fill=(20, 10, 40, 220))
            _text(d, (W // 2, 1500), str(count), 170, fill=(255, 230, 0), stroke=0)
    _brand(d)
    im.save(path)


def card_wyr(data, i, item, path, count=None):
    im = Image.new("RGB", (W, H))
    top, bot = _bg(THEMES[0], i), _bg(THEMES[1], i + 50)
    im.paste(top.crop((0, 0, W, H // 2)), (0, 0))
    im.paste(bot.crop((0, H // 2, W, H)), (0, H // 2))
    d = ImageDraw.Draw(im, "RGBA")
    _pill(d, W // 2, 150, data["screen_title"].upper(), 58)
    for half, (txt, emo) in enumerate([(item["a"], item["a_emoji"]), (item["b"], item["b_emoji"])]):
        cy = 480 if half == 0 else 1440
        e = _emojis(emo, 1)
        if e:
            _paste_row(im, e, cy - 120, 200)
        for k, line in enumerate(_wrap(txt, 76)):
            _text(d, (W // 2, cy + 90 + k * 90), line, 76)
    d.ellipse((W // 2 - 110, H // 2 - 110, W // 2 + 110, H // 2 + 110), fill=(255, 255, 255))
    _text(d, (W // 2, H // 2), str(count) if count is not None else data.get("screen_or", "OR").upper(), 90,
          fill=(30, 10, 40), stroke=0)
    im.save(path)


def card_outro(data, theme, path):
    im = _bg(theme, 99)
    d = ImageDraw.Draw(im, "RGBA")
    for k, line in enumerate(_wrap(data["screen_outro"], 104)):
        _text(d, (W // 2, 760 + k * 130), line.upper(), 104)
    _paste_row(im, ["👇", "💬"], 1250, 220)
    _brand(d)
    im.save(path)


# ----------------------------------------------------------------------------- ses
def _say(text, work, name):
    sub = work / name
    sub.mkdir(parents=True, exist_ok=True)
    path, secs = voice.synthesize(text, sub / "s.mp3")
    return path, secs


def _tone(path, secs, freq=None, beep=0.09):
    ff = config.ffmpeg_bin()
    if freq:
        src = (f"sine=frequency={freq}:duration={beep},volume=0.35,apad=whole_dur={secs}")
        subprocess.run([ff, "-y", "-loglevel", "error", "-f", "lavfi", "-i", src, "-ar", "44100", "-ac", "2",
                        str(path)], check=True)
    else:
        subprocess.run([ff, "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                        f"anullsrc=r=44100:cl=stereo", "-t", str(secs), str(path)], check=True)


def _fit(src, secs, out):
    subprocess.run([config.ffmpeg_bin(), "-y", "-loglevel", "error", "-i", str(src), "-af",
                    f"apad=whole_dur={secs}", "-t", str(secs), "-ar", "44100", "-ac", "2", str(out)], check=True)


def concat(segs, work, out_path):
    """(kart, saniye, ses) parçalarını tek dikey videoya birleştirir."""
    ff = config.ffmpeg_bin()
    vlist, alist = work / "v.txt", work / "a.txt"
    vlist.write_text("".join(f"file '{p.name}'\nduration {s}\n" for p, s, _ in segs) + f"file '{segs[-1][0].name}'\n")
    alist.write_text("".join(f"file '{w.name}'\n" for _, _, w in segs))
    subprocess.run([ff, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(alist),
                    "-c:a", "pcm_s16le", str(work / "ses.wav")], check=True)
    subprocess.run([ff, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(vlist),
                    "-i", str(work / "ses.wav"), "-vf", "fps=30,format=yuv420p", "-c:v", "libx264",
                    "-preset", "veryfast", "-crf", "20", "-c:a", "aac", "-b:a", "160k", "-shortest",
                    "-movflags", "+faststart", str(out_path)], check=True)


def build(data, kind, work, out_path):
    """Kartları ve sesleri sıralayıp dikey Short üretir."""
    from . import season
    global THEMES
    if season.active() == "winter":
        THEMES = season.WINTER_THEMES + [((255, 61, 127), (122, 44, 255))]
    theme = random.choice(THEMES)
    segs = []   # (png, saniye, wav)
    n = 0

    def add(png, secs, wav):
        segs.append((png, round(secs, 2), wav))

    def spoken(text, png_fn, pad=0.25):
        nonlocal n
        n += 1
        mp3, s = _say(text, work, f"v{n}")
        png, wav = work / f"c{n}.png", work / f"a{n}.wav"
        png_fn(png)
        _fit(mp3, s + pad, wav)
        add(png, s + pad, wav)

    def ticks(png_fn_for_count, seconds=3):
        nonlocal n
        for c in range(seconds, 0, -1):
            n += 1
            png, wav = work / f"c{n}.png", work / f"a{n}.wav"
            png_fn_for_count(png, c)
            _tone(wav, 1.0, freq=880 if c > 1 else 1320)
            add(png, 1.0, wav)

    spoken(data["intro_line"], lambda p: card_intro(data, theme, p), 0.2)
    for i, it in enumerate(data["items"]):
        th = THEMES[(THEMES.index(theme) + i + 1) % len(THEMES)]
        if kind == "emoji":
            spoken(it["level_line"], lambda p, i=i, it=it, th=th: card_emoji_q(data, i, it, th, p), 0.1)
            ticks(lambda p, c, i=i, it=it, th=th: card_emoji_q(data, i, it, th, p, count=c))
            spoken(f"{data.get('reveal_prefix', 'It is')} {it['answer']}!",
                   lambda p, i=i, it=it, th=th: card_emoji_q(data, i, it, th, p, reveal=True), 0.35)
        else:
            spoken(it["line"], lambda p, i=i, it=it: card_wyr(data, i, it, p), 0.1)
            ticks(lambda p, c, i=i, it=it: card_wyr(data, i, it, p, count=c))
    spoken(data["outro_line"], lambda p: card_outro(data, theme, p), 0.6)

    concat(segs, work, out_path)
    total = sum(s for _, s, _ in segs)
    season.snow(out_path)
    log.info(f"Etkileşimli video hazır: {out_path.name} ({total:.1f} sn, {len(segs)} kart)")
    return total


# ----------------------------------------------------------------------------- senaryo
def _used_answers():
    try:
        import sqlite3
        con = sqlite3.connect(config.DB_FILE)
        rows = con.execute("select url from seen where url like 'quiz:%'").fetchall()
        return [r[0][5:] for r in rows][-80:]
    except Exception:
        return []


def write(kind):
    lang = writer.LANG_NAME.get(config.LANGUAGE, "English")
    used = ", ".join(_used_answers()[-60:]) or "none"
    common = f"""!!! LANGUAGE: write EVERY text field (screen texts, spoken lines, answers' surrounding words, title,
description) in {lang}{" (Devanagari script; game names may stay in English)" if config.LANGUAGE == "hi" else ""}. Not English unless {lang} is English.
Language of EVERYTHING the viewer reads or hears: {lang} (natural, how teens talk in that country).
Audience: teens and young adults (13-25) who play games. Keep it fun, clean and safe (no violence, no adult themes).
Also return: "title" (max 50 chars + " #shorts" and 1-2 hashtags, curiosity/challenge style, e.g. "Only 1% Get 5/5 🤯"),
"description" (2 short sentences in {lang} + 8 relevant hashtags), "tags" (12 search tags).
{__import__("robot.season", fromlist=["x"]).WINTER_PROMPT if __import__("robot.season", fromlist=["x"]).active() else ""}
AUDIENCE: {config.COUNTRY_PROFILE}
{__import__("robot.trends", fromlist=["x"]).local_pulse()}{__import__("robot.office", fromlist=["x"]).strategy_brief()}
Build the quiz around what this audience loves and what is hot for them right now (local games, stars, shows,
events) whenever it fits; answers must still be famous enough for most of them to know.
Reply ONLY with JSON."""
    if kind == "emoji" and config.THEME == "facts":
        prompt = f"""Create a "Guess it from the emojis" YouTube Short with 5 levels, from EASY to IMPOSSIBLE.
Answers: world-famous things teens know: blockbuster movies, animated films, famous TV series, superheroes,
countries, cities, animals, foods, famous apps/brands, sports. Mix categories.
Do NOT reuse these recent answers: {used}.
Each clue: 3 or 4 SINGLE emojis (no flags, no skin tones, no combined/ZWJ emojis), clever but fair.
Difficulty must really increase.
{common}
JSON keys: screen_title (e.g. "GUESS THE EMOJI"), screen_subtitle (e.g. "ONLY GENIUSES GET 5/5"), intro_emojis (2 emojis),
intro_line (spoken hook, max 12 words, challenge the viewer), screen_question (e.g. "WHAT IS IT?"),
levels (5 short labels EASY..IMPOSSIBLE in {lang}), reveal_prefix (e.g. "It's"),
items: [{{"emojis": "...", "answer": "the answer", "level_line": "spoken, max 4 words, e.g. 'Level one, easy.'"}}] x5,
outro_line (spoken, max 14 words: ask how many they got and to comment their score),
screen_outro (e.g. "HOW MANY DID YOU GET?"), title, description, tags"""
    elif kind == "emoji":
        prompt = f"""Create a "Guess the game from the emojis" YouTube Short with 5 levels, from EASY to IMPOSSIBLE.
Answers: world-famous video games or game characters teens know (Minecraft, Fortnite, Roblox, GTA, Among Us,
Pokémon, Mario, Sonic, Zelda, FNaF, Clash Royale, Brawl Stars, Subway Surfers, Angry Birds, Pac-Man, Tetris,
Rocket League, Valorant, Free Fire, Geometry Dash, Hollow Knight, Cuphead, Stardew Valley, Plants vs Zombies...).
Do NOT reuse these recent answers: {used}.
Each clue: 3 or 4 SINGLE emojis (no flags, no skin tones, no combined/ZWJ emojis), clever but fair: a gamer who
knows the game should be able to solve it. Difficulty must really increase.
{common}
JSON keys: screen_title (e.g. "GUESS THE GAME"), screen_subtitle (e.g. "ONLY 1% GET 5/5"), intro_emojis (2 emojis),
intro_line (spoken hook, max 12 words, challenge the viewer), screen_question (e.g. "WHICH GAME?"),
levels (5 short labels EASY..IMPOSSIBLE in {lang}), reveal_prefix (e.g. "It's"),
items: [{{"emojis": "...", "answer": "official game name", "level_line": "spoken, max 4 words, e.g. 'Level one, easy.'"}}] x5,
outro_line (spoken, max 14 words: ask how many they got and to comment their score),
screen_outro (e.g. "HOW MANY DID YOU GET?"), title, description, tags"""
    elif config.THEME == "facts":
        prompt = f"""Create a "Would you rather" YouTube Short with 5 impossible choices that split opinions 50/50
and make teens argue in the comments (superpowers, money, school, phones, food, travel, fame; e.g. "be able to fly"
vs "be invisible", "$1 million now" vs "$1,000 every day forever"). Funny, relatable, clean, both options tempting.
{common}
JSON keys: screen_title (e.g. "WOULD YOU RATHER"), screen_subtitle (e.g. "IMPOSSIBLE EDITION"), intro_emojis (2 emojis),
intro_line (spoken hook, max 12 words), screen_or (the word "OR" in {lang}),
items: [{{"a": "option A, max 7 words", "a_emoji": "1 emoji", "b": "option B, max 7 words", "b_emoji": "1 emoji",
"line": "spoken: 'Would you rather A, or B?' max 18 words"}}] x5,
outro_line (spoken, max 14 words: ask them to comment their 5 answers like ABAAB),
screen_outro (e.g. "COMMENT YOUR ANSWERS"), title, description, tags"""
    else:
        prompt = f"""Create a gaming "Would you rather" YouTube Short with 5 hard choices that split opinions 50/50
and make people argue in the comments (e.g. "unlimited V-Bucks" vs "never lag again", "only play Minecraft forever"
vs "only play Roblox forever"). Funny, relatable for teen gamers, both options tempting.
{common}
JSON keys: screen_title (e.g. "WOULD YOU RATHER"), screen_subtitle (e.g. "GAMER EDITION"), intro_emojis (2 emojis),
intro_line (spoken hook, max 12 words), screen_or (the word "OR" in {lang}),
items: [{{"a": "option A, max 7 words", "a_emoji": "1 emoji", "b": "option B, max 7 words", "b_emoji": "1 emoji",
"line": "spoken: 'Would you rather A, or B?' max 18 words"}}] x5,
outro_line (spoken, max 14 words: ask them to comment their 5 answers like ABAAB),
screen_outro (e.g. "COMMENT YOUR ANSWERS"), title, description, tags"""
    data = writer._json(writer.ask_claude(prompt, 2500, None))
    items = data.get("items") or []
    if len(items) < 4:
        raise ValueError("eksik soru")
    if kind == "emoji":
        for it in items:
            it["chars"] = _emojis(it.get("emojis", ""), 4)
        items = [it for it in items if len(it["chars"]) >= 2 and it.get("answer")]
    else:
        items = [it for it in items if it.get("a") and it.get("b") and it.get("line")]
    if len(items) < 4:
        raise ValueError("emoji/seçenek doğrulaması geçmedi")
    data["items"] = items[:5]
    for k, v in (("screen_title", "GUESS THE GAME"), ("screen_subtitle", "ONLY 1% GET 5/5"),
                 ("screen_outro", "COMMENT YOUR SCORE"), ("outro_line", "How many did you get? Comment below!")):
        data.setdefault(k, v)
    data["title"] = str(data.get("title", "")).strip()[:95] or data["screen_title"].title() + " #shorts"
    if "#shorts" not in data["title"].lower():
        data["title"] = (data["title"][:85] + " #shorts").strip()
    data["tags"] = [str(t) for t in (data.get("tags") or [])][:15]
    return data


def make(upload=True, kind=None):
    from .pipeline import youtube_upload, _slug, _cleanup_outputs
    from . import office
    kind = kind or ("emoji" if random.random() < 0.35 else "wyr")   # emoji tahmin kısa vadede en zayıf kalan biçim: payı düşürüldü
    log.info(f"Etkileşimli format: {'Emojiden oyunu bil' if kind == 'emoji' else 'Hangisini seçerdin?'}")
    data = write(kind)
    log.info(f"Başlık: {data['title']}")
    stamp = datetime.now().strftime("%Y%m%d_%H%M")
    work = config.WORK / f"quiz_{stamp}"
    work.mkdir(parents=True, exist_ok=True)
    try:
        out = config.OUTPUT / f"{stamp}_{_slug(data['title'])}.mp4"
        build(data, kind, work, out)
        out.with_suffix(".json").write_text(json.dumps(data, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
        vid = youtube_upload(out, data) if upload else None
        if kind == "emoji":
            db.mark_seen([f"quiz:{it['answer']}" for it in data["items"]])
        db.add_video(f"quiz-{kind}", f"quiz:{stamp}", data["title"], out, vid, "yuklendi" if vid else "uretildi")
        if vid:
            office.record_video({**data, "format": f"quiz-{kind}"}, vid, {"title": data["title"], "topic": kind})
        return out
    finally:
        shutil.rmtree(work, ignore_errors=True)
        _cleanup_outputs()
