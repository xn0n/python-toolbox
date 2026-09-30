import sys
import os
import argparse
from clipper_engine import get_video_metadata, find_best_timestamps, cut_and_convert_vertical, get_channel_latest_videos

def main():
    if sys.platform == "win32":
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass

    parser = argparse.ArgumentParser(description="Автоматическая нарезка вирусных вертикальных клипов из YouTube")
    parser.add_argument("--url", type=str, help="Ссылка на конкретное видео на YouTube")
    parser.add_argument("--channel", type=str, help="Ссылка на канал ютубера для автоматической нарезки последнего ролика")
    parser.add_argument("--count", type=int, default=2, help="Сколько нарезок сделать (по умолчанию 2)")
    parser.add_argument("--duration", type=int, default=45, help="Длительность одной нарезки в секундах (по умолчанию 45)")

    args = parser.parse_args()

    print("=" * 60)
    print("✂️  YOUTUBE VIRAL AUTO-CLIPPER [9:16 REELS / SHORTS / TIKTOK]")
    print("=" * 60)

    target_url = args.url

    if not target_url and args.channel:
        print(f"[*] Парсинг свежих роликов с канала: {args.channel}...")
        vids = get_channel_latest_videos(args.channel, max_count=3)
        if not vids:
            print("[-] Видео на канале не обнаружены.")
            return
        target_url = vids[0]["url"]
        print(f"[+] Выбран свежий ролик: «{vids[0]['title']}»")
        print(f"    URL: {target_url} (Просмотры: {vids[0]['views']:,})")

    if not target_url:
        # Дефолтный пример для быстрого теста — ролик подкаста
        print("[!] URL не передан. Запуск теста на тестовом видео...")
        print("Использование: python make_clips.py --url <YOUTUBE_URL>")
        print("         или: python make_clips.py --channel <CHANNEL_URL>")
        return

    print(f"[*] Анализ тепловой карты удержания для: {target_url}...")
    meta = get_video_metadata(target_url)
    title = meta.get("title", "clip")
    print(f"[+] Название: {title}")

    segments = find_best_timestamps(meta, target_duration=args.duration)
    print(f"[+] Найдено перспективных сегментов: {len(segments)}")

    os.makedirs("output", exist_ok=True)
    created_clips = []

    for i, seg in enumerate(segments[:args.count], 1):
        print(f"\n--- [КЛИП #{i}] Начало: {seg['start']}s ({seg['reason']}) ---")
        clean_title = "".join(c for c in title if c.isalnum() or c in (" ", "_", "-")).strip()[:30]
        out_name = f"output/clip_{i}_{clean_title}.mp4"
        try:
            cut_and_convert_vertical(target_url, seg["start"], seg["duration"], out_name)
            created_clips.append(out_name)
        except Exception as e:
            print(f"[-] Ошибка обработки сегмента: {e}")

    print("\n" + "=" * 60)
    print(f"[ГОТОВО] Сгенерирована пачка из {len(created_clips)} вертикальных роликов:")
    for c in created_clips:
        print(f"  🎬 {c}")
    print("=" * 60)

if __name__ == "__main__":
    main()
