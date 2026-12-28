"""Upright Formal letters, numbers and symbols in font units, y up."""
import string
from functools import lru_cache

import pathops
from fontTools.pens.ttGlyphPen import TTGlyphPen

from .formal_upright import draw, path, put


# The left and right sides of the hand-drawn O turn at different
# heights. Keep that motion on the cap and baseline guides, as in ㅇ.
CAP_O = ('M225 737 C383 737 490 594 490 400 C490 193 390 36 231 36 '
         'C85 36 0 165 0 378 C0 594 87 737 225 737 Z')
CAPS = {
    'A': 'M0 45 Q98 415 241 728 L468 45 M89 298 Q221 301 377 311',
    'B': ('M0 45 V728 H112 C310 728 405 656 405 564 '
          'C405 455 281 396 107 396 H4 M107 396 '
          'C292 396 439 362 439 232 C439 114 288 45 122 45 H0'),
    'C': ('M464 671 Q387 737 274 737 C100 737 0 553 0 354 '
          'C0 147 87 36 253 36 Q368 36 468 106'),
    'D': ('M0 728 Q-3 406 10 45 C284 49 455 229 455 402 '
          'C455 603 287 728 0 728 Z'),
    'E': 'M386 728 H2 Q-5 342 8 45 Q214 45 397 57 M7 413 Q154 413 333 421',
    'F': 'M9 45 Q0 357 0 728 H380 M7 407 Q167 407 324 418',
    'G': ('M475 668 Q386 737 268 737 C98 737 0 574 0 363 '
          'C0 155 92 36 252 36 Q384 36 471 99 L465 358 M266 353 L492 365'),
    'H': 'M0 728 Q-3 364 5 45 M445 728 V45 M5 390 Q218 393 439 404',
    'I': 'M0 728 H240 M118 724 Q117 383 123 50 M0 45 H240',
    'J': 'M24 716 Q174 720 348 728 M273 720 Q291 403 284 232 '
         'C279 89 226 36 133 36 Q47 36 0 141',
    'K': 'M0 45 V728 M419 728 L20 364 M94 415 Q240 211 427 45',
    'L': 'M0 728 Q-3 362 7 68 Q8 45 31 45 Q202 45 366 57',
    'M': 'M0 45 L6 728 L282 265 Q436 465 551 728 L560 45',
    'N': 'M2 45 L0 728 L455 45 Q470 355 460 728',
    'O': CAP_O,
    'P': 'M0 45 V728 H114 C302 728 412 651 412 532 C412 411 284 336 87 336 H3',
    'Q': CAP_O + ' M275 237 Q383 67 512 -13',
    'R': ('M0 45 V728 H120 C310 728 407 658 407 551 C407 423 260 355 98 355 H2 '
          'M151 352 Q275 165 430 45'),
    'S': ('M399 675 Q327 737 232 737 C101 737 8 643 8 561 '
          'C8 386 415 403 415 214 C415 111 273 36 158 36 Q69 36 0 93'),
    'T': 'M0 723 Q212 722 424 728 M210 722 Q207 389 217 45',
    'U': ('M2 728 Q-2 496 3 259 C8 101 77 36 211 36 '
          'C363 36 449 113 452 244 Q456 476 450 728'),
    'V': 'M0 728 Q90 304 216 45 L446 728',
    'W': 'M0 728 Q45 280 133 45 L291 512 H302 Q380 226 467 45 Q558 297 604 728',
    'X': 'M0 728 Q207 384 421 45 M413 728 L4 45',
    'Y': 'M0 728 Q85 540 221 401 L444 728 M221 401 Q221 202 227 45',
    'Z': 'M0 728 H406 L5 45 L406 53 M111 393 L295 385',
}

# Keep the single-storey a and g. Reuse the gentle rise of the pen in
# the shoulders of n, h and m, and let a and u finish with a short exit.
BOWL = ('M188 531 C296 531 374 429 374 274 C374 126 300 36 171 36 '
        'C55 36 0 126 0 258 C0 413 80 531 188 531 Z')
