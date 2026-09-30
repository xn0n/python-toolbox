import os
import sys
import json
import subprocess
import re
from typing import List, Dict, Optional

YT_CMD = [sys.executable, "-m", "yt_dlp", "--extractor-args", "youtube:player_client=android,web"]

def run_command(cmd: List[str]) -> str:
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    if res.returncode != 0:
        raise RuntimeError(f"Команда завершилась с ошибкой: {res.stderr.strip()}")
    return res.stdout.strip()

def get_channel_latest_videos(channel_url: str, max_count: int = 3) -> List[Dict]:
    """
    Получение списка последних популярных видео с канала без скачивания самих файлов
    """
    cmd = YT_CMD + [
        "--flat-playlist",
        "--print", "%(id)s\t%(title)s\t%(view_count)s\t%(duration)s",
        "--playlist-end", str(max_count),
        channel_url
    ]
    output = run_command(cmd)
    videos = []
    for line in output.splitlines():
        parts = line.split("\t")
        if len(parts) >= 2:
            vid_id = parts[0]
            title = parts[1]
            views = parts[2] if len(parts) > 2 and parts[2] != "NA" else "0"
            duration = parts[3] if len(parts) > 3 and parts[3] != "NA" else "0"
            videos.append({
                "id": vid_id,
                "url": f"https://www.youtube.com/watch?v={vid_id}",
                "title": title,
                "views": int(views) if views.isdigit() else 0,
                "duration": float(duration) if duration.replace(".", "", 1).isdigit() else 0
            })
    return videos

def get_video_metadata(video_url: str) -> Dict:
    """
    Быстрое получение метаданных видео и тепловой карты удержания (Most Replayed)
    """
    cmd = YT_CMD + [
        "--dump-single-json",
        "--no-download",
        video_url
    ]
    raw_json = run_command(cmd)
    return json.loads(raw_json)

def find_best_timestamps(meta: Dict, target_duration: int = 45) -> List[Dict]:
    """
    Поиск самых вирусных отрезков:
    1. По тепловой карте YouTube (heatmap — пик графика 'часто пересматривают')
    2. По главам (chapters)
    3. По дефолтному золотому сечению (30% хронометража)
    """
    heatmap = meta.get("heatmap")
    duration = meta.get("duration", 600)
    segments = []

    if heatmap and isinstance(heatmap, list):
        sorted_points = sorted(heatmap, key=lambda x: x.get("value", 0), reverse=True)
        used_starts = []
        for point in sorted_points:
            start = max(0, int(point.get("start_time", 0)))
            if any(abs(start - u) < target_duration for u in used_starts):
                continue
            used_starts.append(start)
            segments.append({
                "start": start,
                "duration": target_duration,
                "reason": "Пик интереса зрителей (Most Replayed)"
            })
            if len(segments) >= 3:
                break

    if not segments and meta.get("chapters"):
        for ch in meta["chapters"][:3]:
            ch_start = int(ch.get("start_time", 0))
            segments.append({
                "start": ch_start,
                "duration": target_duration,
                "reason": f"Глава: {ch.get('title', 'Без названия')}"
            })

    if not segments:
        starts = [60, int(duration * 0.25), int(duration * 0.40)]
        for s in starts:
            if s + target_duration < duration:
                segments.append({
                    "start": s,
                    "duration": target_duration,
                    "reason": "Динамический сегмент"
                })

    return segments

def cut_and_convert_vertical(video_url: str, start_sec: int, duration_sec: int, output_mp4: str):
    """
    1. Потоковое скачивание ТОЛЬКО нужного диапазона секунд через yt-dlp (не качает весь ролик!)
    2. Конвертация в вертикальный формат 9:16 (1080x1920) с размытым фоном под Reels/Shorts
    """
    os.makedirs(os.path.dirname(output_mp4) or ".", exist_ok=True)
    temp_clip = f"temp_cut_{start_sec}.mp4"

    end_sec = start_sec + duration_sec
    section_str = f"*{start_sec}-{end_sec}"

    print(f"[*] Выгрузка фрагмента {start_sec}s - {end_sec}s напрямую из потока...")
    dl_cmd = YT_CMD + [
        "--download-sections", section_str,
        "-f", "bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
        "--force-keyframes-at-cuts",
        "-o", temp_clip,
        video_url
    ]
    run_command(dl_cmd)

    print("[*] Рендер в вертикалку 9:16 с размытым фоном через FFmpeg...")
    filter_complex = (
        "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=30:10[bg];"
        "[0:v]scale=1080:-1[fg];"
        "[bg][fg]overlay=(W-w)/2:(H-h)/2[v]"
    )

    ff_cmd = [
        "ffmpeg", "-y",
        "-i", temp_clip,
        "-filter_complex", filter_complex,
        "-map", "[v]",
        "-map", "0:a?",
        "-c:v", "libx264",
        "-preset", "ultrafast",
        "-c:a", "aac",
        "-b:a", "192k",
        "-t", str(duration_sec),
        "-pix_fmt", "yuv420p",
        output_mp4
    ]
    subprocess.run(ff_cmd, check=True)

    if os.path.exists(temp_clip):
        try:
            os.remove(temp_clip)
        except Exception:
            pass

    print(f"[+] Готовый вертикальный клип сохранен: {output_mp4}")
