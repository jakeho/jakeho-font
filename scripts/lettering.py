"""Assemble editable pen drawings on the D2 Coding Ligature character set."""
import copy
import string
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates

from sources import daily, formal, latin
from sources.daily import make

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'sources' / 'D2CodingLigature.ttf'
STYLES = ('Daily', 'Formal')
WEIGHTS = {100: 'Thin', 400: 'Regular', 700: 'Bold'}
KOREAN = [*range(0x3131, 0x3164), *range(0xac00, 0xd7a4)]
OPS = '== != >= <= === !== => -> <- <=> && || := :: ++ -- ... ?? ?. ** // /* */ <> << >>'.split()
# The original 50-unit pen drawings have different proportions in the two hands.
LATIN_FIT = {'Daily': (95, 64), 'Formal': (100, 65)}


def shaped(hbfont,text,features=None):
    b=hb.Buffer()
    b.add_str(text)
    b.guess_segment_properties()
    hb.shape(hbfont,b,features or {})
    return [(q.codepoint,p.x_advance) for q,p in zip(b.glyph_infos,b.glyph_positions)]

def protect_composites(font,changed):
    # The source accented letters have their own hint instructions referencing
    # point indices. Keep copies of any original bases used by these composites.
    glyf=font['glyf']
    order=font.getGlyphOrder()[:]
    saved={}
    for name in order:
        glyph=glyf[name]
        if glyph.isComposite():
            for component in glyph.components:
                old=component.glyphName
                if old not in changed:continue
                if old not in saved:
                    new=old+'.original'
                    saved[old]=new
                    glyf[new]=copy.deepcopy(glyf[old])
                    font['hmtx'][new]=font['hmtx'][old]
                component.glyphName=saved[old]
    font.setGlyphOrder(order+list(saved.values()))


def fitted(c,formal,w,h,tip):
    g=make(c,formal,w,h,tip)
    sx,sy=w/g.xMax,h/g.yMax
    g.coordinates=GlyphCoordinates([(round(x*sx),round(y*sy)) for x,y in g.coordinates])
    g.recalcBounds(None)
    return g


def set_digits(f,style,alt):
    m=f.getBestCmap()
    formal=style=='Formal'
    for num,w in enumerate([363,215 if formal else 191,406,384,438,394,374,391,374,382]):
        g=fitted(str(num),formal,w,657,64)
        g.coordinates.translate(((500-w)//2,16))
        g.recalcBounds(None)
        n=m[48+num]
        f['glyf'][n]=g
        f['hmtx'][n]=500,g.xMin
        if not num:
            sink=TTGlyphPen(None)
            g.draw(sink,f['glyf'])
            sink.moveTo((250,396))
            sink.qCurveTo((300,396),(300,346))
            sink.qCurveTo((300,296),(250,296))
            sink.qCurveTo((200,296),(200,346))
            sink.qCurveTo((200,396),(250,396))
            sink.closePath()
            f['glyf'][alt]=sink.glyph()
            f['hmtx'][alt]=500,g.xMin


def assemble(style):
    f = TTFont(BASE, recalcTimestamp=False)
    g, metrics, cm = f['glyf'], f['hmtx'], f.getBestCmap()
    assert f['head'].unitsPerEm == 1000 and '1.4.0' in f['name'].getDebugName(5)
    hbfont = hb.Font(hb.Face(BASE.read_bytes()))
    alt = f.getGlyphName(shaped(hbfont, '0', {'cv01': True})[0][0])
    ops = {f.getGlyphName(gid) for op in OPS for gid, _ in shaped(hbfont, op)}
    byname = {cm[ord(c)]: c for c in string.ascii_letters+string.digits+string.punctuation}
    byname[alt] = '0'
    protect_composites(f, {cm[ord(c)] for c in latin.LATIN})
    for ch in latin.LATIN:
        n = cm[ord(ch)]
        g[n] = latin.stroke(ch, style == 'Formal', *LATIN_FIT[style])
        metrics[n] = 500, g[n].xMin
    set_digits(f, style, alt)

    layout = formal if style == 'Formal' else daily.Hand()
    blocks, variants, pool = set(), {}, {}
    order = f.getGlyphOrder()[:]
    for cp in KOREAN:
        pieces = layout.jamo(chr(cp)) if cp < 0xac00 else layout.layout(*daily.block(cp))
        pen = TTGlyphPen(g)
        for j, x, y, w, h, tip in pieces:
            key = (j,w,h,tip)
            if key not in variants:
                name = f'part{len(variants):04d}'
                variants[key] = name
                pool[name] = (j[0],w,h,tip)
                g[name] = formal.outline(*key) if style == 'Formal' else fitted(j,False,w,h,tip)
                metrics[name] = 500 if w <= 500 else 1000, 0
            pen.addComponent(variants[key], (1,0,0,1,x,830-y-h))
        n = cm[cp]
        blocks.add(n)
        g[n] = pen.glyph()
        metrics[n] = 1000, min(piece[1] for piece in pieces)
    f.setGlyphOrder(order+list(variants.values()))
    g[alt].recalcBounds(g)
    for tag in ('fpgm','prep','cvt ','hdmx','LTSH','VDMX'):
        if tag in f: del f[tag]
    f['gasp'].gaspRange = {65535:10}
    f['head'].flags = (f['head'].flags | 2) & ~(4|8|16)
    os = f['OS/2']
    os.achVendID = 'NONE'
    os.sCapHeight, os.sxHeight, os.usWidthClass = 694, 510, 5
    return f, (byname, ops, blocks, pool)
