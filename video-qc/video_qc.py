from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).parent / '_video_tools'))
import imageio_ffmpeg
from PIL import Image, ImageDraw

source = Path(sys.argv[1])
out = source.parent / 'qc'
out.mkdir(exist_ok=True)
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
metadata = subprocess.run([ffmpeg, '-hide_banner', '-i', str(source)], capture_output=True, text=True)
print('\n'.join(line for line in metadata.stderr.splitlines() if 'Duration:' in line or 'Stream #' in line))
times = [0, 0.5, 1, 1.5, 2, 2.5, 3, 3.8]
width, height = 270, 480
sheet = Image.new('RGB', (4 * width, 2 * (height + 26)), '#181818')
draw = ImageDraw.Draw(sheet)
for index, time in enumerate(times):
    frame = out / f'{source.stem}_{time:.1f}.png'
    subprocess.run([ffmpeg, '-y', '-loglevel', 'error', '-ss', str(time), '-i', str(source), '-frames:v', '1', str(frame)], check=True)
    picture = Image.open(frame).convert('RGB')
    picture.thumbnail((width, height))
    x, y = (index % 4) * width, (index // 4) * (height + 26)
    sheet.paste(picture, (x, y + 26))
    draw.text((x + 8, y + 7), f'{time:.1f} seconds', fill='white')
destination = out / f'{source.stem}_contact.jpg'
sheet.save(destination, quality=93)
print(destination)
