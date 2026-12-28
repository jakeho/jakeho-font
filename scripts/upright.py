"""Fit Formal to the original text cells and share jamo across syllables."""
from fontTools.pens.ttGlyphPen import TTGlyphPen

from sources.formal_roman import EXTRA, LATIN, MARKS, letter, operator
from sources.formal_upright import component, layout
from .contours import compatible
from .lettering import KOREAN

TIPS = {100: 44, 400: 70, 700: 96}


def roman(face, tip, chars, ops):
    glyphs, cmap = face['glyf'], face.getBestCmap()
    spans = {c: glyphs[cmap[ord(c)]].xMax - glyphs[cmap[ord(c)]].xMin
             for c in LATIN | MARKS | EXTRA}
    for c, width in spans.items():
        yield cmap[ord(c)], letter(c, width, tip)
    for n, c in chars.items():
        old = glyphs[n]
        if n == cmap[ord(c)] or old.isComposite() or n == 'bullet':
            continue
        assert c in '0x'
        outline = letter(c, old.xMax-old.xMin, tip, dotted=c == '0')
        if c == 'x':
            # The contextual multiplication sign is smaller and raised.
            outline.recalcBounds(None)
            xy = outline.coordinates
            xy.translate((0, -outline.yMin))
            xy.scale((1, (old.yMax-old.yMin)/(outline.yMax-outline.yMin)))
            xy.toInt()
            xy.translate((0, old.yMin))
        yield n, outline
    for n, op in ops.items():
        yield n, operator(op, glyphs[n].xMax-glyphs[n].xMin, tip, spans)


def redraw(faces, chars, ops):
    """Replace the original drawings after optical spacing has been fitted."""
    cm = faces[400].getBestCmap()
    tables = [f['glyf'] for f in faces.values()]
    targets = set()

    def replace(name, outlines, part=False):
        for f, g, outline in zip(faces.values(), tables, compatible(outlines)):
            if not part:
                outline.coordinates.translate((g[name].xMin, 0))
            outline.recalcBounds(None)
            if not part:
                assert (outline.xMin, outline.xMax) == (g[name].xMin, g[name].xMax), name
            g[name] = outline
            f['hmtx'][name] = f['hmtx'][name][0], outline.xMin
        targets.add(name)

    drawings = [dict(roman(f, TIPS[w], chars, ops)) for w, f in faces.items()]
    for name in sorted(drawings[1]):
        replace(name, [d[name] for d in drawings])
    for f in faces.values():
        f['OS/2'].sxHeight = f['glyf'][cm[ord('x')]].yMax
        f['OS/2'].sCapHeight = f['glyf'][cm[ord('H')]].yMax

    # Reuse the unencoded component slots of the spacing masters. Each
    # unique triple of component drawings needs just one variation record.
    names = [cm[cp] for cp in KOREAN]
    slots = {c.glyphName for n in names for c in tables[1][n].components}
    assert slots.isdisjoint(cm.values())
    available = iter(n for n in faces[400].getGlyphOrder() if n in slots)
    shared = {}
    for cp, n in zip(KOREAN, names):
        pieces = [layout(cp, g[n].xMin, g[n].xMax, TIPS[w]) for w, g in zip(faces, tables)]
        pens = [TTGlyphPen(g) for g in tables]
        for group in zip(*pieces, strict=True):
            key = tuple(k for k, x, y in group)
            if key not in shared:
                shared[key] = next(available)
                replace(shared[key], [component(*k) for k in key], part=True)
            for pen, (_, x, y) in zip(pens, group):
                pen.addComponent(shared[key], (1, 0, 0, 1, x, y))
        for f, g, pen in zip(faces.values(), tables, pens):
            outline = pen.glyph()
            outline.recalcBounds(g)
            assert g[n].xMin <= outline.xMin < outline.xMax <= g[n].xMax, chr(cp)
            g[n] = outline
            f['hmtx'][n] = f['hmtx'][n][0], outline.xMin
        targets.add(n)
    return targets, set(available)


def remove_spare_parts(font, unused):
    """Discard only the unused internal jamo, leaving public glyph IDs intact."""
    glyphs = font['glyf']
    order = [n for n in font.getGlyphOrder() if n not in unused]
    if 'gvar' in font:
        # fit_variable replaces the entire glyph table with Regular below.
        variations = font['gvar'].variations
        widths = font['HVAR'].table.AdvWidthMap.mapping
        for n in unused:
            del variations[n], widths[n]
    else:
        for n in order:
            if glyphs[n].isComposite():
                assert all(c.glyphName not in unused for c in glyphs[n].components)
    for n in unused:
        del glyphs.glyphs[n], font['hmtx'][n]
    font.setGlyphOrder(order)
