"""Upright Jakeho Formal Hangul. Layout coordinates run down the page."""
from functools import lru_cache
from math import hypot

import pathops
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.svgLib.path import parse_path
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates

from .daily import DOUBLE, MIXED, PAIRS, STACK, block

# Keep the upright grid and bring back the pen movements in formal.LINE.
# In particular the high left entry in ㅁ, the overhang in ㄷ, the bowed
# middle bar in ㅂ and the lift at the ends of ㄴ and ㅍ.
LINES = {
    'ㄱ': 'M0 0 Q38 1 92 1 Q101 1 100 10 Q96 53 97 100',
    'ㄴ': 'M0 0 Q2 40 1 91 Q1 101 11 100 Q53 96 100 97',
    'ㄷ': 'M0 1 Q43 2 94 0 M10 4 Q6 49 8 92 Q8 101 17 100 Q65 100 100 96',
    'ㄹ': ('M6 0 Q42 2 78 2 Q96 2 94 22 L92 41 Q92 49 84 49 '
          'L8 48 Q2 48 1 56 L0 91 Q0 100 10 100 Q61 101 100 96'),
    'ㅁ': ('M2 0 Q4 53 1 100 M4 9 H92 Q101 9 100 18 '
          'Q97 59 98 99 M3 97 Q46 94 96 95'),
    'ㅂ': ('M3 0 Q1 47 3 92 Q3 101 12 100 Q49 96 94 96 '
          'M98 5 Q95 51 98 100 M4 47 Q46 52 94 47'),
    # In 사, 자 and 차 the longer stroke sweeps to the left. The short
    # right stroke leaves it partway down and finishes a little higher.
    'ㅅ': 'M46 0 C42 38 25 75 0 100 M42 35 Q62 73 100 87',
    'ㅇ': ('M45 0 C73 0 100 25 100 53 C100 80 73 100 45 100 '
          'C17 100 0 81 0 53 C0 25 19 0 45 0 Z'),
    'ㅈ': 'M0 0 Q41 3 94 2 M62 6 Q47 62 1 100 M50 43 Q70 75 100 89',
    'ㅊ': ('M29 0 Q44 1 65 3 M2 29 H95 '
          'M61 33 Q45 72 0 100 M49 58 Q70 82 100 92'),
    'ㅋ': ('M0 0 Q41 2 92 2 Q101 2 100 11 Q94 56 97 100 '
          'M2 48 Q44 50 96 49'),
    'ㅌ': ('M0 0 Q43 0 95 3 M10 4 Q7 49 8 92 Q8 101 17 100 '
          'Q65 100 100 96 M9 49 Q45 50 85 47'),
    'ㅍ': 'M0 1 Q45 3 97 0 M26 4 Q22 47 26 97 M73 3 Q74 47 76 95 M5 100 Q59 100 100 95',
    'ㅎ': ('M24 0 Q45 2 74 3 M0 27 L100 26 '
          'M45 52 C62 52 81 63 81 76 C81 89 63 100 46 100 '
          'C29 100 19 91 19 77 C19 64 31 52 45 52 Z'),
    'ㅏ': 'M0 0 V100 M0 47 H100',
    'ㅐ': 'M0 0 V100 M0 47 H100 M100 0 V100',
    'ㅑ': 'M0 0 V100 M0 32 H100 M0 62 H100',
    'ㅒ': 'M0 0 V100 M0 32 H100 M0 62 H100 M100 0 V100',
    'ㅓ': 'M100 0 V100 M0 47 H100',
    'ㅕ': 'M100 0 V100 M0 32 H100 M0 62 H100',
    'ㅗ': 'M0 100 H100 M50 0 V100',
    'ㅛ': 'M0 100 H100 M32 0 V100 M68 0 V100',
    'ㅜ': 'M0 0 H100 M50 0 V100',
    'ㅠ': 'M0 0 H100 M32 0 V100 M68 0 V100',
    'ㅡ': 'M0 0 H100',
    'ㅣ': 'M0 0 V100',
    'ㅣ/solo': 'M0 0 H50 V100 H100',
    'ㅅ/narrow': 'M47 0 Q39 56 0 100 M46 26 Q62 65 100 89',
    'ㅈ/narrow': 'M0 0 Q44 2 97 2 M59 5 Q44 55 1 100 M53 34 Q67 70 100 92',
}
REPEAT = dict(zip(DOUBLE, 'ㄱㄷㅂㅅㅈ'))


