"""Compile the four design axes. The intermediate master stays in memory."""
from io import BytesIO
import numpy as np
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables.ttProgram import Program
from fontTools.fontBuilder import FontBuilder
from fontTools.ttLib.tables import otTables
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.varLib.builder import buildVarRegionList, buildVarData, buildVarStore, buildVarIdxMap
from fontTools.otlLib.builder import buildStatTable
from fontTools.varLib.instancer import instantiateVariableFont, OverlapMode

from .lettering import WEIGHTS, assemble
from .geometry import geometry

VERSION = '0.877'
DEFAULTS = dict(wght=400, wdth=98, KWDH=90, KSPC=-100)

# The drawing origin is a control point in the design space. Keep these
# knots while shifting the release defaults, to avoid rounding the curves.
K_ORIGIN=90
S_ORIGIN=-60
ADVANCE=K_ORIGIN*11+S_ORIGIN
AXES=[('wght',100,400,700,'Weight'),('wdth',90,100,110,'Latin width'),
      ('KWDH',85,K_ORIGIN,100,'Hangul width'),('KSPC',-100,S_ORIGIN,270,'Hangul spacing')]
SUPPORTS=[{axis:pos} for axis,*_ in AXES for pos in [(-1,-1,0),(0,1,1)]]


def describe(f, style, weight, vf):
    family = 'Jakeho ' + style
    ps = family.replace(' ', '')
    inst = WEIGHTS[weight]
    names = {1: family, 2: inst, 3: VERSION+';NONE;'+ps+'-'+inst,
             4: family if weight==400 else family+' '+inst,
             5: 'Version '+VERSION, 6: ps+'-'+inst, 8: 'Jakeho',
             10: family+' with handwritten Hangul, Latin, digits and keyboard punctuation.',
             16: family, 17: inst}
    if vf:names[25]=ps
    table=f['name']
    # The inherited Designer and Designer URL describe D2Coding.
    table.names=[n for n in table.names if n.nameID not in {*names,9,12,20,21,22,25}]
    for k,v in names.items():
        table.setName(v,k,3,1,1033)
        if k in (1,2,4,16,17):table.setName(v,k,3,1,1042)
        if k not in (16,17,25):table.setName(v,k,1,0,0)
    f['head'].fontRevision=float(VERSION)
    f['head'].macStyle=int(weight==700)
    os=f['OS/2']
    os.fsSelection=32 if weight==700 else 64
    os.usWeightClass=weight
    os.xAvgCharWidth=50+5*DEFAULTS['wdth']
    f['post'].isFixedPitch=0


def tables(f,style,variations,widths):
    b=FontBuilder(font=f)
    instances=[dict(location={'wght':w,'wdth':100,'KWDH':K_ORIGIN,'KSPC':S_ORIGIN},
                    stylename=n,postscriptfontname=f'Jakeho{style}-{n}') for w,n in WEIGHTS.items()]
    b.setupFvar(AXES,instances)
    b.setupGvar(variations)
    hv=f['HVAR']=newTable('HVAR')
    v=hv.table=otTables.HVAR()
    v.Version=0x10000
    regions=buildVarRegionList(SUPPORTS[2:],[a[0] for a in AXES])
    advances=list(METRICS.keys())
    items=[list(METRICS[a][2:]) for a in advances]
    v.VarStore=buildVarStore(regions,[buildVarData(list(range(6)),items)])
    v.AdvWidthMap=buildVarIdxMap([advances.index(w) for w in widths],f.getGlyphOrder())
    v.LsbMap=v.RsbMap=None
    buildStatTable(f,[
        dict(tag='wght',name='Weight',values=[
            dict(value=100,name='Thin'),dict(value=400,name='Regular',linkedValue=700,flags=2),
            dict(value=700,name='Bold')]),
        dict(tag='wdth',name='Latin width',values=[
            dict(value=90,name='Narrow'),dict(value=100,name='Normal',flags=2),dict(value=110,name='Wide')]),
        dict(tag='KWDH',name='Hangul width',values=[dict(value=90,name='90%',flags=2)]),
        dict(tag='KSPC',name='Hangul spacing',values=[dict(value=-60,name='Close',flags=2)])],
        elidedFallbackName='Regular')


# ASCII and supporting characters share one grid. Hangul has a separate
# pitch of 11*KWDH + KSPC font units. At the drawing origin this is 930.
METRICS={0:(0,)*8,
         550:(0,0,-50,50,0,0,0,0),
         1100:(0,0,-100,100,0,0,0,0),
         ADVANCE:(0,0,0,0,-55,110,-40,330)}


