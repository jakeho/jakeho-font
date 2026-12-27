"""Enlarge the pen strokes by 8% and freeze the Balanced spacing.

Fit the three weight masters on the same grid. Intermediate font tables
round to TrueType coordinates before the next interpolation, in memory.
"""
import string
from io import BytesIO

import numpy as np
import uharfbuzz as hb
from fontTools.fontBuilder import FontBuilder
from fontTools.otlLib.builder import buildStatTable
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables import otTables
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.varLib.builder import buildVarRegionList, buildVarData, buildVarStore, buildVarIdxMap
from fontTools.varLib.instancer import instantiateVariableFont, OverlapMode

from .axes import master, compile_font
from .lettering import KOREAN, OPS, WEIGHTS, shaped

ENLARGEMENT = 8
LATIN_EXTRA, HANGUL_EXTRA = 34, 52
WEIGHT = [{'wght': (-1,-1,0)}, {}, {'wght': (0,1,1)}]
SIZE = {'SIZE': (0,1,1)}
AXES = [('wght',100,400,700,'Weight'), ('SIZE',0,0,ENLARGEMENT,'Ink enlargement'),
        ('LTSP',0,0,60,'Latin spacing'),('KTSP',0,0,90,'Hangul spacing')]
WIDTHS = {0:(0,0),540:(60,0),1080:(120,0),890:(0,90)}
REGIONS = [{a:(0,1,1)} for a in ('LTSP','KTSP')]


def encode(f):
    buf=BytesIO()
    f.save(buf)
    return buf.getvalue()


def decode(data):
    return TTFont(BytesIO(data),recalcTimestamp=False)


def size_delta(xy, radius, anchor):
    # Move the centres of the strokes and retain the radius of the pen.
    # Fit back to the target bounding box, including rounded terminals.
    target = xy + (xy-anchor) * (ENLARGEMENT/100)
    compensated = target - radius * (ENLARGEMENT/100)
    scale = np.ptp(target, axis=0) / np.maximum(np.ptp(compensated,axis=0),1)
    fitted = (compensated-compensated.min(axis=0))*scale+target.min(axis=0)
    return np.rint(fitted-xy).astype(int)


def enlarge(style):
    design = master(style)
    weights = [compile_font(design, style, w) for w in WEIGHTS]
    masters = [decode(data) for data in weights]
    f = masters[1]
    glyphs = [m['glyf'] for m in masters]
    cm = f.getBestCmap()
    hangul = {cm[cp] for cp in KOREAN}
    pieces = {c.glyphName for n in hangul for c in glyphs[1][n].components}
    letters = {cm[ord(c)] for c in string.ascii_letters + string.digits}
    face = hb.Font(hb.Face(weights[1]))
    letters.add(f.getGlyphName(shaped(face,'0',{'cv01':True})[0][0]))
    variable = decode(compile_font(design, style))
    variations = variable['gvar'].variations
    new = {}
    for name in f.getGlyphOrder():
        new[name] = [v for v in variations[name] if 'wght' in v.axes]
        if name not in hangul and name not in pieces and name not in letters:
            continue
        if name in hangul:
            # Components receive the shape change once. Translate their
            # origins around the centre of the Korean writing area.
            xy = np.array([(c.x,c.y) for c in glyphs[1][name].components])
            delta = np.rint((xy-[445,353]) * (ENLARGEMENT/100)).astype(int)
            moves = [delta]*3
        else:
            xy = [np.array(list(g[name].coordinates),float) for g in glyphs]
            # Thin-to-bold deltas give the local stroke normals. Use a
            # separate tuple at each weight so the ink grows evenly.
            normal = xy[2] - xy[0]
            anchor = [270,0] if name in letters else [0,0]
            moves = [size_delta(points,normal*factor,anchor)
                     for points,factor in zip(xy,(.83,1.32,1.83))]
        for i in (1,0,2):
            d=moves[i] if i==1 else moves[i]-moves[1]
            if d.any():
                new[name].append(TupleVariation({**SIZE,**WEIGHT[i]},
                                  list(map(tuple,d.tolist()))+[(0,0)]*4))
    fb=FontBuilder(font=f)
    fb.setupFvar([('wght',100,400,700,'Weight'),('SIZE',0,0,ENLARGEMENT,'Ink enlargement')],
                 [dict(location=dict(wght=w,SIZE=0),stylename=label) for w,label in WEIGHTS.items()])
    fb.setupGvar(new)
    buildStatTable(f,[dict(tag='wght',name='Weight',values=[
        dict(value=w,name=label,flags=2 if w==400 else 0) for w,label in WEIGHTS.items()]),
        dict(tag='SIZE',name='Ink enlargement',values=[dict(value=0,name='Original',flags=2)])],
        elidedFallbackName='Regular')
    return encode(f)


