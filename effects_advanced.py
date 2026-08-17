# effects_advanced.py
# אפקטים ויזואליים מתקדמים: Ken Burns, Zoom-Through-Window, FloorPlan Reveal

import numpy as np
from PIL import Image, ImageFilter
from moviepy.editor import VideoClip
from config import VIDEO_WIDTH, VIDEO_HEIGHT, FPS


# ---------------------------------------------------------------------------
# עזרים פנימיים
# ---------------------------------------------------------------------------

def _easing_inout(t: float) -> float:
    """עקומת האצה/האטה חלקה (ease-in-out cubic)."""
    return 3 * t**2 - 2 * t**3


def _fit_cover(img: Image.Image, w: int = VIDEO_WIDTH, h: int = VIDEO_HEIGHT) -> np.ndarray:
    """שינוי גודל תמונה כך שתכסה את כל המסך (cover), ואז חיתוך מרכזי."""
    ratio_target = w / h
    ratio_img    = img.width / img.height
    if ratio_img > ratio_target:
        new_h, new_w = h, int(img.width * h / img.height)
    else:
        new_w, new_h = w, int(img.height * w / img.width)
    img = img.resize((new_w, new_h), Image.LANCZOS)
    x = (new_w - w) // 2
    y = (new_h - h) // 2
    return np.array(img.crop((x, y, x + w, y + h)))


def _zoom_frame(base: np.ndarray, zoom: float,
                cx_frac: float = 0.5, cy_frac: float = 0.5) -> np.ndarray:
    """
    חיתוך + שינוי גודל לפי zoom סביב נקודת מיקוד (cx_frac, cy_frac) ביחידות יחסיות.
    """
    h, w = base.shape[:2]
    crop_w = int(w / zoom)
    crop_h = int(h / zoom)
    cx = int(cx_frac * w)
    cy = int(cy_frac * h)
    x1 = max(min(cx - crop_w // 2, w - crop_w), 0)
    y1 = max(min(cy - crop_h // 2, h - crop_h), 0)
    cropped = base[y1:y1 + crop_h, x1:x1 + crop_w]
    return np.array(Image.fromarray(cropped).resize((w, h), Image.LANCZOS))


# ---------------------------------------------------------------------------
# 1. Ken Burns
# ---------------------------------------------------------------------------

def ken_burns_clip(image_path: str, duration: float, params: dict) -> VideoClip:
    """
    זום + פאן חלק על תמונה סטטית.
    params: zoom_from, zoom_to, pan_x (px), pan_y (px)
    """
    zoom_from = params.get("zoom_from", 1.0)
    zoom_to   = params.get("zoom_to",   1.25)
    pan_x     = params.get("pan_x",     0)
    pan_y     = params.get("pan_y",     0)

    base = _fit_cover(Image.open(image_path).convert("RGB"))
    h, w = base.shape[:2]

    def make_frame(t: float) -> np.ndarray:
        p    = _easing_inout(t / duration)
        zoom = zoom_from + (zoom_to - zoom_from) * p
        cx   = w // 2 + int(pan_x * p)
        cy   = h // 2 + int(pan_y * p)
        return _zoom_frame(base, zoom, cx / w, cy / h)

    return VideoClip(make_frame, duration=duration).set_fps(FPS)


# ---------------------------------------------------------------------------
# 2. Zoom-Through-Window  (חוץ → חלון → פנים)
# ---------------------------------------------------------------------------

def zoom_through_window_clip(exterior_path: str, interior_path: str,
                              duration: float,
                              window_x: float = 0.5,
                              window_y: float = 0.4) -> VideoClip:
    """
    שלב 1 (60%): זום-אין לכיוון החלון עד שהוא ממלא את המסך.
    שלב 2 (40%): dissolve לתמונת הפנים עם blur יוצא.
    window_x/y: מיקום יחסי של החלון בתמונת החוץ (0-1).
    """
    ext = _fit_cover(Image.open(exterior_path).convert("RGB"))
    inn = _fit_cover(Image.open(interior_path).convert("RGB"))
    phase1 = duration * 0.60

    def make_frame(t: float) -> np.ndarray:
        if t <= phase1:
            p    = _easing_inout(t / phase1)
            zoom = 1.0 + 2.8 * p          # זום עד פי 3.8
            frame = _zoom_frame(ext, zoom, window_x, window_y)
            # blur קל ככל שמתקרבים
            blur_r = int(p * 3)
            if blur_r > 0:
                frame = np.array(
                    Image.fromarray(frame).filter(ImageFilter.GaussianBlur(blur_r))
                )
            return frame
        else:
            p = _easing_inout((t - phase1) / (duration - phase1))
            # dissolve: ext מטושטש → inn
            ext_blurred = np.array(
                Image.fromarray(_zoom_frame(ext, 3.8, window_x, window_y))
                     .filter(ImageFilter.GaussianBlur(int(p * 12) + 1))
            )
            return (ext_blurred * (1 - p) + inn * p).astype(np.uint8)

    return VideoClip(make_frame, duration=duration).set_fps(FPS)


# ---------------------------------------------------------------------------
# 3. FloorPlan → 3D Reveal  (תוכנית → הדמיה)
# ---------------------------------------------------------------------------

def floorplan_reveal_clip(floorplan_path: str, render_path: str,
                           duration: float) -> VideoClip:
    """
    אנימציה בת 3 שלבים:
      0-30%  : תוכנית אדריכלית עם Ken Burns קל
      30-65% : וילון אנכי (wipe) מגלה את ההדמיה מימין לשמאל
      65-100%: Ken Burns על ההדמיה
    """
    fp  = _fit_cover(Image.open(floorplan_path).convert("RGB"))
    rnd = _fit_cover(Image.open(render_path).convert("RGB"))
    h, w = fp.shape[:2]

    t_wipe_start = duration * 0.30
    t_wipe_end   = duration * 0.65

    def make_frame(t: float) -> np.ndarray:
        if t < t_wipe_start:
            p = _easing_inout(t / t_wipe_start)
            return _zoom_frame(fp, 1.0 + 0.08 * p, 0.5, 0.5)

        elif t < t_wipe_end:
            p        = _easing_inout((t - t_wipe_start) / (t_wipe_end - t_wipe_start))
            wipe_x   = int(p * w)
            fp_frame  = _zoom_frame(fp,  1.08, 0.5, 0.5)
            rnd_frame = _zoom_frame(rnd, 1.0,  0.5, 0.5)

            # קו גבול זוהר
            frame = fp_frame.copy()
            frame[:, :wipe_x] = rnd_frame[:, :wipe_x]
            line_w = 4
            x0 = max(wipe_x - line_w, 0)
            frame[:, x0:wipe_x] = [212, 175, 55]   # קו זהב
            return frame

        else:
            p = _easing_inout((t - t_wipe_end) / (duration - t_wipe_end))
            return _zoom_frame(rnd, 1.0 + 0.12 * p, 0.5, 0.5)

    return VideoClip(make_frame, duration=duration).set_fps(FPS)
