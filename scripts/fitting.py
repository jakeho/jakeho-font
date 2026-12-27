"""Set the final character heights and sidebearings on the shared weight grid."""
import numpy as np
import uharfbuzz as hb
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates

from .fonts import all_operators, CELL as BASE_CELL, HANGUL as BASE_HANGUL
from .lettering import WEIGHTS, KOREAN, shaped
from .spacing import decode

# The approved drawings are 4% taller and their advances are 4% shorter.
ADJUSTMENT = 0.04
CELL = round(BASE_CELL * (1 - ADJUSTMENT))
HANGUL = round(BASE_HANGUL * (1 - ADJUSTMENT))


def outline(points, normal, scale, offset):
    # Keep the ink thickness close to its current value. The change between
    # Thin and Bold estimates the direction of the outside of each stroke.
    moved = points*scale + normal*(1-scale)
    low = points.min(axis=0)*scale + offset
    extent = np.ptp(points,axis=0)*scale
    fitted = low + (moved-moved.min(axis=0))*extent/np.maximum(1,np.ptp(moved,axis=0))
    return np.rint(fitted).astype(int)


def keyboard(f, data):
    ops = all_operators(f,data)
    assert len(ops)==112
    cmap = f.getBestCmap()
    h = hb.Font(hb.Face(data))
    spans = {cmap[cp]:1 for cp in [*range(32,127),160]}
    for gid,_ in [shaped(h,'==')[0],shaped(h,'0',{'cv01':True})[0]]:
        spans[f.getGlyphName(gid)] = 1
    # Contextual math forms and the remaining multi-cell alternates.
    for sub in f['GSUB'].table.LookupList.Lookup[80].SubTable:
        for base,alt in sub.mapping.items():
            if base in spans:
                spans[alt] = 1
    for n in f.getGlyphOrder():
        g=f['glyf'][n]
        if f['hmtx'][n][0]==BASE_CELL and getattr(g,'xMin',0)<-180:
            spans[n]=max(2,round(2-(g.xMin+g.xMax)/BASE_CELL))
    spans.update({n:len(op) for n,op in ops.items()})
    return spans


def setup(data):
    masters=[decode(data[w]) for w in WEIGHTS]
    f=masters[1]
    spans=keyboard(f,data[400])
    m=f.getBestCmap()
    hangul={m[cp] for cp in KOREAN}
    parts={c.glyphName for n in hangul for c in f['glyf'][n].components}
    coords={}
    for name in parts|set(spans):
        g=f['glyf'][name]
        if g.numberOfContours>0:
            coords[name]=[np.array(list(face['glyf'][name].coordinates),float) for face in masters]
    return spans, hangul, parts, coords


def fitted_face(data,weight,model):
    spans,hangul,parts,coords=model
    f=decode(data)
    lat,kor=CELL,HANGUL
    # The sidebearings absorb most of the change to the advance.
    sx,sy=1-ADJUSTMENT/3,1+ADJUSTMENT
    idx=list(WEIGHTS).index(weight)
    glyf,mt=f['glyf'],f['hmtx'].metrics
    for name,masters in coords.items():
        g=glyf[name]
        if name in parts:
            scale=np.array([sx,sy])
            offset=np.zeros(2)
        else:
            span=spans[name]
            avail=span*lat-28
            fit=min(sx,avail/max(np.ptp(a[:,0]) for a in masters))
            if span>1:
                fit=min(fit,lat/BASE_CELL)
            scale=np.array([fit,sy])
            offset=np.array([(2-span)*(lat-BASE_CELL*fit)/2,0])
        normal=(masters[2]-masters[0])*(.83,1.32,1.83)[idx]
        xy=outline(masters[idx],normal,scale,offset)
        if name in spans:
            left=(1-spans[name])*lat
            dx=max(left+13-xy[:,0].min(),min(0,lat-13-xy[:,0].max()))
            xy[:,0]+=dx
        g.coordinates=GlyphCoordinates(xy.tolist())
        g.recalcBounds(glyf)
        mt[name]=(mt[name][0],g.xMin)
    for name in spans:
        g=glyf[name]
        if g.isComposite():
            for c in g.components:
                c.y=round(c.y*sy)
            g.recalcBounds(glyf)
        mt[name]=(lat,getattr(g,'xMin',0))
    # Scale each jamo once. Move its origin around the syllable's visual
    # center. Protect the edges in long and doubled consonant clusters.
    for n in hangul:
        g=glyf[n]
        for c in g.components:
            c.x=round((c.x-BASE_HANGUL/2)*sx+kor/2)
            c.y=round((c.y-353)*sy+353)
        g.recalcBounds(glyf)
        dx=max(12-g.xMin,min(0,kor-12-g.xMax))
        if dx:
            for c in g.components:c.x+=dx
            g.recalcBounds(glyf)
        mt[n]=(kor,g.xMin)
    os=f['OS/2']
    os.sCapHeight=round(os.sCapHeight*sy)
    os.sxHeight=round(os.sxHeight*sy)
    return f
