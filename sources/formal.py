"""Formal pen drawings, measured against the 04 sheet and its two free lines.

These are centre paths with y running down the page. The letter after a
slash indicates a differently drawn position in the block. The same path
is reused in every corresponding context, including the rare syllables.
"""
from functools import lru_cache
from fontTools.svgLib.path import parse_path
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.cu2quPen import Cu2QuPen
import pathops

from .daily import FIRST, DOUBLE, PAIRS, MIXED, STACK

# In 개, 간 and 걷 the top stroke descends and the downstroke bows
# towards the left. In 구 and 국 the pen changes direction more sharply.
LINE={
'ㄱ':'M1 0 Q40 10 93 16 Q100 17 96 25 Q82 62 84 100',
'ㄱ/top':'M0 0 Q48 8 94 10 Q102 10 97 19 Q89 54 86 100',
'ㄱ/end':'M0 3 Q31 1 93 5 Q100 6 98 15 Q96 57 100 99',
'ㄲ':'M0 0 Q19 6 46 10 Q42 47 33 99 M46 10 Q69 9 98 17 Q93 48 90 96',
'ㄴ':'M0 0 Q5 29 4 91 Q3 101 9 98 Q52 84 100 80',
'ㄴ/top':'M2 0 Q-2 55 3 90 Q4 102 14 98 Q56 90 100 91',
'ㄴ/end':'M17 0 Q4 32 2 86 Q1 99 15 98 Q58 90 100 94',
'ㄷ':'M0 7 Q27 6 90 1 M19 5 Q9 57 13 98 Q55 95 100 84',
'ㄸ':'M1 2 Q37 6 88 2 M9 4 Q8 49 10 96 Q17 102 44 95 M53 1 Q47 53 47 95 L100 81',
# 라 and 릴 have a rounded upper-right turn. The final in 얼 and
# 잘 is shorter, open on the left, with a longer rising last stroke.
'ㄹ':'M14 0 Q34 3 61 5 Q88 6 79 37 Q77 46 67 44 L13 40 Q5 54 2 95 Q52 99 100 88',
'ㄹ/end':'M12 3 Q36 1 67 4 Q81 5 74 45 Q44 41 14 46 Q4 68 3 95 Q47 100 100 89',
'ㄹ/top':'M9 0 Q38 4 80 7 Q91 8 87 23 L80 46 Q39 43 4 42 L3 96 Q44 98 100 86',
'ㅁ':'M10 0 Q13 50 4 100 M2 17 L97 20 L88 88 M5 97 Q50 86 88 83',
'ㅁ/top':'M5 1 Q6 44 1 98 M4 9 L99 17 Q87 56 86 92 M2 97 Q41 88 86 90',
'ㅁ/end':'M7 1 L2 98 M7 3 Q52 10 91 6 L100 96 M2 97 Q39 89 100 94',
'ㅂ':'M7 0 Q3 49 6 98 Q52 88 93 84 M2 49 Q51 53 99 49 M95 10 Q90 52 96 91',
'ㅃ':'M3 0 L2 93 Q20 88 41 86 M39 13 L40 94 M1 46 L40 43 M60 4 L59 93 L97 86 M95 9 L100 94 M59 44 L98 46',
# The high joint and long left stroke occur in 사, 시, 서, 쇼 and 손.
'ㅅ':'M32 0 Q10 42 3 99 M13 43 Q52 60 100 66',
'ㅅ/top':'M0 100 Q8 47 30 0 Q54 21 100 33',
'ㅅ/end':'M27 1 Q7 58 1 99 M27 1 Q57 38 100 53',
'ㅆ':'M19 0 Q5 43 0 90 M9 51 Q21 66 41 70 M65 7 Q44 55 40 100 M54 31 Q74 55 100 66',
'ㅆ/top':'M16 0 Q4 47 3 99 M9 45 Q26 63 49 62 M62 24 Q50 51 49 97 M56 49 L100 65',
# The free line 어 is egg-shaped. In 오 and 울 the axis and closure
# change. The lower counter is compact in 방, 빵 and 땅.
'ㅇ':'M32 1 C18 2 -1 50 4 73 Q10 105 46 98 C78 92 104 69 93 43 Q80 9 32 1 Z',
'ㅇ/tall':'M56 0 C29 1 5 35 2 66 C-1 99 37 113 74 89 C99 72 101 40 87 18 Q74 0 56 0 Z',
'ㅇ/top':'M48 1 C23 0 -4 41 6 75 C14 99 39 107 69 90 C104 70 106 43 87 24 Q68 5 48 1 Z',
'ㅇ/end':'M44 1 C22 7 1 31 6 67 C9 98 38 105 65 90 C98 72 104 46 88 28 Q66 1 44 1 Z',
'ㅈ':'M0 0 Q40 5 86 5 Q49 42 36 99 M58 39 Q75 57 100 68',
'ㅈ/i':'M4 0 Q23 0 57 5 Q52 38 22 98 M47 41 L99 77',
'ㅈ/top':'M0 1 Q28 5 68 7 Q53 52 29 100 M64 20 Q80 31 100 46',
'ㅉ':'M0 0 L42 7 Q25 41 9 97 M21 56 L38 72 M42 7 Q62 6 96 14 Q71 46 57 99 M74 54 L100 75',
'ㅊ':'M28 0 L44 9 M0 31 L80 34 Q53 65 28 100 M55 60 Q76 72 100 78',
'ㅊ/low':'M27 0 L45 7 M0 40 L83 42 L28 100 M57 69 Q75 78 100 81',
'ㅋ':'M0 1 Q43 9 95 12 Q78 53 84 99 M0 51 Q47 54 100 53',
'ㅌ':'M1 3 Q36 2 97 11 M16 4 L9 99 Q45 96 100 86 M10 51 Q31 53 73 49',
'ㅍ':'M1 9 Q37 8 96 1 M29 8 Q22 50 30 96 M66 6 L73 88 M12 99 Q65 97 100 85',
'ㅎ':'M12 0 Q32 3 86 7 M0 31 Q41 29 98 27 M38 51 C19 51 1 77 15 94 C29 106 60 99 78 83 Q92 68 38 51 Z',
'ㅎ/low':'M14 0 L74 4 M0 31 L100 29 M44 57 C21 57 4 77 19 92 C35 106 74 97 82 82 Q90 62 44 57 Z',
# Slight rightward finish of the long stem. The side strokes in 개, 말,
# 써 and 지 start at different heights, with short entries in ㅔ and ㅖ.
'ㅏ':'M9 0 Q2 49 19 100 M10 46 Q61 49 100 46',
'ㅐ':'M6 1 Q0 44 12 93 M7 44 Q54 50 88 45 M88 10 Q85 67 100 99',
'ㅑ':'M5 0 Q3 64 14 100 M7 34 L100 39 M8 67 L93 68',
'ㅒ':'M2 0 L10 98 M4 34 L89 40 M7 60 L92 66 M88 8 Q87 56 100 97',
'ㅓ':'M0 23 Q49 28 91 27 M88 0 Q87 53 100 100',
'ㅔ':'M0 32 Q29 39 44 37 M46 1 L53 86 M95 11 Q88 45 100 99',
'ㅕ':'M0 29 L93 25 M5 55 Q42 57 94 54 M89 1 Q90 65 100 100',
'ㅖ':'M1 28 Q30 31 46 28 M5 59 L50 58 M44 4 Q48 52 51 81 M93 1 L100 99',
'ㅗ':'M0 96 Q59 99 100 85 M53 1 Q52 40 60 93',
'ㅛ':'M0 94 Q44 99 100 90 M29 11 Q30 60 36 95 M59 1 Q60 55 54 95',
'ㅜ':'M0 2 Q49 9 100 7 M70 8 Q68 52 78 100',
'ㅠ':'M1 6 Q51 6 100 0 M43 6 L42 90 M67 4 Q63 55 73 100',
'ㅡ':'M0 32 Q42 48 100 18',
'ㅣ':'M42 0 Q38 52 60 100',
}


