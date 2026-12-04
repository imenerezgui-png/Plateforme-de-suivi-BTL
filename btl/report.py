"""PPTX report generation, modelled on the 'Rapport Installations TDS' deck.

Slide deck structure:
1. Cover slide: 3SG logo + "PRESENTE" above a red line.
2. Title slide: "Rapport - <project>" above a red line.
3. One slide per location/date group: title + red rule + up to 3 photos.
4. Closing slide: 3SG logo + "MERCI".
"""

import os
from io import BytesIO

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Emu, Inches, Pt

from .i18n import TRANSLATIONS

BLACK = RGBColor(0x00, 0x00, 0x00)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
RED = RGBColor(0xD8, 0x26, 0x2F)

SLIDE_W = Inches(10)
SLIDE_H = Inches(5.625)
FONT = "Calibri"
MAX_PHOTOS_PER_SLIDE = 3

# Photo area below the title rule (matches the sample deck).
AREA_TOP = Inches(0.66)
AREA_BOTTOM = Inches(5.60)
AREA_LEFT = Inches(0.19)
AREA_RIGHT = Inches(9.81)


def _t(key, lang):
    return TRANSLATIONS.get(key, {}).get(lang, key)


def _blank_slide(prs):
    return prs.slides.add_slide(prs.slide_layouts[6])


def _add_text(slide, left, top, width, height, text, size, bold=True,
              color=BLACK, align=PP_ALIGN.LEFT):
    box = slide.shapes.add_textbox(left, top, width, height)
    frame = box.text_frame
    frame.word_wrap = True
    para = frame.paragraphs[0]
    para.alignment = align
    run = para.add_run()
    run.text = text
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    return box


def _add_rule(slide, left, top, width, weight=2.5, color=RED):
    line = slide.shapes.add_connector(1, left, top, left + width, top)
    line.line.color.rgb = color
    line.line.width = Pt(weight)
    return line


def _add_logo_centered(slide, logo_path, top, height):
    with Image.open(logo_path) as im:
        ratio = im.width / im.height
    width = Emu(int(height * ratio))
    left = Emu(int((SLIDE_W - width) / 2))
    slide.shapes.add_picture(logo_path, left, top, height=height)


def _cover_slide(prs, logo_path, lang):
    slide = _blank_slide(prs)
    _add_logo_centered(slide, logo_path, Inches(1.55), Inches(1.9))
    _add_rule(slide, Inches(4.03), Inches(3.72), Inches(1.98))
    _add_text(
        slide, Inches(3.5), Inches(3.80), Inches(3.0), Inches(0.4),
        _t("report_presents", lang), 14, color=BLACK, align=PP_ALIGN.CENTER,
    )


def _title_slide(prs, project, lang):
    slide = _blank_slide(prs)
    title = f"{_t('report_title_prefix', lang)} \u2013 {project['name']}"
    _add_text(
        slide, Inches(0.45), Inches(1.87), Inches(9.1), Inches(1.21),
        title, 28, color=BLACK, align=PP_ALIGN.CENTER,
    )
    _add_rule(slide, Inches(1.19), Inches(3.07), Inches(7.37))
    if project["task"]:
        _add_text(
            slide, Inches(0.45), Inches(3.25), Inches(9.1), Inches(0.5),
            project["task"], 14, bold=False, color=RGBColor(0x59, 0x59, 0x59),
            align=PP_ALIGN.CENTER,
        )


def _photo_slide(prs, title, photo_paths):
    slide = _blank_slide(prs)
    _add_text(slide, Inches(0.30), Inches(0.16), Inches(9.4), Inches(0.43),
              title, 16)
    _add_rule(slide, AREA_LEFT, Inches(0.61), Inches(9.62), weight=2.5)

    n = len(photo_paths)
    if n == 0:
        return
    area_w = AREA_RIGHT - AREA_LEFT
    area_h = AREA_BOTTOM - AREA_TOP
    gap = Inches(0.25)
    cell_w = int((area_w - gap * (n - 1)) / n)

    for i, path in enumerate(photo_paths):
        try:
            with Image.open(path) as im:
                ratio = im.width / im.height
        except Exception:
            continue
        # Fit the photo in its cell while preserving aspect ratio.
        h = area_h
        w = int(h * ratio)
        if w > cell_w:
            w = cell_w
            h = int(w / ratio)
        cell_left = AREA_LEFT + (cell_w + gap) * i
        left = cell_left + int((cell_w - w) / 2)
        top = AREA_TOP + int((area_h - h) / 2)
        slide.shapes.add_picture(path, left, top, width=w, height=h)


def _closing_slide(prs, logo_path, lang):
    slide = _blank_slide(prs)
    _add_logo_centered(slide, logo_path, Inches(1.55), Inches(1.9))
    _add_rule(slide, Inches(4.03), Inches(3.72), Inches(1.98))
    _add_text(
        slide, Inches(3.5), Inches(3.80), Inches(3.0), Inches(0.4),
        _t("report_thanks", lang), 14, color=RED, align=PP_ALIGN.CENTER,
    )


def build_report(project, photos, uploads_folder, logo_path, lang="fr"):
    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H

    _cover_slide(prs, logo_path, lang)
    _title_slide(prs, project, lang)

    # Group photos by (location, taken_at), preserving chronological order.
    groups = []
    index = {}
    for photo in photos:
        key = (photo["location"], photo["taken_at"])
        if key not in index:
            index[key] = []
            groups.append((key, index[key]))
        path = os.path.join(uploads_folder, photo["filename"])
        if os.path.exists(path):
            index[key].append(path)

    for (location, taken_at), paths in groups:
        title = f"{location} \u2014 {taken_at}" if taken_at else location
        for start in range(0, len(paths), MAX_PHOTOS_PER_SLIDE):
            _photo_slide(prs, title, paths[start:start + MAX_PHOTOS_PER_SLIDE])

    _closing_slide(prs, logo_path, lang)

    stream = BytesIO()
    prs.save(stream)
    stream.seek(0)
    return stream