@lru_cache(None)
def path(line):
    p = pathops.Path()
    parse_path(line, p.getPen())
    return p


def pen_ends(center, tip, softness):
    """Shape free ends from square (0) to the original pen lift (1).

    Each cap extends half a stroke along the tangent, the same as a square
    cap. One side rounds a little more than the other.
    """
    caps = pathops.Path()
    pen = caps.getPen()

    def finish(end, inner):
        dx, dy = end[0] - inner[0], end[1] - inner[1]
        length = hypot(dx, dy)
        if not length:
            return
        dx, dy = dx * tip / length, dy * tip / length

        def pt(along, across):
            return (end[0] + along * dx - across * dy,
                    end[1] + along * dy + across * dx)

        pen.moveTo(pt(-.06, .5))
        pen.lineTo(pt(.50 - .27 * softness, .50))
        pen.qCurveTo(pt(.50, .50), pt(.50, .50 - .31 * softness))
        pen.qCurveTo(pt(.50, -.05), pt(.50 - .04 * softness, -.50 + .17 * softness))
        pen.qCurveTo(pt(.50 - .06 * softness, -.50), pt(.50 - .20 * softness, -.50))
        pen.lineTo(pt(-.06, -.5))
        pen.closePath()

    for op, pts in center.segments:
        if op == 'moveTo':
            points = list(pts)
        elif op == 'endPath':
            if len(points) > 1:
                finish(points[0], points[1])
                finish(points[-1], points[-2])
        elif op != 'closePath':
            points.extend(pts)
    return caps


def draw(p, width, height, tip, down=False, trim=None, rounded=False, *, end_softness=1):
    """Fit the centre line before stroking to avoid stretching the nib."""
    x0, y0, x1, y1 = p.bounds
    sx = max(1, width - tip) / max(1, x1 - x0)
    # The nib is slightly lighter across the horizontal.
    contrast = .91 if down else .95
    sy = max(1, height - tip * contrast) / max(1, y1 - y0)
    p = p.transform(scaleX=sx, scaleY=(-sy if down else sy) / contrast)
    cap = pathops.LineCap.ROUND_CAP if rounded else pathops.LineCap.BUTT_CAP
    ends = None if rounded else pen_ends(p, tip, end_softness)
    p.stroke(tip, cap, pathops.LineJoin.MITER_JOIN, 5 if trim else 1.65)
    p.convertConicsToQuads(.35)
    p.simplify(clockwise=True)
    if ends:
        p.addPath(ends)
        p.simplify(clockwise=True)
    p = p.transform(scaleX=1, scaleY=contrast)
    if trim:
        # Clip the diagonal stems to the cap and baseline guides.
        bottom, top = trim
        box = pathops.Path()
        parse_path(f'M{x0*sx-tip/2} {y0*sy-tip*bottom} H{x1*sx+tip/2} '
                   f'V{y1*sy+tip*top} H{x0*sx-tip/2} Z', box.getPen())
        p = pathops.op(p, box, pathops.PathOp.INTERSECTION, clockwise=True)
    sink = TTGlyphPen(None)
    target = Cu2QuPen(sink, max_err=.45)
    # The inside of a tight pen turn can leave a tiny loop when
    # stroked. These collapse to zero height or width in TrueType.
    for contour in p.contours:
        if abs(contour.area) >= 1:
            contour.draw(target)
    g = sink.glyph()
    g.recalcBounds(None)
    # Quantize each ink box exactly once, including the curved ends.
    ax = width / (g.xMax - g.xMin)
    ay = height / (g.yMax - g.yMin)
    g.coordinates = GlyphCoordinates([
        (round((x - g.xMin) * ax), round((y - g.yMin) * ay))
        for x, y in g.coordinates
    ])
    g.recalcBounds(None)
    return g


