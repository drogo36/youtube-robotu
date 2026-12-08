"""Tek bir videonun baştan sona üretimi: trend -> senaryo -> ses -> görsel -> kurgu -> yükleme."""
import json
import re
import shutil
from datetime import datetime

from . import config, db, office, trends, video, visuals, voice, writer
from .log import log


def _slug(text):
    s = re.sub(r"[^a-zA-Z0-9]+", "-", text.lower()).strip("-")
    return s[:50] or "video"


def _cleanup_outputs(keep=30):
    vids = sorted(config.OUTPUT.glob("*.mp4"), key=lambda p: p.stat().st_mtime, reverse=True)
    for old in vids[keep:]:
        old.unlink(missing_ok=True)
        old.with_suffix(".json").unlink(missing_ok=True)


def make_one(upload=True, task=""):
    import os
    import random
    mix, means = office.format_mix()
    if os.environ.get("QUIZ_SHARE") or os.environ.get("EVERGREEN_SHARE"):   # elle seçilen tür (oyun / bilgi)
        q, e = config.QUIZ_SHARE, config.EVERGREEN_SHARE
        mix = {"quiz": q, "evergreen": (1 - q) * e, "news": (1 - q) * (1 - e)}

    if os.environ.get("RANK_ONLY") == "1":
        mix = {"rank": 1.0}
    log.info("Tür karışımı: " + ", ".join(f"{k} %{round(v * 100)}" for k, v in mix.items())
             + (f"  (ortalama izlenme: {means})" if means else ""))
    kind = "news" if task else random.choices(list(mix), weights=list(mix.values()))[0]
    if kind == "rank":
        from . import rank
        try:
            return rank.make(upload=upload)
        except Exception as e:
            log.warning(f"Sıralama videosu yapılamadı ({e}); başka türe geçiliyor")
            kind = "quiz"
    if kind == "quiz":
        from . import quiz
        try:
            return quiz.make(upload=upload)
        except Exception as e:
            log.warning(f"Etkileşimli video yapılamadı ({e}); başka türe geçiliyor")
            if config.THEME == "facts":
                kind = "evergreen"
    if kind == "evergreen":
        story = trends.evergreen_story()
        if story:
            log.info(f"Her zaman izlenen konu: {story['topic']} (Wikipedia bilgileriyle)")
            return _produce(story, [], upload, task)
    candidates, trending = trends.collect()
    if task:   # sahibinin plazadan verdiği görev: önce o konudaki haberler
        office.task_received(task)
        extra = trends.google_news(task[:80], max_age_hours=24 * 7)
        candidates = extra + [c for c in candidates if c["link"] not in {e["link"] for e in extra}]
    if not candidates:
        log.info("Yeni haber yok, bu tur atlanıyor")
        return None
    story = writer.choose_topic(candidates, trending, task=task)
    if not story:
        db.mark_seen([c["link"] for c in candidates])
        log.info("Claude yeterince iyi bir konu bulamadı, bu tur atlanıyor")
        return None
    related = [a for a in trends.articles_for_topic(story["topic"]) if a["link"] != story["link"]]
    return _produce(story, related, upload, task)


def _produce(story, related, upload, task):
    data = writer.write_video(story, related, task=task)
    data = office.qa_review(story, data)   # Yayın Kurulu: puanla, zayıfsa yeniden yazdır
    log.info(f"Başlık: {data['title']}")

    stamp = datetime.now().strftime("%Y%m%d_%H%M")
    work = config.WORK / stamp
    work.mkdir(parents=True, exist_ok=True)
    try:
        voice_path, secs = voice.synthesize(data["script"], work / "ses.mp3")
        clips = visuals.stock_clips(data["pexels_queries"], secs + 1, work)
        if config.AI_IMAGES and data.get("image_prompts"):
            images = visuals.ai_images(data["image_prompts"], work)
            mixed = []  # yapay zekâ görseli ve stok video sırayla: görsel, klip, görsel, klip...
            for k in range(max(len(images), len(clips))):
                if k < len(images):
                    mixed.append(images[k])
                if k < len(clips):
                    mixed.append(clips[k])
            clips = mixed
        out = config.OUTPUT / f"{stamp}_{_slug(data['title'])}.mp4"
        video.render(data, voice_path, secs, clips, work, out)
        from . import season
        season.snow(out)
        out.with_suffix(".json").write_text(json.dumps({**data, "source": story}, ensure_ascii=False, indent=2),
                                            encoding="utf-8")
        db.mark_seen([story["link"]] + [a["link"] for a in related])

        from urllib.parse import quote_plus
        q = str(data.get("amazon_query") or "").strip()
        if config.AMAZON_TAG and q:   # ürün/indirim haberlerinde ortaklık linki = YouTube şartlarını beklemeden gelir
            data["description"] = (f"🛒 Check the price: https://www.amazon.com/s?k={quote_plus(q)}&tag={config.AMAZON_TAG}\n"
                                   f"(As an Amazon Associate we earn from qualifying purchases.)\n\n" + data["description"])

        vid = None
        if upload:
            vid = youtube_upload(out, data)
        from . import deals, telegram
        deals.add(q, data["title"], vid)   # kanal profilindeki tıklanabilir "fırsatlar" sayfası
        telegram.send_video(out, (data.get("tiktok_caption") or data["title"]).strip())
        db.add_video(story["topic"], story["link"], data["title"], out, vid, "yuklendi" if vid else "uretildi")
        if vid:
            office.record_video(data, vid, story)
            if task:
                office.task_done(task, data["title"], vid)
        return out
    finally:
        shutil.rmtree(work, ignore_errors=True)
        _cleanup_outputs()


def youtube_upload(path, data):
    from . import youtube
    title, desc = writer.nativize(data["title"], data["description"].strip())
    data["title"] = title
    return youtube.upload(path, title, desc, data["tags"], localizations=writer.localize(title, desc))
