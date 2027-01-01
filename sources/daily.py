"""Daily Hangul drawings and both sets of digits.

The pen has round ends. All paths are top-down in a 100 x 100 area. Stroke
after placing each path, so the pen does not stretch with a long stem or a
compressed final. Use the same master for repeated parts of different words.
"""
from functools import lru_cache
from fontTools.svgLib.path import parse_path
import pathops
from .latin import inked

FIRST='ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ'
VOWEL='ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ'
LAST=' ㄱㄲㄳㄴㄵㄶㄷㄹㄺㄻㄼㄽㄾㄿㅀㅁㅂㅄㅅㅆㅇㅈㅊㅋㅌㅍㅎ'
PAIRS=dict(zip('ㄳㄵㄶㄺㄻㄼㄽㄾㄿㅀㅄ',('ㄱㅅ','ㄴㅈ','ㄴㅎ','ㄹㄱ','ㄹㅁ','ㄹㅂ','ㄹㅅ','ㄹㅌ','ㄹㅍ','ㄹㅎ','ㅂㅅ')))
MIXED=dict(zip('ㅘㅙㅚㅝㅞㅟㅢ',('ㅗㅏ','ㅗㅐ','ㅗㅣ','ㅜㅓ','ㅜㅔ','ㅜㅣ','ㅡㅣ')))
STACK='ㅗㅛㅜㅠㅡ'
DOUBLE='ㄲㄸㅃㅆㅉ'

# Daily Hangul and the shorter forms used in dense syllables.
P={
    'ㄱ': 'M1 1 Q48 7 86 12 Q99 14 91 29 Q74 60 67 99',
    'ㄲ': 'M1 2 L43 13 Q51 17 43 38 L24 99 M43 13 Q102 11 92 42 L77 95',
    'ㄴ': 'M13 0 Q3 45 4 99 Q39 96 99 76',
    'ㄷ': 'M1 4 Q33 4 87 2 M10 5 Q6 53 11 99 Q54 94 100 82',
    'ㄸ': 'M0 5 Q43 7 97 3 M5 5 L4 96 L48 87 M54 6 L52 89 L100 81',
    'ㄹ': 'M2 0 Q27 3 51 9 Q65 13 56 30 L21 93 Q18 102 28 98 L99 62',
    'ㅁ': 'M4 5 L91 2 Q99 2 98 13 L95 86 L7 99 Q4 52 6 6 Z',
    'ㅂ': 'M5 1 Q3 59 5 99 L95 87 M4 48 L95 43 M98 3 L96 90',
    'ㅃ': 'M3 1 L2 96 L40 90 M41 1 L40 92 M1 51 L41 47 M58 1 L58 96 L96 88 M99 3 L96 91 M58 48 L97 44',
    'ㅅ': 'M37 1 Q13 39 1 99 M33 13 Q56 48 99 62',
    'ㅆ': 'M17 0 L0 98 M10 41 L45 65 M62 3 L41 97 M56 39 Q74 61 100 68',
    'ㅇ': 'M56 1 C29 -2 3 39 3 65 C3 91 25 104 53 96 C76 90 101 68 98 40 Q95 10 56 1 Z',
    'ㅈ': 'M0 2 Q39 6 81 6 Q45 48 23 99 M56 39 Q74 55 100 61',
    'ㅉ': 'M0 1 L42 5 L5 99 M24 51 L37 69 M42 5 L90 7 L52 98 M72 52 Q87 70 100 75',
    'ㅊ': 'M35 0 L57 10 M1 31 L84 33 L15 99 M54 62 Q75 77 99 85',
    'ㅋ': 'M3 1 L95 9 L84 99 M0 52 Q37 49 90 50',
    'ㅌ': 'M1 5 L90 1 M9 5 Q4 53 7 99 L100 86 M7 48 L82 44',
    'ㅍ': 'M0 6 L97 1 M25 8 Q24 56 28 94 M71 4 Q66 52 68 91 M5 98 L100 85',
    'ㅎ': 'M34 1 L61 7 M1 30 Q49 30 99 27 M54 52 C12 49 -1 93 37 98 C82 104 111 54 54 52 Z',
    'ㅏ': 'M9 0 Q5 53 11 100 M9 44 L100 47',
    'ㅐ': 'M3 0 Q1 50 7 100 M4 48 L96 43 M97 4 Q94 55 100 100',
    'ㅑ': 'M5 0 Q3 50 8 100 M5 33 L98 36 M6 65 L100 62',
    'ㅒ': 'M3 0 Q0 45 6 100 M3 33 L93 35 M4 63 L95 60 M95 4 L99 100',
    'ㅓ': 'M1 46 Q39 46 92 43 M92 0 Q90 49 99 100',
    'ㅔ': 'M0 46 L44 45 M44 3 L47 90 M96 0 Q95 55 100 100',
    'ㅕ': 'M1 33 L93 35 M5 64 L95 61 M95 0 Q91 48 99 100',
    'ㅖ': 'M1 32 L42 35 M1 64 L44 61 M42 4 L46 91 M95 0 L100 100',
    'ㅗ': 'M0 99 Q51 96 100 92 M51 1 L48 96',
    'ㅛ': 'M0 99 L100 93 M39 0 L37 96 M67 4 L65 95',
    'ㅜ': 'M0 6 Q56 6 100 0 M68 5 Q66 56 74 100',
    'ㅠ': 'M0 6 L100 1 M46 4 L43 89 M77 3 L82 100',
    'ㅡ': 'M0 65 Q56 72 100 37',
    'ㅣ': 'M42 0 Q33 46 60 100',
}
LOW_H='M33 0 L61 5 M1 30 L100 28 M53 56 C8 54 1 99 45 99 C91 98 100 58 53 56 Z'
LOW_CH='M31 0 L58 6 M1 39 L83 41 L15 99 M54 67 Q75 82 99 88'

