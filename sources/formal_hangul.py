"""Jakeho Formal Hangul drawings from the handwritten bookshop paragraph."""

from functools import lru_cache

from fontTools.pens.ttGlyphPen import TTGlyphPen

from .daily import DOUBLE, MIXED, PAIRS, STACK, block
from .formal_upright import draw, path, put


# Top-down pen paths. Bent strokes keep their corners and slight slants.
# Keep the high entry in 문, the hooked ㅈ in 자, and the asymmetric loop in 옮.
STROKES = {
    'ㄱ': 'M0 4 Q45 1 96 7 L82 100',
    'ㄴ': 'M7 0 L3 98 Q51 97 100 87',
    'ㄷ': 'M0 4 L97 3 M13 5 L9 98 Q57 96 100 87',
    'ㄹ': 'M0 1 L94 7 L84 49 L13 48 L7 98 Q55 97 100 85',
    'ㅁ': 'M4 0 L2 96 M4 11 L98 7 L94 91 L2 96',
    'ㅂ': 'M6 0 L5 96 L95 90 M6 47 L96 41 M100 4 L95 100',
    'ㅅ': 'M58 0 Q40 55 0 100 M48 29 Q69 65 100 81',
    'ㅇ': (
        'M48 1 C22 1 3 27 1 54 C0 79 14 100 39 100 '
        'C67 100 99 78 100 48 C101 24 82 4 48 1 Z'
    ),
    'ㅈ': 'M0 2 L92 7 Q70 34 54 54 Q26 87 2 100 M54 55 Q76 78 100 88',
    'ㅊ': (
        'M38 0 L62 8 M0 28 L94 31 '
        'Q75 49 58 66 Q32 89 7 100 M57 65 Q76 81 100 90'
    ),
    'ㅋ': 'M0 3 Q46 0 96 7 L82 100 M5 48 L90 47',
    'ㅌ': 'M0 4 L96 3 M13 5 L9 98 Q59 96 100 88 M10 47 L87 43',
    'ㅍ': 'M0 7 L96 3 M27 6 L28 96 M69 5 L71 93 M1 99 L100 89',
    'ㅎ': (
        'M35 0 L64 7 M0 28 L100 26 '
        'M51 52 C30 52 16 66 17 79 C19 93 32 100 47 100 '
        'C65 100 85 88 84 74 C83 60 68 52 51 52 Z'
    ),
    'ㅏ': 'M6 0 L5 45 L12 100 M5 46 L100 42',
    'ㅐ': 'M5 1 L5 48 L10 96 M5 47 L97 43 M94 0 L100 100',
    'ㅑ': 'M6 0 L5 43 L12 100 M5 34 L100 30 M7 62 L97 57',
    'ㅒ': 'M5 1 L5 47 L10 96 M5 33 L96 29 M6 62 L97 57 M94 0 L100 100',
    'ㅓ': 'M0 48 L93 44 M94 0 L92 45 L100 100',
    'ㅔ': 'M-17 48 L20 45 M25 3 L28 97 M94 0 L100 100',
    'ㅕ': 'M0 35 L93 30 M4 64 L94 59 M94 0 L92 46 L100 100',
    'ㅖ': 'M-17 35 L20 31 M-14 63 L21 59 M25 3 L28 97 M94 0 L100 100',
    'ㅗ': 'M0 99 Q44 98 100 92 M53 0 L52 96',
    'ㅛ': 'M0 99 Q45 98 100 92 M38 2 L36 96 M67 0 L66 94',
    'ㅜ': 'M0 7 Q45 8 100 1 M56 6 L59 100',
    'ㅠ': 'M0 7 Q45 7 100 1 M39 6 L41 96 M68 4 L70 100',
    'ㅡ': 'M0 9 Q49 10 100 3',
    'ㅣ': 'M2 0 L3 44 L8 100',
}

DOUBLED = dict(zip(DOUBLE, ('ㄱㄱ', 'ㄷㄷ', 'ㅂㅂ', 'ㅅㅅ', 'ㅈㅈ')))
CLUSTERS = {**DOUBLED, **PAIRS}
BRANCH_EXTENSION = 34
SIDE_WIDTH = {'ㅏ': 190, 'ㅐ': 239, 'ㅑ': 192, 'ㅒ': 243, 'ㅓ': 192,
              'ㅔ': 254 + BRANCH_EXTENSION, 'ㅕ': 194, 'ㅖ': 258 + BRANCH_EXTENSION, 'ㅣ': 85}
TALL_FINALS = 'ㄹㄺㄻㄼㄽㄾㄿㅀㅊㅌㅎ'
FINAL_WIDTH = {'ㄹ': 418, 'ㅁ': 426, 'ㅇ': 370, 'ㅊ': 486, 'ㅎ': 394, 'ㄲ': 538, 'ㅆ': 548}


def cluster_parts(letter, width):
    left, right = CLUSTERS[letter]
    gap = 44 if width < 500 else 54
    half = (width - gap) // 2
    return (left, 0, half), (right, width - half, half)