def put(pen, glyph, x, y):
    glyph.draw(TransformPen(pen, (1, 0, 0, 1, x, y)), None)


@lru_cache(None)
def component(c, w, h, tip):
    if c in REPEAT or c in PAIRS:
        first, second = REPEAT[c] * 2 if c in REPEAT else PAIRS[c]
        gap = round(min(72, .115 * w))
        half = (w - gap) // 2
        pen = TTGlyphPen(None)
        for letter, x in [(first, 0), (second, w - half)]:
            put(pen, component(letter, half, h, tip), x, 0)
        return pen.glyph()
    # Reserve white space between crossbars and inside small counters.
    if c in 'ㅂㅁㄹㅌ':
        tip = min(tip, round(.253 * h), round(.369 * w))
    if c in 'ㅅㅈ' and w < 300:
        c += '/narrow'
        tip = min(tip, round(.336 * w))
    if c == 'ㄷ':
        tip = min(tip, round(.355 * w))
    if c == 'ㅍ':
        tip = min(tip, round(.277 * w))
    if c in 'ㅎㅊ':
        tip = min(tip, round((.168 if c == 'ㅎ' else .18) * h))
    if c in 'ㅔㅖ':
        # Draw the left vowel first. All extra width goes into the
        # space before ㅣ, keeping the short branches independent of it.
        arm = 84 if w == vowel_width(c, tip) else min(74, round(.365 * (w - tip)))
        tip = min(tip, round(.35 * (w - arm)))
        pen = TTGlyphPen(None)
        put(pen, component('ㅓ' if c == 'ㅔ' else 'ㅕ', tip + arm, h, tip), 0, 0)
        put(pen, component('ㅣ', tip, h, tip), w - tip, 0)
        return pen.glyph()
    if c in 'ㅐㅒ':
        tip = min(tip, round(.346 * w))
    return draw(path(LINES[c]), w, h, tip, down=True)


def vowel_width(vowel, tip, compact=False):
    """Measure short arms from the edge of the main stem.

    Paired stems need extra separation as the pen gets heavier.
    """
    if vowel == 'ㅣ':
        return tip
    if vowel in 'ㅐㅒ':
        return tip + (172 if compact else 192) + round(.30 * (tip - 70))
    if vowel in 'ㅔㅖ':
        return tip + (218 if compact else 240) + round(.30 * (tip - 70))
    if vowel in 'ㅑㅕ':
        return tip + (100 if compact else 116)
    return tip + (110 if compact else 128)


def vowel_height(bar, tip, compact=False):
    if bar == 'ㅡ':
        return tip
    if compact:
        branch = 84
    else:
        branch = 136 if bar in 'ㅛㅠ' else 148
    return round(.91 * tip) + branch


