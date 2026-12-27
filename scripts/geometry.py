"""Fit the pen strokes to the weight and width axes."""
import numpy as np
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates


def normals(points,ends):
    """Outward offsets at both on-curve points and tangent intersections.
    Treat TrueType contours as closed, with a bounded join at acute corners.
    """
    i=np.arange(len(points))
    start=np.r_[0,ends[:-1]+1]
    after=i+1
    after[ends]=start
    before=i-1
    before[start]=ends
    edge=points[after]-points
    length=np.hypot(edge[:,0],edge[:,1])
    unit=np.column_stack((-edge[:,1],edge[:,0]))/np.maximum(length,.001)[:,None]
    # A repeated TT control at the end of a stroke is common at a pen
    # lift. Carry the tangent through it instead of forming a false corner.
    forward=unit.copy()
    back=unit[before].copy()
    for _ in range(4):
        bad=(forward==0).all(axis=1)
        forward[bad]=forward[after[bad]]
        bad=(back==0).all(axis=1)
        back[bad]=back[before[bad]]
    unit,prev=forward,back
    pair=unit+prev
    den=np.sum(pair*pair,axis=1)
    return pair*(2/np.maximum(den,1.25))[:,None]


def stroke_room(spec):
    j,w,h,pen=spec
    scale=min(1,pen/62)
    # ㅎ has three stacked strokes and a counter. Small double
    # consonants and double vowels also need less boldening.
    if j=='ㅎ':scale*=min(1,h/485)
    if j in 'ㄹㅌㅊㅍ':scale*=min(1,h/340)
    if j=='ㅋ' and h<295:scale*=.46
    if j in 'ㅃㅉㄸ':scale*=min(1,w/550)
    if j in 'ㅖㅔㅒ':scale*=min(1,w/360)
    if j=='ㅇ' and w<270:scale*=.8
    return scale