ARCH = 'M8 255 C29 414 114 531 219 531 C313 531 363 455 366 337 Q368 160 376 45'
LOWER = {
    'a': ('M369 254 C352 420 297 531 188 531 C88 531 0 394 0 229 '
          'C0 103 55 36 158 36 Q267 36 367 141 M365 479 Q357 95 421 56'),
    'b': ('M0 778 Q-5 392 5 63 Q71 36 148 36 C286 36 374 147 374 303 '
          'C374 474 235 574 4 506'),
    'c': ('M345 463 Q294 531 203 531 C92 531 0 408 0 264 '
          'C0 114 67 36 190 36 Q276 36 349 85'),
    'd': ('M367 778 Q366 376 374 75 Q287 36 183 36 C58 36 0 121 0 247 '
          'C0 409 97 531 224 531 Q295 531 353 498'),
    'e': ('M3 294 C201 276 378 294 378 401 C378 483 304 531 204 531 '
          'C80 531 0 419 0 264 C0 117 70 36 194 36 Q283 36 373 92'),
    'f': 'M114 45 Q107 377 106 607 Q105 778 228 778 Q282 778 310 726 M0 490 H287',
    'g': ('M351 485 Q296 531 213 531 C83 531 0 419 0 281 C0 141 74 62 185 62 '
          'Q284 62 356 118 M365 522 Q377 222 374 47 C371 -94 314 -172 192 -172 '
          'Q89 -172 26 -81'),
    'h': 'M0 778 Q-4 401 5 45 ' + ARCH,
    'i': 'M0 522 H86 Q87 280 92 45 H186',
    'j': 'M35 522 H181 Q188 234 187 -30 Q185 -172 73 -172 Q34 -172 0 -151',
    'k': 'M0 778 V45 M337 522 L14 258 M91 308 Q199 144 353 45',
    'l': 'M0 774 L92 778 Q88 459 95 172 Q98 45 177 45 Q200 45 220 53',
    'm': ('M0 522 Q-1 267 5 45 M8 253 C28 424 91 531 180 531 Q278 531 280 365 '
          'L286 45 M288 253 C311 422 381 531 461 531 Q556 531 560 355 L570 45'),
    'n': 'M0 522 Q-1 278 5 45 ' + ARCH,
    'o': ('M166 531 C301 531 382 428 382 296 C382 163 284 36 164 36 '
          'C53 36 0 145 0 277 C0 431 65 531 166 531 Z'),
    'p': ('M0 522 L5 -172 M4 491 C209 587 374 501 374 306 '
          'C374 157 227 43 8 36'),
    'q': BOWL + ' M369 522 Q367 172 384 -172',
    'r': 'M0 522 Q0 249 7 45 M6 217 C45 437 136 531 215 531 Q249 531 271 515',
    's': ('M292 479 Q241 531 162 531 C82 531 8 473 8 407 '
          'C8 284 309 319 309 174 C309 94 222 36 121 36 Q53 36 0 73'),
    't': 'M100 704 Q98 381 109 167 Q118 36 205 36 Q247 36 293 68 M0 495 L279 505',
    'u': ('M0 522 Q-3 395 3 247 C7 94 58 36 157 36 C238 36 317 121 345 224 '
          'M356 522 Q348 118 389 45'),
    'v': 'M0 522 Q82 269 174 45 L364 522',
    'w': ('M0 522 Q42 45 113 45 Q195 45 259 381 '
          'Q320 45 406 45 Q487 45 520 522'),
    'x': 'M0 522 Q157 292 346 45 M341 522 L4 45',
    'y': 'M0 522 Q82 306 189 119 M373 522 L132 -55 Q86 -172 0 -172',
    'z': 'M0 522 Q135 520 335 514 L4 45 Q179 45 335 52',
}

