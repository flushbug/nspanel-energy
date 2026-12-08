"""
Seasonal decorations for the NSPanel layout - preview renderer (draft, not used by the build yet).

Every motif is drawn once by the same code in two variants:
  A  firmware only: aliased pixel art at display resolution, later sent as runs of
     "fill" commands (TFT unchanged). Only black areas outside every box of render.py.
  B  TFT update: drawn at 4x and scaled down (anti-aliased, soft glows, more detail),
     later baked into one seasonal background picture per motif.

Run:  python tools/seasons.py      -> out/saison/*.gif, *.png, index.html
"""
import datetime as dt
import math
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render as r

OUT = r.OUT / "saison"
OUT.mkdir(exist_ok=True)
SS = 4  # supersampling for variant B


def C(v): return ((v >> 16) & 255, (v >> 8) & 255, v & 255)


RED, GOLD, GREEN, BLUE = r.NOW, r.PV, r.CHARGE, r.SMART
WHITE = (255, 255, 255)
LIGHTS = [RED, GOLD, GREEN, BLUE]


# ---------------------------------------------------------------- free area mask
def free_mask():
    """255 where decoration may go: black in picture 0 and outside every dynamic box."""
    bg = r.background(False)
    m = Image.new("L", (r.W, r.H), 255)
    d = ImageDraw.Draw(m)
    boxes = [v[:4] for v in r.COMP.values()] + list(r.CROPS.values()) + [r.HOME_COL, r.CAR_COL]
    for x, y, w, h in boxes:
        d.rectangle([x - 1, y - 1, x + w, y + h], fill=0)   # 1 px margin
    d.rectangle([r.VW, 0, r.W, r.H], fill=0)
    px, mp = bg.load(), m.load()
    for y in range(r.H):
        for x in range(r.W):
            if px[x, y] != (0, 0, 0):
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        if 0 <= x + dx < r.W and 0 <= y + dy < r.H:
                            mp[x + dx, y + dy] = 0
    return m


MASK = free_mask()
# text boxes: in variant B the backdrop continues behind them, dimmed for legibility
DIM_BOXES = ["tPv", "tCharge", "tHomeSoc", "tCarSoc", "tVehicle", "tModeCap", "tLimitCap"]


def back_mask():
    """Variant B backdrop: everywhere except the icons; dimmed inside text boxes. Bars and
    cards are drawn over it by the firmware anyway."""
    bg = r.background(False)
    m = Image.new("L", (r.W, r.H), 255)
    d = ImageDraw.Draw(m)
    for n in DIM_BOXES:
        x, y, w, h = r.COMP[n][:4]
        d.rectangle([x + 4, y + 4, x + w - 5, y + h - 5], fill=60)
    m = m.filter(ImageFilter.GaussianBlur(6))   # soft edges: no visible box outline
    d = ImageDraw.Draw(m)
    for n in ("jHome", "jCar"):
        x, y, w, h = r.COMP[n][:4]
        d.rectangle([x - 4, y - 12, x + w + 3, y + h + 3], fill=0)
    d.rectangle([r.VW, 0, r.W, r.H], fill=0)
    px, mp = bg.load(), m.load()
    for y in range(r.H):
        for x in range(r.W):
            if px[x, y] != (0, 0, 0):
                for dy in (-2, -1, 0, 1, 2):
                    for dx in (-2, -1, 0, 1, 2):
                        if 0 <= x + dx < r.W and 0 <= y + dy < r.H:
                            mp[x + dx, y + dy] = 0
    return m


BMASK = back_mask()


# ---------------------------------------------------------------- canvas
class Canvas:
    """Draws in display coordinates; hi=True: variant B (4x, glows, extra detail)."""

    def __init__(self, hi):
        self.hi, self.s = hi, (SS if hi else 1)
        self.img = Image.new("RGBA", (r.W * self.s, r.H * self.s), (0, 0, 0, 0))
        self.glow_img = Image.new("RGBA", (r.W, r.H), (0, 0, 0, 0)) if hi else None
        self.d = ImageDraw.Draw(self.img)

    def P(self, pts): return [(x * self.s, y * self.s) for x, y in pts]

    def ell(self, cx, cy, rx, ry, c, outline=None, w=1):
        s = self.s
        self.d.ellipse([(cx - rx) * s, (cy - ry) * s, (cx + rx) * s - (1 if s == 1 else 0),
                        (cy + ry) * s - (1 if s == 1 else 0)], fill=c, outline=outline,
                       width=max(1, int(w * s)) if outline else 0)

    def circ(self, cx, cy, rad, c): self.ell(cx, cy, rad, rad, c)

    def cap(self, cx, cy, rx, ry, c):
        """Upper half ellipse (mushroom cap, dome)."""
        s = self.s
        self.d.pieslice([(cx - rx) * s, (cy - ry) * s, (cx + rx) * s, (cy + ry) * s], 180, 360, fill=c)

    def ring(self, cx, cy, rad, c, w=1): self.ell(cx, cy, rad, rad, None, outline=c, w=w)

    def poly(self, pts, c): self.d.polygon(self.P(pts), fill=c)

    def line(self, pts, c, w=1):
        self.d.line(self.P(pts), fill=c, width=max(1, int(w * self.s)), joint="curve" if self.hi else None)

    def rect(self, x, y, w, h, c):
        s = self.s
        self.d.rectangle([x * s, y * s, (x + w) * s - 1, (y + h) * s - 1], fill=c)

    def arc(self, cx, cy, rad, a0, a1, c, w=1):
        s = self.s
        self.d.arc([(cx - rad) * s, (cy - rad) * s, (cx + rad) * s, (cy + rad) * s], a0, a1, fill=c,
                   width=max(1, int(w * s)))

    def glow(self, cx, cy, rad, c, a=110):
        """Soft halo (B only)."""
        if not self.hi:
            return
        g = Image.new("RGBA", (r.W, r.H), (0, 0, 0, 0))
        ImageDraw.Draw(g).ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=c + (a,))
        g = g.filter(ImageFilter.GaussianBlur(rad / 2))
        self.glow_img = Image.alpha_composite(self.glow_img, g)

    def layer(self, mask=None):
        img = self.img
        if self.hi:
            img = img.resize((r.W, r.H), Image.LANCZOS)
            img = Image.alpha_composite(self.glow_img, img)
        a = img.getchannel("A")
        if not self.hi:
            a = a.point(lambda v: 255 if v >= 128 else 0)
        if mask is None:
            a = Image.composite(a, Image.new("L", a.size, 0), MASK)
        else:
            from PIL import ImageChops
            a = ImageChops.multiply(a, mask)
        img.putalpha(a)
        return img


# ---------------------------------------------------------------- shared shapes
def shade(c, f): return tuple(max(0, min(255, int(v * f))) for v in c)


def star5(cv, cx, cy, ro, c, ri=None, rot=-90):
    ri = ri or ro * 0.45
    pts = [(cx + (ro if i % 2 == 0 else ri) * math.cos(math.radians(rot + i * 36)),
            cy + (ro if i % 2 == 0 else ri) * math.sin(math.radians(rot + i * 36))) for i in range(10)]
    cv.poly(pts, c)


def flake(cv, x, y, s, c):
    for a in (0, 60, 120):
        dx, dy = s * math.cos(math.radians(a)), s * math.sin(math.radians(a))
        cv.line([(x - dx, y - dy), (x + dx, y + dy)], c, 1 if not cv.hi else 0.8)
        if cv.hi and s >= 4:
            for sgn in (-1, 1):
                bx, by = x + sgn * dx * 0.6, y + sgn * dy * 0.6
                for b in (-50, 50):
                    ex = bx + sgn * 1.6 * math.cos(math.radians(a + b))
                    ey = by + sgn * 1.6 * math.sin(math.radians(a + b))
                    cv.line([(bx, by), (ex, ey)], c, 0.6)


def heart(cv, cx, cy, s, c):
    pts = []
    for i in range(40):
        t = 2 * math.pi * i / 40
        x = 16 * math.sin(t) ** 3
        y = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
        pts.append((cx + x * s / 32, cy + y * s / 32))
    cv.poly(pts, c)


def egg(cv, cx, cy, rx, ry, c, band=None):
    pts = []
    for i in range(36):
        t = 2 * math.pi * i / 36
        yy = math.sin(t)
        k = 1 - 0.18 * (-yy)  # narrower top
        pts.append((cx + rx * math.cos(t) * k, cy + ry * yy))
    cv.poly(pts, c)
    if band:
        cv.line([(cx - rx * 0.9, cy + 1), (cx - rx * 0.3, cy - 1), (cx + rx * 0.3, cy + 1),
                 (cx + rx * 0.9, cy - 1)], band, 1.2)
    if cv.hi:
        cv.ell(cx - rx * 0.35, cy - ry * 0.35, rx * 0.22, ry * 0.18, shade(c, 1.35) + (190,))


def fir(cv, cx, top, h, w, c, c2, snow=False):
    tiers = 3
    for i in range(tiers):
        y0 = top + i * h * 0.27
        y1 = y0 + h * 0.42
        hw = w / 2 * (0.5 + 0.25 * i)
        cv.poly([(cx, y0), (cx + hw, y1), (cx - hw, y1)], c if i % 2 == 0 else c2)
        if snow:
            cv.poly([(cx, y0), (cx + hw * 0.35, y0 + h * 0.14), (cx - hw * 0.35, y0 + h * 0.14)], WHITE)
    cv.rect(cx - 1.5, top + h * 0.96, 3, h * 0.12, C(0x6E4628))


