from pathlib import Path
import argparse

from PIL import Image
from PIL import ImageDraw
from PIL import ImageFont


parser = argparse.ArgumentParser()

parser.add_argument(
    "--word",
    required=True
)

parser.add_argument(
    "--font",
    required=True
)

parser.add_argument(
    "--output",
    required=False,
    default=None
)

args = parser.parse_args()

font_path = Path(
    args.font
)

img = Image.new(
    "L",
    (400, 100),
    color=255
)

draw = ImageDraw.Draw(
    img
)

font = ImageFont.truetype(
    str(font_path),
    72    
)

draw.text(
    (20, 20),
    args.word,
    fill=0,
    font=font
)

output = (
    args.output
    if args.output
    else f"{args.word}.png"
)

img.save(
    output
)

print(
    f"Saved {output}"
)