@lru_cache(None)
def pen_path(key):
    p=pathops.Path()
    parse_path(LINE[key],p.getPen())
    return p


def outline(key,w,h,tip):
    """Slightly oblique oval nib. Fit the centreline before adding ink so
    a short final does not become a horizontally stretched brushstroke."""
    path=pen_path(key)
    x0,y0,x1,y1=path.bounds
    contrast=.91
    shear=.075
    sx=(w-tip)/(x1-x0)
    sy=-(h-tip*contrast)/(y1-y0)
    p=path.transform(scaleX=sx,scaleY=sy/contrast,skewX=-sy*shear/contrast)
    p.stroke(tip,pathops.LineCap.ROUND_CAP,pathops.LineJoin.ROUND_JOIN,4.0)
    p.convertConicsToQuads(.35)
    p=p.transform(scaleX=1,scaleY=contrast,skewX=shear)
    p.simplify(clockwise=True)
    target=TTGlyphPen(None)
    p.draw(Cu2QuPen(target,max_err=.55))
    g=target.glyph()
    g.recalcBounds(None)
    ax=w/(g.xMax-g.xMin)
    ay=h/(g.yMax-g.yMin)
    g.coordinates=GlyphCoordinates([(round((x-g.xMin)*ax),round((y-g.yMin)*ay)) for x,y in g.coordinates])
    g.recalcBounds(None)
    return g