def garland_wire(x0, x1, step, sag, y0=1):
    pts = []
    hooks = list(range(x0, x1 + 1, step))
    for a, b in zip(hooks, hooks[1:]):
        for i in range(9):
            t = i / 8
            pts.append((a + (b - a) * t, y0 + sag * 4 * t * (1 - t)))
    return hooks, pts


def bulbs(cv, ph, colors, y=None, step=54, n_per=2, rad=3):
    hooks, pts = garland_wire(4, 436, step, 6)
    cv.line(pts, C(0x3C5A3C) if not cv.hi else C(0x46644A), 1)
    k = 0
    for a, b in zip(hooks, hooks[1:]):
        for t in ([0.3, 0.7] if n_per == 2 else [0.5]):
            x = a + (b - a) * t
            yy = 1 + 6 * 4 * t * (1 - t) + 2
            col = colors[(k + ph) % len(colors)]
            cv.glow(x, yy + 1, 6, col, 140)
            cv.ell(x, yy + 1, rad - (0.5 if cv.hi else 0), rad, col)
            if cv.hi:
                cv.circ(x - 0.8, yy, 0.9, shade(col, 1.6) + (220,))
            k += 1


def bunting(cv, colors, w=14, h=8, ph=0):
    _, pts = garland_wire(2, 438, 72, 2, 0)
    cv.line(pts, C(0x9E9E9E), 0.8 if cv.hi else 1)
    x, k = 4, 0
    while x + w < 438:
        seg = int((x - 2) // 72)
        t = ((x - 2) % 72) / 72
        y = 0 + 2 * 4 * t * (1 - t)
        cv.poly([(x, y), (x + w, y), (x + w / 2, y + h)], colors[(k + ph) % len(colors)])
        x += w + 3
        k += 1


def scatter(cv, fn, pts):
    for i, p in enumerate(pts):
        fn(cv, i, *p)


# small free spots (centre x, y, max size) and the larger scenes
SPOTS = [(112, 204, 4), (148, 219, 3), (290, 214, 4), (330, 201, 3), (104, 158, 3), (338, 158, 3),
         (200, 158, 3), (270, 158, 3), (9, 292, 3), (434, 296, 3), (9, 262, 3), (434, 266, 3),
         (82, 74, 3), (128, 80, 3)]
# GAP: x 200-249, y 254-319 between the two cards; LS: x 77-174, y 183-228; RS: x 265-365, y 183-219
GX = 225


# ---------------------------------------------------------------- motifs
def m_winter(cv, ph):
    # icicles under a snow line
    cv.rect(0, 0, 440, 2, WHITE)
    for i, x in enumerate(range(3, 436, 9)):
        ln = (3, 7, 5, 8, 4)[i % 5]
        cv.poly([(x, 2), (x + 5, 2), (x + 2.5, 2 + ln)], C(0xB3E5FC) if (i + ph) % 7 else WHITE)
    # snowman
    cv.circ(GX, 304, 13, WHITE)
    cv.circ(GX, 281, 9, WHITE)
    if cv.hi:
        cv.circ(GX + 4, 307, 9, (215, 228, 240, 255))
        cv.circ(GX + 3, 283, 6, (215, 228, 240, 255))
        cv.circ(GX - 1, 303, 11, WHITE)
        cv.circ(GX - 1, 280, 7.5, WHITE)
    cv.rect(GX - 9, 271, 18, 2, C(0x333333))
    cv.rect(GX - 6, 259, 12, 12, C(0x333333))
    cv.rect(GX - 6, 268, 12, 2, RED)
    cv.circ(GX - 3, 279, 1.2, C(0x222222))
    cv.circ(GX + 3, 279, 1.2, C(0x222222))
    cv.poly([(GX, 282), (GX + 8, 284), (GX, 285)], C(0xFF8A30))
    cv.rect(GX - 9, 289, 18, 3, RED)
    cv.rect(GX + 3, 291, 4, 8, RED)
    for y in (300, 306, 312):
        cv.circ(GX, y, 1.2, C(0x333333))
    cv.line([(GX - 9, 286), (GX - 20, 278)], C(0x7A5230), 1.2)
    cv.line([(GX + 9, 286), (GX + 20, 278)], C(0x7A5230), 1.2)
    # left: snowy firs, right: falling snow
    cv.rect(77, 224, 98, 5, WHITE)
    for x, h in ((92, 34), (118, 26), (150, 38)):
        fir(cv, x, 224 - h, h, h * 0.75, C(0x1B6E32), C(0x268C41), snow=True)
    for i, (x, y, s) in enumerate(SPOTS):
        flake(cv, x, y + (ph % 2), s, WHITE if (i + ph) % 3 else C(0x90A4B8))
    for i, (x, y) in enumerate(((280, 190), (305, 205), (340, 188), (355, 210), (320, 216))):
        flake(cv, x, y, 5 if i % 2 else 4, WHITE if (i + ph) % 2 else C(0xB3E5FC))


def m_valentin(cv, ph):
    for i, x in enumerate(range(8, 436, 18)):
        heart(cv, x, 4, 8, (RED, C(0xF48FB1), C(0xE91E63))[(i + ph) % 3])
    pulse = 1.0 + 0.08 * (ph % 2)
    cv.glow(GX, 288, 26, C(0xE91E63), 120)
    heart(cv, GX, 288, 40 * pulse, C(0xE53935))
    if cv.hi:
        heart(cv, GX - 6, 281, 12, C(0xFF8A80) + (200,))
    cv.line([(GX - 24, 302), (GX + 22, 272)], C(0xD7B46A), 1.5)
    cv.poly([(GX + 22, 272), (GX + 15, 273), (GX + 20, 278)], C(0xD7B46A))
    cv.poly([(GX - 24, 302), (GX - 20, 298), (GX - 27, 297)], C(0xEEEEEE))
    for i, (x, y, s) in enumerate(SPOTS):
        heart(cv, x, y, s * 3, (C(0xF48FB1), RED, C(0xE91E63))[(i + ph) % 3])
    for x, y, s in ((100, 200, 18), (140, 195, 12), (165, 215, 10), (290, 200, 14), (330, 192, 20), (355, 212, 10)):
        heart(cv, x, y, s, C(0xE91E63) if s > 12 else C(0xF48FB1))


def confetti(cv, ph, pts, n=1):
    cols = [RED, GOLD, GREEN, BLUE, C(0xE040FB), WHITE]
    for i, (x, y, s) in enumerate(pts):
        c = cols[(i * 3 + ph) % len(cols)]
        if i % 3 == 0:
            cv.rect(x - 1.5, y - 1, 3, 2, c)
        elif i % 3 == 1:
            cv.circ(x, y, 1.3, c)
        else:
            cv.poly([(x - 2, y + 1), (x, y - 2), (x + 2, y + 1)], c)


def streamer(cv, x0, y0, length, amp, c, w=1.5, vertical=False):
    pts = []
    for i in range(30):
        t = i / 29
        if vertical:
            pts.append((x0 + amp * math.sin(t * 4 * math.pi), y0 + t * length))
        else:
            pts.append((x0 + t * length, y0 + amp * math.sin(t * 4 * math.pi)))
    cv.line(pts, c, w)


def m_fasching(cv, ph):
    cols = [RED, GOLD, GREEN, BLUE, C(0xE040FB)]
    for i, x in enumerate(range(0, 440, 44)):
        streamer(cv, x, 4.5, 44, 3, cols[(i + ph) % 5], 1.6)
    # mask (Colombina) with feathers
    for i, a in enumerate((-30, -10, 10, 30)):
        x1 = GX + 26 * math.sin(math.radians(a))
        cv.line([(GX, 290), (x1, 262)], (C(0xE040FB), GOLD, C(0x00BCD4), RED)[(i + ph) % 4], 3)
    cv.poly([(GX - 22, 288), (GX - 14, 280), (GX, 284), (GX + 14, 280), (GX + 22, 288), (GX + 14, 298),
             (GX + 4, 296), (GX, 292), (GX - 4, 296), (GX - 14, 298)], C(0x7B1FA2))
    cv.ell(GX - 10, 289, 5, 3.5, (0, 0, 0))
    cv.ell(GX + 10, 289, 5, 3.5, (0, 0, 0))
    for x in (GX - 18, GX - 6, GX + 6, GX + 18):
        cv.circ(x, 295 if abs(x - GX) > 10 else 297, 1, GOLD)
    cv.line([(GX + 22, 290), (GX + 20, 318)], C(0xD7B46A), 1.2)
    # side scenes: curly streamers and confetti
    streamer(cv, 84, 186, 40, 6, GOLD, 1.5, vertical=True)
    streamer(cv, 160, 186, 40, 6, C(0xE040FB), 1.5, vertical=True)
    streamer(cv, 280, 186, 30, 6, GREEN, 1.5, vertical=True)
    streamer(cv, 356, 186, 30, 6, RED, 1.5, vertical=True)
    pts = [(x, y, 2) for x, y, _ in SPOTS]
    pts += [(95 + 11 * k % 70, 188 + 13 * k % 38, 2) for k in range(14)]
    pts += [(290 + 13 * k % 60, 188 + 7 * k % 30, 2) for k in range(12)]
    pts += [(80 + 23 * k % 280, 152 + 5 * k % 12, 2) for k in range(18)]
    confetti(cv, ph, pts)


def flower(cv, x, y, rad, c, center=GOLD):
    for k in range(5):
        a = math.radians(k * 72 - 90)
        cv.circ(x + rad * 0.7 * math.cos(a), y + rad * 0.7 * math.sin(a), rad * 0.55, c)
    cv.circ(x, y, rad * 0.4, center)


def tulip(cv, x, y, h, c):
    cv.line([(x, y), (x, y + h)], C(0x388E3C), 1.5)
    cv.poly([(x, y + h * 0.75), (x - 6, y + h * 0.35), (x - 1, y + h * 0.6)], C(0x43A047))
    cv.poly([(x - 5, y - 2), (x - 5, y - 9), (x - 2, y - 6), (x, y - 10), (x + 2, y - 6), (x + 5, y - 9),
             (x + 5, y - 2), (x + 3, y + 1), (x - 3, y + 1)], c)
    if cv.hi:
        cv.poly([(x - 3, y - 2), (x - 3, y - 7), (x - 1, y - 5)], shade(c, 1.3) + (200,))


def butterfly(cv, x, y, s, c, ph):
    k = 1 if ph % 2 == 0 else 0.55
    cv.ell(x - s * 0.55 * k, y - s * 0.3, s * 0.5 * k, s * 0.45, c)
    cv.ell(x + s * 0.55 * k, y - s * 0.3, s * 0.5 * k, s * 0.45, c)
    cv.ell(x - s * 0.4 * k, y + s * 0.35, s * 0.35 * k, s * 0.3, shade(c, 0.8))
    cv.ell(x + s * 0.4 * k, y + s * 0.35, s * 0.35 * k, s * 0.3, shade(c, 0.8))
    cv.line([(x, y - s * 0.5), (x, y + s * 0.6)], C(0x333333), 1)
    cv.line([(x, y - s * 0.5), (x - 2, y - s)], C(0x555555), 0.6)
    cv.line([(x, y - s * 0.5), (x + 2, y - s)], C(0x555555), 0.6)


def bee(cv, x, y, ph):
    cv.ell(x - 1, y - 4 - (ph % 2), 2.5, 2, (220, 235, 255))
    cv.ell(x + 2, y - 4 - (ph % 2), 2.5, 2, (220, 235, 255))
    cv.ell(x, y, 5, 3.5, GOLD)
    cv.rect(x - 1.5, y - 3.5, 1.5, 7, C(0x222222))
    cv.rect(x + 1.5, y - 3.5, 1.5, 7, C(0x222222))


def m_fruehling(cv, ph):
    _, pts = garland_wire(2, 438, 48, 3, 1)
    cv.line(pts, C(0x43A047), 1)
    cols = [C(0xF48FB1), GOLD, WHITE, C(0xCE93D8), C(0x81D4FA)]
    for i, (x, y) in enumerate(pts[::3]):
        if i % 2:
            cv.ell(x, y + 2, 2.5, 1.5, C(0x66BB6A))
        else:
            flower(cv, x, y + 2, 4, cols[(i // 2 + ph) % 5], GOLD if cols[(i // 2 + ph) % 5] != GOLD else C(0xE65100))
    # tulips in grass
    for x, h, c in ((GX - 14, 30, RED), (GX, 22, GOLD), (GX + 14, 28, C(0xE91E63)), (GX - 6, 36, C(0xCE93D8)), (GX + 7, 34, C(0xFF7043))):
        tulip(cv, x, 318 - h, h, c)
    for k in range(13):
        x = 202 + k * 4
        cv.poly([(x, 319), (x + 2, 310 - (k % 3) * 2), (x + 4, 319)], C(0x2E7D32) if k % 2 else C(0x43A047))
    butterfly(cv, 110, 200, 10, C(0x29B6F6), ph)
    butterfly(cv, 150, 192, 7, C(0xFFA726), ph + 1)
    for x in range(80, 172, 10):
        cv.poly([(x, 228), (x + 3, 220 - (x % 3) * 2), (x + 6, 228)], C(0x43A047))
    flower(cv, 92, 218, 4, WHITE)
    flower(cv, 132, 220, 4, C(0xF48FB1))
    flower(cv, 162, 216, 4, GOLD, C(0xE65100))
    bee(cv, 300 + (ph % 2) * 3, 200, ph)
    for x, c in ((285, C(0xF48FB1)), (320, WHITE), (350, C(0xCE93D8))):
        cv.line([(x, 219), (x, 210)], C(0x43A047), 1)
        flower(cv, x, 208, 5, c)
    for i, (x, y, s) in enumerate(SPOTS):
        if y > 240 or y < 100:
            flower(cv, x, y, s + 1, cols[(i + ph) % 5])


def bunny(cv, x, y, c):
    cv.ell(x - 4, y - 24, 3, 9, c)
    cv.ell(x + 4, y - 25, 3, 10, c)
    if cv.hi:
        cv.ell(x - 4, y - 23, 1.4, 6, C(0xF8BBD0))
        cv.ell(x + 4, y - 24, 1.4, 7, C(0xF8BBD0))
    cv.circ(x, y - 12, 8, c)
    cv.ell(x + 1, y + 6, 13, 13, c)
    cv.circ(x - 12, y + 12, 4, WHITE)
    cv.circ(x - 3, y - 13, 1.2, C(0x222222))
    cv.circ(x + 4, y - 13, 1.2, C(0x222222))
    cv.circ(x + 0.5, y - 9.5, 1.2, C(0xF06292))
    cv.ell(x + 7, y + 17, 5, 2.5, shade(c, 0.9))


def m_ostern(cv, ph):
    _, pts = garland_wire(2, 438, 62, 2, 0)
    cv.line(pts, C(0x9E9E9E), 1)
    cols = [C(0xF48FB1), C(0x81D4FA), C(0xFFF59D), C(0xA5D6A7), C(0xCE93D8)]
    for i, (x, y) in enumerate(pts[1::3]):
        egg(cv, x, y + 4.5, 3, 4.5, cols[(i + ph) % 5], WHITE if i % 2 else None)
    bunny(cv, GX - 4, 294, C(0xE8E0D8))
    egg(cv, GX + 15, 311, 5, 7, C(0x81D4FA), C(0xF48FB1))
    egg(cv, GX - 18, 313, 4, 5.5, C(0xFFF59D), RED)
    for k in range(13):
        x = 201 + k * 4
        cv.poly([(x, 319), (x + 2, 312 - (k % 3) * 2), (x + 4, 319)], C(0x43A047))
    # nest with eggs left, chick right
    cv.ell(125, 222, 32, 7, C(0x8D6E63))
    for i, x in enumerate((104, 116, 128, 140, 150)):
        egg(cv, x, 212, 5, 7, cols[(i + ph) % 5], (RED, BLUE, GREEN, GOLD, WHITE)[i])
    cv.ell(125, 223, 30, 4, C(0xA1887F))
    for k in range(10):
        cv.line([(98 + k * 6, 221), (104 + k * 6, 225)], C(0x6D4C41), 0.8)
    cx, cy = 310, 205
    cv.circ(cx, cy + 4, 10, C(0xFFEB3B))
    cv.circ(cx + 6, cy - 7, 7, C(0xFFEB3B))
    cv.circ(cx + 8, cy - 8, 1.2, C(0x222222))
    cv.poly([(cx + 12, cy - 6), (cx + 17, cy - 5), (cx + 12, cy - 3)], C(0xFF9800))
    cv.ell(cx - 3, cy + 4, 5, 3, C(0xFBC02D))
    cv.poly([(cx - 12, cy + 15), (cx + 14, cy + 15), (cx + 10, cy + 8), (cx + 4, cy + 12), (cx - 2, cy + 7),
             (cx - 8, cy + 12)], WHITE)
    for i, (x, y, s) in enumerate(SPOTS):
        if y > 240 or y < 100:
            egg(cv, x, y, s * 0.8, s * 1.1, cols[(i + ph) % 5])


def m_sommer(cv, ph):
    bunting(cv, [RED, GOLD, C(0x00BCD4), GREEN, C(0xFF7043), BLUE], 12, 8, ph)
    # ice cream
    cv.poly([(GX - 10, 290), (GX + 10, 290), (GX, 319)], C(0xD4A056))
    for k in range(4):
        cv.line([(GX - 8 + k * 5, 291), (GX - 2 + k * 3, 312)], C(0xA9783A), 0.8)
        cv.line([(GX + 8 - k * 5, 291), (GX + 2 - k * 3, 312)], C(0xA9783A), 0.8)
    cv.circ(GX - 6, 285, 8, C(0xF8BBD0))
    cv.circ(GX + 6, 285, 8, C(0xFFF59D))
    cv.circ(GX, 274, 8, C(0x8D6E63))
    cv.circ(GX, 263, 3, RED)
    cv.line([(GX, 260), (GX + 4, 256)], C(0x2E7D32), 1)
    if cv.hi:
        for x, y in ((GX - 8, 282), (GX + 4, 282), (GX - 2, 271)):
            cv.ell(x, y, 2.5, 1.5, (255, 255, 255, 150))
    # left: sail boat on waves, right: sun
    for k in range(3):
        y = 221 + k * 3
        pts = [(77 + i * 2, y + 1.5 * math.sin((i + ph * 3 + k * 5) / 3)) for i in range(49)]
        cv.line(pts, (C(0x29B6F6), C(0x0288D1), C(0x01579B))[k], 1.5)
    bx = 120 + (ph % 2) * 2
    cv.poly([(bx - 16, 214), (bx + 16, 214), (bx + 11, 221), (bx - 11, 221)], C(0x8D6E63))
    cv.line([(bx, 214), (bx, 184)], C(0xEEEEEE), 1)
    cv.poly([(bx + 1, 185), (bx + 1, 212), (bx + 16, 212)], WHITE)
    cv.poly([(bx - 1, 190), (bx - 1, 212), (bx - 12, 212)], RED)
    sx, sy = 330, 200
    cv.glow(sx, sy, 22, GOLD, 120)
    for k in range(12):
        a = math.radians(k * 30 + ph * 15)
        cv.line([(sx + 12 * math.cos(a), sy + 12 * math.sin(a)), (sx + 17 * math.cos(a), sy + 17 * math.sin(a))],
                C(0xFFD54F), 1.5)
    cv.circ(sx, sy, 10, C(0xFFC107))
    if cv.hi:
        cv.circ(sx - 2, sy - 2, 7, C(0xFFD54F))
    cv.ell(285, 194, 10, 3.5, WHITE)
    cv.ell(290, 191, 6, 3.5, WHITE)


def wheat(cv, x, y0, h, c, lean=0):
    top = (x + lean, y0)
    cv.line([(x, y0 + h), top], C(0xC8A951), 1)
    for k in range(5):
        yy = y0 + 2 + k * 3.2
        xx = x + lean * (1 - (yy - y0) / h)
        cv.ell(xx - 2, yy, 1.6, 2.6, c)
        cv.ell(xx + 2, yy, 1.6, 2.6, c)
    cv.ell(top[0], y0 - 1, 1.4, 2.4, c)


def pumpkin(cv, x, y, rad, c, face=False, ph=0):
    cv.line([(x, y - rad * 0.8), (x + 2, y - rad - 3)], C(0x5D4037), 2)
    for dx, k in ((-0.55, 0.62), (0.55, 0.62), (-0.25, 0.75), (0.25, 0.75), (0, 0.6)):
        cv.ell(x + dx * rad, y, rad * k, rad * 0.85, shade(c, 0.85 if abs(dx) > 0.4 else 1))
    if face:
        lit = (C(0xFFEB3B), C(0xFFB300))[ph % 2]
        cv.poly([(x - rad * 0.55, y - rad * 0.15), (x - rad * 0.2, y - rad * 0.15), (x - rad * 0.37, y - rad * 0.5)], lit)
        cv.poly([(x + rad * 0.2, y - rad * 0.15), (x + rad * 0.55, y - rad * 0.15), (x + rad * 0.37, y - rad * 0.5)], lit)
        cv.poly([(x - rad * 0.6, y + rad * 0.2), (x - rad * 0.3, y + rad * 0.35), (x - rad * 0.15, y + rad * 0.22),
                 (x, y + rad * 0.38), (x + rad * 0.15, y + rad * 0.22), (x + rad * 0.3, y + rad * 0.35),
                 (x + rad * 0.6, y + rad * 0.2), (x + rad * 0.3, y + rad * 0.6), (x - rad * 0.3, y + rad * 0.6)], lit)


def apple(cv, x, y, rad, c):
    cv.circ(x - rad * 0.3, y, rad * 0.8, c)
    cv.circ(x + rad * 0.3, y, rad * 0.8, c)
    cv.line([(x, y - rad * 0.6), (x + 1, y - rad * 1.2)], C(0x5D4037), 1)
    cv.ell(x + 3, y - rad * 1.1, 2, 1, C(0x43A047))


def m_erntedank(cv, ph):
    for i, x in enumerate(range(0, 440, 10)):
        wheat(cv, x + 5, 0, 10, (C(0xE0B84F), C(0xD4A13A))[i % 2], lean=2)
    # wheat sheaf with ribbon
    for k, lean in enumerate((-14, -9, -5, -2, 2, 5, 9, 14)):
        wheat(cv, GX + lean * 0.3, 258 + abs(lean) * 0.5, 60 - abs(lean) * 0.5, (C(0xE0B84F), C(0xD4A13A))[k % 2], lean)
    for k in range(-6, 7, 2):
        cv.line([(GX + k * 0.6, 290), (GX + k * 1.4, 318)], C(0xC8A951), 1)
    cv.rect(GX - 6, 290, 12, 4, RED)
    cv.poly([(GX, 292), (GX - 6, 299), (GX - 3, 300)], RED)
    cv.poly([(GX, 292), (GX + 6, 299), (GX + 3, 300)], RED)
    # left: pumpkins and apples, right: basket of apples and pears
    pumpkin(cv, 100, 216, 11, C(0xF57C00))
    pumpkin(cv, 128, 220, 8, C(0xFFB300))
    apple(cv, 152, 222, 6, RED)
    apple(cv, 165, 223, 5, C(0x7CB342))
    bx = 315
    for k, (x, c) in enumerate(((-12, RED), (-4, C(0x7CB342)), (5, RED), (13, C(0xFFB300)), (0, C(0xE53935)))):
        apple(cv, bx + x, 196 - (6 if k == 4 else 0), 5, c)
    cv.poly([(bx - 22, 200), (bx + 22, 200), (bx + 16, 219), (bx - 16, 219)], C(0xA1887F))
    for k in range(4):
        cv.line([(bx - 20 + k, 204 + k * 4), (bx + 20 - k, 204 + k * 4)], C(0x6D4C41), 1)
    cv.arc(bx, 200, 20, 180, 360, C(0x8D6E63), 2)
    for i, (x, y, s) in enumerate(SPOTS):
        if y > 240 or y < 100:
            wheat(cv, x, y - 5, 10, C(0xE0B84F))


LEAF = [C(0xE65100), C(0xFF8F00), C(0xC62828), C(0x8D6E63), C(0xFBC02D)]


def leaf(cv, x, y, s, c, a=0):
    pts = []
    for i in range(20):
        t = 2 * math.pi * i / 20
        px, py = s * math.cos(t), s * 0.5 * math.sin(t) * (1 + 0.3 * math.cos(3 * t))
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        pts.append((x + px * ca - py * sa, y + px * sa + py * ca))
    cv.poly(pts, c)
    if cv.hi:
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        cv.line([(x - s * ca, y - s * sa), (x + s * ca, y + s * sa)], shade(c, 0.6), 0.5)


def m_herbst(cv, ph):
    _, pts = garland_wire(2, 438, 55, 3, 1)
    cv.line(pts, C(0x6D4C41), 1)
    for i, (x, y) in enumerate(pts[::2]):
        leaf(cv, x, y + 3, 4, LEAF[(i + ph) % 5], 60 + i * 37 % 60)
    # tree with autumn crown
    cv.poly([(GX - 3, 319), (GX - 2, 286), (GX + 2, 286), (GX + 3, 319)], C(0x5D4037))
    cv.line([(GX, 296), (GX - 10, 286)], C(0x5D4037), 1.5)
    cv.line([(GX, 300), (GX + 11, 290)], C(0x5D4037), 1.5)
    for x, y, rr, c in ((GX, 272, 15, C(0xE65100)), (GX - 12, 282, 10, C(0xFF8F00)), (GX + 12, 281, 11, C(0xC62828)),
                        (GX - 5, 262, 9, C(0xFBC02D)), (GX + 8, 266, 9, C(0xFF8F00))):
        cv.circ(x, y, rr, c)
    if cv.hi:
        for k in range(14):
            leaf(cv, GX - 14 + (k * 11) % 28, 260 + (k * 7) % 28, 2.5, LEAF[k % 5], k * 40)
    for k, (x, y) in enumerate(((GX - 18, 302), (GX + 17, 309), (GX - 12, 316))):
        leaf(cv, x, y + (ph % 2) * 2, 3.5, LEAF[(k + ph) % 5], 30 * k + ph * 40)
    # hedgehog left, mushrooms right
    hx, hy = 118, 214
    for k in range(9):
        a = math.radians(200 + k * 17)
        cv.poly([(hx + 9 * math.cos(a), hy + 9 * math.sin(a) * 0.8), (hx + 19 * math.cos(a), hy + 15 * math.sin(a)),
                 (hx + 9 * math.cos(a + 0.25), hy + 9 * math.sin(a + 0.25) * 0.8)], C(0x5D4037))
    cv.ell(hx, hy + 2, 15, 10, C(0x6D4C41))
    cv.poly([(hx + 12, hy - 2), (hx + 25, hy + 8), (hx + 12, hy + 10)], C(0xD7B899))
    cv.circ(hx + 25, hy + 8, 1.5, C(0x222222))
    cv.circ(hx + 16, hy + 3, 1.2, C(0x222222))
    for x, s in ((90, 1), (152, 0.8), (165, 1.1)):
        leaf(cv, x, 225, 5 * s, LEAF[int(x) % 5], 10)
    for x, h, rr in ((295, 18, 11), (322, 12, 8)):
        cv.rect(x - 3, 219 - h, 6, h, C(0xF5F5F5))
        cv.cap(x, 219 - h + 1, rr, rr * 0.8, C(0xD32F2F))
        for dx, dy in ((-5, -3), (2, -5), (5, -2), (-1, -2)):
            cv.circ(x + dx * rr / 10, 219 - h + dy * rr / 10, 1.2, WHITE)
    for i, (x, y, s) in enumerate(SPOTS):
        leaf(cv, x, y + (ph % 2), s + 1, LEAF[(i + ph) % 5], (i * 53 + ph * 30) % 180)


def bat(cv, x, y, s, c, ph=0):
    flap = 1 if ph % 2 == 0 else -0.5
    cv.poly([(x, y), (x - s * 0.4, y - s * 0.3 * flap), (x - s, y - s * 0.2 * flap), (x - s * 0.8, y + s * 0.15),
             (x - s * 0.55, y + s * 0.05), (x - s * 0.3, y + s * 0.3), (x, y + s * 0.2), (x + s * 0.3, y + s * 0.3),
             (x + s * 0.55, y + s * 0.05), (x + s * 0.8, y + s * 0.15), (x + s, y - s * 0.2 * flap),
             (x + s * 0.4, y - s * 0.3 * flap)], c)
    cv.ell(x, y + s * 0.05, s * 0.18, s * 0.25, c)


def m_halloween(cv, ph):
    # cobweb in the top strip
    for x in range(0, 440, 40):
        cv.arc(x + 20, -14, 22, 30, 150, C(0x9E9E9E), 0.7)
    for x in range(0, 441, 40):
        cv.line([(x, 0), (x, 6)], C(0x9E9E9E), 0.7)
    for i, x in enumerate(range(20, 440, 80)):
        cv.line([(x, 0), (x, 4)], C(0xBDBDBD), 0.5)
        cv.circ(x, 6, 2.5, C(0x222222) if not cv.hi else C(0x111111))
        cv.circ(x, 6, 1.6, C(0x7E57C2))
    # jack-o-lantern
    cv.glow(GX, 296, 28, C(0xFF6F00), 150 if ph % 2 == 0 else 100)
    pumpkin(cv, GX, 298, 21, C(0xEF6C00), face=True, ph=ph)
    # ghost left, moon + bats right
    gx, gy = 120, 200
    pts = [(gx - 13, gy + 26)]
    for k in range(5):
        pts += [(gx - 13 + k * 6.5 + 3, gy + 22 + (ph % 2) * 2), (gx - 13 + (k + 1) * 6.5, gy + 26)]
    pts += [(gx + 13, gy), (gx + 9, gy - 10), (gx, gy - 14), (gx - 9, gy - 10), (gx - 13, gy)]
    cv.poly(pts, C(0xECEFF1))
    cv.ell(gx - 5, gy - 2, 2.5, 3.5, C(0x222222))
    cv.ell(gx + 5, gy - 2, 2.5, 3.5, C(0x222222))
    cv.ell(gx, gy + 7, 2.5, 3.5, C(0x222222))
    cv.glow(338, 200, 18, C(0xFFF59D), 90)
    cv.circ(338, 200, 13, C(0xFFF59D))
    cv.circ(345, 196, 11, (0, 0, 0, 255))
    bat(cv, 290, 196, 12, C(0x4A148C) if cv.hi else C(0x6A1B9A), ph)
    bat(cv, 315, 212, 8, C(0x4A148C) if cv.hi else C(0x6A1B9A), ph + 1)
    for i, (x, y, s) in enumerate(SPOTS):
        if y > 240 or y < 100:
            bat(cv, x, y, s + 3, C(0x7E57C2), ph + i)
        else:
            cv.circ(x, y, 1.5, (C(0xFF9800), C(0x7E57C2))[(i + ph) % 2])


def lantern(cv, x, y, rad, c, ph, stick=True):
    if stick:
        cv.line([(x, y - rad - 2), (x - rad * 1.6, y - rad * 3.2)], C(0x8D6E63), 1)
    cv.line([(x, y - rad - 2), (x, y - rad)], C(0x666666), 1)
    cv.glow(x, y, rad * 2.2, c, 140 if ph % 2 == 0 else 90)
    cv.ell(x, y, rad, rad * 1.05, c)
    cv.rect(x - rad * 0.7, y - rad * 1.05, rad * 1.4, 1.5, shade(c, 0.6))
    cv.rect(x - rad * 0.7, y + rad * 0.9, rad * 1.4, 1.5, shade(c, 0.6))
    if cv.hi:
        cv.ell(x, y, rad * 0.45, rad * 0.55, (255, 245, 200, 200 if ph % 2 == 0 else 150))


def m_martin(cv, ph):
    _, pts = garland_wire(2, 438, 72, 2, 0)
    cv.line(pts, C(0x8D6E63), 1)
    cols = [C(0xFF7043), GOLD, C(0xEF5350), C(0x66BB6A), C(0x42A5F5)]
    for i, x in enumerate(range(20, 440, 32)):
        lantern(cv, x, 6, 3, cols[(i + ph) % 5], ph + i, stick=False)
    # big lantern on its stick
    lx, ly = GX + 4, 292
    cv.line([(lx, ly - 18), (lx - 12, ly - 34)], C(0x8D6E63), 1.5)
    cv.line([(lx - 12, ly - 34), (lx - 24, ly - 30)], C(0x8D6E63), 1.5)
    cv.line([(lx, ly - 18), (lx, ly - 15)], C(0x666666), 1)
    cv.glow(lx, ly, 30, C(0xFFB74D), 150 if ph % 2 == 0 else 105)
    cv.ell(lx, ly, 17, 16, C(0xFF8A65))
    cv.rect(lx - 12, ly - 16, 24, 3, C(0xBF360C))
    cv.rect(lx - 12, ly + 13, 24, 3, C(0xBF360C))
    star5(cv, lx - 6, ly - 2, 5, GOLD)
    cv.ell(lx + 6, ly + 3, 4, 4, GOLD)
    cv.circ(lx + 8, ly + 2, 3.5, C(0xFF8A65))
    # left: procession of small lanterns, right: moon and stars
    for k, (x, c) in enumerate(((95, C(0xFF7043)), (125, GOLD), (155, C(0x42A5F5)))):
        lantern(cv, x, 212 - (k % 2) * 4, 6, c, ph + k)
    cv.circ(330, 200, 12, C(0xFFF59D))
    cv.circ(336, 196, 11, (0, 0, 0, 255))
    for i, (x, y) in enumerate(((285, 192), (300, 210), (355, 188), (360, 212), (310, 188))):
        star5(cv, x, y, 3 if (i + ph) % 2 else 2, C(0xFFF59D))
    for i, (x, y, s) in enumerate(SPOTS):
        if y > 240 or y < 100:
            star5(cv, x, y, s, C(0xFFF59D) if (i + ph) % 2 else C(0xFFCC80))


def candle(cv, x, base, h, c, lit, ph):
    cv.rect(x - 3, base - h, 6, h, c)
    if cv.hi:
        cv.rect(x - 3, base - h, 2, h, shade(c, 1.3))
    cv.line([(x, base - h), (x, base - h - 2)], C(0x333333), 1)
    if lit:
        fl = 1 if ph % 2 == 0 else 0.8
        cv.glow(x, base - h - 5, 8, C(0xFFB300), 130)
        cv.ell(x, base - h - 5, 2.3 * fl, 4.5 * fl, C(0xFFC107))
        cv.ell(x, base - h - 4, 1.1, 2.2, C(0xFFF59D))


def fir_garland(cv, bows=True):
    _, pts = garland_wire(0, 440, 55, 4, 0)
    for i, (x, y) in enumerate(pts):
        for a in (-60, -20, 20, 60, 100, 140):
            ex, ey = x + 3.5 * math.cos(math.radians(a)), y + 1.5 + 3 * math.sin(math.radians(a))
            cv.line([(x, y + 1.5), (ex, ey)], (C(0x1B5E20), C(0x2E7D32))[(i + a // 20) % 2], 1)
    if bows:
        for x in range(0, 441, 55):
            cv.poly([(x, 3), (x - 5, 0), (x - 5, 6)], RED)
            cv.poly([(x, 3), (x + 5, 0), (x + 5, 6)], RED)
            cv.circ(x, 3, 1.5, C(0xB71C1C))


def m_advent(cv, ph, lit=2):
    fir_garland(cv)
    # wreath with 4 candles (seen slightly from above)
    cv.ell(GX, 307, 24, 9, C(0x1B5E20))
    for k in range(16):
        a = math.radians(k * 22.5)
        cv.ell(GX + 20 * math.cos(a), 307 + 7 * math.sin(a), 5, 3, (C(0x2E7D32), C(0x388E3C))[k % 2])
    for k, a in enumerate((200, 250, 290, 340)):
        cv.circ(GX + 20 * math.cos(math.radians(a + 10)), 307 + 7 * math.sin(math.radians(a + 10)) + 1, 1.6, RED)
    for k, (dx, h) in enumerate(((-15, 22), (-5, 22), (5, 22), (15, 22))):
        candle(cv, GX + dx, 306 + (abs(dx) < 10) * -2, h, C(0xC62828), k < lit, ph + k)
    cv.ell(GX, 308, 12, 3, C(0x2E7D32))
    # left: parcels, right: straw stars
    for x, w, h, c, rb in ((86, 20, 18, RED, GOLD), (110, 24, 24, BLUE, WHITE), (138, 18, 14, GREEN, RED), (158, 14, 20, GOLD, RED)):
        cv.rect(x, 228 - h, w, h, c)
        cv.rect(x + w / 2 - 1.5, 228 - h, 3, h, rb)
        cv.rect(x, 228 - h * 0.6, w, 3, rb)
        cv.poly([(x + w / 2, 228 - h), (x + w / 2 - 6, 228 - h - 5), (x + w / 2 - 6, 228 - h + 1)], rb)
        cv.poly([(x + w / 2, 228 - h), (x + w / 2 + 6, 228 - h - 5), (x + w / 2 + 6, 228 - h + 1)], rb)
    for i, (x, y, s) in enumerate(((290, 198, 11), (330, 194, 8), (352, 212, 6), (312, 214, 5))):
        cv.line([(x, 183), (x, y - s)], C(0x9E9E9E), 0.6)
        for a in range(0, 180, 45):
            dx, dy = s * math.cos(math.radians(a)), s * math.sin(math.radians(a))
            cv.line([(x - dx, y - dy), (x + dx, y + dy)], C(0xE6C35C) if (i + ph) % 2 else C(0xFFE082), 1.5 if cv.hi else 1)
        cv.circ(x, y, 1.5, RED)
    for i, (x, y, s) in enumerate(SPOTS):
        if y > 240 or y < 100:
            star5(cv, x, y, s, GOLD if (i + ph) % 2 else WHITE)
        else:
            flake(cv, x, y, s, WHITE if (i + ph) % 3 else C(0x90A4B8))


def m_weihnachten(cv, ph):
    bulbs(cv, ph, LIGHTS)
    # tree
    if cv.hi:
        cv.glow(GX, 290, 30, C(0x2E7D32), 70)
    for y0, w0, w1, h in ((262, 6, 22, 14), (274, 10, 32, 15), (287, 14, 42, 17)):
        if cv.hi:
            cv.poly([(GX - w0 / 2, y0), (GX + w0 / 2, y0), (GX + w1 / 2, y0 + h), (GX - w1 / 2, y0 + h)], C(0x1B6E32))
            cv.poly([(GX, y0), (GX + w0 / 2, y0), (GX + w1 / 2, y0 + h), (GX + w1 / 6, y0 + h)], C(0x155A28))
            cv.line([(GX - w1 / 2, y0 + h - 0.5), (GX + w1 / 2, y0 + h - 0.5)], WHITE, 1.2)
        else:
            for k in range(h):
                w = int(w0 + (w1 - w0) * k / (h - 1)) // 2 * 2
                cv.rect(GX - w // 2, y0 + k, w, 1, C(0x1B6E32) if k % 4 else C(0x288C41))
    cv.rect(GX - 4, 304, 8, 11, C(0x6E4628))
    if cv.hi:
        cv.glow(GX, 258, 9, GOLD, 170)
        star5(cv, GX, 258, 6.5, GOLD if ph % 2 == 0 else C(0xFFEB96))
    else:
        sc = GOLD if ph % 2 == 0 else C(0xFFEB96)
        cv.rect(GX - 1, 253, 2, 11, sc)
        cv.rect(GX - 5, 257, 10, 2, sc)
        cv.line([(GX - 4, 254), (GX + 3, 261)], sc)
        cv.line([(GX + 3, 254), (GX - 4, 261)], sc)
    for i, (x, y) in enumerate(((-4, 270), (5, 280), (-9, 285), (9, 294), (-2, 297), (-15, 300), (15, 301))):
        c = LIGHTS[(i + ph + 1) % 4]
        cv.glow(GX + x, y, 4, c, 160)
        cv.circ(GX + x, y, 2, c)
    # parcels left, snowflakes everywhere
    for x, w, h, c, rb in ((92, 20, 16, RED, GOLD), (116, 22, 22, BLUE, WHITE), (142, 18, 13, GREEN, RED)):
        cv.rect(x, 228 - h, w, h, c)
        cv.rect(x + w / 2 - 1.5, 228 - h, 3, h, rb)
        cv.rect(x, 228 - h * 0.6, w, 3, rb)
        cv.poly([(x + w / 2, 228 - h), (x + w / 2 - 6, 228 - h - 5), (x + w / 2 - 6, 228 - h + 1)], rb)
        cv.poly([(x + w / 2, 228 - h), (x + w / 2 + 6, 228 - h - 5), (x + w / 2 + 6, 228 - h + 1)], rb)
    for i, (x, y, s) in enumerate(SPOTS + [(290, 196, 5), (330, 205, 4), (355, 190, 3), (305, 214, 3)]):
        flake(cv, x, y, s, WHITE if (i + ph) % 3 else C(0x90A4B8))


def firework(cv, x, y, rad, c, ph, k=0):
    grow = (0.55, 1.0, 0.8)[(ph + k) % 3]
    n = 12
    for i in range(n):
        a = math.radians(i * 360 / n + k * 15)
        r0, r1 = rad * grow * 0.35, rad * grow
        cv.line([(x + r0 * math.cos(a), y + r0 * math.sin(a)), (x + r1 * math.cos(a), y + r1 * math.sin(a))], c, 1)
        if cv.hi:
            cv.circ(x + r1 * math.cos(a), y + r1 * math.sin(a), 1, shade(c, 1.3))
    cv.glow(x, y, rad * grow, c, 80)


def m_silvester(cv, ph):
    for i, x in enumerate(range(0, 440, 44)):
        streamer(cv, x, 4.5, 44, 3, (GOLD, C(0xE0E0E0))[(i + ph) % 2], 1.5)
    # two champagne glasses clinking
    for sgn in (-1, 1):
        bx = GX + sgn * 9
        tilt = sgn * 10
        rim = [(bx - 7 + tilt * 0.3, 266), (bx + 7 + tilt * 0.3, 266)]
        cv.poly([rim[0], rim[1], (bx + 4, 292), (bx - 4, 292)], (220, 220, 220, 120) if cv.hi else C(0x9E9E9E))
        cv.poly([(bx - 6.5 + tilt * 0.3, 272), (bx + 6.5 + tilt * 0.3, 272), (bx + 3.6, 291), (bx - 3.6, 291)], C(0xFFD54F))
        cv.line([(bx, 292), (bx, 312)], C(0xE0E0E0), 1.5)
        cv.ell(bx, 314, 7, 2, C(0xE0E0E0))
        for k in range(3):
            cv.circ(bx + (k - 1) * 2, 286 - k * 5 - (ph % 2) * 2, 0.8, WHITE)
    star5(cv, GX, 262, 4, WHITE if ph % 2 == 0 else GOLD)
    firework(cv, 115, 202, 20, C(0xFF5252), ph, 0)
    firework(cv, 158, 190, 12, GOLD, ph, 1)
    firework(cv, 300, 200, 16, C(0x40C4FF), ph, 2)
    firework(cv, 345, 196, 13, C(0x69F0AE), ph, 1)
    pts = [(x, y, 2) for x, y, _ in SPOTS] + [(80 + 23 * k % 280, 152 + 5 * k % 12, 2) for k in range(18)]
    cols = [GOLD, WHITE, C(0xE0E0E0)]
    for i, (x, y, s) in enumerate(pts):
        c = cols[(i + ph) % 3]
        cv.rect(x - 1, y - 1, 2, 2, c)


# ---------------------------------------------------------------- variant B backdrops
# Only in variant B: baked into the seasonal background picture, so they may continue behind
# the values (dimmed there by BMASK) and fill the bottom band and the screen corners.
import random


def rnd_pts(n, seed, y0=0, y1=320):
    rg = random.Random(seed)
    return [(rg.uniform(2, 438), rg.uniform(y0, y1), rg.random()) for _ in range(n)]


def snowfall(cv, ph, n=80, seed=1):
    for x, y, k in rnd_pts(n, seed):
        y = (y + ph * (2 + 3 * k)) % 320
        if k > 0.8:
            flake(cv, x, y, 3.5, (235, 245, 255))
        else:
            cv.circ(x, y, 0.8 + 1.2 * k, (230, 240, 255, int(140 + 115 * k)))


def ground(cv, c, c2, y=244, bumps=9):
    pts = [(0, 320)]
    for i in range(0, 441, 4):
        pts.append((i, y + 4 * math.sin(i / 440 * math.pi * bumps)))
    pts.append((440, 320))
    cv.poly(pts, c)
    if c2:
        cv.line(pts[1:-1], c2, 1.2)


def meadow(cv, ph, flowers=True, seed=3):
    ground(cv, C(0x1B5E20), C(0x2E7D32), 246, 7)
    rg = random.Random(seed)
    for i in range(160):
        x = rg.uniform(0, 440)
        h = rg.uniform(5, 13)
        lean = rg.uniform(-3, 3) + (ph % 2) * 0.8
        cv.line([(x, 252), (x + lean, 252 - h)], (C(0x388E3C), C(0x43A047), C(0x66BB6A))[i % 3], 0.9)
    if flowers:
        cols = [C(0xF48FB1), WHITE, GOLD, C(0xCE93D8), C(0x81D4FA)]
        for i in range(26):
            flower(cv, rg.uniform(2, 438), rg.uniform(240, 250), 2.6, cols[i % 5])


def b_winter(cv, ph):
    for i, x in enumerate(range(2, 438, 7)):
        ln = (6, 13, 9, 16, 7, 11)[i % 6]
        cv.poly([(x, 0), (x + 5, 0), (x + 2.5, ln)], (200, 230, 250, 230))
    cv.rect(0, 0, 440, 3, WHITE)
    ground(cv, (236, 242, 250), (255, 255, 255), 242, 6)
    for x, h in ((6, 40), (434, 46), (14, 30)):
        fir(cv, x, 318 - h, h, h * 0.7, C(0x1B6E32), C(0x268C41), snow=True)
    snowfall(cv, ph, 90, 7)


def b_valentin(cv, ph):
    rg = random.Random(11)
    for i in range(34):
        x, y, s = rg.uniform(0, 440), rg.uniform(0, 320), rg.uniform(7, 20)
        heart(cv, x, y + (ph % 2), s, ((120, 20, 50), (160, 30, 80), (200, 60, 110))[i % 3])
    _, pts = garland_wire(0, 440, 88, 8, 0)
    cv.line(pts, C(0xF8BBD0), 1)
    for i, (x, y) in enumerate(pts[::2]):
        heart(cv, x, y + 4, 10, (RED, C(0xF48FB1), C(0xE91E63))[(i + ph) % 3])


def b_fasching(cv, ph):
    cols = [RED, GOLD, GREEN, BLUE, C(0xE040FB), C(0x00BCD4)]
    for i, x in enumerate(range(10, 440, 34)):
        streamer(cv, x, 0, 26 + (i % 3) * 8, 3, cols[i % 6], 1.6, vertical=True)
    rg = random.Random(5)
    for i in range(240):
        x, y = rg.uniform(0, 440), rg.uniform(0, 320)
        c = cols[(i + ph) % 6]
        a = rg.uniform(0, 180)
        dx, dy = 2.2 * math.cos(math.radians(a)), 2.2 * math.sin(math.radians(a))
        cv.line([(x - dx, y - dy), (x + dx, y + dy)], c, 1.6)


def b_fruehling(cv, ph):
    meadow(cv, ph)
    _, pts = garland_wire(0, 440, 55, 7, 0)
    cv.line(pts, C(0x43A047), 1.2)
    cols = [C(0xF48FB1), GOLD, WHITE, C(0xCE93D8), C(0x81D4FA)]
    for i, (x, y) in enumerate(pts[::2]):
        flower(cv, x, y + 2, 5, cols[(i + ph) % 5], GOLD if cols[(i + ph) % 5] != GOLD else C(0xE65100))
        cv.ell(x + 5, y + 4, 3, 1.5, C(0x66BB6A))
    butterfly(cv, 160, 30, 9, C(0xFFA726), ph)
    butterfly(cv, 300, 140, 8, C(0x29B6F6), ph + 1)


def b_ostern(cv, ph):
    meadow(cv, ph, flowers=False, seed=4)
    cols = [C(0xF48FB1), C(0x81D4FA), C(0xFFF59D), C(0xA5D6A7), C(0xCE93D8)]
    rg = random.Random(8)
    for i in range(18):
        egg(cv, rg.uniform(4, 436), rg.uniform(244, 252), 3.5, 5, cols[i % 5], (RED, BLUE, WHITE)[i % 3])
    _, pts = garland_wire(0, 440, 62, 6, 0)
    cv.line(pts, C(0xBDBDBD), 0.8)
    for i, (x, y) in enumerate(pts[1::2]):
        egg(cv, x, y + 7, 4, 6, cols[(i + ph) % 5], WHITE if i % 2 else RED)


def b_sommer(cv, ph):
    sx, sy = 96, 4
    cv.glow(sx, sy, 34, GOLD, 120)
    for k in range(16):
        a = math.radians(k * 22.5 + ph * 8)
        cv.line([(sx + 14 * math.cos(a), sy + 14 * math.sin(a)), (sx + 26 * math.cos(a), sy + 26 * math.sin(a))],
                C(0xFFD54F), 1.6)
    cv.circ(sx, sy, 12, C(0xFFC107))
    for k in range(4):
        y = 240 + k * 4
        pts = [(i * 2, y + 2 * math.sin((i + ph * 3 + k * 7) / 4)) for i in range(221)] + [(440, 320), (0, 320)]
        cv.poly(pts, (C(0x4FC3F7), C(0x29B6F6), C(0x0288D1), C(0x01579B))[k])
    for x, y in ((180, 22), (200, 30), (390, 16)):
        cv.arc(x - 4, y, 4, 200, 340, C(0xECEFF1), 1.2)
        cv.arc(x + 4, y, 4, 200, 340, C(0xECEFF1), 1.2)
    bunting(cv, [RED, GOLD, C(0x00BCD4), GREEN, C(0xFF7043), BLUE], 16, 12, ph)


def b_erntedank(cv, ph):
    ground(cv, C(0x5D4037), None, 250, 3)
    rg = random.Random(9)
    for i in range(110):
        x = rg.uniform(0, 440)
        wheat(cv, x, rg.uniform(232, 240), 16, (C(0xE0B84F), C(0xD4A13A), C(0xC8A951))[i % 3],
              lean=rg.uniform(-2, 2) + (ph % 2))
    for x in (8, 432):
        cv.line([(x, 320), (x, 262)], C(0x558B2F), 2)
        for k in range(14):
            a = math.radians(k * 360 / 14)
            cv.ell(x + 7 * math.cos(a), 262 + 7 * math.sin(a), 2.5, 2.5, C(0xFBC02D))
        cv.circ(x, 262, 4.5, C(0x5D4037))
    for i, x in enumerate(range(0, 440, 9)):
        wheat(cv, x + 4, 0, 14, (C(0xE0B84F), C(0xD4A13A))[i % 2], lean=2)


def b_herbst(cv, ph):
    rg = random.Random(12)
    for i in range(55):
        x, y = rg.uniform(0, 440), rg.uniform(0, 300)
        leaf(cv, x, (y + ph * 3) % 300, rg.uniform(3, 6), LEAF[i % 5], rg.uniform(0, 180) + ph * 20)
    ground(cv, C(0x4E342E), None, 248, 5)
    for i in range(70):
        leaf(cv, rg.uniform(0, 440), rg.uniform(244, 254), rg.uniform(3, 5), LEAF[i % 5], rg.uniform(0, 180))
    _, pts = garland_wire(0, 440, 55, 7, 0)
    cv.line(pts, C(0x6D4C41), 1.2)
    for i, (x, y) in enumerate(pts):
        leaf(cv, x, y + 3, 5, LEAF[(i + ph) % 5], 60 + i * 37 % 90)


def web(cv, cx, cy, rad, a0, a1, c):
    n = 6
    for k in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * k / n)
        cv.line([(cx, cy), (cx + rad * math.cos(a), cy + rad * math.sin(a))], c, 0.7)
    for rr in range(8, int(rad), 8):
        pts = [(cx + rr * math.cos(math.radians(a0 + (a1 - a0) * k / n)),
                cy + rr * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]
        cv.line(pts, c, 0.6)


def b_halloween(cv, ph):
    web(cv, 0, 0, 46, 0, 90, (190, 190, 190))
    web(cv, 440, 0, 46, 90, 180, (190, 190, 190))
    sy = 28 + (ph % 2) * 4
    cv.line([(410, 0), (410, sy - 4)], (190, 190, 190), 0.6)
    for k in range(4):
        for sgn in (-1, 1):
            cv.line([(410, sy), (410 + sgn * 7, sy - 4 + k * 3)], C(0x9E9E9E), 0.7)
    cv.ell(410, sy, 3.5, 4, C(0x424242))
    ground(cv, (40, 30, 60), None, 246, 5)
    for x in (10, 60, 380, 425):
        cv.rect(x - 6, 238, 12, 14, C(0x616161))
        cv.circ(x, 238, 6, C(0x616161))
        cv.rect(x - 1, 236, 2, 8, C(0x424242))
        cv.rect(x - 3, 239, 6, 2, C(0x424242))
    rg = random.Random(13)
    for i in range(12):
        bat(cv, rg.uniform(150, 360), rg.uniform(10, 150), rg.uniform(7, 12), (110, 60, 170), ph + i)
    for x in (10, 432):
        pumpkin(cv, x, 306, 8, C(0xEF6C00), face=True, ph=ph)


def b_martin(cv, ph):
    for x, y, k in rnd_pts(70, 21, 0, 240):
        if (int(k * 10) + ph) % 3:
            cv.circ(x, y, 0.6 + k, (255, 245, 200, int(110 + 140 * k)))
    ground(cv, (30, 30, 50), None, 248, 4)
    cols = [C(0xFF7043), GOLD, C(0xEF5350), C(0x66BB6A), C(0x42A5F5)]
    for i, x in enumerate(range(12, 440, 26)):
        lantern(cv, x, 240 - (i % 2) * 3, 4.5, cols[(i + ph) % 5], ph + i)
    _, pts = garland_wire(0, 440, 72, 6, 0)
    cv.line(pts, C(0x8D6E63), 1)
    for i, (x, y) in enumerate(pts[2::4]):
        lantern(cv, x, y + 6, 4.5, cols[(i + ph) % 5], ph + i, stick=False)


def fir_band(cv, sag):
    _, pts = garland_wire(0, 440, 55, sag, 0)
    for i, (x, y) in enumerate(pts):
        for a in range(-80, 260, 30):
            cv.line([(x, y + 2), (x + 6 * math.cos(math.radians(a)), y + 2 + 5 * math.sin(math.radians(a)))],
                    (C(0x1B5E20), C(0x2E7D32), C(0x388E3C))[(i + a // 30) % 3], 1.2)
    return pts


def b_advent(cv, ph):
    for x, y, k in rnd_pts(50, 31, 0, 240):
        star5(cv, x, y, 1.5 + 2 * k, (255, 236, 160, int(120 + 120 * k)) if (int(k * 7) + ph) % 3 else (255, 255, 255, 200))
    ground(cv, (236, 242, 250), WHITE, 244, 5)
    fir_band(cv, 8)
    for x in range(0, 441, 55):
        cv.poly([(x, 5), (x - 8, 0), (x - 8, 10)], RED)
        cv.poly([(x, 5), (x + 8, 0), (x + 8, 10)], RED)
        cv.circ(x, 5, 2.2, C(0xB71C1C))
        cv.line([(x, 6), (x - 4, 16)], RED, 2)
        cv.line([(x, 6), (x + 4, 16)], RED, 2)


def b_weihnachten(cv, ph):
    ground(cv, (236, 242, 250), WHITE, 244, 6)
    snowfall(cv, ph, 80, 17)
    for x, h in ((6, 44), (432, 50)):
        fir(cv, x, 316 - h, h, h * 0.7, C(0x1B6E32), C(0x268C41), snow=True)
    pts = fir_band(cv, 9)
    for i, (x, y) in enumerate(pts[1::2]):
        c = LIGHTS[(i + ph) % 4]
        cv.glow(x, y + 7, 7, c, 170)
        cv.ell(x, y + 7, 2.5, 3.2, c)


def b_silvester(cv, ph):
    for k, (x, y, rad, c) in enumerate(((180, 60, 44, C(0xFF5252)), (320, 40, 36, GOLD), (60, 210, 26, C(0x40C4FF)),
                                       (260, 120, 30, C(0x69F0AE)), (400, 140, 28, C(0xE040FB)))):
        grow = (0.55, 1.0, 0.8)[(ph + k) % 3]
        for i in range(24):
            a = math.radians(i * 15 + k * 7)
            r0, r1 = rad * grow * 0.3, rad * grow
            cv.line([(x + r0 * math.cos(a), y + r0 * math.sin(a)),
                     (x + r1 * math.cos(a), y + r1 * math.sin(a) + 3 * grow)], c, 1.1)
            cv.circ(x + r1 * math.cos(a), y + r1 * math.sin(a) + 3 * grow, 1.1, shade(c, 1.3))
        cv.glow(x, y, rad * grow, c, 70)
    for x, y, k in rnd_pts(60, 41):
        if (int(k * 9) + ph) % 3 == 0:
            star5(cv, x, y, 1.5 + 2 * k, GOLD)
    for i, x in enumerate(range(0, 440, 40)):
        streamer(cv, x + 6, 0, 24 + (i % 3) * 6, 3, (GOLD, C(0xE0E0E0))[i % 2], 1.4, vertical=True)


BACK = {"winter": b_winter, "valentin": b_valentin, "fasching": b_fasching, "fruehling": b_fruehling,
        "ostern": b_ostern, "sommer": b_sommer, "erntedank": b_erntedank, "herbst": b_herbst,
        "halloween": b_halloween, "martin": b_martin, "advent": b_advent, "weihnachten": b_weihnachten,
        "silvester": b_silvester}


# ---------------------------------------------------------------- calendar
def easter(y):
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mo = (h + l - 7 * m + 114) // 31
    return dt.date(y, mo, (h + l - 7 * m + 114) % 31 + 1)


def first_advent(y):
    xmas = dt.date(y, 12, 25)
    sun4 = xmas - dt.timedelta(days=xmas.weekday() + 1)  # last Sunday before 25.12.
    return sun4 - dt.timedelta(weeks=3)


def erntedank(y):
    oct1 = dt.date(y, 10, 1)
    return oct1 + dt.timedelta(days=(6 - oct1.weekday()) % 7)


def motif_for(day):
    y = day.year
    e = easter(y)
    if (day.month, day.day) in ((12, 31), (1, 1)):
        return "silvester"
    if day >= dt.date(y, 12, 24) or day <= dt.date(y, 1, 6):
        return "weihnachten"
    if first_advent(y) <= day <= dt.date(y, 12, 23):
        return "advent"
    if (day.month, day.day) == (2, 14):
        return "valentin"
    if e - dt.timedelta(days=52) <= day <= e - dt.timedelta(days=47):
        return "fasching"
    if e - dt.timedelta(days=7) <= day <= e + dt.timedelta(days=1):
        return "ostern"
    ed = erntedank(y)
    if ed <= day <= ed + dt.timedelta(days=6):
        return "erntedank"
    if dt.date(y, 10, 24) <= day <= dt.date(y, 10, 31):
        return "halloween"
    if dt.date(y, 11, 4) <= day <= dt.date(y, 11, 11):
        return "martin"
    if day.month in (1, 2):
        return "winter"
    if day.month in (3, 4, 5):
        return "fruehling"
    if day.month in (6, 7, 8):
        return "sommer"
    return "herbst"


MOTIFS = [  # key, title, when (text), draw
    ("winter", "Winter", "7. Januar bis Ende Februar", m_winter),
    ("valentin", "Valentinstag", "14. Februar", m_valentin),
    ("fasching", "Fasching", "Weiberfastnacht bis Faschingsdienstag (nach Ostern berechnet)", m_fasching),
    ("fruehling", "Frühling", "März bis Mai", m_fruehling),
    ("ostern", "Ostern", "Palmsonntag bis Ostermontag", m_ostern),
    ("sommer", "Sommer", "Juni bis August", m_sommer),
    ("erntedank", "Erntedank", "1. Sonntag im Oktober und die Woche danach", m_erntedank),
    ("herbst", "Herbst", "September bis November (außerhalb der Feste)", m_herbst),
    ("halloween", "Halloween", "24. bis 31. Oktober", m_halloween),
    ("martin", "St. Martin", "4. bis 11. November", m_martin),
    ("advent", "Advent", "1. Advent bis 23. Dezember, Kerzen nach Adventssonntagen", m_advent),
    ("weihnachten", "Weihnachten", "24. Dezember bis 6. Januar (wie in 0.5.3, mit Geschenken)", m_weihnachten),
    ("silvester", "Silvester", "31. Dezember und 1. Januar", m_silvester),
]


# ---------------------------------------------------------------- output
STATE = dict(pv=7400, charge=11000, max_kw=11, charging=True, phases=3, batt_soc=65, car_soc=42,
             mode=1, vehicle="Zoe", limit="80 %", limit_set=True)


def deco_layer(fn, hi, ph):
    cv = Canvas(hi)
    fn(cv, ph)
    return cv.layer()


def runs(layer):
    """Number of horizontal single-colour runs (= fill commands for variant A)."""
    px = layer.load()
    n = 0
    for y in range(r.H):
        prev = None
        for x in range(r.W):
            p = px[x, y]
            cur = p[:3] if p[3] else None
            if cur is not None and cur != prev:
                n += 1
            prev = cur
    return n


ORIG_BG = r.background


def frame(key, fn, hi, ph):
    if not hi:   # A: drawn over the finished screen, only in free black areas
        base = r.render_preview(STATE).convert("RGBA")
        img = Image.alpha_composite(base, deco_layer(fn, False, ph))
        return img.crop((0, 0, r.VW, r.H)).convert("RGB")
    # B: backdrop + motif baked into pictures 0/1, the firmware draws the values over them
    cv = Canvas(True)
    BACK[key](cv, ph)
    # below y 254 only the screen corners: captions and the motif in the gap stay on black
    cv.rect(20, 254, 410, 66, (0, 0, 0, 0))
    back = cv.layer(BMASK)
    front = deco_layer(fn, True, ph)

    def seasonal(active):
        img = Image.alpha_composite(ORIG_BG(active).convert("RGBA"), back)
        return Image.alpha_composite(img, front).convert("RGB")
    r.background = seasonal
    try:
        img = r.render_preview(STATE)
    finally:
        r.background = ORIG_BG
    return img.crop((0, 0, r.VW, r.H))


def main():
    stats = {}
    sheet = {v: Image.new("RGB", (r.VW * 4 + 30, r.H * 4 + 30), (24, 24, 24)) for v in "AB"}
    for idx, (key, title, when, fn) in enumerate(MOTIFS):
        for v, hi in (("A", False), ("B", True)):
            frames = [frame(key, fn, hi, ph) for ph in range(3)]
            big = [f.resize((f.width * 2, f.height * 2), Image.NEAREST if not hi else Image.LANCZOS) for f in frames]
            pal = [b.convert("P", palette=Image.ADAPTIVE, colors=255) for b in big]
            pal[0].save(OUT / f"{v}-{key}.gif", save_all=True, append_images=pal[1:], duration=700, loop=0)
            big[0].save(OUT / f"{v}-{key}.png")
            sx, sy = (idx % 4) * (r.VW + 10), (idx // 4) * (r.H + 10)
            sheet[v].paste(frames[0], (sx, sy))
        lay = deco_layer(fn, False, 0)
        stats[key] = runs(lay)
    for v in "AB":
        sheet[v].save(OUT / f"uebersicht-{v}.png")
    return stats


if __name__ == "__main__":
    st = main()
    for k, n in st.items():
        print(f"{k:12s} {n:5d} fills  ~{n * 22 / 1024:.1f} KB")
    y = 2027
    d = dt.date(y, 1, 1)
    last = None
    while d.year == y:
        m = motif_for(d)
        if m != last:
            print(d.isoformat(), m)
            last = m
        d += dt.timedelta(days=1)