# Numbers keep the stem placement of the handwritten digits and a short entry
# stroke on 1 to distinguish it from the vertical bar and lowercase L.
NUM={
'0':('M42 1 C13 1 0 30 4 64 C8 102 41 109 74 89 C117 62 97 6 42 1 Z',
     'M39 1 C13 5 5 39 8 68 C12 105 50 107 81 85 C114 58 95 4 39 1 Z'),
'1':('M14 17 L54 2 Q52 51 60 99',
     'M14 18 Q41 16 58 1 L61 99'),
'2':('M3 11 C29 -4 89 -2 91 20 Q94 36 9 98 Q54 96 99 92',
     'M4 7 C48 -5 103 5 86 29 Q73 47 7 97 L98 97'),
'3':('M6 7 C59 -8 109 23 32 47 C113 42 108 91 21 99',
     'M10 6 C63 -6 112 24 23 46 C104 37 119 84 23 99'),
'4':('M31 1 L2 74 L98 70 M65 12 L69 100',
     'M66 1 L1 69 L99 67 M66 1 L68 99'),
'5':('M97 5 L14 2 L11 50 C91 17 134 70 25 98',
     'M96 4 L11 3 L10 50 C73 17 111 51 88 78 Q62 106 17 95'),
'6':('M52 1 Q10 37 6 65 C2 110 89 107 95 73 C99 48 52 37 6 66',
     'M51 1 C12 36 3 58 8 77 C13 105 84 107 94 76 C101 49 49 38 8 61'),
'7':('M9 25 L4 1 L96 10 Q55 56 56 99',
     'M8 28 L4 2 L97 6 L53 99'),
'8':('M47 46 C-25 27 15 -5 58 2 Q132 18 47 46 C-17 66 1 104 56 97 C114 89 108 59 47 46 Z',
     'M50 47 C-11 29 5 2 49 2 C96 2 119 28 50 47 C-12 67 -2 98 50 98 C104 98 109 66 50 47 Z'),
'9':('M88 36 C101 11 64 -8 29 7 C-9 22 -5 62 49 57 Q75 54 88 36 Q83 70 96 99',
     'M87 36 C93 8 60 -6 29 7 C-5 20 -7 61 47 56 Q74 54 87 36 L92 99')
}

@lru_cache(None)
def centre(c,formal,short):
    raw=NUM[c][int(formal)] if c in NUM else (short or P[c])
    p=pathops.Path()
    parse_path(raw,p.getPen())
    return p

def make(c,formal,w,h,tip):
    """Fit a single pen path, stroke and translate its ink box to the origin."""
    short=None
    if c=='ㅎ' and h<430:short=LOW_H
    if c=='ㅊ' and h<435:short=LOW_CH
    p=centre(c,formal,short)
    x0,y0,x1,y1=p.bounds
    sx=(w-tip)/(x1-x0)
    sy=-(h-tip)/(y1-y0)
    g=inked(p.transform(scaleX=sx,scaleY=sy),tip)
    g.coordinates.translate((-g.xMin,-g.yMin))
    g.recalcBounds(None)
    return g


def block(cp):
    lead,rem=divmod(cp-0xac00,588)
    vowel,tail=divmod(rem,28)
    return FIRST[lead],VOWEL[vowel],LAST[tail].strip()


