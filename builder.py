# builder.py
# הרכבת הסרטון הסופי - משלב את כל האפקטים המתקדמים

import os
from moviepy.editor import (
    VideoFileClip, concatenate_videoclips, CompositeVideoClip
)
from effects_advanced import ken_burns_clip, zoom_through_window_clip, floorplan_reveal_clip
from transitions import crossfade_transition, swipe_transition, zoom_out_in_transition
from motion_graphics import split_screen_clip, data_popups_overlay, animated_frame_overlay
from overlays import build_info_overlay, build_logo_overlay, build_intro_title
from config import (
    ASSETS_DIR, OUTPUT_PATH,
    VIDEO_WIDTH, VIDEO_HEIGHT, FPS,
    IMAGE_DURATION, TRANSITION_DURATION,
    KEN_BURNS_PARAMS, SCENE_SEQUENCE
)

VIDEO_EXTS = {".mp4", ".mov", ".avi", ".mkv"}


def _full_path(filename: str) -> str:
    return os.path.join(ASSETS_DIR, filename)


def _resize_video(clip: VideoFileClip) -> VideoFileClip:
    """שינוי גודל סרטון לפורמט 9:16 עם חיתוך מרכזי."""
    ratio_t = VIDEO_WIDTH / VIDEO_HEIGHT
    ratio_c = clip.w / clip.h
    if ratio_c > ratio_t:
        clip = clip.resize(height=VIDEO_HEIGHT)
        xc   = clip.w / 2
        clip = clip.crop(x1=xc - VIDEO_WIDTH / 2, x2=xc + VIDEO_WIDTH / 2)
    else:
        clip = clip.resize(width=VIDEO_WIDTH)
        yc   = clip.h / 2
        clip = clip.crop(y1=yc - VIDEO_HEIGHT / 2, y2=yc + VIDEO_HEIGHT / 2)
    return clip


# ---------------------------------------------------------------------------
# בניית קליפ בודד לפי הגדרת סצנה
# ---------------------------------------------------------------------------

def _build_scene_clip(scene: dict, kb_index: int) -> tuple:
    """
    מחזיר (clip, kb_index_updated).
    """
    effect = scene.get("effect", "ken_burns")
    path   = _full_path(scene["file"])

    if effect == "ken_burns":
        params = KEN_BURNS_PARAMS[kb_index % len(KEN_BURNS_PARAMS)]
        clip   = ken_burns_clip(path, IMAGE_DURATION, params)
        kb_index += 1

    elif effect == "zoom_through_window":
        # דורש תמונת פנים - אם אין pair, משתמש בתמונה הבאה ברצף
        pair_path = _full_path(scene.get("pair", scene["file"]))
        clip = zoom_through_window_clip(
            path, pair_path,
            duration=IMAGE_DURATION + 1.0,
            window_x=scene.get("window_x", 0.5),
            window_y=scene.get("window_y", 0.4),
        )

    elif effect == "floorplan_reveal":
        pair_path = _full_path(scene["pair"])
        clip = floorplan_reveal_clip(path, pair_path, duration=IMAGE_DURATION + 1.0)

    elif effect == "split_screen":
        pair_path = _full_path(scene["pair"])
        clip = split_screen_clip(path, pair_path, duration=IMAGE_DURATION)

    elif effect == "video":
        ext  = os.path.splitext(path)[1].lower()
        clip = _resize_video(VideoFileClip(path))

    else:
        params = KEN_BURNS_PARAMS[kb_index % len(KEN_BURNS_PARAMS)]
        clip   = ken_burns_clip(path, IMAGE_DURATION, params)
        kb_index += 1

    return clip, kb_index


# ---------------------------------------------------------------------------
# בחירת מעבר לפי סוג הסצנה
# ---------------------------------------------------------------------------

_TRANSITION_MAP = {
    ("drone",     "exterior"):  "zoom_out_in",
    ("exterior",  "interior"):  "swipe_left",
    ("interior",  "floorplan"): "swipe_up",
    ("floorplan", "interior"):  "crossfade",
    ("interior",  "interior"):  "swipe_left",
}


def _pick_transition(type_a: str, type_b: str):
    key = (type_a, type_b)
    return _TRANSITION_MAP.get(key, "crossfade")


def _apply_transition(clip_a, clip_b, transition_type: str, dur: float):
    t = transition_type
    if t == "swipe_left":
        return swipe_transition(clip_a, clip_b, dur, direction="left")
    elif t == "swipe_up":
        return swipe_transition(clip_a, clip_b, dur, direction="up")
    elif t == "zoom_out_in":
        return zoom_out_in_transition(clip_a, clip_b, dur)
    else:
        return crossfade_transition(clip_a, clip_b, dur)


# ---------------------------------------------------------------------------
# פונקציה ראשית
# ---------------------------------------------------------------------------

def build_video():
    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)

    scenes   = SCENE_SEQUENCE
    kb_index = 0
    clips    = []

    print(f"בונה {len(scenes)} סצנות...")

    for scene in scenes:
        clip, kb_index = _build_scene_clip(scene, kb_index)
        clips.append((scene["type"], clip))

    # --- שרשור עם מעברים חכמים ---
    if len(clips) == 1:
        main_video = clips[0][1]
    else:
        result = clips[0][1]
        for i in range(1, len(clips)):
            type_a, clip_a = clips[i - 1]
            type_b, clip_b = clips[i]
            trans_type = _pick_transition(type_a, type_b)
            trans_clip = _apply_transition(clip_a, clip_b, trans_type, TRANSITION_DURATION)

            # clip_a (ללא החלק האחרון) + מעבר + clip_b (ללא החלק הראשון)
            body_a = clip_a.subclip(0, max(clip_a.duration - TRANSITION_DURATION, 0.1))
            body_b = clip_b.subclip(TRANSITION_DURATION)
            result = concatenate_videoclips([result if i == 1 else result,
                                             trans_clip, body_b],
                                            method="compose")
        main_video = result

    total_duration = main_video.duration
    print(f"משך סרטון: {total_duration:.1f} שניות")

    # --- שכבות עיצוב ---
    layers = [main_video]

    # מסגרת פינות זהב
    frame_overlay = animated_frame_overlay(total_duration)
    layers.append(frame_overlay.set_opacity(0.85))

    # Data pop-ups
    popups = data_popups_overlay(total_duration)
    layers.append(popups.set_opacity(0.95))

    # רצועת מידע תחתונה
    info = build_info_overlay(total_duration)
    layers.append(info)

    # לוגו
    logo = build_logo_overlay(total_duration)
    if logo:
        layers.append(logo.set_opacity(0.9))

    # כרטיס פתיחה
    intro = build_intro_title(duration=2.2)
    layers.append(intro.set_start(0).set_end(2.2))

    final = CompositeVideoClip(layers, size=(VIDEO_WIDTH, VIDEO_HEIGHT))

    # --- ייצוא ---
    print(f"מייצא ל: {OUTPUT_PATH}")
    final.write_videofile(
        OUTPUT_PATH,
        fps=FPS,
        codec="libx264",
        audio_codec="aac",
        preset="fast",
        ffmpeg_params=["-crf", "18", "-pix_fmt", "yuv420p"],
        logger="bar",
    )
    print("✅ הסרטון נוצר בהצלחה!")