def grid_policy(font):
    # Ask TrueType to preserve the unhinted outlines at every ppem. In
    # FreeType, leaving out fpgm on an unhinted face can cause auto-hinting
    # to move the pen according to the contours of each individual weight.
    def program(tag, assembly):
        font[tag] = newTable(tag)
        font[tag].program = Program()
        font[tag].program.fromAssembly(assembly)
    program('fpgm', ['PUSHB[ ] 0', 'FDEF[ ]', 'PUSHB[ ] 1 1', 'INSTCTRL[ ]', 'ENDF[ ]'])
    program('prep', ['PUSHB[ ] 0', 'CALL[ ]'])
    maxp = font['maxp']
    maxp.maxSizeOfInstructions = 0
    maxp.maxStackElements = 4
    maxp.maxFunctionDefs = 1


def master(style):
    f,groups=assemble(style)
    _,_,blocks,pool=groups
    order,widths,base,deltas,cuts=geometry(f,groups)
    g=f['glyf']
    variations={}
    metrics=[]
    for index,n in enumerate(order):
        a,b=cuts[index:index+2]
        coords=base[a:b].copy()
        advance=widths[index]*11//10
        moves={i:delta[a:b] for i,delta in enumerate(deltas)}
        if n in pool or n in blocks:
            # Remove the old wdth contribution from the Korean outlines.
            # Bring the centre lines closer, keeping the pen weight and all
            # vertical coordinates. Keep the block centred after tracking.
            moves={i:v for i,v in moves.items() if i<2}
            cx=coords[:,0].astype(float)
            if n in blocks:
                advance=ADVANCE
                # The block centre lies at 550. Add balanced
                # sidebearings for the new advance and the tracking axis.
                def centres(k):
                    return np.rint((cx-550)*scale(k)+(11*k+S_ORIGIN)/2)
                for i,dx in [(6,-20),(7,165)]:
                    move=np.zeros_like(coords)
                    move[:,0]=dx
                    moves[i]=move
            else:
                # Estimate the horizontal pen radius using the two weight
                # extremes. Counters stay open at the narrow end.
                radius=(moves[1][:,0]-moves[0][:,0])*1.26
                def centres(k):
                    return np.rint(radius+(cx-radius)*scale(k))
            normal=centres(K_ORIGIN)
            for i,k in ((4,85),(5,100)):
                move=np.zeros_like(coords)
                move[:,0]=centres(k)-normal
                moves[i]=move
            coords[:,0]=normal
        glyph=g[n]
        if glyph.isComposite():
            for comp,(x,y) in zip(glyph.components,coords.tolist()):
                comp.x,comp.y=x,y
        elif glyph.numberOfContours:
            glyph.coordinates=GlyphCoordinates(coords.tolist())
        specs=[]
        for i,dw in enumerate(METRICS[advance]):
            change=moves.get(i)
            if not dw and (change is None or not change.any()):continue
            offsets=[(0,0)]*len(coords) if change is None else list(map(tuple,change.tolist()))
            offsets.extend([(0,0),(dw,0),(0,0),(0,0)])
            specs.append(TupleVariation(SUPPORTS[i],offsets))
        variations[n]=specs
        metrics.append(advance)
    for name,advance in zip(order,metrics):
        glyph=g[name]
        if glyph.numberOfContours:glyph.recalcBounds(g)
        f['hmtx'][name]=advance,getattr(glyph,'xMin',0)
    grid_policy(f)
    describe(f,style,400,True)
    tables(f,style,variations,metrics)
    buf=BytesIO()
    f.save(buf)
    return buf.getvalue()


def scale(k):
    # Compensate for the ink at the outer edges. A 10% reduction of the
    # block calls for about 10.9% on its centre lines, preserving stroke.
    return 1+(k-100)*.0109


def compile_font(data, style, weight=None):
    """Keep all axes for a variable font, or freeze a single named weight."""
    vf = weight is None
    f = TTFont(BytesIO(data), recalcTimestamp=False)
    limits = {a.axisTag:(a.minValue,DEFAULTS[a.axisTag],a.maxValue) for a in f['fvar'].axes
              if a.defaultValue!=DEFAULTS[a.axisTag]} if vf else dict(DEFAULTS,wght=weight)
    instantiateVariableFont(f,limits,inplace=True,optimize=False,
                            overlap=OverlapMode.KEEP_AND_DONT_SET_FLAGS)
    # Preserve the unchanged glyph positioning table byte for byte.
    f.tables.pop('GPOS',None)
    describe(f,style,weight or 400,vf)
    if vf:
        for instance in f['fvar'].instances:
            instance.coordinates=dict(DEFAULTS,wght=instance.coordinates['wght'])
        axes=[a.AxisTag for a in f['STAT'].table.DesignAxisRecord.Axis]
        for val in f['STAT'].table.AxisValueArray.AxisValue:
            if val.Flags & 2:val.Value=DEFAULTS[axes[val.AxisIndex]]
    else:
        if 'STAT' in f:del f['STAT']
        f['name'].names=[n for n in f['name'].names if n.nameID<=257]
    out=BytesIO()
    f.save(out)
    return out.getvalue()
