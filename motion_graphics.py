# motion_graphics.py
# Split Screen, Data Pop-ups, מסגרות ויזואליות מונפשות

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from moviepy.editor import VideoClip, ImageClip
from config import (
    VIDEO_WIDTH, VIDEO_HEIGHT, FPS,
    PRIMARY_COLOR, ACCENT_COLOR, FONT_PATH,
    SPLIT_SCREEN_GAP, DATA_POP_ITEMS
)


def _load_font(size: int) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(FONT_PATH, size) if FONT_PATH else ImageFont.load_default()
    except Exception:
        return ImageFont.load_default()


def _easing_out_back(t: float) -> float:
    """קפיצה קלה בסוף האנימציה (overshoot)."""
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (t - 1)**3 + c1 * (t - 1)**2


def _fit_cover(img: Image.Image, w: int, h: int) -> Image.Image:
    ratio_t = w / h
    ratio_i = img.width / img.height
    if ratio_i > ratio_t:
        img = img.resize((int(img.width * h / img.height), h), Image.LANCZOS)
    else:
        img = img.resize((w, int(img.height * w / img.width)), Image.LANCZOS)
    x = (img.width  - w) // 2
    y = (img.height - h) // 2
    return img.crop((x, y, x + w, y + h))


# ---------------------------------------------------------------------------
# 1. Split Screen  (שני פאנלים זה לצד זה)
# ---------------------------------------------------------------------------

