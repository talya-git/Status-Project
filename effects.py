# effects.py
# אפקט Ken Burns וזום דינמי על תמונות סטטיות

import numpy as np
from PIL import Image
from moviepy.editor import VideoClip
from config import VIDEO_WIDTH, VIDEO_HEIGHT, FPS


def _crop_center(img_array: np.ndarray, target_w: int, target_h: int) -> np.ndarray:
    """חיתוך מרכזי לרזולוציה הנדרשת."""
    h, w = img_array.shape[:2]
    x = max((w - target_w) // 2, 0)
    y = max((h - target_h) // 2, 0)
    return img_array[y:y + target_h, x:x + target_w]


def _fit_to_frame(img: Image.Image) -> np.ndarray:
    """שינוי גודל תמונה כך שתכסה את כל המסך האנכי (cover)."""
    target_ratio = VIDEO_WIDTH / VIDEO_HEIGHT
    img_ratio = img.width / img.height

    if img_ratio > target_ratio:
        new_h = VIDEO_HEIGHT
        new_w = int(img.width * VIDEO_HEIGHT / img.height)
    else:
        new_w = VIDEO_WIDTH
        new_h = int(img.height * VIDEO_WIDTH / img.width)

    img = img.resize((new_w, new_h), Image.LANCZOS)
    return _crop_center(np.array(img), VIDEO_WIDTH, VIDEO_HEIGHT)


def ken_burns_clip(image_path: str, duration: float, params: dict) -> VideoClip:
    """
    יוצר קליפ עם אפקט Ken Burns על תמונה סטטית.

    params:
        zoom_from  - זום התחלתי (1.0 = ללא)
        zoom_to    - זום סופי
        pan_x      - הזזה אופקית בפיקסלים (חיובי = ימינה)
        pan_y      - הזזה אנכית בפיקסלים (חיובי = למטה)
    """
    zoom_from = params.get("zoom_from", 1.0)
    zoom_to   = params.get("zoom_to",   1.2)
    pan_x     = params.get("pan_x",     0)
    pan_y     = params.get("pan_y",     0)

    base = _fit_to_frame(Image.open(image_path).convert("RGB"))
    h, w = base.shape[:2]

    def make_frame(t: float) -> np.ndarray:
        progress = t / duration  # 0.0 → 1.0
        zoom = zoom_from + (zoom_to - zoom_from) * progress

        # גודל חלון החיתוך בהתאם לזום
        crop_w = int(VIDEO_WIDTH  / zoom)
        crop_h = int(VIDEO_HEIGHT / zoom)

        # מרכז בסיסי + הזזת פאן ליניארית
        cx = w // 2 + int(pan_x * progress)
        cy = h // 2 + int(pan_y * progress)

        x1 = max(cx - crop_w // 2, 0)
        y1 = max(cy - crop_h // 2, 0)
        x1 = min(x1, w - crop_w)
        y1 = min(y1, h - crop_h)

        cropped = base[y1:y1 + crop_h, x1:x1 + crop_w]
        resized = np.array(
            Image.fromarray(cropped).resize((VIDEO_WIDTH, VIDEO_HEIGHT), Image.LANCZOS)
        )
        return resized

    return VideoClip(make_frame, duration=duration).set_fps(FPS)