# Based on the Formal samples in daily.NUM. Turn the 2 into a low,
# nearly level exit, keep the short entry on 7 and cross the waist of 8.
NUMBERS = {
    '0': ('M162 731 C291 731 380 565 380 383 C380 163 282 37 166 37 '
          'C48 37 0 151 0 367 C0 579 52 731 162 731 Z'),
    '1': 'M0 612 Q85 618 157 722 Q157 406 163 45',
    '2': ('M0 655 Q80 731 198 731 C313 731 377 666 377 576 '
          'C377 465 298 382 220 295 L8 45 L390 52'),
    '3': ('M0 675 Q70 731 177 731 C281 731 355 671 355 584 '
          'C355 495 271 423 115 403 C282 418 375 332 375 232 '
          'C375 115 247 37 138 37 Q65 37 24 62'),
    '4': 'M311 45 L305 722 L0 241 L420 253',
    '5': ('M362 715 L42 722 L29 391 Q104 444 185 444 '
          'C325 444 385 350 385 251 C385 115 279 37 167 37 Q83 37 10 99'),
    '6': ('M289 731 C112 611 0 397 0 229 C0 103 76 37 184 37 '
          'C299 37 380 115 380 241 C380 364 294 435 196 435 Q84 435 20 333'),
    '7': 'M8 585 L0 722 L360 711 Q221 357 129 45',
    '8': ('M188 407 C67 460 23 506 23 587 C23 673 95 731 188 731 '
          'C283 731 356 675 356 586 C356 509 302 463 188 407 '
          'C60 346 0 281 0 202 C0 102 82 37 190 37 '
          'C303 37 380 104 380 205 C380 288 304 352 188 407 Z'),
    '9': ('M368 510 C368 641 299 731 195 731 C85 731 0 641 0 510 '
          'C0 396 70 323 168 323 Q293 323 356 437 '
          'M368 510 Q387 159 304 37'),
}
LATIN = {**CAPS, **LOWER, **NUMBERS}
assert set(LATIN) == set(string.ascii_letters + string.digits)

# The two quotes follow slightly different pen strokes. The comma
# curls back under its entry. See the Formal samples in keyboard.PEN.
COMMA = 'M-21 80 Q48 62 48 10 Q48 -53 -67 -121'
MARKS = {
    '!': 'M12 728 Q-3 398 16 239',
    '"': 'M28 772 Q20 662 0 573 M220 778 L204 581',
    '#': ('M173 711 Q115 442 60 47 M376 722 Q322 403 273 45 '
          'M29 491 Q207 481 430 493 M0 269 Q203 258 403 275'),
    '$': ('M367 581 C308 659 256 679 197 679 C104 679 11 613 11 528 '
          'C11 350 384 456 384 227 C384 148 289 77 176 77 Q76 77 0 166 '
          'M197 795 Q202 361 183 -46'),
    '%': 'M418 728 Q157 393 42 43',
    '&': ('M450 45 C268 170 69 435 69 574 C69 664 129 737 223 737 '
          'C296 737 335 690 335 628 C335 478 0 388 0 184 '
          'C0 83 78 36 170 36 Q318 36 450 297'),
    "'": 'M26 778 Q17 658 0 573',
    '(': 'M189 814 C55 686 0 529 0 342 Q0 58 217 -102',
    ')': 'M9 814 Q211 582 211 378 Q211 168 0 -102',
    '*': 'M350 635 Q192 412 74 173 M68 604 Q205 383 354 194 M0 406 Q193 399 400 411',
    '+': 'M0 336 L420 347 M206 551 Q198 247 219 131',
    ',': COMMA,
    '-': 'M0 344 Q154 332 350 342',
    '.': 'M0 64 V63',
    '/': 'M308 778 Q165 346 0 -70',
    ':': 'M0 468 V467 M0 64 V63',
    ';': COMMA,
    '<': 'M336 603 Q190 466 0 349 Q153 193 345 79',
    '=': 'M9 447 Q184 436 420 447 M0 235 Q197 247 411 241',
    '>': 'M0 603 Q132 461 345 359 Q205 224 20 79',
    '?': ('M0 674 Q67 737 153 737 C251 737 314 668 314 585 '
          'C314 464 143 423 135 239'),
    '@': ('M360 427 C337 559 173 548 164 354 C161 194 308 193 361 398 '
          'M366 484 Q374 216 445 216 C504 216 540 300 540 394 '
          'C540 595 405 726 270 726 C104 726 0 553 0 382 '
          'C0 166 114 38.25 270 38.25 Q347 38.25 426 82'),
    '[': 'M227 806 L6 814 Q-6 246 6 -102 Q116 -95 239 -88',
    '\\': 'M0 778 Q138 281 308 -70',
    ']': 'M5 804 L239 814 Q223 380 234 -93 L0 -102',
    '^': 'M0 452 L196 728 Q282 587 410 456',
    '_': 'M0 -98 Q218 -92 440 -95',
    '`': 'M0 778 Q79 668 170 585',
    '{': ('M204 806 Q182 814 160 814 C54 814 93 634 93 510 '
          'Q93 363 0 359 Q90 351 89 190 C87 41 74 -102 180 -102'),
    '|': 'M0 810 L100 814 M48 809 Q42 365 53 -99 M2 -102 L99 -98',
    '}': ('M0 814 C143 814 112 672 110 514 Q106 368 213 364 '
          'Q111 360 116 207 C123 39 118 -102 10 -102'),
    '~': 'M0 294 C121 539 266 164 400 388',
}
assert set(MARKS) == set(string.punctuation)

