#!/usr/bin/env python3
"""Generate application icon for md2pdf."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def create_icon(size: int = 256) -> Image.Image:
    """Create a simple md->pdf icon."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    bg_color = (37, 99, 235)
    draw.rounded_rectangle([(0, 0), (size, size)], radius=size // 8, fill=bg_color)

    arrow_y = size // 2
    arrow_left = size * 0.25
    arrow_right = size * 0.75
    arrow_width = size // 20

    draw.polygon(
        [
            (arrow_left, arrow_y - arrow_width),
            (arrow_right - arrow_width * 2, arrow_y - arrow_width),
            (arrow_right - arrow_width * 2, arrow_y - arrow_width * 2),
            (arrow_right, arrow_y),
            (arrow_right - arrow_width * 2, arrow_y + arrow_width * 2),
            (arrow_right - arrow_width * 2, arrow_y + arrow_width),
            (arrow_left, arrow_y + arrow_width),
        ],
        fill=(255, 255, 255),
    )

    try:
        font_size = size // 8
        font = ImageFont.truetype("arial.ttf", font_size)
    except Exception:
        font = ImageFont.load_default()

    text_md = "MD"
    text_pdf = "PDF"
    text_color = (255, 255, 255)

    bbox_md = draw.textbbox((0, 0), text_md, font=font)
    text_width_md = bbox_md[2] - bbox_md[0]
    text_height = bbox_md[3] - bbox_md[1]

    bbox_pdf = draw.textbbox((0, 0), text_pdf, font=font)
    text_width_pdf = bbox_pdf[2] - bbox_pdf[0]

    draw.text(
        (arrow_left - text_width_md // 2, size * 0.25 - text_height // 2),
        text_md,
        fill=text_color,
        font=font,
    )
    draw.text(
        (arrow_right - text_width_pdf // 2, size * 0.75 - text_height // 2),
        text_pdf,
        fill=text_color,
        font=font,
    )

    return img


def main() -> None:
    project_dir = Path(__file__).resolve().parent
    assets_dir = project_dir / "assets"
    assets_dir.mkdir(exist_ok=True)

    icon_256 = create_icon(256)
    icon_256.save(assets_dir / "icon.png")
    print(f"已生成: {assets_dir / 'icon.png'}")

    icon_256.save(assets_dir / "icon.ico", format="ICO", sizes=[(256, 256), (128, 128), (64, 64), (32, 32), (16, 16)])
    print(f"已生成: {assets_dir / 'icon.ico'}")


if __name__ == "__main__":
    main()
