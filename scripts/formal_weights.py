"""Add the new Hangul drawings to the three Formal masters and weight axis."""

from copy import copy
from functools import lru_cache

import numpy as np
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates

from sources.formal_hangul import CLUSTERS, cluster_parts, component, layout, stroke, stroke_tip
from sources.formal_upright import put
from .contours import compatible
from .geometry import normals
from .lettering import KOREAN, WEIGHTS
from .masters import fit_variable


def trace_weight(letter, width, height, regular_tip, tip):
    # Change the nib around the same pen path. Leave room for stroke growth
    # in both directions instead of confining it to the Regular ink box.
    dx = tip - regular_tip
    dy = round(.91 * dx)
    glyph = stroke(letter, width + dx, height + dy, tip)
    glyph.coordinates.translate((-round(dx / 2), -round(dy / 2)))
    return glyph


def adjust_joined_strokes(regular, letter, tip):
    # The pen lifts in ㅊ and ㅎ and the short joins in ㅠ can change
    # contour topology when restroked. Use the approved points at all weights.
    points = np.asarray(regular.coordinates, dtype=float)
    ends = np.asarray(regular.endPtsOfContours)
    direction = normals(points, ends)
    thin = -round(tip * .20)
    bold = round(tip * .20)
    light, heavy = points + thin * direction, points + bold * direction
    if letter == 'ㅊ' and len(ends) == 2:
        # Lift the detached mark a little as the Bold strokes gain thickness.
        first, second = slice(0, ends[0] + 1), slice(ends[0] + 1, ends[1] + 1)
        top = max((first, second), key=lambda span: points[span, 1].mean())
        heavy[top, 1] += round(bold * .7)
    drawings = []
    for coords in (light, heavy):
        glyph = copy(regular)
        glyph.coordinates = GlyphCoordinates(np.rint(coords).astype(int).tolist())
        drawings.append(glyph)
    return drawings[0], regular, drawings[1]


@lru_cache(None)
def part_masters(letter, width, height, tip):
    if letter in CLUSTERS:
        pens = [TTGlyphPen(None) for _ in WEIGHTS]
        for c, x, span in cluster_parts(letter, width):
            for pen, glyph in zip(pens, part_masters(c, span, height, tip), strict=True):
                put(pen, glyph, x, 0)
        return tuple(pen.glyph() for pen in pens)

    regular = component(letter, width, height, tip)
    nib = stroke_tip(letter, width, height, tip)
    if letter in 'ㅊㅎㅠ':
        return adjust_joined_strokes(regular, letter, nib)
    thin = trace_weight(letter, width, height, nib, round(nib * .64))
    bold = trace_weight(letter, width, height, nib, round(nib * 1.37))
    try:
        return compatible((thin, regular, bold))
    except AssertionError:
        # Some short turns close up when traced with a wider nib.
        return adjust_joined_strokes(regular, letter, nib)


def install_hangul(faces, variable):
    regular = faces[400]
    order = regular.getGlyphOrder()[:]
    cmap = regular.getBestCmap()
    if any(f.getGlyphOrder() != order or f.getBestCmap() != cmap for f in (*faces.values(), variable)):
        raise ValueError('The approved Formal faces must share glyph IDs and a character map.')

    tables = [f['glyf'] for f in faces.values()]
    metrics = [f['hmtx'].metrics for f in faces.values()]
    parts = {}
    targets = set()
    for cp in KOREAN:
        name = cmap[cp]
        advance = regular['hmtx'][name][0]
        pens = [TTGlyphPen(g) for g in tables]
        for key, x, y in layout(cp, advance):
            if key not in parts:
                part = parts[key] = f'formal.part{len(parts):04d}'
                for g, m, outline in zip(tables, metrics, part_masters(*key), strict=True):
                    outline.recalcBounds(None)
                    g[part] = outline
                    m[part] = (0, outline.xMin)
            for pen in pens:
                pen.addComponent(parts[key], (1, 0, 0, 1, x, y))
        for g, m, pen in zip(tables, metrics, pens, strict=True):
            glyph = pen.glyph()
            glyph.recalcBounds(g)
            if not 0 <= glyph.xMin < glyph.xMax <= advance:
                raise ValueError(f'Hangul drawing exceeds its advance: {chr(cp)}')
            g[name] = glyph
            m[name] = (advance, glyph.xMin)
        targets.add(name)

    # Keep all original glyph IDs. The existing HVAR row for a zero-width
    # glyph also applies to the new unencoded zero-width components.
    new_names = list(parts.values())
    variable['gvar'].ensureDecompiled()
    widths = variable['HVAR'].table.AdvWidthMap.mapping
    zero_width = next(n for n in order if variable['hmtx'][n][0] == 0)
    widths.update(dict.fromkeys(new_names, widths[zero_width]))
    for font in (*faces.values(), variable):
        font.setGlyphOrder(order + new_names)
    fit_variable(variable, faces, targets.union(new_names))
