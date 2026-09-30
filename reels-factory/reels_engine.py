import asyncio
import os
import subprocess
import edge_tts

VOICE = "ru-RU-DmitryNeural"  # Отличный мужской нейроголос от Microsoft

def generate_subtitles_ass(text: str, duration: float, output_ass: str):
    """
    Генерация стилизованных субтитров под формат Reels/TikTok:
    Шрифт жирный, по центру, неоново-желтый с плотной черной обводкой.
    """
    words = text.split()
    total_words = len(words)
    if total_words == 0:
        return

    words_per_chunk = 3
    chunks = [words[i:i + words_per_chunk] for i in range(0, total_words, words_per_chunk)]
    chunk_duration = duration / len(chunks)

    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: TikTok,Arial,84,&H0000FFFF,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,8,4,5,60,60,960,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = []
    for idx, chunk in enumerate(chunks):
        start_sec = idx * chunk_duration
        end_sec = min((idx + 1) * chunk_duration, duration)

        def fmt_time(s):
            h = int(s // 3600)
            m = int((s % 3600) // 60)
            sec = int(s % 60)
            ms = int((s - int(s)) * 100)
            return f"{h}:{m:02d}:{sec:02d}.{ms:02d}"

        line_text = " ".join(chunk).upper()
        events.append(f"Dialogue: 0,{fmt_time(start_sec)},{fmt_time(end_sec)},TikTok,,0,0,0,,{line_text}")

    with open(output_ass, "w", encoding="utf-8") as f:
        f.write(header + "\n".join(events))

async def synthesize_speech(text: str, output_audio: str) -> float:
    communicate = edge_tts.Communicate(text, VOICE, rate="+15%")
    await communicate.save(output_audio)

    cmd = [
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", output_audio
    ]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        return float(res.stdout.strip())
    except Exception:
        return 10.0

def render_vertical_video(audio_file: str, ass_file: str, output_mp4: str, duration: float):
    """
    Рендер вертикального 9:16 видео 1080x1920 с темным фоном, виньеткой и субтитрами через FFmpeg (высокая скорость)
    """
    ass_escaped = ass_file.replace("\\", "/").replace(":", "\\:")

    filter_complex = f"[0:v]vignette=PI/4,subtitles='{ass_escaped}'[v]"

    cmd = [
        "ffmpeg", "-y",
        "-f", "lavfi", "-i", f"color=c=0x0f141c:s=1080x1920:r=30:d={duration}",
        "-i", audio_file,
        "-filter_complex", filter_complex,
        "-map", "[v]",
        "-map", "1:a",
        "-c:v", "libx264",
        "-preset", "ultrafast",
        "-c:a", "aac",
        "-b:a", "192k",
        "-t", str(duration),
        "-pix_fmt", "yuv420p",
        output_mp4
    ]

    subprocess.run(cmd, check=True)

async def build_reel(text: str, filename_prefix: str = "reel_1"):
    os.makedirs("output", exist_ok=True)
    audio_path = f"output/{filename_prefix}.mp3"
    ass_path = f"output/{filename_prefix}.ass"
    video_path = f"output/{filename_prefix}.mp4"

    print(f"[*] Синтез речи (нейроголос {VOICE})...")
    duration = await synthesize_speech(text, audio_path)
    print(f"[+] Аудио готово: {duration:.2f} сек.")

    print("[*] Генерация караоке-субтитров в стиле TikTok...")
    generate_subtitles_ass(text, duration, ass_path)

    print("[*] Рендер вертикального видео 1080x1920 через FFmpeg...")
    render_vertical_video(audio_path, ass_path, video_path, duration)
    print(f"[+] Рилс успешно создан: {video_path}")
    return video_path
