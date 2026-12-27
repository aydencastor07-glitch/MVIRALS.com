"""Exam papers: painted textures plus sheets that can be torn in two."""
import os, sys, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); B = os.path.join(HERE, '..', 'build'); HAND = os.path.join(B, 'caveat.ttf')
SANS = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
W, H = 1260, 1782


def paint(who, grade=None):
    out = f'{B}/exam_{who.lower()}{"_graded" if grade else ""}.png'
    if os.path.exists(out): return out
    im = Image.new('RGB', (W, H), (246, 244, 236)); d = ImageDraw.Draw(im); rnd = random.Random(who)
    f = lambda p, s: ImageFont.truetype(p, s)
    d.text((90, 80), 'FINAL EXAM', font=f(SANS, 84), fill=(25, 27, 38)); d.line((90, 190, W - 90, 190), fill=(25, 27, 38), width=6)
    d.text((90, 235), 'Name:', font=f(SANS, 58), fill=(25, 27, 38)); d.line((310, 318, 860, 318), fill=(90, 90, 100), width=4)
    ink = (24, 44, 150) if who == 'Milo' else (20, 20, 24)
    d.text((370, 175), who, font=f(HAND, 170), fill=ink, stroke_width=3, stroke_fill=ink)
    good = [('1.  Solve  3x + 7 = 22', '3x = 15   so   x = 5'), ('2.  Area of a circle, r = 4', 'A = pi x 4 x 4 = 50.3'), ('3.  Who wrote Hamlet?', 'William Shakespeare'), ('4.  Boiling point of water', '100 C  at sea level'), ('5.  Capital of Australia', 'Canberra')]
    bad = ['x = banana ??', 'very big circle', 'Mr. Hamlet, obviously', 'when it goes blub blub', 'Kangaroo City']
    y = 400
    for i, (q, a) in enumerate(good):
        d.text((90, y), q, font=f(SANS, 40), fill=(40, 42, 55))
        for k in (1, 2): d.line((90, y + 62 + 88 * k, W - 90, y + 62 + 88 * k), fill=(176, 190, 214), width=3)
        t = Image.new('L', (W, 200), 0); ImageDraw.Draw(t).text((40, 20), a if who == 'Milo' else bad[i], font=f(HAND, 96 if who == 'Milo' else 108), fill=255, stroke_width=1)
        t = t.rotate(0 if who == 'Milo' else rnd.uniform(-3, 3), resample=Image.BICUBIC); im.paste(ink, (90, y + 36), t)
        if grade: d.line((W - 190, y + 100, W - 160, y + 140, W - 95, y + 40), fill=(205, 22, 30), width=12, joint='curve')
        y += 268
    if grade:
        g = Image.new('L', (520, 330), 0); q = ImageDraw.Draw(g); q.text((256, 160), grade, anchor='mm', font=f(HAND, 190), fill=255, stroke_width=5); q.ellipse((12, 14, 500, 312), outline=255, width=11)
        im.paste((205, 22, 30), (W - 540, 24), g.rotate(8, resample=Image.BICUBIC, expand=False))
    im.save(out); return out


def note():
    out = f'{B}/note.png'
    if not os.path.exists(out):
        im = Image.new('RGB', (700, 460), (250, 236, 150)); d = ImageDraw.Draw(im); f = ImageFont.truetype(HAND, 92)
        for i, t in enumerate(('1) x = 5', '2) A = 50.3', '3) Shakespeare', '4) 100 C')): d.text((50, 26 + i * 98), t, font=f, fill=(20, 20, 24), stroke_width=1)
        im.save(out)
    return out


def poster(i):
    out = f'{B}/poster{i}.png'
    if not os.path.exists(out):
        cols = [((250, 200, 60), (40, 50, 110)), ((60, 150, 160), (250, 240, 215)), ((225, 95, 70), (255, 240, 215)), ((90, 80, 170), (250, 225, 130))]; bg, fg = cols[i % 4]
        im = Image.new('RGB', (600, 840), bg); d = ImageDraw.Draw(im); f = lambda s: ImageFont.truetype(SANS, s); t = [('READ', 'MORE'), ('STAY', 'CURIOUS'), ('BE', 'KIND'), ('THINK', 'BIG')][i % 4]
        for k, w in enumerate(t):
            s = min(150, int(760 / len(w))); d.text((300, 590 + k * 125), w, font=f(s), fill=fg, anchor='mm')
        if i % 4 == 0:
            for s in (-1, 1): d.polygon([(300, 210), (300 + s * 210, 160), (300 + s * 210, 420), (300, 470)], fill=fg, outline=bg)
        elif i % 4 == 1: [d.ellipse((300 - r, 290 - r * .4, 300 + r, 290 + r * .4), outline=fg, width=10) for r in (210, 150)]; d.ellipse((240, 230, 360, 350), fill=fg)
        elif i % 4 == 2: d.ellipse((150, 170, 310, 330), fill=fg); d.ellipse((290, 170, 450, 330), fill=fg); d.polygon([(162, 290), (438, 290), (300, 470)], fill=fg)
        else: d.ellipse((180, 130, 420, 370), fill=fg); d.rectangle((250, 360, 350, 460), fill=fg)
        im.save(out)
    return out


def board():
    out = f'{B}/board.png'
    if not os.path.exists(out):
        im = Image.new('RGB', (1800, 675), (28, 62, 48)); d = ImageDraw.Draw(im); rnd = random.Random(4)
        sm = Image.new('L', im.size, 0); q = ImageDraw.Draw(sm)
        for _ in range(26): x, y = rnd.randint(0, 1800), rnd.randint(0, 675); q.line((x, y, x + rnd.randint(200, 600), y + rnd.randint(-60, 60)), fill=26, width=70)
        im.paste((170, 190, 180), (0, 0), sm.filter(ImageFilter.GaussianBlur(28))); d = ImageDraw.Draw(im); f = lambda s: ImageFont.truetype(HAND, s); c = (232, 236, 226)
        d.text((900, 170), 'FINAL EXAM', font=f(230), fill=c, anchor='mm', stroke_width=3); d.line((480, 290, 1320, 282), fill=(240, 205, 110), width=8)
        d.text((900, 400), 'No talking. No phones. No cheating!', font=f(110), fill=c, anchor='mm', stroke_width=1); d.text((900, 550), '9:00 - 11:00', font=f(110), fill=(240, 205, 110), anchor='mm', stroke_width=1)
        im.save(out)
    return out