class Hand:
    """Place the parts in a two-column cell on shared top and bottom guides."""
    tip=61

    def layout(self,l,v,t):
        stacked=v in STACK
        mixed=v in MIXED
        strong=l in DOUBLE
        tall=t in 'ㄹㄺㄻㄼㄽㄾㄿㅀㅎㅌ' if t else False
        top=(67 if t else 104)
        base=887 if t else 836
        parts=[]
        def put(c,cx,y,w,h,tip=None):
            tip=tip or self.tip
            if c=='ㅃ' and w<485:tip=min(tip,51)
            if c in 'ㅆㅉㄸ' and w<455:tip=min(tip,55)
            if c=='ㅎ' and h<350:tip=min(tip,51 if h<296 else 54)
            if c=='ㅎ' and h<410:tip=min(tip,round(h*.158))
            if c=='ㅊ' and h<322:tip=min(tip,50)
            if c in 'ㅒㅖ' and w<335:tip=min(tip,53)
            if c=='ㅡ':h=tip+17
            if c=='ㅣ':w=tip+25
            parts.append((c,int(cx-w/2),int(y),int(w),int(h),int(tip)))

        if t:
            # Use fewer height classes so the middle row stays level.
            bottom={'ㄱ':449,'ㄲ':527,'ㄴ':463,'ㄷ':457,'ㄹ':455,'ㅁ':412,
                    'ㅂ':441,'ㅅ':438,'ㅆ':539,'ㅇ':368,'ㅈ':439,'ㅊ':438,
                    'ㅋ':429,'ㅌ':448,'ㅍ':480,'ㅎ':383}
            fh=323 if tall else 278
            centre=553 if stacked else 586
            if t in PAIRS:
                space=48
                left,right=PAIRS[t]
                mid=516 if stacked else 538
                w=301
                put(left,mid-(w+space)/2,base-fh,w,fh,54)
                put(right,mid+(w+space)/2,base-fh+6,w,fh-6,54)
            else:
                fw=402 if t=="ㄹ" else bottom[t]
                put(t,centre,base-fh,fw,fh,56 if tall else self.tip-3)
            end=base-fh-52
        else:
            end=base

        if stacked or mixed:
            bar,right=MIXED[v] if mixed else (v,None)
            if mixed:
                mid={'ㅏ':319,'ㅐ':316,'ㅓ':315,'ㅔ':294,'ㅣ':376}[right]
                bw=2*(mid-94)
                rw={'ㅏ':290,'ㅓ':293,'ㅐ':297,'ㅔ':340,'ㅣ':85}[right]
                rx=905-rw/2 if right!='ㅣ' else 787
                put(right,rx,top,rw,end-top,self.tip-2)
            else:
                mid=500
                bw=700
            if bar=='ㅡ':
                bh=self.tip+17
                by=end-bh-(15 if t else 43)
            else:
                bh=(175 if tall else 196) if t else (307 if bar in 'ㅜㅠ' else 280)
                if l in 'ㅎㄹㅌㅊ' and t:bh-=26
                by=end-bh-(0 if t else 8)
            put(bar,mid,by,bw,bh,self.tip-3 if t else self.tip)
            spare=by-top-(45 if t else 50)
            h=min(spare,486 if l=='ㄹ' else 435 if not t else 356)
            y=top+(spare-h)*.54
            if mixed:
                w=bw-(14 if strong else 66)
            else:
                w=558 if strong else 476
                if l=='ㄹ':w=415
            if l in 'ㅇㅎ':w=min(w,round(h*1.31),404)
            if l=='ㅁ':w-=31
            if l=='ㅅ':w-=14
            # A slight left bias offsets the user's rightward downstroke on ㅜ.
            put(l,mid-13,y,w,h,(56 if h<300 else self.tip-1))

        else:
            if v=='ㅣ':
                rx=776
                rw=80
                lx=145
                split=612 if strong else 582
            else:
                rw=350 if v in 'ㅔㅖ' else 308 if v in 'ㅐㅒ' else 293
                if strong:rw-=19
                right=893 if v not in 'ㅓㅕ' else 875
                rx=right-rw/2
                lx=94 if not strong else 77
                split=right-rw-58
            put(v,rx,top,rw,end-top,self.tip-1)
            w=int(split-lx)
            if l in 'ㅇㅁ':w-=16
            if l in 'ㅅㅎ':w-=32
            if l in 'ㄹㄴㄷ':w-=11
            if l=='ㄹ':w-=29
            height={'ㄱ':456,'ㄲ':468,'ㄴ':538,'ㄷ':464,'ㄸ':459,'ㄹ':518,
                    'ㅁ':449,'ㅂ':516,'ㅃ':479,'ㅅ':506,'ㅆ':486,'ㅇ':432,
                    'ㅈ':500,'ㅉ':460,'ㅊ':556,'ㅋ':461,'ㅌ':486,'ㅍ':427,'ㅎ':539}[l]
            if t:height=min(end-top-27,round(height*.82))
            cy=(top+end)//2-(9 if t else 18)
            if l in 'ㅊㅎ':cy-=3
            put(l,(lx+split)/2,cy-height//2,w,height,self.tip-1 if t else self.tip)
        return parts

    def jamo(self,c):
        # Modern compatibility jamo, normalized to the text size.
        if c in PAIRS:
            return [(a,129+i*399,248,341,448,56) for i,a in enumerate(PAIRS[c])]
        if c in MIXED:
            bar,r=MIXED[c]
            mid=319 if r!='ㅣ' else 374
            w=2*(mid-92)
            rw=84 if r=='ㅣ' else 320
            return [(bar,92,615 if bar=='ㅡ' else 382,w,76 if bar=='ㅡ' else 340,61),
                    (r,776 if r=='ㅣ' else 589,108,rw,710,61)]
        if c in FIRST:
            w=693 if c in DOUBLE else 555
            h=568 if c in 'ㅊㅎㅅㅈㅂ' else 496
            if c=='ㅇ':w=511
        elif c in STACK:
            w,h=709,(77 if c=='ㅡ' else 460)
        else:
            w,h=(80 if c=='ㅣ' else 490),706
        return [(c,500-w//2,466-h//2,w,h,self.tip)]
