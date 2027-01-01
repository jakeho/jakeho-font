"""Build an installable Jakeho Formal Regular preview from the 0.870 face."""

from argparse import ArgumentParser
from pathlib import Path

from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

from sources.formal_hangul import component, layout
from .axes import VERSION
from .lettering import KOREAN, ROOT


BASE = ROOT / 'output/Jakeho 0.870/Static/JakehoFormal-Regular.ttf'
FILENAME = 'JakehoFormalPreview-Regular.ttf'


def rename(font):
    family = 'Jakeho Formal Preview'
    postscript = 'JakehoFormalPreview-Regular'
    name = font['name']
    name.removeNames(nameID=9)
    name.removeNames(nameID=12)
    labels = {
        1: family,
        3: f'{VERSION};NONE;{postscript}',
        4: family,
        5: 'Version ' + VERSION,
        6: postscript,
        10: family + ' with Hangul drawn from the handwritten bookshop paragraph.',
        16: family,
    }
    for record in name.names:
        if record.nameID in labels:
            record.string = labels[record.nameID].encode(record.getEncoding())
    font['head'].fontRevision = float(VERSION)


def build(destination):
    with TTFont(BASE, recalcTimestamp=False) as font:
        cmap = font.getBestCmap()
        glyf = font['glyf']
        metrics = font['hmtx'].metrics
        original_order = font.getGlyphOrder()[:]
        new_parts = {}
        for codepoint in KOREAN:
            name = cmap[codepoint]
            advance = metrics[name][0]
            pen = TTGlyphPen(glyf)
            for key, x, y in layout(codepoint, advance):
                if key not in new_parts:
                    part = f'formalPreview.part{len(new_parts):04d}'
                    new_parts[key] = part
                    glyf[part] = component(*key)
                    metrics[part] = (0, 0)
                pen.addComponent(new_parts[key], (1, 0, 0, 1, x, y))
            glyph = pen.glyph()
            glyph.recalcBounds(glyf)
            if not 0 <= glyph.xMin < glyph.xMax <= advance:
                raise ValueError(f'Hangul drawing exceeds its advance: {chr(codepoint)}')
            glyf[name] = glyph
            metrics[name] = (advance, glyph.xMin)

        # Append component drawings to preserve the approved glyph IDs and
        # existing layout tables, including the Latin contextual forms.
        font.setGlyphOrder(original_order + list(new_parts.values()))
        rename(font)
        destination.parent.mkdir(parents=True, exist_ok=True)
        font.save(destination)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path, nargs='?', default=ROOT / 'proofs' / FILENAME)
    args = parser.parse_args()
    build(args.destination)
    print(args.destination)
