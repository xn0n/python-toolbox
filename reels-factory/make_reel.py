import asyncio
import sys
from reels_engine import build_reel

DEFAULT_SCRIPT = (
    "Три вещи, которые меняют всё в двадцать двадцать шесть. "
    "Первое. Забудь про ручной труд там, где работают скрипты. "
    "Второе. Трафик решает больше, чем идеальный продукт. "
    "И третье. Тот, кто строит сетки и автоматизацию — забирает весь рынок. "
    "Подпишись, чтобы не остаться за бортом."
)

async def main():
    if sys.platform == "win32":
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass

    text = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_SCRIPT
    print("=" * 60)
    print("🎬 REELS / TIKTOK AUTOMATION FACTORY")
    print("=" * 60)
    print(f"Текст сценария:\n{text}\n")
    out = await build_reel(text, "sample_viral_reel")
    print(f"\n[ГОТОВО] Файл лежит здесь: {out}")

if __name__ == "__main__":
    asyncio.run(main())