# The Korean currency signs and typographic quotes in the supporting
# font have a single weight. Match them to the text on either side.
WON = ('M42 722 Q88 347 155 45 L290 505 Q348 260 425 45 L538 722 '
       'M3 441 L580 448 M0 285 L575 292')
EXTRA = {
    '₩': WON, '￦': WON,
    '‘': 'M102 768 C43 735 1 680 7 600',
    '’': 'M0 768 Q30 679 -102 600',
    '“': 'M100 768 C42 735 2 682 6 600 M276 765 Q159 704 176 603',
    '”': 'M0 768 Q33 678 -100 600 M176 765 Q205 684 76 603',
    '–': MARKS['-'], '—': MARKS['-'],
    '…': 'M0 64 V63 M180 64 V63 M360 64 V63',
}


TRIM = {
    **dict.fromkeys('AVWXYvx', (.16, .16)),
    **dict.fromkeys('MNZz124', (.47, .47)),
    '7': (.14, .47),
    **dict.fromkeys('KRk', (.11, .47)),
    'y': (.5, .13),
}


# Shared centre-line guides in the 1000-unit em. The original Latin
# skeletons above use different top lines for capitals, digits and b/d/l.
# Remap the skeleton, leaving the nib and the optical overshoots intact.
BASE, X_HEIGHT, CAP = 24, 482, 713


@lru_cache(None)
def text_path(c, line):
    if c not in LATIN:
        return path(line)

    def level(y):
        if c.islower():
            if y < 45:
                return BASE + (y - 45) * .91
            if y > 531:
                return X_HEIGHT + 9 + (y - 531) * (CAP - X_HEIGHT - 9) / (778 - 531)
            return BASE + (y - 45) * (X_HEIGHT - BASE) / (522 - 45)
        top = 722 if c.isdigit() else 728
        return BASE + (y - 45) * (CAP - BASE) / (top - 45)

    p = pathops.Path()
    pen = p.getPen()
    for op, pts in path(line).segments:
        getattr(pen, op)(*((x, level(y)) for x, y in pts))
    return p


def stroke(pen, line, x, width, tip, trim=None, rounded=False, char=None, guides=None):
    p = text_path(char, line)
    _, low, _, high = p.bounds
    if guides:
        low, high = guides
    g = draw(p, width, round(high - low) + tip, tip, trim=trim, rounded=rounded)
    put(pen, g, x, round(low - tip / 2))


def dab(pen, x, y, w, h, rising=False):
    """A small diagonal pen impression within the existing dot bounds."""
    def point(a, b):
        return x + round(w * a), y + round(h * (1 - b if rising else b))

    sides = [((0, 1), (0, .63)), ((0, .31), (.40, .10)),
             ((.58, 0), (.70, 0)), ((1, 0), (1, .35)),
             ((1, .66), (.60, .92)), ((.46, 1), (.30, 1))]
    pen.moveTo(point(.30, 1))
    if not rising:
        # Reverse the winding of the falling dab.
        sides = [(sides[i][0], sides[i - 1][1]) for i in reversed(range(len(sides)))]
    for control, end in sides:
        pen.qCurveTo(point(*control), point(*end))
    pen.closePath()


