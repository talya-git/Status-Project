# overlays.py
# שכבות טקסט, לוגו ועיצוב מיתוגי

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from moviepy.editor import ImageClip, VideoClip
from config import (
    VIDEO_WIDTH, VIDEO_HEIGHT, FPS,
    PRIMARY_COLOR, TEXT_COLOR, BG_OVERLAY_ALPHA,
    FONT_PATH, PROPERTY, LOGO_PATH
)


def _load_font(size: int) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(FONT_PATH, size) if FONT_PATH else ImageFont.load_default()
    except Exception:
        return ImageFont.load_default()


def _draw_rounded_rect(draw: ImageDraw.Draw, xy, radius: int, fill):
    x0, y0, x1, y1 = xy
    draw.rounded_rectangle([x0, y0, x1, y1], radius=radius, fill=fill)


def build_info_overlay(duration: float) -> ImageClip:
    """
    שכבת מידע קבועה: רקע כהה תחתון + פרטי נכס + פרטי סוכן.
    מוצגת לאורך כל הסרטון.
    """
    img = Image.new("RGBA", (VIDEO_WIDTH, VIDEO_HEIGHT), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # רצועה כהה תחתונה
    bar_h = 520
    overlay = Image.new("RGBA", (VIDEO_WIDTH, bar_h), (0, 0, 0, int(255 * BG_OVERLAY_ALPHA)))
    img.paste(overlay, (0, VIDEO_HEIGHT - bar_h), overlay)

    # קו זהב עליון
    draw.rectangle([(0, VIDEO_HEIGHT - bar_h), (VIDEO_WIDTH, VIDEO_HEIGHT - bar_h + 4)],
                   fill=PRIMARY_COLOR)

    font_large  = _load_font(72)
    font_medium = _load_font(48)
    font_small  = _load_font(38)

    y = VIDEO_HEIGHT - bar_h + 30
    padding = 50

    # מחיר
    draw.text((padding, y), PROPERTY["price"], font=font_large, fill=PRIMARY_COLOR)
    y += 90

    # חדרים | קומה | גודל
    details = f'{PROPERTY["rooms"]}  |  {PROPERTY["floor"]}  |  {PROPERTY["size"]}'
    draw.text((padding, y), details, font=font_medium, fill=TEXT_COLOR)
    y += 70

    # שכונה
    draw.text((padding, y), PROPERTY["neighborhood"], font=font_medium, fill=TEXT_COLOR)
    y += 80

    # קו מפריד
    draw.rectangle([(padding, y), (VIDEO_WIDTH - padding, y + 2)],
                   fill=(*PRIMARY_COLOR, 180))
    y += 20

    # פרטי סוכן
    draw.text((padding, y), PROPERTY["agent_name"], font=font_small, fill=TEXT_COLOR)
    draw.text((VIDEO_WIDTH - padding - 280, y), PROPERTY["agent_phone"],
              font=font_small, fill=PRIMARY_COLOR)

    return ImageClip(np.array(img.convert("RGB")), ismask=False).set_duration(duration).set_fps(FPS)


def build_logo_overlay(duration: float) -> ImageClip | None:
    """שכבת לוגו בפינה עליונה ימנית."""
    try:
        logo = Image.open(LOGO_PATH).convert("RGBA")
    except FileNotFoundError:
        return None

    max_w = 220
    ratio = max_w / logo.width
    logo = logo.resize((max_w, int(logo.height * ratio)), Image.LANCZOS)

    canvas = Image.new("RGBA", (VIDEO_WIDTH, VIDEO_HEIGHT), (0, 0, 0, 0))
    x = VIDEO_WIDTH - logo.width - 40
    canvas.paste(logo, (x, 40), logo)

    return ImageClip(np.array(canvas.convert("RGB")), ismask=False).set_duration(duration).set_fps(FPS)


def build_intro_title(duration: float = 2.0) -> VideoClip:
    """כרטיס פתיחה עם שם הסוכנות ופרטי הנכס."""
    def make_frame(t: float) -> np.ndarray:
        alpha = min(t / 0.4, 1.0)  # fade-in
        img = Image.new("RGB", (VIDEO_WIDTH, VIDEO_HEIGHT), (10, 10, 10))
        draw = ImageDraw.Draw(img)

        font_title = _load_font(80)
        font_sub   = _load_font(50)

        # שם סוכנות
        agency = PROPERTY["agency_name"]
        bbox = draw.textbbox((0, 0), agency, font=font_title)
        tw = bbox[2] - bbox[0]
        draw.text(((VIDEO_WIDTH - tw) // 2, 820), agency, font=font_title, fill=PRIMARY_COLOR)

        # כתובת
        addr = PROPERTY["neighborhood"]
        bbox2 = draw.textbbox((0, 0), addr, font=font_sub)
        tw2 = bbox2[2] - bbox2[0]
        draw.text(((VIDEO_WIDTH - tw2) // 2, 940), addr, font=font_sub, fill=TEXT_COLOR)

        # קו קישוט
        draw.rectangle([(VIDEO_WIDTH // 2 - 120, 800), (VIDEO_WIDTH // 2 + 120, 804)],
                       fill=PRIMARY_COLOR)

        arr = np.array(img).astype(float)
        return (arr * alpha).astype(np.uint8)

    return VideoClip(make_frame, duration=duration).set_fps(FPS)