def layout(cp, left, right, tip):
    """Set vowels from their own proportions within the 0.860 advance."""
    pieces = []
    width = right - left
    growth = round((tip - 70) / 2)

    def part(c, x, y, w, h):
        # Layout y is the distance down from the center of the writing area.
        w, h = round(w), round(h)
        pieces.append(((c, w, h, tip), left + round(x), 355 - round(y) - h))

    if cp < 0xac00:
        c = chr(cp)
        if c in MIXED:
            bar, side = MIXED[c]
            rw = vowel_width(side, tip)
            bh = vowel_height(bar, tip)
            part(bar, 0, 302 - bh, width - rw - 82, bh)
            part(side, width - rw, -368 - growth, rw, 736 + 2 * growth)
        else:
            h = 530 + 2 * growth
            w = width
            if c in STACK:
                h = vowel_height(c, tip)
            elif c in 'ㅏㅐㅑㅒㅓㅔㅕㅖㅣ':
                h = 760 + 2 * growth
                if c == 'ㅣ':
                    c = 'ㅣ/solo'
                else:
                    w = vowel_width(c, tip)
            part(c, (width - w) / 2, -h / 2, w, h)
        return pieces

    first, vowel, last = block(cp)
    stack = vowel in STACK
    mixed = vowel in MIXED
    strong = first in DOUBLE
    # One set of baselines per syllable structure. The initial and vowel
    # share these guides across all 19 initials, including doubles. Ink
    # gains are symmetric about each stroke, leaving the grid in place.
    top = (-444 if last else -400) - growth
    bottom = (444 if last else 400) + growth
    if last:
        # Allow a little extra clearance on either side of a stacked
        # medial as it gains weight, particularly between ㅇ and ㅜ in 울.
        dense = max(growth, 0) if stack or mixed else 0
        fh = 274 + 2 * growth - dense // 2
        if last in PAIRS or last in 'ㄲㅆ':
            fw = min(width - 12, 586 + 2 * growth)
        elif last == 'ㅇ':
            fw = 304 + 2 * growth
        else:
            fw = 436 + 2 * growth
        fx = min(width - fw, (width - fw) / 2 + (0 if stack else 28))
        part(last, fx, bottom - fh, fw, fh)
        bottom = 116 + growth

    room = bottom - top
    # Keep one ㅇ drawing and ink box across all four arrangements
    # (아 오 울 역), including syllables with a compound vowel.
    diameter = 354
    if stack or mixed:
        bar, side = MIXED[vowel] if mixed else (vowel, None)
        bw = width
        if mixed:
            rw = vowel_width(side, tip, compact=True)
            bw -= rw + (88 - 2 * growth)
            part(side, width - rw, top, rw, room)
        h = 354 if last else 368
        w = 376 if last else 390
        if strong:
            w += 68
        if first == 'ㅇ':
            w = h = diameter
        if bar == 'ㅡ':
            bh = 64
            gap = 98 if last else 148
        else:
            bh = vowel_height(bar, tip, bool(last)) - 2 * growth
            gap = 58 if last else 126
        y = top + (room - 2 * growth - h - gap - bh) // 2
        w = min(w + 2 * growth, bw - 28)
        part(first, (bw - w) / 2, y, w, h + 2 * growth)
        part(bar, 0, y + h + gap, bw, bh + 2 * growth)
    else:
        rw = vowel_width(vowel, tip, bool(last))
        w = 368 if last else 386
        h = 364 if last else 386
        if first == 'ㅇ':
            w = h = diameter
        if strong:
            w += 76
        if vowel == 'ㅣ' and first != 'ㅇ':
            w += 34
        w += 2 * growth
        h += 2 * growth
        # Shortening an arm must not leave the initial closer to the
        # preceding syllable than to its own vowel. Centre the pair in
        # the original cell, leaving a little more room before a stem.
        pad = 0
        if vowel != 'ㅣ':
            clearance = 60 if vowel in 'ㅔㅖ' else 74
            rw = min(rw, width - w - (clearance - 2 * growth))
            gap = 132 if vowel in 'ㅏㅑㅐㅒ' else 100
            pad = max(0, width - w - rw - gap + 2 * growth)
            if last:
                # A wide final such as ㄺ can set the rightmost edge.
                pad = min(pad, 2 * (width - round(fx) - fw))
        y = top + (room - h) // 2 - (10 if last else 23)
        assert width - rw - w >= 24, (chr(cp), width, rw, w)
        start = pad // 2
        part(first, start, y, w, h)
        part(vowel, width - rw - (pad - start), top, rw, room)
    return pieces