def letter(c, width, tip, dotted=False):
    pen = TTGlyphPen(None)
    line = LATIN.get(c) or MARKS.get(c) or EXTRA[c]
    if c in '₩￦':
        tip = round(tip * (.69 if c == '₩' else .84))
    if c == '…':
        tip += 30
    if c in '@%':
        tip = round(tip * .79)
    if c in '#$&*mwW':
        tip = round(tip * .91)
    if c in '.:…':
        size = min(width, tip) if c == '…' else width
        bottom = round(63 - size / 2)
        dab(pen, 0, bottom, size, size + 1)
        if c == ':':
            dab(pen, 0, bottom + 404, size, size + 1)
        if c == '…':
            for x in (round((width - size) / 2), width - size):
                dab(pen, x, bottom, size, size + 1)
    elif c in '!?':
        size = width if c == '!' else tip + 38
        bar = min(tip + 12, width) if c == '!' else width
        stroke(pen, line, (width - bar) // 2, bar, min(tip, width))
        dab(pen, (width - size) // 2, round(63 - size / 2), size, size + 1)
    elif c == ';':
        stroke(pen, line, 0, width, tip)
        size = tip + 25
        dab(pen, (width - size) // 2, 468 + tip // 2 - size, size, size)
    elif c == '%':
        # Jakeho's percent sign has two rising pen marks.
        size = tip + 88
        stroke(pen, line, 14, width - 28, tip)
        dab(pen, 0, 573 - tip // 2, size, size - 21, rising=True)
        dab(pen, width - size, 140 - tip // 2, size, size - 21, rising=True)
    elif c in '-–—_':
        guide = -95 if c == '_' else 341
        stroke(pen, line, 0, width, tip, guides=(guide, guide))
    else:
        stroke(pen, line, 0, width, tip, TRIM.get(c), char=c)
    if c in 'ij':
        d = tip + 12
        center = (tip / 2 + .4785 * (width - tip)) if c == 'i' else width - tip / 2
        stroke(pen, 'M0 650 V666', min(width-d, round(center - d/2)), d, d, rounded=True)
    if dotted:
        size = tip + 34
        dab(pen, (width - size) // 2, 368 - size // 2, size, size + 1)
    return pen.glyph()


def joined(op, width):
    """Return centre lines for operators with a shared shaft or crossbar."""
    mid = width / 2
    if op in ('==', '===', '!=', '!==', '/=', '/==', '=/='):
        levels = (553, 341, 129) if op in ('===', '!==', '/==') else (447, 235)
        line = ' '.join(f'M0 {y} H{width}' for y in levels)
        if op not in ('==', '==='):
            line += f' M{mid-164} 4 L{mid+164} 678'
        return line
    if op in ('<=', '>='):
        return ('M0 77 H400 ' + ('M400 693 L0 477 L400 261' if op == '<='
                                 else 'M0 693 L400 477 L0 261'))
    if op == '~=':
        return 'M0 437 C133 636 267 332 400 531 M0 193 H400'
    if op in ('->', '<-', '-->', '<--', '<->', '=>', '==>', '<==', '<=>',
              '~>', '~~>', '<~', '<~~', '<~>'):
        back, forth = op[0] == '<', op[-1] == '>'
        head = min(295, width * .32)
        line = f'M{head} 601 L0 341 L{head} 81 ' if back else ''
        if forth:
            line += f'M{width-head} 601 L{width} 341 L{width-head} 81 '
        if '=' in op:
            inset = head * 84 / 260
            for y in (425, 257):
                line += f'M{inset * back} {y} H{width-inset * forth} '
        elif '~' in op:
            step = width / op.count('~')
            line += 'M0 341 '
            for i in range(op.count('~')):
                line += f'c{step/3} 216 {step*2/3} -216 {step} 0 '
        else:
            line += f'M0 341 H{width}'
        return line
    return None


def operator(op, width, tip, spans):
    pen = TTGlyphPen(None)
    if op in ('--', '---', '__'):
        return letter(op[0], width, tip)
    line = joined(op, width - tip)
    if line:
        stroke(pen, line, 0, width, tip)
    else:
        # The ligature is anchored in its last character's cell. Divide the
        # original ink span between the new marks without shifting its ends.
        sizes = [spans[c] for c in op]
        gap = min(88, round(width / len(op) * .17))
        space = width - gap * (len(op) - 1)
        x = 0
        for i, c in enumerate(op):
            end = round(space * sum(sizes[:i+1]) / sum(sizes)) + i * gap
            put(pen, letter(c, end - x, tip), x, 0)
            x = end + gap
    return pen.glyph()