def stroke_tip(letter, width, height, tip):
    # Thinner strokes protect enclosed spaces and close parallel bars.
    if letter in 'ㄹㅁㅂㅌ':
        return min(tip, round(height * .245), round(width * .30))
    if letter in 'ㅊㅎ':
        return min(tip, round(height * .183))
    if letter in 'ㅔㅖ':
        # The extra width belongs to the branches and leaves the nib size alone.
        return min(tip, round((width - BRANCH_EXTENSION) * .22))
    if letter in 'ㅍㅐㅒ':
        return min(tip, round(width * .205))
    return tip


def stroke(letter, width, height, tip):
    return draw(path(STROKES[letter]), width, height, tip, down=True, end_softness=.55)


@lru_cache(None)
def component(letter, width, height, tip):
    if letter in CLUSTERS:
        pen = TTGlyphPen(None)
        for c, x, span in cluster_parts(letter, width):
            put(pen, component(c, span, height, tip), x, 0)
        return pen.glyph()
    return stroke(letter, width, height, stroke_tip(letter, width, height, tip))


def layout(cp, advance):
    """Place parts on fixed guides for side, stacked, and compound vowels."""
    pieces = []

    def part(letter, x, y, width, height, tip=69):
        # Convert the ink box from distance below the top guide to font coordinates.
        pieces.append(((letter, width, height, tip), x, 790 - y - height))

    if cp < 0xac00:
        letter = chr(cp)
        if letter in MIXED:
            bar, side = MIXED[letter]
            width = SIDE_WIDTH[side]
            gap = 70
            bar_width = 652 - width - gap
            x = (advance - 652) // 2
            part(bar, x, 474, bar_width, 73 if bar == 'ㅡ' else 174)
            part(side, x + bar_width + gap, 55, width, 648)
        elif letter in STACK:
            part(letter, (advance - 642) // 2, 370, 642, 73 if letter == 'ㅡ' else 210)
        elif letter in SIDE_WIDTH:
            width = SIDE_WIDTH[letter]
            part(letter, (advance - width) // 2, 50, width, 664)
        else:
            width = 672 if letter in CLUSTERS else 504 if letter == 'ㅇ' else 544
            height = 539 if letter in 'ㅂㅅㅈㅊㅎ' else 502
            part(letter, (advance - width) // 2, (750 - height) // 2, width, height)
        return pieces

    lead, vowel, tail = block(cp)
    closed = bool(tail)
    tall_tail = closed and tail in TALL_FINALS
    tail_height = 348 if tall_tail else 303
    tail_bottom = 880
    side_height = tail_bottom - tail_height - 51 if closed else 777

    if vowel in STACK or vowel in MIXED:
        bar, side = MIXED.get(vowel, (vowel, None))
        bar_width = 694
        x = (advance - bar_width) // 2
        if side:
            side_width = SIDE_WIDTH[side] - (13 if closed else 0)
            gap = 56
            bar_width = max(416, 740 - side_width - gap)
            x = (advance - bar_width - gap - side_width) // 2
            part(side, x + bar_width + gap, 0, side_width, side_height)

        if bar == 'ㅡ':
            bar_height = 78
            bar_y = side_height - bar_height - (15 if closed else 35)
            head_bottom = bar_y - (44 if closed else 90)
        else:
            bar_height = (156 if tall_tail else 180) if closed else 249
            bar_y = side_height - bar_height - (0 if closed else 10)
            head_bottom = bar_y - (45 if closed else 52)

        head_height = min(head_bottom - (10 if closed else 21), 372 if closed else 444)
        head_width = 536 if lead in DOUBLE else 436 if lead == 'ㄹ' else 469
        head_width -= 44 if side else 0
        if lead in 'ㅇㅎ':
            head_width = min(408, round(head_height * (1.23 if side else 1.34)))
        head_width = min(head_width, bar_width - 18)
        part(lead, x + (bar_width - head_width) // 2, head_bottom - head_height, head_width,
             head_height)
        part(bar, x, bar_y, bar_width, bar_height, 66)
    else:
        side_width = SIDE_WIDTH[vowel] - (13 if closed and vowel != 'ㅣ' else 0)
        head_width = 484 if lead in DOUBLE else 414 if lead in 'ㅇㅁ' else 443
        head_height = 444 if closed else 511
        if lead in 'ㄴㄹㅂㅊㅎ':
            head_height += 25
        elif lead in 'ㅇㅁㅍ':
            head_height -= 27
        head_height = min(head_height, side_height - 28)
        gap = 68 if vowel in 'ㅏㅐㅑㅒㅣ' else 64
        x = (advance - head_width - gap - side_width) // 2
        rise = 29 if closed else 50
        head_y = max(11, (side_height - head_height) // 2 - rise)
        part(lead, x, head_y, head_width, head_height)
        part(vowel, x + head_width + gap, 0, side_width, side_height)

    if tail:
        width = 638 if tail in PAIRS else FINAL_WIDTH.get(tail, 456)
        x = (advance - width) // 2 + (0 if vowel in STACK else 16)
        part(tail, x, tail_bottom - tail_height, width, tail_height, 67)
    return pieces