# Vertical blocks. The leading consonant typically starts above the
# vowel, whose shorter stem ends slightly below the consonant. Tuples
# give the ink height, the starting offset of the vowel and the amount
# to shorten the stem for each open block. Closed blocks use the same
# relative step with a smaller headroom.
SIDE={
 'ㄱ':(560,10,14), 'ㄲ':(483,47,12), 'ㄴ':(648,69,19), 'ㄷ':(512,21,10),
 'ㄸ':(496,15,0), 'ㄹ':(628,84,0), 'ㅁ':(655,109,12), 'ㅂ':(607,66,8),
 'ㅃ':(615,65,9), 'ㅅ':(732,122,98), 'ㅆ':(655,105,60), 'ㅇ':(585,71,8),
 'ㅈ':(651,93,0), 'ㅉ':(526,34,0), 'ㅊ':(648,102,12), 'ㅋ':(608,85,5),
 'ㅌ':(551,66,4), 'ㅍ':(549,56,7), 'ㅎ':(665,100,0)
}
FINAL_WIDTH={'ㄱ':372,'ㄲ':491,'ㄴ':389,'ㄷ':391,'ㄹ':413,'ㅁ':342,'ㅂ':359,
             'ㅅ':409,'ㅆ':507,'ㅇ':320,'ㅈ':410,'ㅊ':415,'ㅋ':395,'ㅌ':401,'ㅍ':448,'ㅎ':355}


def part(c,x,y,w,h,tip=66,role=''):
    key=c+'/'+role if c+'/'+role in LINE else c
    if c=='ㅊ' and h<455:key='ㅊ/low'
    if c=='ㅎ' and h<485:key='ㅎ/low'
    if c=='ㅃ':tip=min(tip,round(w*.13),58)
    if c in 'ㅆㅉㄸ' and w<460:tip=min(tip,55)
    if c=='ㄹ' and h<360:tip=min(tip,round(h*.192),58)
    if c=='ㅎ':tip=min(tip,round(h*.163))
    if c=='ㅊ':tip=min(tip,round(h*.19))
    if c=='ㅌ' and h<315:tip=min(tip,54)
    if c=='ㅍ' and w<370:tip=min(tip,53)
    if c in 'ㅔㅖㅒ' and w<312:tip=min(tip,54)
    if c=='ㅖ' and h<390:tip=min(tip,54)
    return key,round(x),round(y),round(w),round(h),tip


