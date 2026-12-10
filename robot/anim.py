"""Animasyon Stüdyosu.

animasyon/<parça>/ klasörlerinde Claude'un kodla çizdiği animasyonlu Short'lar durur (cth9191/animate skill'iyle
yapılır). Bu modül her parçayı kanalın dilinde render eder (yazılar meta.json'dan gelir), yükler ve ofise bildirir.
Her parça her kanala bir kez yüklenir.
"""
import json
import logging
import os
import shutil
import subprocess
from datetime import datetime
from pathlib import Path

from . import config, office, youtube

log = logging.getLogger("anim")
SKILL = Path(os.environ.get("ANIMATE_SKILL", "/tmp/animate/plugins/animate/skills/animate"))
ROOT = config.ROOT / "animasyon"
DRY = os.environ.get("DRY") == "1"      # sadece render et, yükleme (önizleme)


def _meta(piece):
    return json.loads((piece / "meta.json").read_text(encoding="utf-8"))


def pending():
    done = {v.get("topic") for v in office.load().get("videos", [])}
    out = []
    for p in sorted(ROOT.iterdir()) if ROOT.exists() else []:
        if (p / "piece.json").exists() and (p / "meta.json").exists() and f"anim:{p.name}" not in done \
                and config.LANGUAGE in _meta(p).get("langs", {}) and (DRY or _meta(p).get("yayinla")):
            out.append(p)
    return out


def render(piece):
    lang = _meta(piece)["langs"][config.LANGUAGE]
    work = config.DATA / "anim" / piece.name
    if work.exists():
        shutil.rmtree(work)
    shutil.copytree(piece, work)
    (work / "src" / "lang.js").write_text(
        f"const LANG = {json.dumps(config.LANGUAGE)};\nconst TXT = {json.dumps(lang['texts'], ensure_ascii=False)};\n",
        encoding="utf-8")
    subprocess.run(["node", str(SKILL / "tools" / "build.mjs"), str(work)], check=True)
    subprocess.run(["node", str(SKILL / "tools" / "export.mjs"), str(work), "--workers", "2"], check=True)
    mp4 = work / "renders" / "final.mp4"
    if not mp4.exists():
        raise RuntimeError(f"Render çıktısı yok: {mp4}")
    return mp4


def publish(piece):
    lang = _meta(piece)["langs"][config.LANGUAGE]
    mp4 = render(piece)
    keep = config.ROOT / "anim_out"
    keep.mkdir(exist_ok=True)
    shutil.copy(mp4, keep / f"{piece.name}-{config.CHANNEL_KEY or 'en'}.mp4")   # incelemek için Actions çıktısı
    if DRY:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp4), "-vf", "fps=1/3,scale=270:-1,tile=8x1",
                        "-frames:v", "1", str(keep / f"{piece.name}-{config.CHANNEL_KEY or 'en'}-kareler.png")])
        for t in (1.5, 6.5, 10.8, 14.6, 18.8, 21.5, 23.5):   # büyük önizleme kareleri
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(t), "-i", str(mp4), "-frames:v", "1",
                            "-vf", "scale=540:-1", str(keep / f"{piece.name}-{config.CHANNEL_KEY or 'en'}-{t}.png")])
        print(f"Önizleme hazır (yüklenmedi): {mp4}")
        return None
    vid = youtube.upload(mp4, lang["title"], lang["description"], lang.get("tags", []))
    st = office.load()
    st.setdefault("videos", []).append({
        "id": vid, "title": lang["title"], "format": "anim", "kind": "anim", "topic": f"anim:{piece.name}",
        "deal": False, "score": None, "date": datetime.now().strftime("%Y-%m-%d %H:%M"), "views": 0})
    office.note(st, "Animasyon Stüdyosu", f"Yeni animasyonlu Short yayında: {lang['title']} (https://youtu.be/{vid})")
    office.save(st)
    office.render_board(st)
    log.info(f"Animasyon yüklendi: https://youtu.be/{vid}")
    return vid


def run():
    todo = pending()
    if not todo:
        print("Bu kanal için yeni animasyon yok.")
        return []
    return [publish(p) for p in todo]
