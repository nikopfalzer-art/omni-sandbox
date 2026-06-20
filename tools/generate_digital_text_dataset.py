from pathlib import Path
from PIL import Image
from PIL import ImageDraw
from PIL import ImageFont
import random


OUTPUT_DIR = Path(
    "datasets/digital_text"
)

CHARS = (
    "0123456789"
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    "abcdefghijklmnopqrstuvwxyz"
)

FONTS = [
    "/home/Omnissiah/.local/share/fonts/CloisterBlack.ttf",
    "/usr/share/fonts/Adwaita/AdwaitaMono-Regular.ttf",
    "/usr/share/fonts/gnu-free/FreeMono.otf",
    "/usr/share/fonts/gnu-free/FreeSerif.otf",
]

SAMPLES_PER_CHAR = 200


for char in CHARS:

    char_dir = (
        OUTPUT_DIR / char
    )

    char_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    for i in range(
        SAMPLES_PER_CHAR
    ):

        img = Image.new(
            "L",
            (128, 128),
            color=255
        )

        draw = ImageDraw.Draw(
            img
        )

        font_size = random.randint(
            48,
            96
        )

        font_path = random.choice(
            FONTS
        )

        print(
            f"{char} -> {font_path}"
        )

        font = ImageFont.truetype(
            font_path,
            font_size
        )

        x = random.randint(
            10,
            40
        )

        y = random.randint(
            10,
            40
        )

        draw.text(
            (x, y),
            char,
            fill=0,
            font=font
        )

        img.save(
            char_dir
            /
            f"{i:04d}.png"
        )

print(
    "Dataset generated."
)