def spacing(data):
    f=decode(data)
    g,mt=f['glyf'],f['hmtx'].metrics
    order=f.getGlyphOrder()
    korean={f.getBestCmap()[cp] for cp in KOREAN}
    parts={c.glyphName for n in korean for c in g[n].components}
    source=hb.Font(hb.Face(data))
    operators={f.getGlyphName(shaped(source,s)[-1][0]):len(s) for s in OPS}
    def movement(name):
        q=g[name]
        width=mt[name][0]
        if name in parts or not q.numberOfContours:return 0
        # A contextual ligature draws backwards from its last cell.
        # Centre the whole mark between the new start and end positions.
        if width==540 and q.xMin < -180:
            span=operators.get(name,max(2,round(2-(q.xMin+q.xMax)/540)))
            return (2-span)*30
        return sum(WIDTHS[width])//2
    shifts={n:movement(n) for n in order}
    var=f['gvar'].variations
    for name in order:
        q=g[name]
        width=mt[name][0]
        if not width:continue
        axis=int(width==890)
        dw=WIDTHS[width][axis]
        dx=shifts[name]
        if q.isComposite():
            offsets=[(dx-round(shifts[c.glyphName]*c.getComponentInfo()[1][0]),0)
                     for c in q.components]
        else:
            offsets=[(dx,0)]*len(getattr(q,'coordinates',()))
        var[name].append(TupleVariation(REGIONS[axis],offsets+[(0,0),(dw,0),(0,0),(0,0)]))
    fb=FontBuilder(font=f)
    fb.setupFvar(AXES,[dict(location=dict(wght=w,SIZE=0,LTSP=0,KTSP=0),stylename=n)
                       for w,n in WEIGHTS.items()])
    h=f['HVAR']=newTable('HVAR')
    v=h.table=otTables.HVAR()
    v.Version=0x10000
    regions=buildVarRegionList(REGIONS,[a[0] for a in AXES])
    v.VarStore=buildVarStore(regions,[buildVarData([0,1],[list(v) for v in WIDTHS.values()])])
    v.AdvWidthMap=buildVarIdxMap([list(WIDTHS).index(mt[n][0]) for n in order],order)
    v.LsbMap=v.RsbMap=None
    buildStatTable(f,[dict(tag='wght',name='Weight',values=[
        dict(value=w,name=label,flags=2 if w==400 else 0) for w,label in WEIGHTS.items()])]+[
        dict(tag=tag,name=label) for tag,_,_,_,label in AXES[1:]],elidedFallbackName='Regular')
    return encode(f)


def balanced(style):
    f=decode(spacing(enlarge(style)))
    coords=dict(SIZE=ENLARGEMENT, LTSP=LATIN_EXTRA, KTSP=HANGUL_EXTRA)
    instantiateVariableFont(f,coords,inplace=True,optimize=False,
                            overlap=OverlapMode.KEEP_AND_DONT_SET_FLAGS)
    ps='Jakeho'+style
    FontBuilder(font=f).setupFvar(AXES[:1],[
        dict(location=dict(wght=w),stylename=name,postscriptfontname=ps+'-'+name)
        for w,name in WEIGHTS.items()])
    buildStatTable(f,[dict(tag='wght',name='Weight',values=[
        dict(value=w,name=label,flags=2 if w==400 else 0) for w,label in WEIGHTS.items()])],
        elidedFallbackName='Regular')
    f['OS/2'].xAvgCharWidth=540+LATIN_EXTRA
    f.tables.pop('GPOS',None)
    return encode(f)
