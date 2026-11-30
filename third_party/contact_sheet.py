"""Lay out the Blender stills, showing missing/failed tests instead of hiding them."""
import json
import math
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont, ImageOps


out = Path(sys.argv[1])
report = json.loads((out / "report.json").read_text())
items = report["items"]
cols, width, tile, title = 4, 387, 348, 72
font = ImageFont.load_default(size=16)
large = ImageFont.load_default(size=27)
sheet = Image.new("RGB", (cols * width, title + (tile + 48) * math.ceil(len(items) / cols)), "#101924")
draw = ImageDraw.Draw(sheet)
draw.text((20, 10), "KINDA WILD FILMS / THIRD-PARTY SMOKE", fill="#f0f6ff", font=large)
draw.text((20, 43), f"Blender {report['blender']}  |  CPU Cycles  |  no purchased assets",
          fill="#a3b7d0", font=font)
for i, result in enumerate(items):
    row, col = divmod(i, cols)
    x, y = col * width + 15, title + row * (tile + 48)
    draw.rectangle((x, y, x + tile, y + tile), fill="#202c3b")
    image = out / result.get("still", "missing")
    if image.is_file():
        with Image.open(image) as frame:
            sheet.paste(ImageOps.contain(frame.convert("RGB"), (tile, tile)), (x, y))
    else:
        draw.text((x + 18, y + tile // 2), result["status"].upper(), font=large, fill="#e2b587")
    draw.text((x, y + tile + 4), result["label"], font=font, fill="#edf3fb")
    color = {"passed": "#8bdc9e", "skipped": "#e2b587", "failed": "#f49692"}[result["status"]]
    draw.text((x, y + tile + 25), result["status"].upper(), font=font, fill=color)
sheet.save(out / "contact_sheet.jpg", quality=91)
assert len(items) == 14, f"Only {len(items)} of 14 tests ran"
sys.exit(any(item["status"] == "failed" for item in items))
