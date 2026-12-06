"""Mevsim teması: Aralık-Ocak'ta kış / yılbaşı. Videolara kar yağışı animasyonu ve kışa uygun konular ekler."""
import os
import random
import subprocess
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

from . import config
from .log import log


def active():
    s = (os.environ.get("SEASON") or "auto").lower()
    if s == "none":
        return None
    if s == "auto" and config.CHANNEL_KEY in ("pt", "id", "hi"):   # Brezilya yaz, Endonezya/Hindistan tropik: kar yok
        return None
    if s == "winter" or (s == "auto" and datetime.now().month in (12, 1)):
        return "winter"
    return None


WINTER_FACTS = ["Snowflake", "Polar bear", "Antarctica", "Christmas", "Santa Claus", "Christmas tree", "Reindeer",
                "Aurora", "Ice age", "Emperor penguin", "Hibernation", "Avalanche", "Iceberg", "Snow", "Igloo",
                "Arctic fox", "Hot chocolate", "Gingerbread", "Saint Nicholas", "New Year's Eve", "Ice hotel",
                "Krampus", "Winter Olympic Games", "Lapland (Finland)", "Mistletoe", "Candy cane", "Jingle Bells",
                "Rudolph the Red-Nosed Reindeer", "Christmas truce", "Snowman", "Frozen (2013 film)", "Ice skating",
                "Oymyakon", "Vostok Station", "Glacier", "Musk ox", "Snowy owl", "Walrus", "Narwhal", "Yeti"]

WINTER_PROMPT = ("SEASON: it is December/winter. Make this a WINTER & CHRISTMAS edition: snow, ice, polar animals, "
                 "Christmas movies, holiday foods, New Year, winter sports; for gaming: snow levels, Christmas events "
                 "and winter skins in games. Add 1 festive emoji to the title and #christmas or #winter to the hashtags.")

WINTER_THEMES = [((120, 200, 255), (40, 70, 200)), ((220, 30, 60), (120, 0, 30)), ((20, 150, 90), (0, 70, 50)),
                 ((90, 60, 220), (20, 20, 90)), ((0, 180, 220), (0, 60, 120))]


def _layer(path, n, rmin, rmax, blur, seed):
    rnd = random.Random(seed)
    im = Image.new("RGBA", (1080, 3840), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for _ in range(n):
        r = rnd.uniform(rmin, rmax)
        x, y = rnd.uniform(0, 1080), rnd.uniform(0, 1920)
        a = rnd.randint(150, 235)
        for yy in (y, y + 1920):          # iki kat: kesintisiz döngü
            d.ellipse((x - r, yy - r, x + r, yy + r), fill=(255, 255, 255, a))
    if blur:
        im = im.filter(ImageFilter.GaussianBlur(blur))
    im.save(path)


def snow(video_path):
    """Videoya iki katmanlı, sürekli yağan kar animasyonu ekler (yerinde değiştirir)."""
    if active() != "winter":
        return video_path
    video_path = Path(video_path)
    work = video_path.with_suffix("")
    work.mkdir(exist_ok=True)
    far, near = work / "kar1.png", work / "kar2.png"
    _layer(far, 220, 2, 4, 0.6, 1)
    _layer(near, 70, 5, 9, 1.4, 2)
    out = video_path.with_name(video_path.stem + "_kar.mp4")
    try:
        import shutil
        probe = subprocess.run([shutil.which("ffprobe") or config.ffmpeg_bin().replace("ffmpeg", "ffprobe"), "-v", "error", "-select_streams",
                                "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", str(video_path)],
                               capture_output=True, text=True).stdout.strip().split(",")
        w, h = int(probe[0]), int(probe[1])
        if w > h:          # yatay uzun videolar: kar yok
            return video_path
        flt = ("[1:v]format=rgba[a];[2:v]format=rgba[b];"
               "[0:v][a]overlay=x=0:y='-1920+mod(t*90\\,1920)':shortest=1[v1];"
               "[v1][b]overlay=x=0:y='-1920+mod(t*190\\,1920)':shortest=1,format=yuv420p[v]")
        subprocess.run([config.ffmpeg_bin(), "-y", "-loglevel", "error", "-i", str(video_path),
                        "-loop", "1", "-i", str(far), "-loop", "1", "-i", str(near),
                        "-filter_complex", flt, "-map", "[v]", "-map", "0:a?", "-c:v", "libx264", "-preset", "veryfast",
                        "-crf", "21", "-c:a", "copy", "-movflags", "+faststart", str(out)], check=True)
        out.replace(video_path)
        log.info("Kış teması: kar yağışı animasyonu eklendi")
    except Exception as e:
        log.warning(f"Kar efekti eklenemedi: {e}")
    finally:
        for p in (far, near):
            p.unlink(missing_ok=True)
        try:
            work.rmdir()
        except OSError:
            pass
    return video_path
