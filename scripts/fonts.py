"""Build the in-memory masters with handwritten keyboard symbols and ligatures."""
from copy import deepcopy

import numpy as np
import uharfbuzz as hb
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.varLib.instancer import instantiateVariableFont, OverlapMode

from sources.keyboard import PEN, symbol, ligature, CELL
from .axes import describe
from .geometry import normals
from .lettering import OPS, shaped
from .spacing import balanced, HANGUL_EXTRA, encode, decode

HANGUL=890+HANGUL_EXTRA
SUPPORTS=[{'wght':(-1,-1,0)},{'wght':(0,1,1)}]


def all_operators(f,data):
    # The font first substitutes blank cells, then places the complete
    # drawing in the last one. Ask HarfBuzz to resolve each source sequence.
    rev={v:chr(u) for u,v in f.getBestCmap().items() if u<128}
    h=hb.Font(hb.Face(data))
    blank=shaped(h,'==')[0][0]
    out={}
    for lookup in f['GSUB'].table.LookupList.Lookup:
        if lookup.LookupType!=6:continue
        for sub in lookup.SubTable:
            if sub.Format!=3 or sub.BacktrackCoverage or not sub.SubstLookupRecord:continue
            seq=sub.InputCoverage+sub.LookAheadCoverage
            if any(len(c.glyphs)!=1 for c in seq):continue
            op=''.join(rev.get(c.glyphs[0],' ') for c in seq)
            if len(op)<2 or not set(op)<=set(PEN):continue
            ids=[gid for gid,_ in shaped(h,op)]
            if ids[:-1]!=[blank]*(len(op)-1) or ids[-1]==blank:continue
            name=f.getGlyphName(ids[-1])
            assert name not in out or out[name]==op
            out[name]=op
    assert set(OPS)<=set(out.values())
    return out


def guard_components(f,targets):
    # Keep the old outlines where punctuation serves as an accent or a
    # piece of a supporting glyph. Append bases without renumbering the font.
    g=f['glyf']
    order=f.getGlyphOrder()[:]
    metrics=f['hmtx'].metrics
    variations=f['gvar'].variations
    m=f['HVAR'].table.AdvWidthMap.mapping
    saved={}
    for name in order:
        if name in targets or not g[name].isComposite():continue
        for c in g[name].components:
            n=c.glyphName
            if n not in targets:continue
            if n not in saved:
                k=n+'.source'
                saved[n]=k
                g[k]=deepcopy(g[n])
                metrics[k]=metrics[n]
                variations[k]=deepcopy(variations[n])
                m[k]=m[n]
            c.glyphName=saved[n]
    f.setGlyphOrder(order+list(saved.values()))


def assign(f,n,q,text):
    points=np.asarray(list(q.coordinates),dtype=float)
    direction=normals(points,np.array(q.endPtsOfContours))
    # Move along each stroke normal at a constant pitch. Dense loops
    # receive a little less ink to keep their openings visible in Bold.
    strength=10 if set(text)&set('@%') else 12 if set(text)&set('#$&*') else 14
    specs=[]
    for support,d in zip(SUPPORTS,(-14,strength)):
        move=np.rint(direction*d).astype(int)
        specs.append(TupleVariation(support,list(map(tuple,move.tolist()))+[(0,0)]*4))
    f['glyf'][n]=q
    f['gvar'].variations[n]=specs
    assert f['hmtx'][n][0]==CELL
    f['hmtx'][n]=CELL,q.xMin


def label_release(f,style,weight=None):
    describe(f,style,weight or 400,weight is None)
    # Keep the weight axis, named instances and dotted zero. Remove the
    # labels of the internal enlargement and spacing axes after freezing.
    table=f['name']
    table.names=[n for n in table.names
                 if n.nameID not in (259,262,263,264) and (weight is None or n.nameID<258)]
    f['OS/2'].xAvgCharWidth=CELL
    if weight is not None and 'STAT' in f:
        del f['STAT']


def variable_master(style):
    data=balanced(style)
    f=decode(data)
    ops=all_operators(f,data)
    assert len(ops)==112
    formal=style=='Formal'
    charmap=f.getBestCmap()
    singles={charmap[ord(c)]:c for c in PEN}
    # Also refresh the alternate mathematical forms of +, -, * and :.
    # They already reference the original glyphs, so the position offsets
    # in the existing components determine their alternate baseline.
    variants={}
    lookups=f['GSUB'].table.LookupList.Lookup
    for table in lookups[80].SubTable:
        for old,alt in table.mapping.items():
            if old in singles and f['glyf'][alt].isComposite():
                variants[alt]=singles[old]
    guard_components(f,set(singles)|set(ops)|set(variants))
    for n,ch in singles.items():assign(f,n,symbol(ch,formal),ch)
    for n,op in ops.items():assign(f,n,ligature(op,formal),op)
    for n in variants:
        q=f['glyf'][n]
        q.recalcBounds(f['glyf'])
        f['hmtx'][n]=(CELL,q.xMin)
    label_release(f,style)
    print(style,len(singles),'marks',len(ops),'operator forms',len(variants),'alternates',flush=True)
    return encode(f)


def static_master(data,style,weight):
    f=decode(data)
    instantiateVariableFont(f,dict(wght=weight),inplace=True,optimize=False,
                            overlap=OverlapMode.KEEP_AND_DONT_SET_FLAGS)
    f.tables.pop('GPOS',None)
    label_release(f,style,weight)
    return encode(f)