def layout(l,v,t):
    stacked=v in STACK
    mixed=v in MIXED
    strong=l in DOUBLE
    parts=[]
    top=71 if t else 111
    base=882 if t else 830
    if t:
        # Short compact finals below the upper right, as in 간, 잘, 방.
        # Paired finals have a shared base and extra room for short strokes.
        tall=t in 'ㄹㄺㄻㄼㄽㄾㄿㅀㅎㅌ'
        fh=313 if tall else 279
        if t in PAIRS:
            left,right=PAIRS[t]
            mid=524 if stacked else 552
            parts.append(part(left,mid-322,base-fh,296,fh,55,'end'))
            parts.append(part(right,mid+21,base-fh+9,290,fh-9,55,'end'))
        else:
            mid=558 if stacked else (592 if mixed else 603)
            if t in 'ㄴㄹ':mid+=4
            if l in 'ㅅㅆㅈㄹ' and not stacked and not mixed:mid-=34
            if stacked and t=='ㄹ':mid+=8
            if t in 'ㅇㅁ':mid+=7
            if v=='ㅣ':mid-=20
            if t=='ㄴ' and stacked and v in 'ㅜㅠ':mid+=18
            w=FINAL_WIDTH[t]
            parts.append(part(t,mid-w/2,base-fh,w,fh,61,'end'))
        end=base-fh-43
    else:
        end=base

    if stacked or mixed:
        bar,right=MIXED[v] if mixed else (v,None)
        if mixed:
            mid={'ㅏ':333,'ㅐ':321,'ㅓ':317,'ㅔ':303,'ㅣ':389}[right]
            bw=2*(mid-102)
            x=mid+bw/2+42
            rw=898-x
            if right=='ㅣ':x,rw=782,110
            rise=117 if t else 181
            if bar=='ㅜ':rise-=35
            if right=='ㅣ' and t:rise+=30
            parts.append(part(right,x,top+rise,rw,end-top-rise-13,62))
        else:
            mid=500
            bw=584 if t else 610
            if l in 'ㅇㅎㅁ' and t:bw-=35
            if strong:bw+=37
            if v in 'ㅜㅠ':bw-=48
            if v=='ㅜ' and l=='ㅆ':bw+=48
            if v=='ㅡ':bw+=34
        if bar=='ㅡ':
            bh=78
            by=end-bh-(15 if t else 42)
            if l=='ㄴ' and t:by-=20
        else:
            bh=(176 if tall else 213) if t else (329 if bar in 'ㅜㅠ' else 261)
            if t and l in 'ㄹㅌㅎㅊ':bh-=36
            if t and bar=='ㅜ' and l in 'ㄱㅆㅂㅍ':bh-=26
            by=end-bh
        # A longer descending left stem beside ㅗ and ㅛ, as in 소 and 쇼.
        hook=bar in 'ㅗㅛ' and l=='ㅅ' and not t and not mixed
        if hook:
            bw-=130
            parts.append(part(bar,mid-bw/2+81,by-115,bw,bh+115,65))
        else:
            parts.append(part(bar,mid-bw/2,by,bw,bh,61 if t else 65))
        room=by-top-(33 if t else 35)
        if bar=='ㅡ':room-=5
        if bar in 'ㅗㅛ' and l not in 'ㅅㅉ':room+=9
        if bar=='ㅜ' and l=='ㄱ':room+=10
        if hook:room+=211
        h=room if hook else min(room,495 if l=='ㄹ' else 475 if not t else 357)
        y=top+(room-h)*.55
        if mixed:
            w=bw-(14 if strong else 51)
        else:
            w=525 if strong else (402 if t else 442)
            if l in 'ㄴㄹㄷㅂㅁ':w-=47
            if l=='ㅅ' and not t:w+=46
            if l=='ㄱ' and v=='ㅜ':w-=31
        if l=='ㅇ':w=min(w,round(h*1.12),465)
        if l=='ㅇ' and bar=='ㅜ' and t:w=round(h*.89)
        if l=='ㅎ':w=min(w,round(h*1.25),377)
        cx=mid-(32 if t else 22)
        if l in 'ㅅㅈ' or strong:cx+=15
        if hook:cx-=38
        variant='tall' if l=='ㅇ' and bar=='ㅜ' and t else 'top'
        parts.append(part(l,cx-w/2,y,w,h,59 if h<300 else 65,variant))
    else:
        # Leave stems a little closer than in 06. The vowel in a short
        # block is smaller and the whole top group sits to the left.
        if v=='ㅣ':
            x,rw=721,102
            if t:x-=26
            x0=153 if not t else 127
            gap=95 if not strong else 68
        else:
            x0=(89 if not t else 94)-(14 if strong else 0)
            rw=334 if v in 'ㅔㅖ' else 302 if v in 'ㅐㅒ' else 283
            if strong:rw-=22
            if v in 'ㅓㅕ':rw+=28
            right=889 if not t else 815
            if v in 'ㅓㅕ':right-=15
            if strong:right+=16
            x=right-rw
            gap=29 if v in 'ㅓㅕㅔㅖ' else 53
        w=x-gap-x0
        if l in 'ㅅㅁㅇㅎ' and not strong:
            x0+=22
            w-=22
        if l in 'ㅁㅂㅎ' or (l=='ㅇ' and v in 'ㅏㅑㅣ'):
            x0+=30
            w-=49
        if l in 'ㅅㅆ' and v=='ㅓ':
            # Their right arm falls well below the entry of the vowel.
            w+=33
            x-=24
            rw+=24
        if v=='ㅣ' and l in 'ㅈㅅ':
            x-=27
            x0+=9
            w+=26
        height,step,raise_end=SIDE[l]
        if v in 'ㅐㅒㅔㅖ' and not t:
            step=max(step-23,0)
            height-=21
        if v in 'ㅓㅕ' and l=='ㅇ':step=20
        if v in 'ㅑㅒ':step=1
        if v=='ㅣ' and l=='ㅈ':step+=32
        if t:
            step=round(step*.63)
            vh=end-top-step-(55 if l in 'ㅅㅆㅈ' else 3)
            if v=='ㅣ' and l in 'ㄹㅍ':
                vh-=76
                step+=31
            h=min(end-top,round(height*.754))
            y=top+max(0,(end-top-h)*.35)
            vy=top+step
        else:
            # A high shoulder on 사 and a lower crossbar on 마.
            h=height
            y=top+32 if l in 'ㄱㄲㄷㄸㅉㅌㅍ' else top
            vy=top+step
            vh=end-vy-raise_end
            if v=='ㅣ':
                vy+=35
                vh-=105 if l in 'ㅅㅈㄹ' else 71
            if v in 'ㅐㅒㅔㅖ' and l in 'ㄱㄲㄷㄸㅉㅌㅍ':
                y+=32
                vy+=43
                vh-=82
        parts.append(part(v,x,vy,rw,vh,64))
        parts.append(part(l,x0,y,w,h,65 if t else 67,'i' if v=='ㅣ' else ''))
    return parts


def jamo(c):
    if c in PAIRS:
        return [part(a,137+i*391,230,336,464,59) for i,a in enumerate(PAIRS[c])]
    if c in MIXED:
        bar,r=MIXED[c]
        mid=317 if r!='ㅣ' else 369
        w=2*(mid-92)
        return [part(bar,92,606 if bar=='ㅡ' else 378,w,81 if bar=='ㅡ' else 346,64),
                part(r,765 if r=='ㅣ' else 589,162,107 if r=='ㅣ' else 313,650,65)]
    if c in FIRST:
        w=675 if c in DOUBLE else 541
        h=604 if c in 'ㅊㅎㅅㅈㅂ' else 513
        if c=='ㅇ':w=504
    elif c in STACK:
        w,h=697,(84 if c=='ㅡ' else 459)
    else:
        w,h=(108 if c=='ㅣ' else 451),701
    return [part(c,500-w/2,469-h/2,w,h)]