def geometry(f,groups):
    """Per-point base coordinates and four piecewise-linear deltas.

    Components use the same local origin at every coordinate. The
    gain on vertical strokes is compensated when widening the letters.
    """
    byname,ops,blocks,pool=groups
    g=f['glyf']
    order=f.getGlyphOrder()
    # Both dots are separate outer contours, reverse their winding
    # before measuring the outward direction of the strokes.
    for char in '!?':
        q=g[f.getBestCmap()[ord(char)]]
        st=q.endPtsOfContours[0]+1
        q.coordinates=GlyphCoordinates(q.coordinates[:st]+q.coordinates[st:][::-1])
        q.flags[st:]=q.flags[st:][::-1]
    widths=[f['hmtx'][name][0] for name in order]
    assert set(widths)=={0,500,1000}
    data=[]
    ends=[]
    sizes=[]
    settings=[]
    indices=[]
    npoints=0
    for name,aw in zip(order,widths):
        q=g[name]
        if hasattr(q,'program'):q.removeHinting()
        if q.numberOfContours==0:
            sizes.append(0)
            continue
        if q.isComposite():
            # No component instructions may override our new advances.
            for c in q.components:c.flags &= ~(0x200|4)
            p=[(c.x,c.y) for c in q.components]
            ends.extend(range(npoints,npoints+len(p)))
        else:
            p=q.coordinates
            ends.extend(npoints+v for v in q.endPtsOfContours)
        sizes.append(len(p))
        data.extend(p)
        npoints+=len(p)
        # x slope, x intercept, correction for the nib, thin/regular/bold
        # radial offsets. Width deltas represent one full side of the axis.
        k=.1
        shift=0.
        corr=0.
        thin=reg=bold=0.
        if name in blocks:
            k=.064
            shift=18
        elif name in pool:
            j,w,h,tip=pool[name]
            k=.064
            gain=stroke_room(pool[name])
            corr=tip*k*.45
            thin=-9.1*min(1,tip/60)
            reg=3.25*gain
            bold=15.7*gain
        elif name in byname and byname[name].isalnum():
            char=byname[name]
            k=.16 if char.isdigit() else .136
            if char in 'iloI1jt':k=.125
            if char in 'oO0':k=.162
            # Centre the widened strokes within the available bearings,
            # leaving enough room for bold combinations such as MWMW.
            span=q.xMax-q.xMin
            k=min(k,(556/span-1)/2)
            shift=25+(.5*aw-(q.xMin+q.xMax)*.5)*(1+k)-k*.5*aw
            corr=32*k
            thin=-10.
            reg=3.25
            bold=min(16.,max(10.,(aw-span-15)/2))
            if char in 'mMWw':bold=min(13.,bold)
        elif name in byname or name in ops:
            # Preserve the joins in long operators, including glyphs
            # whose left sidebearing extends several columns backwards.
            thin,reg,bold=-9.,1.5,12.
            if name in byname and q.xMax-q.xMin>450:bold=6.
            corr=2.7
        elif not q.isComposite():
            # Unchanged mathematical box extents for rules and blocks.
            # A restrained stroke range protects the denser CJK contours.
            if aw and q.xMin>0 and q.xMax<aw and len(p)>4:
                amount=min(1,88/len(p))
                thin,reg,bold=-5.*amount,0.,6.5*amount
        settings.append((k,shift,corr,thin,reg,bold))
        indices.append(len(p))

    coords=np.asarray(data,dtype=float)
    ns=normals(coords,np.array(ends))
    cuts=np.r_[0,np.cumsum(sizes)]
    ids={n:i for i,n in enumerate(order)}
    for name,(j,w,h,pen) in pool.items():
        if j not in 'ㅕㅂㅃㅎㅊ':continue
        i=ids[name]
        sl=slice(cuts[i],cuts[i+1])
        nm=ns[sl]
        en=np.r_[0,np.array(g[name].endPtsOfContours)+1]
        pos=coords[sl]
        rng=[slice(a,b) for a,b in zip(en,en[1:])]
        if j=='ㅕ':
            nm[:,1]*=np.clip((h-275)/300,.17,1)
        if j in 'ㅂㅃ':
            # Short rectangular counters have angled baselines. Scale from
            # the middle so both sides stay open at bold.
            for r in rng[1:]:
                y=pos[r,1]
                if np.ptp(y)<110:
                    nm[r,1]=np.clip((y.mean()-y)*.035,-1,1)
        if j=='ㅃ':
            # Give the two halves their own sidebearings.
            for r in rng:
                x=pos[r,0]
                right=x.mean()>w/2
                x[:]=x*.93+(.07*w if right else 0)
            nm[:,0]*=.88
        if j in 'ㅎㅊ':
            ordered=sorted(rng,key=lambda r:pos[r,1].mean())
            bars=ordered[-2:] if j=='ㅎ' else ordered[-1:]
            low=max(pos[r,1].max() for r in ordered[:-len(bars)])
            gap=min(pos[bars[0],1])-low
            if len(bars)>1:gap=min(gap,min(pos[bars[1],1])-max(pos[bars[0],1]))
            nm[:,1]*=np.clip((gap-4)/(32*stroke_room(pool[name])),.24,.9)

    k,shift,corr,thin,reg,bold=np.repeat(np.array(settings),indices,axis=0).T
    narrow=coords.copy()
    normal=coords.copy()
    wide=coords.copy()
    dx=(coords[:,0]*k+shift-ns[:,0]*corr)
    normal[:,0]+=dx
    wide[:,0]+=2*dx
    base=np.rint(normal+ns*reg[:,None]).astype(np.int32)
    masters=[np.rint(normal+ns*thin[:,None]),np.rint(normal+ns*bold[:,None]),
             np.rint(narrow+ns*reg[:,None]),np.rint(wide+ns*reg[:,None])]
    deltas=[a.astype(np.int32)-base for a in masters]
    # Limit overhang of wide handwritten capitals in all four corners
    # of the design space. Do not move the marks in operator ligatures.
    for n,ch in byname.items():
        if not ch.isalnum():continue
        i=ids[n]
        sl=slice(cuts[i],cuts[i+1])
        base_x=base[sl,0]
        for edge,aw in [(2,500),(3,600)]:
            trial=base_x+deltas[edge][sl,0]+deltas[1][sl,0]
            left,right=trial.min(),trial.max()
            if left>=17 and right<=aw-17:continue
            width=min(right-left,aw-34)
            newleft=np.clip(left,17,aw-17-width)
            target=(trial-left)*width/(right-left)+newleft
            deltas[edge][sl,0]+=np.rint(target-trial).astype(np.int32)
        mid=np.rint((deltas[2][sl,0]+deltas[3][sl,0])*.5).astype(np.int32)
        base_x+=mid
        for edge in (2,3):deltas[edge][sl,0]-=mid
    return order,widths,base,deltas,cuts