def split_screen_clip(path_left: str, path_right: str, duration: float) -> VideoClip:
    """
    שני פאנלים שנכנסים מהצדדים ומתחברים למרכז.
    קו זהב מפריד ביניהם.
    """
    gap  = SPLIT_SCREEN_GAP
    pw   = (VIDEO_WIDTH - gap) // 2
    ph   = VIDEO_HEIGHT

    left_img  = _fit_cover(Image.open(path_left).convert("RGB"),  pw, ph)
    right_img = _fit_cover(Image.open(path_right).convert("RGB"), pw, ph)
    left_arr  = np.array(left_img)
    right_arr = np.array(right_img)

    slide_dur = min(0.6, duration * 0.25)

    def make_frame(t: float) -> np.ndarray:
        p = min(t / slide_dur, 1.0)
        p = _easing_out_back(p)
        offset = int((1 - p) * pw)

        canvas = np.zeros((ph, VIDEO_WIDTH, 3), dtype=np.uint8)
        # פאנל שמאל נכנס מהשמאל
        lx = -offset
        if lx + pw > 0:
            src_x = max(-lx, 0)
            dst_x = max(lx, 0)
            w_copy = min(pw - src_x, VIDEO_WIDTH - dst_x)
            if w_copy > 0:
                canvas[:, dst_x:dst_x + w_copy] = left_arr[:, src_x:src_x + w_copy]

        # פאנל ימין נכנס מהימין
        rx = VIDEO_WIDTH - pw + offset
        if rx < VIDEO_WIDTH:
            src_x = 0
            dst_x = max(rx, 0)
            w_copy = min(pw, VIDEO_WIDTH - dst_x)
            if w_copy > 0:
                canvas[:, dst_x:dst_x + w_copy] = right_arr[:, src_x:src_x + w_copy]

        # קו זהב מפריד
        mid = VIDEO_WIDTH // 2
        canvas[:, mid - gap // 2: mid + gap // 2] = PRIMARY_COLOR
        return canvas

    return VideoClip(make_frame, duration=duration).set_fps(FPS)


# ---------------------------------------------------------------------------
# 2. Data Pop-ups  (נתונים שקופצים על המסך)
# ---------------------------------------------------------------------------

def data_popups_overlay(total_duration: float) -> VideoClip:
    """
    כל פריט ב-DATA_POP_ITEMS מופיע בזמן t שלו עם אנימציית scale+fade,
    ונשאר על המסך עד הסוף.
    """
    font_val   = _load_font(64)
    font_label = _load_font(36)
    anim_dur   = 0.35   # שניות לאנימציית כניסה

    # מיקומים אנכיים לכל פריט (מלמעלה)
    positions_y = [180, 310, 440, 570]

    def _draw_item(draw: ImageDraw.Draw, item: dict, idx: int, scale: float, alpha: int):
        y_base = positions_y[idx % len(positions_y)]
        x      = 55

        # רקע כהה מעוגל
        label_text = item["label"]
        value_text = item["value"]
        box_w, box_h = 420, 110
        overlay = Image.new("RGBA", (box_w, box_h), (0, 0, 0, int(180 * (alpha / 255))))
        # scale סביב מרכז הקופסה
        scaled_w = int(box_w * scale)
        scaled_h = int(box_h * scale)
        overlay  = overlay.resize((scaled_w, scaled_h), Image.LANCZOS)
        return (x, y_base, overlay, label_text, value_text, scale, alpha)

    def make_frame(t: float) -> np.ndarray:
        canvas = Image.new("RGBA", (VIDEO_WIDTH, VIDEO_HEIGHT), (0, 0, 0, 0))
        draw   = ImageDraw.Draw(canvas)

        for idx, item in enumerate(DATA_POP_ITEMS):
            t_start = item["t"]
            if t < t_start:
                continue
            p     = min((t - t_start) / anim_dur, 1.0)
            scale = _easing_out_back(p)
            alpha = int(min(p * 2, 1.0) * 255)

            y_base = positions_y[idx % len(positions_y)]
            x      = 55
            box_w, box_h = 430, 115

            # רקע
            bg = Image.new("RGBA", (box_w, box_h), (15, 15, 15, int(190 * (alpha / 255))))
            sw = max(int(box_w * scale), 1)
            sh = max(int(box_h * scale), 1)
            bg = bg.resize((sw, sh), Image.LANCZOS)
            bx = x + (box_w - sw) // 2
            by = y_base + (box_h - sh) // 2
            canvas.paste(bg, (bx, by), bg)

            # קו זהב שמאלי
            draw.rectangle([(x, y_base + 10), (x + 5, y_base + box_h - 10)],
                           fill=(*PRIMARY_COLOR, alpha))

            # טקסט label
            draw.text((x + 20, y_base + 12), item["label"],
                      font=font_label, fill=(*ACCENT_COLOR, alpha))
            # טקסט value
            draw.text((x + 20, y_base + 52), item["value"],
                      font=font_val, fill=(*PRIMARY_COLOR, alpha))

        return np.array(canvas.convert("RGB"))

    return VideoClip(make_frame, duration=total_duration).set_fps(FPS)


# ---------------------------------------------------------------------------
# 3. מסגרת ויזואלית מונפשת  (פינות זהב שנכנסות)
# ---------------------------------------------------------------------------

def animated_frame_overlay(total_duration: float) -> VideoClip:
    """
    4 פינות זהב שנכנסות פנימה בתחילת כל קליפ ונשארות כמסגרת.
    """
    corner_len  = 80    # אורך קו הפינה בפיקסלים
    line_w      = 5
    margin      = 30
    anim_dur    = 0.5

    def make_frame(t: float) -> np.ndarray:
        p = min(t / anim_dur, 1.0)
        p = 3 * p**2 - 2 * p**3
        cl = int(corner_len * p)

        canvas = Image.new("RGBA", (VIDEO_WIDTH, VIDEO_HEIGHT), (0, 0, 0, 0))
        draw   = ImageDraw.Draw(canvas)
        color  = (*PRIMARY_COLOR, 220)
        m      = margin
        W, H   = VIDEO_WIDTH, VIDEO_HEIGHT

        # פינה שמאל-עליון
        draw.rectangle([(m, m), (m + cl, m + line_w)], fill=color)
        draw.rectangle([(m, m), (m + line_w, m + cl)], fill=color)
        # פינה ימין-עליון
        draw.rectangle([(W - m - cl, m), (W - m, m + line_w)], fill=color)
        draw.rectangle([(W - m - line_w, m), (W - m, m + cl)], fill=color)
        # פינה שמאל-תחתון
        draw.rectangle([(m, H - m - line_w), (m + cl, H - m)], fill=color)
        draw.rectangle([(m, H - m - cl), (m + line_w, H - m)], fill=color)
        # פינה ימין-תחתון
        draw.rectangle([(W - m - cl, H - m - line_w), (W - m, H - m)], fill=color)
        draw.rectangle([(W - m - line_w, H - m - cl), (W - m, H - m)], fill=color)

        return np.array(canvas.convert("RGB"))

    return VideoClip(make_frame, duration=total_duration).set_fps(FPS)
