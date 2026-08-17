# transitions.py
# מעברים דינמיים בין קליפים: crossfade, swipe, zoom-out-in

import numpy as np
from PIL import Image
from moviepy.editor import VideoClip
from config import VIDEO_WIDTH, VIDEO_HEIGHT, FPS


def _easing_inout(t: float) -> float:
    return 3 * t**2 - 2 * t**3


def _get_frame(clip, t: float) -> np.ndarray:
    """שליפת פריים בטוחה מקליפ."""
    t = max(0.0, min(t, clip.duration - 1 / FPS))
    return clip.get_frame(t)


def crossfade_transition(clip_a, clip_b, duration: float):
    """Dissolve רגיל בין שני קליפים."""
    def make_frame(t: float) -> np.ndarray:
        p = _easing_inout(t / duration)
        fa = _get_frame(clip_a, clip_a.duration - duration + t)
        fb = _get_frame(clip_b, t)
        return (fa * (1 - p) + fb * p).astype(np.uint8)
    return VideoClip(make_frame, duration=duration).set_fps(FPS)


def swipe_transition(clip_a, clip_b, duration: float, direction: str = "left"):
    """
    מעבר החלקה: clip_b נכנס מהצד.
    direction: "left" | "right" | "up" | "down"
    """
    w, h = VIDEO_WIDTH, VIDEO_HEIGHT

    def make_frame(t: float) -> np.ndarray:
        p  = _easing_inout(t / duration)
        fa = _get_frame(clip_a, clip_a.duration - duration + t)
        fb = _get_frame(clip_b, t)
        canvas = np.zeros((h, w, 3), dtype=np.uint8)

        if direction == "left":
            offset = int(p * w)
            canvas[:, :w - offset] = fa[:, offset:]
            canvas[:, w - offset:] = fb[:, :offset]
        elif direction == "right":
            offset = int(p * w)
            canvas[:, offset:] = fa[:, :w - offset]
            canvas[:, :offset] = fb[:, w - offset:]
        elif direction == "up":
            offset = int(p * h)
            canvas[:h - offset, :] = fa[offset:, :]
            canvas[h - offset:, :] = fb[:offset, :]
        else:  # down
            offset = int(p * h)
            canvas[offset:, :] = fa[:h - offset, :]
            canvas[:offset, :] = fb[h - offset:, :]
        return canvas

    return VideoClip(make_frame, duration=duration).set_fps(FPS)


def zoom_out_in_transition(clip_a, clip_b, duration: float):
    """
    clip_a מתרחק (zoom-out) ו-clip_b מתקרב (zoom-in) בו-זמנית.
    """
    w, h = VIDEO_WIDTH, VIDEO_HEIGHT

    def _zoom(frame: np.ndarray, scale: float) -> np.ndarray:
        if abs(scale - 1.0) < 0.01:
            return frame
        new_w = max(int(w * scale), 2)
        new_h = max(int(h * scale), 2)
        resized = np.array(Image.fromarray(frame).resize((new_w, new_h), Image.LANCZOS))
        canvas  = np.zeros((h, w, 3), dtype=np.uint8)
        x = (w - new_w) // 2
        y = (h - new_h) // 2
        if scale < 1.0:
            canvas[max(-y, 0):h - max(-y, 0),
                   max(-x, 0):w - max(-x, 0)] = resized[
                max(y, 0):new_h - max(y, 0),
                max(x, 0):new_w - max(x, 0)]
        else:
            canvas = resized[max(-y, 0):max(-y, 0) + h,
                             max(-x, 0):max(-x, 0) + w]
        return canvas

    def make_frame(t: float) -> np.ndarray:
        p  = _easing_inout(t / duration)
        fa = _get_frame(clip_a, clip_a.duration - duration + t)
        fb = _get_frame(clip_b, t)
        scale_a = 1.0 - 0.25 * p
        scale_b = 0.75 + 0.25 * p
        za = _zoom(fa, scale_a)
        zb = _zoom(fb, scale_b)
        return (za * (1 - p) + zb * p).astype(np.uint8)

    return VideoClip(make_frame, duration=duration).set_fps(FPS)
