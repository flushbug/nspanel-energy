"""
Full-screen scenes for a new display TFT (pictures of the TFT).

Unlike variant B in seasons.py (clip art on black) the whole visible area is one picture:
sky with gradient, landscape, light sources. The upper middle stays dark so the values are
readable; the firmware would crop every text and column from the scene's picture.

Run:  python tools/scenes.py      -> out/saison/scene-<name>.png (picture for the TFT),
                                     scene-<name>-vorschau.png, scenes-vorschau.png
"""
import math
import multiprocessing
import random
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render as r

OUT = r.OUT / "saison"
S = 4
W, H = r.W, r.H
LIGHT = (222, 228, 238)      # captions and secondary values on a picture


def C(v): return ((v >> 16) & 255, (v >> 8) & 255, v & 255)


def mix(a, b, t): return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


class Scene:
    def __init__(self, stops):
        """stops: [(y, colour)] vertical sky gradient."""
        self.img = Image.new("RGB", (W * S, H * S))
        d = ImageDraw.Draw(self.img)
        for y in range(H * S):
            yy = y / S
            for (y0, c0), (y1, c1) in zip(stops, stops[1:]):
                if y0 <= yy <= y1:
                    d.line([(0, y), (W * S, y)], fill=mix(c0, c1, (yy - y0) / (y1 - y0)))
                    break

    def paint(self, fn, blur=0.0, a=1.0, add=False):
        """fn(draw, P) draws on a layer; P scales points. add: light (screen blend)."""
        lay = Image.new("RGBA", self.img.size, (0, 0, 0, 0))
        fn(ImageDraw.Draw(lay), lambda *p: [(x * S, y * S) for x, y in p])
        if blur:
            pm = Image.merge("RGB", lay.split()[:3])       # keep the colour, blur only alpha
            al = lay.getchannel("A").filter(ImageFilter.GaussianBlur(blur * S))
            full = Image.new("RGB", lay.size, next((c[:3] for n, c in (lay.getcolors(1 << 24) or []) if c[3]), (0, 0, 0)))
            lay = Image.merge("RGBA", (*(full if add else pm.filter(ImageFilter.GaussianBlur(blur * S))).split(), al))
            if not add:
                lay = Image.merge("RGBA", (*full.split(), al))
        al = lay.getchannel("A").point(lambda v: int(v * a))
        if add:
            light = Image.composite(lay.convert("RGB"), Image.new("RGB", lay.size), al)
            self.img = ImageChops.screen(self.img, light)
        else:
            self.img.paste(lay.convert("RGB"), (0, 0), al)

    def poly(self, pts, c, **k): self.paint(lambda d, P: d.polygon(P(*pts), fill=c), **k)

    def ell(self, x, y, rx, ry, c, **k):
        self.paint(lambda d, P: d.ellipse(P((x - rx, y - ry), (x + rx, y + ry)), fill=c), **k)

    def glow(self, x, y, rad, c, a=0.8):
        self.ell(x, y, rad * 0.5, rad * 0.5, c, blur=rad * 0.35, a=a, add=True)

    def ridge(self, base, amp, c, seed, c2=None, freq=1.0, depth=60):
        """Hill line; c2: shaded towards the bottom."""
        rg = random.Random(seed)
        w = [(rg.uniform(.5, 1.0) * freq * k, rg.uniform(0, 6.3), 1 / k) for k in (1, 2, 4, 7)]
        f = lambda x: base + amp * sum(g * math.sin(x / 70 * q + p) for q, p, g in w) / 1.6
        pts = [(x, f(x)) for x in range(-2, W + 3, 2)]
        self.poly([(-2, H)] + pts + [(W + 2, H)], c)
        if c2:
            for k in range(12):
                t = (k + 1) / 12
                self.poly([(-2, H)] + [(x, y + t * depth) for x, y in pts] + [(W + 2, H)], mix(c, c2, t))
        return f

    def stars(self, n, seed, ymax, avoid=True):
        rg = random.Random(seed)

        def fn(d, P):
            for _ in range(n):
                x, y, q = rg.uniform(0, 440), rg.uniform(0, ymax), rg.uniform(.25, .8)
                if avoid and 170 < x < 370 and 12 < y < 145 and rg.random() < .75:
                    continue
                d.ellipse(P((x - q, y - q), (x + q, y + q)), fill=(255, 255, 255, rg.randint(70, 220)))
        self.paint(fn)

    def picture(self):
        """480x320, dithered to RGB565 so dark gradients do not band."""
        img = calm(self.img.resize((W, H), Image.LANCZOS))
        rg = random.Random(1)
        px = img.load()
        for y in range(H):
            for x in range(W):
                c = px[x, y]
                n = rg.random() - .5
                r5, g6, b5 = (max(0, min(m, int(v * m / 255 + .5 + n))) for v, m in zip(c, (31, 63, 31)))
                px[x, y] = (r5 * 255 // 31, g6 * 255 // 63, b5 * 255 // 31)
        return img


def p95(img, box):
    """Relative luminance (WCAG) of the bright parts of an area."""
    f = lambda v: v / 255 / 12.92 if v <= 10 else ((v / 255 + .055) / 1.055) ** 2.4
    raw = img.crop(box).convert("RGB").tobytes()
    ls = sorted(.2126 * f(raw[i]) + .7152 * f(raw[i + 1]) + .0722 * f(raw[i + 2]) for i in range(0, len(raw), 3))
    return ls[int(len(ls) * .95)]


def calm(img):
    """Darken the areas behind the texts, only as far as each scene needs it."""
    # area, highest luminance (contrast 3:1 for the big green value, 4.5:1 for the small texts), edge, blur
    zones = [((170, 94, 365, 142), .066, 20, 0)] + \
            [(z, .108, 12 if z == VEH else 7, 0 if z == VEH else 1.4) for z in SMALL]
    for box, limit, edge, blur in zones:
        m = Image.new("L", img.size)
        x0, y0, x1, y1 = box
        ImageDraw.Draw(m).rounded_rectangle([x0 - edge, y0 - edge, x1 + edge, y1 + edge], edge * 1.5, fill=255)
        m = m.filter(ImageFilter.GaussianBlur(edge * .8))
        for _ in range(6):
            now = p95(img, box)
            if now <= limit:
                break
            k = max(.45, (limit / now) ** .45 * .97)
            soft = (img.filter(ImageFilter.GaussianBlur(blur)) if blur else img).point(lambda v: int(v * k))
            img = Image.composite(soft, img, m)
            blur = 0
    for box in SMALL:
        img = dim_spots(img, box)
    return img


def luminance(img):
    v = np.asarray(img.convert("RGB"), dtype=float) / 255
    return np.where(v <= .04, v / 12.92, ((v + .055) / 1.055) ** 2.4) @ np.array([.2126, .7152, .0722])


def dim_spots(img, box, limit=.115):
    """Dim single bright things (window, ear of corn, branch) that would sit right behind one digit."""
    x0, y0, x1, y1 = box
    m = Image.new("L", img.size)
    ImageDraw.Draw(m).rounded_rectangle([x0 - 4, y0 - 4, x1 + 4, y1 + 4], 6, fill=255)
    m = np.asarray(m.filter(ImageFilter.GaussianBlur(2)), dtype=float) / 255
    for _ in range(4):
        gain = np.minimum(1, (limit * 1.04 / np.maximum(luminance(img), 1e-4)) ** .42)
        g = Image.fromarray((gain * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(.4))
        k = 1 - m * (1 - np.asarray(g, dtype=float) / 255)
        img = Image.fromarray((np.asarray(img.convert("RGB"), dtype=float) * k[..., None]).astype("uint8"))
    return img


VEH = (112, 231, 328, 251)     # room for a long vehicle name
KWH = (346, 222, 438, 242)     # car without SoC: "19,9 kWh" needs the whole box, "42 %" only its middle
SMALL = ((10, 222, 66, 242), KWH, VEH, (75, 256, 145, 276), (293, 256, 387, 276))


def behind_text(x, y):
    return any(x0 - 4 < x < x1 + 2 and y0 - 5 < y < y1 + 2 for x0, y0, x1, y1 in SMALL)


# ---------------------------------------------------------------- building blocks
def fir(sc, x, base, h, c, snow=None):
    """Layered fir; snow: colour of the snow on the branches."""
    def fn(d, P):
        d.rectangle(P((x - h * .03, base - h * .1), (x + h * .03, base)), fill=mix(c, (30, 18, 10), .6))
        for k in range(5):
            t0, t1 = base - h + k * h * .155, base - h + (k + 1.9) * h * .155
            w = h * (.09 + .062 * k)
            col = mix(c, (0, 0, 0), .05 * (4 - k))
            d.polygon(P((x, t0), (x + w * .5, t0 + (t1 - t0) * .62), (x + w, t1), (x + w * .35, t1 - h * .02),
                        (x, t1 + h * .012), (x - w * .35, t1 - h * .02), (x - w, t1),
                        (x - w * .5, t0 + (t1 - t0) * .62)), fill=col)
            if snow:
                d.polygon(P((x, t0), (x + w * .5, t0 + (t1 - t0) * .62), (x + w, t1), (x + w * .45, t1 - h * .05),
                            (x + w * .1, t1 - h * .035), (x - w * .3, t1 - h * .075), (x - w * .5, t0 + (t1 - t0) * .62)),
                          fill=snow)
    sc.paint(fn)


def cottage(sc, x, y, w, wall, roof, snow=None):
    h = w * .5
    win = C(0xFFC65C)
    sc.glow(x + w * .5, y - h * .4, w * 1.5, C(0xFF9A30), .5)

    def fn(d, P):
        d.rectangle(P((x, y - h), (x + w, y)), fill=wall)
        d.rectangle(P((x + w * .72, y - h * 2.0), (x + w * .84, y - h * 1.2)), fill=mix(roof, (0, 0, 0), .2))
        d.polygon(P((x - w * .12, y - h * .95), (x + w * .5, y - h * 1.95), (x + w * 1.12, y - h * .95)), fill=roof)
        if snow:
            d.polygon(P((x - w * .14, y - h * .93), (x + w * .5, y - h * 2.06), (x + w * 1.14, y - h * .93),
                        (x + w * .98, y - h * 1.0), (x + w * .5, y - h * 1.72), (x + w * .02, y - h * 1.0)), fill=snow)
            d.rectangle(P((x + w * .70, y - h * 2.08), (x + w * .86, y - h * 1.95)), fill=snow)
        d.rectangle(P((x + w * .42, y - h * .62), (x + w * .60, y)), fill=C(0x3A2015))
        for wx in (.12, .72):
            d.rectangle(P((x + w * wx, y - h * .66), (x + w * (wx + .18), y - h * .28)), fill=win)
            d.line(P((x + w * (wx + .09), y - h * .66), (x + w * (wx + .09), y - h * .28)), fill=C(0x5A3416), width=S // 2)
            d.line(P((x + w * wx, y - h * .47), (x + w * (wx + .18), y - h * .47)), fill=C(0x5A3416), width=S // 2)
    sc.paint(fn)


# ---------------------------------------------------------------- scenes
def weihnachten():
    sc = Scene([(0, C(0x050A1C)), (120, C(0x0B1836)), (200, C(0x1C3258)), (320, C(0x2A4670))])
    sc.stars(150, 3, 165)
    sc.glow(74, 62, 46, C(0x8FA9D8), .5)
    sc.ell(74, 62, 9, 9, C(0xF3EFD8))
    sc.ell(71, 59, 2.0, 1.6, C(0xDAD5BC))
    sc.ell(77, 65, 1.4, 1.2, C(0xDAD5BC))
    sc.ridge(182, 15, C(0x20365C), 11, C(0x2B4670), 1.3)
    sc.ridge(204, 8, C(0x2C4871), 5, C(0x3F6190), 1.0)
    rg = random.Random(4)
    for i in range(46):
        x = i * 10 + rg.uniform(-4, 4)
        fir(sc, x, 217 + rg.uniform(-3, 5), rg.uniform(15, 27), C(0x142B47))
    f = sc.ridge(226, 6, C(0x7F9CC6), 8, C(0x2C4A78), .8, 34)   # dark towards the captions
    cottage(sc, 291, f(305) + 5, 34, C(0x5B3A26), C(0x3A2418), C(0xDDE8F8))
    for x, h in ((84, 46), (106, 34), (152, 40), (272, 30), (337, 28)):
        fir(sc, x, f(x) + 6, h, C(0x1B4A3A), C(0xC4D6EE))
    # decorated tree in the gap between the cards
    sc.ell(225, 317, 26, 5, C(0x6F8CB8))
    fir(sc, 225, 317, 62, C(0x1F6B3C), None)
    for i, (dx, y) in enumerate(((-2, 270), (5, 277), (-7, 281), (9, 288), (-1, 290), (-12, 295), (13, 300), (3, 302), (-6, 306))):
        c = [C(0xFF4A3D), C(0xFFD24A), C(0x6CC8FF), C(0xFFB0E0)][i % 4]
        sc.glow(225 + dx, y, 7, c, .7)
        sc.ell(225 + dx, y, 1.5, 1.5, c)
    sc.glow(225, 256, 20, C(0xFFD860), .9)
    pts = []
    for k in range(10):
        a, q = math.radians(-90 + 36 * k), 5.2 if k % 2 == 0 else 2.2
        pts.append((225 + q * math.cos(a), 257 + q * math.sin(a)))
    sc.poly(pts, C(0xFFE27A))
    flakes(sc, 170, 9)
    return sc


def flakes(sc, n, seed):
    rg = random.Random(seed)

    def fn(d, P):
        for _ in range(n):
            x, y, q = rg.uniform(0, 440), rg.uniform(0, 320), rg.uniform(.4, 1.5)
            text = 170 < x < 370 and 12 < y < 145
            d.ellipse(P((x - q, y - q), (x + q, y + q)), fill=(255, 255, 255, 60 if text else rg.randint(120, 230)))
    sc.paint(fn, blur=0)


def halloween():
    sc = Scene([(0, C(0x0A0614)), (110, C(0x1E0F33)), (190, C(0x4A1F4A)), (235, C(0x8A3A2E)), (320, C(0x3A1620))])
    sc.stars(80, 5, 120)
    sc.glow(343, 192, 95, C(0xFF9A3C), .55)
    sc.ell(343, 192, 20, 20, C(0xF6D18A))
    for x, y, q in ((336, 186, 4), (350, 198, 3), (348, 184, 2)):
        sc.ell(x, y, q, q, C(0xE2B96E))
    sc.ridge(210, 9, C(0x33173A), 21, C(0x241029), 1.2)
    f = sc.ridge(230, 6, C(0x180B1E), 7, C(0x0E0612), .9)

    def castle(d, P):   # silhouette with lit windows on the left hill
        c = C(0x120818)
        for x, y, w in ((92, 196, 16), (108, 206, 30), (138, 190, 14)):
            d.rectangle(P((x, y), (x + w, 236)), fill=c)
            d.polygon(P((x - 3, y), (x + w / 2, y - (20 if w < 20 else 7)), (x + w + 3, y)), fill=c)
        for x, y in ((98, 204), (143, 198), (114, 213), (127, 213)):
            d.rectangle(P((x, y), (x + 3.4, y + 5.5)), fill=C(0xFFB43C))
    sc.glow(122, 210, 60, C(0xFF7A20), .35)
    sc.paint(castle)

    def tree(d, P):     # bare tree in front of the moon
        def br(x, y, a, l, w):
            if l < 3:
                return
            x2, y2 = x + l * math.cos(a), y + l * math.sin(a)
            d.line(P((x, y), (x2, y2)), fill=C(0x10070F), width=max(1, int(w * S)))
            for da, k in ((-.5, .72), (.42, .68), (.05, .5)):
                br(x2, y2, a + da, l * k, w * .62)
        br(306, 240, -1.65, 17, 3.2)
    sc.paint(tree)

    def bats(d, P):
        for x, y, s in ((150, 160, 6), (276, 192, 7), (170, 178, 4), (82, 74, 5), (145, 82, 4), (322, 176, 5)):
            d.polygon(P((x - s * 2, y - s * .5), (x - s, y - s * .2), (x - s * .3, y - s * .5), (x, y - s * .15),
                        (x + s * .3, y - s * .5), (x + s, y - s * .2), (x + s * 2, y - s * .5), (x + s * 1.2, y + s * .5),
                        (x + s * .5, y + s * .2), (x, y + s * .8), (x - s * .5, y + s * .2), (x - s * 1.2, y + s * .5)),
                      fill=C(0x0B0510))
    sc.paint(bats)
    for x in range(0, 441, 40):   # ground fog
        sc.ell(x, 246 + (x // 40 % 3) * 4, 46, 5, C(0x8E6C92), blur=6, a=.28)
    pumpkin(sc, 225, 293, 21)
    pumpkin(sc, 9, 300, 10)
    pumpkin(sc, 434, 296, 9)
    return sc


def pumpkin(sc, x, y, q):
    sc.glow(x, y, q * 3.2, C(0xFF7A1A), .55)

    def fn(d, P):
        d.polygon(P((x - q * .12, y - q * .7), (x - q * .02, y - q * 1.2), (x + q * .25, y - q * 1.15), (x + q * .14, y - q * .7)), fill=C(0x4F5B22))
        for dx, k, c in ((-.58, .5, 0xB9480A), (.58, .5, 0xB9480A), (-.32, .55, 0xD85A0C), (.32, .55, 0xD85A0C), (0, .45, 0xF07A1C)):
            d.ellipse(P((x + (dx - k) * q, y - q * .8), (x + (dx + k) * q, y + q * .85)), fill=C(c))
        g = C(0xFFE37A)
        for m in (-1, 1):
            d.polygon(P((x + m * q * .62, y - q * .12), (x + m * q * .18, y - q * .10), (x + m * q * .36, y - q * .48)), fill=g)
        d.polygon(P((x - q * .7, y + q * .15), (x - q * .4, y + q * .3), (x - q * .28, y + q * .18), (x, y + q * .36), (x + q * .28, y + q * .18),
                    (x + q * .4, y + q * .3), (x + q * .7, y + q * .15), (x + q * .32, y + q * .62), (x + q * .1, y + q * .5), (x - q * .1, y + q * .62),
                    (x - q * .36, y + q * .58)), fill=g)
    sc.paint(fn)


def sommer():
    sc = Scene([(0, C(0x0C1236)), (100, C(0x2A2152)), (165, C(0x6B3558)), (206, C(0xC8643F)), (212, C(0xE08A48)), (320, C(0x102A48))])
    sc.stars(50, 8, 70)
    sc.glow(322, 206, 120, C(0xFFB04A), .6)
    sc.ell(322, 204, 17, 17, C(0xFFE3A0))
    for x, y, rx in ((110, 172, 40), (140, 178, 30), (340, 176, 44), (300, 182, 26), (60, 184, 30)):
        sc.ell(x, y, rx, 2.6, C(0xE58A62), blur=2, a=.5)

    def sea(d, P):
        for y in range(212 * S, H * S):
            t = (y / S - 212) / 108
            d.line([(0, y), (W * S, y)], fill=mix(C(0x9A4F55), C(0x0E2A4A), min(1, t * 2.1)))
    sc.paint(sea)
    rg = random.Random(6)

    def glitter(d, P):
        for _ in range(150):
            t = rg.random() ** 1.3
            y = 214 + t * 100
            x = 322 + rg.gauss(0, 7 + t * 24)
            w = rg.uniform(2, 5 + 8 * t)
            d.line(P((x - w, y), (x + w, y)), fill=C(0xFFC878) + (int(200 * (1 - t * .75)),), width=max(1, int(S * .7)))
        for _ in range(170):
            x, y = rg.uniform(0, 440), rg.uniform(216, 320)
            d.line(P((x - 5, y), (x + 5, y)), fill=(255, 190, 170, 34), width=max(1, S // 2))
    sc.paint(glitter)

    def boat(d, P):
        d.polygon(P((101, 224), (141, 224), (134, 231), (107, 231)), fill=C(0x3A1D26))
        d.line(P((120, 224), (120, 187)), fill=C(0x2A1520), width=S)
        d.polygon(P((122, 189), (122, 221), (140, 221)), fill=C(0xF6D9BE))
        d.polygon(P((118, 194), (118, 221), (104, 221)), fill=C(0xE0774E))
        for k in range(5):
            d.line(P((108 + k * 2, 234 + k * 2.4), (132 - k * 2, 234 + k * 2.4)), fill=C(0xF0B090) + (110 - k * 18,), width=S // 2)
    sc.paint(boat)
    # beach with palm in the gap between the cards
    sc.ell(225, 324, 46, 14, C(0xC99763))
    sc.ell(225, 326, 42, 12, C(0xE0B47E))

    def palm(d, P):
        tr = [(221 + 5 * math.sin(k / 9), 315 - k * 1.9) for k in range(22)]
        for k in range(21):
            d.line(P(tr[k], tr[k + 1]), fill=mix(C(0x6A4028), C(0x8A5A38), k % 2), width=int((3.6 - k * .07) * S))
        tx, ty = tr[-1]
        for a, l in ((-168, 20), (-140, 18), (-105, 13), (-70, 13), (-38, 18), (-10, 20), (20, 16), (160, 16)):
            a = math.radians(a)
            top = [(tx + l * q * math.cos(a), ty + l * q * math.sin(a) + 9 * q * q) for q in [i / 10 for i in range(11)]]
            low = [(px, py + 4.2 * math.sin(math.pi * i / 10) + (1.2 if i % 2 else 0)) for i, (px, py) in enumerate(top)]
            d.polygon(P(*(top + low[::-1])), fill=C(0x1E6B45))
            d.line(P(*top), fill=C(0x58A868), width=max(1, S // 2))
        for dx in (-2, 2):
            d.ellipse(P((tx + dx - 1.8, ty + .5), (tx + dx + 1.8, ty + 4.1)), fill=C(0x5A3420))
    sc.paint(palm)
    return sc


# ---------------------------------------------------------------- more building blocks
def crown(sc, x, y, q, cols, seed, n=60):
    """Round tree crown made of many leaves clusters, lit from the upper left."""
    rg = random.Random(seed)

    def fn(d, P):
        blobs = []
        for _ in range(n):
            a, t = rg.uniform(0, 6.28), rg.random() ** .5
            blobs.append((x + q * t * math.cos(a), y + q * .82 * t * math.sin(a), rg.uniform(.13, .27) * q))
        blobs.sort(key=lambda b: b[0] * .4 + b[1] * -1)
        d.ellipse(P((x - q * .9, y - q * .72), (x + q * .9, y + q * .75)), fill=mix(cols[0], (0, 0, 0), .35))
        for bx, by, bq in sorted(blobs, key=lambda b: -((b[0] - x) + (b[1] - y))):
            t = max(0, min(1, .5 - ((bx - x) * .5 + (by - y)) / (2 * q)))
            c = mix(cols[0], cols[-1], t) if len(cols) == 2 else cols[min(len(cols) - 1, int(t * len(cols)))]
            d.ellipse(P((bx - bq, by - bq), (bx + bq, by + bq)), fill=mix(c, (0, 0, 0), rg.uniform(0, .16)))
    sc.paint(fn)


def trunk(sc, x, y0, y1, w, c):
    sc.poly([(x - w * .35, y0), (x + w * .35, y0), (x + w * .5, y1 - 2), (x + w * .9, y1), (x - w * .9, y1), (x - w * .5, y1 - 2)], c)


def grass(sc, f, c1, c2, seed, n=420, h=6, y1=60):
    """Blades on the hill line f and below it."""
    rg = random.Random(seed)

    def fn(d, P):
        for _ in range(n):
            x = rg.uniform(-3, 443)
            y = f(x) + rg.random() ** 2 * y1
            l = h * rg.uniform(.5, 1.2)
            d.line(P((x, y + 1), (x + rg.uniform(-1.6, 1.6), y - l)), fill=mix(c1, c2, rg.random()), width=max(1, int(S * .7)))
    sc.paint(fn)


def blossom(d, P, x, y, q, c, mid=(255, 210, 90), n=5):
    for k in range(n):
        a = 6.283 * k / n + x
        px, py = x + q * .62 * math.cos(a), y + q * .62 * math.sin(a)
        d.ellipse(P((px - q * .5, py - q * .5), (px + q * .5, py + q * .5)), fill=mix(c, (0, 0, 0), .06 * (k % 2)))
    d.ellipse(P((x - q * .32, y - q * .32), (x + q * .32, y + q * .32)), fill=mid)


def flowers(sc, f, cols, seed, n, y1=26, q=(1.4, 2.8)):
    rg = random.Random(seed)

    def fn(d, P):
        for i in range(n):
            x, t = rg.uniform(0, 440), rg.random()
            y = f(x) + t * y1 - 3
            if any(x0 - 5 < x < x2 + 5 and y0 - 4 < y < y2 + 4 for x0, y0, x2, y2 in
                   (VEH, (0, 222, 66, 244), (346, 222, 440, 244), (75, 256, 145, 276), (293, 256, 387, 276))):
                continue                # not behind the small texts
            blossom(d, P, x, y, q[0] + (q[1] - q[0]) * t, cols[i % len(cols)])
    sc.paint(fn)


def tulip(sc, x, y, h, c, lean=0):
    tx, ty = x + lean, y - h

    def fn(d, P):
        d.line(P((x, y), (x + lean * .3, y - h * .5), (tx, ty)), fill=C(0x3F8F4C), width=int(1.6 * S), joint="curve")
        for m in (-1, 1):
            d.polygon(P((x, y), (x + m * 5, y - h * .28), (x + m * 6.5, y - h * .58), (x + m * 2, y - h * .3)), fill=mix(C(0x2E7D3E), C(0x5BB565), .5 + m * .3))
        q = 5.2
        d.polygon(P((tx - q, ty - 6), (tx - q * .55, ty - 3), (tx, ty - 8.5), (tx + q * .55, ty - 3), (tx + q, ty - 6),
                    (tx + q * .9, ty + 1.5), (tx + q * .4, ty + 4.2), (tx - q * .4, ty + 4.2), (tx - q * .9, ty + 1.5)), fill=c)
        d.polygon(P((tx - q * .5, ty - 3), (tx, ty - 8.5), (tx + q * .5, ty - 3), (tx + q * .3, ty + 3.8), (tx - q * .3, ty + 3.8)), fill=mix(c, (255, 255, 255), .22))
    sc.paint(fn)


def egg(sc, x, y, q, c, band, tilt=0):
    lay = Image.new("RGBA", (int(q * 4) * S, int(q * 4) * S), (0, 0, 0, 0))
    d, m = ImageDraw.Draw(lay), q * 2
    pts = []
    for k in range(48):
        a = 6.283 * k / 48
        w = .76 + .08 * math.sin(a)
        pts.append(((m + q * w * math.cos(a)) * S, (m + q * math.sin(a)) * S))
    d.polygon(pts, fill=c)
    mask = lay.getchannel("A")
    b = Image.new("RGBA", lay.size, (0, 0, 0, 0))
    e = ImageDraw.Draw(b)
    for yy, ww in ((-.32, .16), (.32, .16)):
        e.rectangle([0, (m + (yy - ww / 2) * q) * S, lay.width, (m + (yy + ww / 2) * q) * S], fill=band)
    zz = [((m + (k - 6) * q * .2) * S, (m + (.1 if k % 2 else -.1) * q) * S) for k in range(13)]
    e.line(zz, fill=mix(band, (255, 255, 255), .5), width=max(1, int(q * .13 * S)))
    e.ellipse([(m - q * .45) * S, (m - q * .75) * S, (m - q * .1) * S, (m - q * .4) * S], fill=(255, 255, 255, 120))
    lay.paste(b, (0, 0), ImageChops.multiply(b.getchannel("A"), mask))
    lay = lay.rotate(tilt, resample=Image.BICUBIC)
    sc.img.paste(lay.convert("RGB"), (int((x - m) * S), int((y - m) * S)), lay.getchannel("A"))


def heart_pts(x, y, q, tilt=0):
    out = []
    for k in range(60):
        t = 6.283 * k / 60
        hx, hy = q * math.sin(t) ** 3, -q * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) / 16
        out.append((x + hx * math.cos(tilt) - hy * math.sin(tilt), y + hx * math.sin(tilt) + hy * math.cos(tilt)))
    return out


def heart(sc, x, y, q, c, tilt=0, shine=True):
    sc.poly(heart_pts(x, y, q, tilt), c)
    if shine:
        sc.ell(x - q * .45, y - q * .45, q * .22, q * .15, (255, 255, 255), blur=q * .05, a=.5)


def leaf(d, P, x, y, q, a, c):
    ca, sa = math.cos(a), math.sin(a)
    R = lambda u, v: (x + u * ca - v * sa, y + u * sa + v * ca)
    d.polygon(P(R(-q, 0), R(-q * .4, -q * .5), R(q * .3, -q * .45), R(q, 0), R(q * .3, q * .45), R(-q * .4, q * .5)), fill=c)
    d.line(P(R(-q * 1.4, 0), R(q * .8, 0)), fill=mix(c, (0, 0, 0), .35), width=max(1, S // 2))


def lantern(sc, x, y, q, c, stick=None):
    sc.glow(x, y, q * 4.2, c, .6)

    def fn(d, P):
        if stick:
            d.line(P((x, y - q), stick), fill=C(0x8A6A4A), width=S)
        d.ellipse(P((x - q, y - q), (x + q, y + q)), fill=c)
        for k in (-.6, 0, .6):
            w = q * math.sqrt(1 - k * k)
            d.line(P((x - w, y + k * q), (x + w, y + k * q)), fill=mix(c, (0, 0, 0), .22), width=max(1, S // 2))
        for m in (-1, 1):
            d.rectangle(P((x - q * .45, y + m * q - q * .12), (x + q * .45, y + m * q + q * .12)), fill=C(0x3A2015))
    sc.paint(fn)
    sc.ell(x, y, q * .5, q * .55, C(0xFFF2C0), blur=q * .3, a=.85)


def town(sc, base, seed, wall, x0=-5, x1=445, h=(20, 38), lit=.6, roof=True, w=(16, 28), snow=None, foot=30):
    """Row of houses as silhouettes with lit windows."""
    rg = random.Random(seed)
    lights = []

    def fn(d, P):
        x = x0
        while x < x1:
            ww, hh = rg.uniform(*w), rg.uniform(*h)
            c = mix(wall, (0, 0, 0), rg.uniform(0, .3))
            top = base - hh
            d.rectangle(P((x, top), (x + ww, base + foot)), fill=c)
            if roof:
                d.polygon(P((x - 1.5, top), (x + ww / 2, top - ww * .5), (x + ww + 1.5, top)), fill=snow or mix(c, (0, 0, 0), .25))
            for yy in range(int(top) + 4, int(base) - 4, 8):
                for k in range(int(ww // 7)):
                    if rg.random() < lit:
                        wx, c1 = x + 3 + k * 7, rg.choice((C(0xFFC65C), C(0xFFB347), C(0xFFE09A)))
                        if behind_text(wx, yy):
                            continue
                        d.rectangle(P((wx, yy), (wx + 3, yy + 4)), fill=c1)
                        lights.append((wx, yy))
            x += ww + rg.uniform(-1, 1)
    sc.paint(fn)


def burst(sc, x, y, q, c, seed, a=1.0):
    rg = random.Random(seed)
    sc.glow(x, y, q * 1.7, c, .4 * a)

    def fn(d, P):
        for k in range(30):
            an, l = 6.283 * k / 30 + rg.uniform(-.06, .06), q * rg.uniform(.75, 1.05)
            for j in range(9):
                t0, t1 = .22 + j * .085, .22 + (j + .8) * .085
                p = lambda t: (x + l * t * math.cos(an), y + l * t * math.sin(an) + q * .16 * t * t)
                d.line(P(p(t0), p(t1)), fill=mix(c, (255, 255, 255), j / 14) + (int(a * (60 + 21 * j)),), width=max(1, int(S * .8)))
            ex, ey = p(1.03)
            d.ellipse(P((ex - .9, ey - .9), (ex + .9, ey + .9)), fill=(255, 255, 255, int(230 * a)))
    sc.paint(fn)


def snow_ground(sc, amp=6, seed=8):
    return sc.ridge(226, amp, C(0x7F9CC6), seed, C(0x2C4A78), .8, 34)


# ---------------------------------------------------------------- more scenes
def winter():
    sc = Scene([(0, C(0x040A18)), (110, C(0x08203A)), (190, C(0x14506A)), (320, C(0x1D4468))])

    def aurora(d, P):
        for k in range(150):
            x = k * 3
            y = 118 + 22 * math.sin(x / 55) + 8 * math.sin(x / 21)
            hh = 52 + 16 * math.sin(x / 17 + 1)
            d.polygon(P((x, y - hh), (x + 4, y - hh), (x + 4, y), (x, y)), fill=C(0x35D6A0) + (60 + int(38 * math.sin(x / 9)),))
    sc.paint(aurora, blur=9, a=.62, add=True)
    sc.stars(150, 13, 150)

    def peaks(d, P):
        for x, y, w, c in ((60, 150, 80, 0x1D3E5E), (170, 164, 70, 0x1A3856), (300, 146, 95, 0x1D3E5E), (410, 158, 75, 0x1A3856)):
            d.polygon(P((x - w, 226), (x, y), (x + w, 226)), fill=C(c))
            d.polygon(P((x, y), (x + w * .3, y + 23), (x + w * .16, y + 20), (x + w * .08, y + 27), (x - w * .03, y + 19), (x - w * .14, y + 25), (x - w * .28, y + 21)), fill=C(0xBCD6EA))
    sc.paint(peaks)
    rg = random.Random(3)
    for i in range(46):
        x = i * 10 + rg.uniform(-4, 4)
        fir(sc, x, 218 + rg.uniform(-3, 5), rg.uniform(12, 22), C(0x0F2C40))
    f = snow_ground(sc, 6, 18)
    for x, h in ((88, 40), (110, 30), (156, 36), (282, 44), (304, 32), (335, 30)):
        fir(sc, x, f(x) + 6, h, C(0x1B4A48), C(0xC9DCEF))
    snowman(sc, 225, 317)
    flakes(sc, 150, 19)
    return sc


def snowman(sc, x, y):
    sc.ell(x, y, 24, 4, C(0x6F8CB8))
    for dy, q in ((-14, 15), (-35, 11), (-50, 8)):
        sc.ell(x, y + dy, q, q * .95, C(0x9DB6D6))
        sc.ell(x - q * .12, y + dy - q * .1, q * .86, q * .82, C(0xF2F7FF), blur=q * .07)

    def fn(d, P):
        d.rectangle(P((x - 9, y - 57.5), (x + 9, y - 55.5)), fill=C(0x1B1B24))
        d.rectangle(P((x - 5.8, y - 64), (x + 5.8, y - 57)), fill=C(0x24242F))
        d.rectangle(P((x - 5.8, y - 59.5), (x + 5.8, y - 57.5)), fill=C(0xC0392B))
        for dx in (-2.8, 2.8):
            d.ellipse(P((x + dx - 1, y - 53), (x + dx + 1, y - 51)), fill=C(0x20242C))
        d.polygon(P((x, y - 50.4), (x + 8, y - 48.4), (x, y - 47.8)), fill=C(0xF08030))
        d.polygon(P((x - 8.6, y - 45), (x + 8.6, y - 45), (x + 9, y - 41), (x - 9, y - 41)), fill=C(0xD64532))
        d.polygon(P((x + 3, y - 42), (x + 8, y - 42), (x + 9, y - 30), (x + 4.6, y - 30)), fill=C(0xB93626))
        for yy in (-36, -31, -18, -12):
            d.ellipse(P((x - 1.2, y + yy - 1.2), (x + 1.2, y + yy + 1.2)), fill=C(0x2A2E38))
        for m in (-1, 1):
            d.line(P((x + m * 10, y - 36), (x + m * 19, y - 44), (x + m * 22, y - 43)), fill=C(0x6A4528), width=S)
            d.line(P((x + m * 19, y - 44), (x + m * 20, y - 48)), fill=C(0x6A4528), width=S)
    sc.paint(fn)


def valentin():
    sc = Scene([(0, C(0x16061E)), (110, C(0x3A0F36)), (185, C(0x7E2350)), (225, C(0xB8456A)), (320, C(0x3A0F2C))])
    sc.stars(90, 21, 130)
    sc.glow(225, 226, 170, C(0xFF7A9A), .35)
    sc.ridge(205, 10, C(0x5C1C46), 31, C(0x3E1234), 1.1)
    f = sc.ridge(228, 5, C(0x3C1230), 12, C(0x1E0A1C), .8, 40)
    # tree with a heart shaped crown and a bench
    trunk(sc, 118, 208, f(118) + 4, 6, C(0x2A0E20))
    rg = random.Random(5)

    def crown_heart(d, P):
        for _ in range(420):
            a, t = rg.uniform(0, 6.28), rg.random() ** .5
            hx = 25 * t * math.sin(a) ** 3
            hy = -25 * t * (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)) / 16
            q = rg.uniform(1.3, 2.5)
            c = mix(C(0xB01848), C(0xFF7FA6), max(0, min(1, .5 - (hx + hy) / 60 + rg.uniform(-.2, .2))))
            d.polygon(P(*heart_pts(118 + hx, 203 + hy * .82, q, rg.uniform(-.5, .5))), fill=c)
    sc.paint(crown_heart)
    for x, y, q, c in ((286, 199, 9, 0xF0466E), (306, 193, 7, 0xFF8FB0), (326, 203, 8, 0xD42A58), (346, 194, 6, 0xFFB3C8)):
        sc.paint(lambda d, P: d.line(P((x, y + q), (x + 1.5, y + q + 8), (316, 229)), fill=C(0xE8B8C8) + (150,), width=max(1, S // 2)))
        heart(sc, x, y, q, C(c), .08)
    rg = random.Random(8)
    for _ in range(38):
        x, y, q = rg.uniform(4, 436), rg.uniform(4, 180), rg.uniform(1.2, 3.8)
        text = 165 < x < 370 and 10 < y < 148
        heart(sc, x, y, q, mix(C(0xFF5C86), C(0xFFB8CC), rg.random()) + ((38 if text else 150),), rg.uniform(-.5, .5), False)
    sc.glow(225, 288, 46, C(0xFF3C6A), .75)
    heart(sc, 225, 290, 21, C(0xD81E4A))
    heart(sc, 224.3, 289, 17.5, C(0xF2456C))
    sc.ell(215.5, 279.5, 5, 3.4, (255, 235, 240), blur=1.0, a=.75)
    return sc


def fasching():
    sc = Scene([(0, C(0x0C0822)), (120, C(0x1D1244)), (200, C(0x4A1F63)), (235, C(0x7A2C66)), (320, C(0x1C0F2E))])
    sc.stars(60, 2, 120)
    for x, a, c in ((40, .42, 0xFF5CA8), (110, .1, 0x4FC3FF), (330, -.1, 0xFFD24A), (402, -.42, 0x7CFF9A)):
        dx = 230 * math.tan(a)
        sc.poly([(x - 2, 235), (x + 2, 235), (x + dx + 24, 0), (x + dx - 24, 0)], C(c), blur=4, a=.13, add=True)
    f = sc.ridge(230, 3, C(0x2A1440), 9, C(0x170B26), .8, 40)

    def tent(d, P):
        x, w = 122, 38
        for k in range(8):
            u0, u1 = -w + k * w / 4, -w + (k + 1) * w / 4
            c = C(0xD83A4A) if k % 2 else C(0xF4E6CF)
            d.polygon(P((x, 188), (x + u0, 210), (x + u1, 210)), fill=c)
            d.polygon(P((x + u0, 210), (x + u1, 210), (x + u1 * .9, 233), (x + u0 * .9, 233)), fill=mix(c, (20, 0, 40), .25))
            d.pieslice(P((x + u0, 206.5), (x + u1, 213.5)), 0, 180, fill=c)
        d.polygon(P((x - 6, 233), (x, 214), (x + 6, 233)), fill=C(0x2A1030))
        d.line(P((x, 188), (x, 182.5)), fill=C(0xE0C060), width=S)
        d.polygon(P((x, 183), (x + 9, 185), (x, 187.4)), fill=C(0xFFD24A))
    sc.glow(122, 214, 70, C(0xFFB060), .4)
    sc.paint(tent)

    def wheel(d, P):
        x, y, q = 316, 208, 23
        d.line(P((x - 13, 236), (x, y), (x + 13, 236)), fill=C(0xB6A4D8), width=int(1.4 * S))
        for k in range(12):
            a = 6.283 * k / 12 + .13
            d.line(P((x, y), (x + q * math.cos(a), y + q * math.sin(a))), fill=C(0x8E7CB8), width=max(1, S // 2))
        d.ellipse(P((x - q, y - q), (x + q, y + q)), outline=C(0xD8C8F4), width=S)
        for k in range(12):
            a = 6.283 * k / 12 + .13
            cx, cy = x + q * math.cos(a), y + q * math.sin(a)
            d.ellipse(P((cx - 2.6, cy - 2.6), (cx + 2.6, cy + 2.6)), fill=[C(0xFF5C6A), C(0xFFD24A), C(0x5CC8FF), C(0x74E08A)][k % 4])
    sc.glow(316, 208, 60, C(0xA070FF), .4)
    sc.paint(wheel)
    rg = random.Random(77)

    def conf(d, P):
        cols = (0xFF4D5E, 0xFFD24A, 0x4FC3FF, 0x66DB7E, 0xFF7AC8, 0xFF9A3C)
        for _ in range(230):
            x, y, a, q = rg.uniform(0, 440), rg.uniform(0, 316), rg.uniform(0, 3.14), rg.uniform(1.2, 2.5)
            text = (165 < x < 370 and 10 < y < 148) or (y > 218 and (x < 80 or 100 < x < 420))
            u, v = q * math.cos(a), q * math.sin(a)
            d.polygon(P((x - u - v * .4, y - v + u * .4), (x + u - v * .4, y + v + u * .4), (x + u + v * .4, y + v - u * .4), (x - u + v * .4, y - v - u * .4)),
                      fill=C(rg.choice(cols)) + ((55 if text else 235),))
    sc.paint(conf)

    def mask(d, P):
        x, y = 225, 297
        for k, (a, c) in enumerate(((-2.35, 0xFF4D8E), (-1.95, 0xFFB03C), (-1.57, 0x3CC8F0), (-1.19, 0x66DB7E), (-.79, 0xB070FF))):
            l = 33 - abs(k - 2) * 3
            tx, ty = x + l * math.cos(a), y - 7 + l * math.sin(a)
            nx, ny = -math.sin(a) * 5, math.cos(a) * 5
            mx, my = x + l * .62 * math.cos(a), y - 7 + l * .62 * math.sin(a)
            d.polygon(P((x, y - 5), (mx + nx, my + ny), (tx, ty), (mx - nx, my - ny)), fill=C(c))
            d.line(P((x, y - 5), (tx, ty)), fill=mix(C(c), (255, 255, 255), .5), width=max(1, S // 2))
        body = [(x - 23, y - 10), (x - 12, y - 11), (x, y - 6), (x + 12, y - 11), (x + 23, y - 10), (x + 21, y + 3), (x + 12, y + 11), (x + 4, y + 9), (x, y + 3), (x - 4, y + 9), (x - 12, y + 11), (x - 21, y + 3)]
        d.polygon(P(*body), fill=C(0x7A2BC0))
        d.line(P(*(body + body[:1])), fill=C(0xFFD45A), width=int(1.4 * S), joint="curve")
        for m in (-1, 1):
            d.polygon(P((x + m * 4.5, y + .5), (x + m * 9, y - 4), (x + m * 17, y - 5), (x + m * 14, y + 2.5), (x + m * 8, y + 3.5)), fill=C(0x140A20))
        d.polygon(P((x, y - 13), (x + 3.4, y - 8.5), (x, y - 4), (x - 3.4, y - 8.5)), fill=C(0x5CE0FF))
    sc.glow(225, 292, 46, C(0xB060FF), .5)
    sc.paint(mask)
    return sc


def fruehling():
    sc = Scene([(0, C(0x0A1E30)), (110, C(0x154258)), (185, C(0x3E8088)), (226, C(0xA6BE8C)), (320, C(0x153A28))])
    sc.stars(35, 14, 60)
    sc.glow(330, 214, 130, C(0xFFE0A0), .5)
    sc.ell(330, 210, 13, 13, C(0xFFF2C4))
    sc.ridge(202, 10, C(0x2E6660), 41, C(0x245246), 1.1)
    sc.ridge(214, 7, C(0x2E7050), 42, C(0x1F5038), 1.3)
    f = sc.ridge(230, 4, C(0x2F7A42), 43, C(0x123A22), .9, 40)
    trunk(sc, 112, 204, f(112) + 3, 6, C(0x4A3026))
    crown(sc, 112, 199, 24, [C(0xC76A92), C(0xFFD3E4)], 6, 90)
    trunk(sc, 158, 214, f(158) + 3, 3.4, C(0x4A3026))
    crown(sc, 158, 209, 13, [C(0xBE628A), C(0xFFC9DE)], 7, 50)
    grass(sc, f, C(0x2C7A3E), C(0x63B65C), 5)
    flowers(sc, f, [C(0xF7F3FF), C(0xFFD85A), C(0xE88AC8), C(0xA68CF0)], 9, 150, 34)
    rg = random.Random(15)

    def petals(d, P):
        for _ in range(40):
            x, y = rg.uniform(60, 435), rg.uniform(20, 215)
            text = 165 < x < 370 and 10 < y < 148
            leaf(d, P, x, y, rg.uniform(1.2, 2.2), rg.uniform(0, 3), C(0xFFC4DA) + ((50 if text else 210),))
    sc.paint(petals)

    def fly(d, P):
        for x, y, q, c in ((285, 200, 7, 0xFFA63C), (352, 192, 5.5, 0x5CB8FF), (82, 88, 5, 0xFFE05A)):
            for m in (-1, 1):
                d.ellipse(P(*sorted_box(x + m * q * .62, y - q * .3, q * .55, q * .62)), fill=C(c))
                d.ellipse(P(*sorted_box(x + m * q * .48, y + q * .45, q * .38, q * .42)), fill=mix(C(c), (255, 255, 255), .3))
            d.line(P((x, y - q * .7), (x, y + q * .8)), fill=C(0x2A2020), width=S)
    sc.paint(fly)
    for x, h, c, l in ((214, 30, 0xF25A7C, -3), (237, 32, 0xFFB03C, 3), (206, 20, 0xB07AF0, -2), (244, 20, 0xFF7AA8, 1), (225, 44, 0xF23C4E, 0)):
        tulip(sc, x, 320, h, C(c), l)
    return sc


def sorted_box(x, y, rx, ry): return (x - rx, y - ry), (x + rx, y + ry)


def ostern():
    sc = Scene([(0, C(0x101A3A)), (110, C(0x2C3A6A)), (180, C(0x7A6A98)), (226, C(0xF0B08C)), (320, C(0x173C28))])
    sc.stars(35, 24, 60)
    sc.glow(225, 226, 170, C(0xFFC890), .45)
    for x, y, rx in ((95, 178, 34), (330, 174, 40), (290, 184, 24)):
        sc.ell(x, y, rx, 3, C(0xFFC9B4), blur=2, a=.5)
    sc.ridge(208, 9, C(0x4B6A62), 51, C(0x2F5444), 1.1)
    f = sc.ridge(229, 4, C(0x3A8244), 52, C(0x123A22), .9, 40)
    grass(sc, f, C(0x2F7C3E), C(0x74BE5E), 6)

    def bunny_far(d, P):       # two hares on the hill
        for x, y, k, m in ((102, 226, 1.0, 1), (322, 226, .85, -1)):
            c = C(0x7A5640)
            E = lambda u, v, a, b, col=c: d.ellipse(P((x + m * u * k - a * k, y + v * k - b * k), (x + m * u * k + a * k, y + v * k + b * k)), fill=col)
            for u, t in ((9, -2.5), (13, 1)):
                d.polygon(P((x + m * u * k, y - 22 * k), (x + m * (u + t - 2) * k, y - 37 * k), (x + m * (u + t + 1) * k, y - 38 * k), (x + m * (u + 3.4) * k, y - 21 * k)), fill=c)
            E(-3, -8, 12, 9.5); E(6, -12, 7, 8); E(11, -19, 6, 5.4); E(-14, -6, 3.4, 3.4, C(0xF4E6D8))
            E(13, -20, 1, 1, C(0x201410)); E(8, -1.5, 6, 2)
    sc.paint(bunny_far)
    cols = [(0xF2708E, 0xFFE27A), (0x5CB8F0, 0xFFFFFF), (0xFFC94A, 0xE8604A), (0x8E72E0, 0xBFF0C8), (0x5CC48A, 0xFFF0A0)]
    for i, (x, t) in enumerate(((78, 12), (134, -14), (158, 8), (277, -10), (296, 14))):
        egg(sc, x, f(x) - 7, 7.5, C(cols[i % 5][0]), C(cols[i % 5][1]), t)
    flowers(sc, f, [C(0xFFF6D8), C(0xFFD85A), C(0xF0A0D0)], 19, 110, 30, (1.2, 2.2))
    # basket in the gap
    for i, (x, y, t) in enumerate(((211, 286, 22), (239, 286, -20), (225, 279, 0), (217, 291, 10), (233, 291, -12))):
        egg(sc, x, y, 10, C(cols[i][0]), C(cols[i][1]), t)

    def basket(d, P):
        d.arc(P((204, 256), (246, 330)), 180, 360, fill=C(0x8A5A30), width=int(2.4 * S))
        d.polygon(P((201, 293), (249, 293), (243, 318), (207, 318)), fill=C(0xA87040))
        for k in range(4):
            for j in range(9):
                x, y = 203 + j * 5.2 + (k % 2) * 2.6, 295 + k * 6
                if 203 + k < x < 244 - k:
                    d.rectangle(P((x, y), (x + 3.6, y + 3.4)), fill=C(0xCB9258))
        d.rectangle(P((199, 291), (251, 295)), fill=C(0xC08548))
    sc.paint(basket)
    return sc


def erntedank():
    sc = Scene([(0, C(0x120C22)), (110, C(0x3A1F3A)), (175, C(0x8E4638)), (224, C(0xF0A04A)), (320, C(0x3A2210))])
    sc.stars(35, 34, 60)
    sc.glow(108, 216, 140, C(0xFFC060), .55)
    sc.ell(108, 212, 15, 15, C(0xFFE8A8))
    sc.ridge(210, 8, C(0x6A3A2C), 61, C(0x4E2A1E), 1.1)

    def mill(d, P):
        x, y = 322, 200
        d.polygon(P((x - 6, y), (x + 6, y), (x + 9, 230), (x - 9, 230)), fill=C(0x3A2018))
        d.pieslice(P((x - 7, y - 8), (x + 7, y + 8)), 180, 360, fill=C(0x241210))
        for k in range(4):
            a = .5 + k * 1.571
            e = (x + 21 * math.cos(a), y - 1 + 21 * math.sin(a))
            n = (-math.sin(a) * 3.4, math.cos(a) * 3.4)
            s0 = (x + 5 * math.cos(a), y - 1 + 5 * math.sin(a))
            d.line(P((x, y - 1), e), fill=C(0x241210), width=S)
            d.polygon(P(s0, e, (e[0] + n[0], e[1] + n[1]), (s0[0] + n[0], s0[1] + n[1])), fill=C(0xE8C890))
        d.rectangle(P((x - 2, 208), (x + 2, 213)), fill=C(0xFFC65C))
    sc.paint(mill)
    f = sc.ridge(228, 4, C(0xC08030), 62, C(0x3E2410), .8, 36)
    rg = random.Random(23)

    def corn(d, P):
        for i in range(620):
            x = rg.uniform(-2, 442)
            y = f(x) + rg.random() ** 1.6 * 22
            t = (y - f(x)) / 22
            c = mix(mix(C(0xE8B04A), C(0xFFD87A), rg.random()), C(0x4A2C14), t * .85)
            l = rg.uniform(7, 11)
            d.line(P((x, y + 3), (x + 1.2, y - l)), fill=c, width=max(1, S // 2))
            d.ellipse(P((x + .2, y - l - 3), (x + 2.2, y - l + 1.6)), fill=c)
    sc.paint(corn)
    for x, y, q in ((146, 229, 10), (280, 230, 9)):      # hay bales
        sc.ell(x + 5, y, q, q, C(0x8A5A20))
        sc.ell(x, y, q, q, C(0xD8A048))
        for k in (.75, .5, .25):
            sc.paint(lambda d, P: d.ellipse(P((x - q * k, y - q * k), (x + q * k, y + q * k)), outline=C(0xA87430), width=max(1, S // 2)))

    def sheaf(d, P):
        for k in range(26):
            u = (k - 12.5) / 12.5
            tx, ty, bx = 225 + u * 20, 263 + abs(u) ** 2 * 9 + (k % 3) * 2, 225 + u * 13
            c = mix(C(0xD09A3C), C(0xFFD87A), (k * 7 % 10) / 10)
            d.line(P((bx, 319), (225 + u * 4, 297), (tx, ty)), fill=c, width=int(1.2 * S), joint="curve")
            for j in range(4):
                d.ellipse(P((tx - 2 + (j % 2) * 2, ty - 5 + j * 3), (tx + (j % 2) * 2, ty - .5 + j * 3)), fill=mix(c, (255, 255, 255), .15))
        d.polygon(P((217.5, 294), (232.5, 294), (232.5, 299), (217.5, 299)), fill=C(0xC83A30))
        d.polygon(P((225, 296), (215, 306), (219, 308)), fill=C(0xA82C24))
        d.polygon(P((225, 296), (234, 307), (230, 309)), fill=C(0xA82C24))
    sc.paint(sheaf)
    for x, y, q in ((209, 312, 7), (241, 313, 6.5)):
        plain_pumpkin(sc, x, y, q)
    return sc


def plain_pumpkin(sc, x, y, q):
    def fn(d, P):
        d.polygon(P((x - q * .1, y - q * .7), (x, y - q * 1.2), (x + q * .25, y - q * 1.1), (x + q * .14, y - q * .7)), fill=C(0x5F6B2A))
        for dx, k, c in ((-.58, .5, 0xC05A12), (.58, .5, 0xB04E0E), (-.32, .55, 0xE07A20), (.32, .55, 0xD06A18), (0, .45, 0xF59A38)):
            d.ellipse(P((x + (dx - k) * q, y - q * .8), (x + (dx + k) * q, y + q * .85)), fill=C(c))
    sc.paint(fn)


def herbst():
    sc = Scene([(0, C(0x141026)), (110, C(0x35203C)), (180, C(0x8A4038)), (222, C(0xE88A48)), (320, C(0x2A1810))])
    sc.stars(35, 44, 60)
    sc.glow(225, 220, 170, C(0xFFA050), .4)
    sc.ridge(202, 10, C(0x5C3038), 71, C(0x44242C), 1.1)
    rg = random.Random(12)
    for i in range(30):          # distant forest
        x = i * 15 + rg.uniform(-5, 5)
        c = rg.choice((0x8A3A22, 0xA85A24, 0x6E2C22, 0xB87830))
        crown(sc, x, 217 + rg.uniform(-3, 3), rg.uniform(8, 12), [mix(C(c), (40, 16, 30), .45), mix(C(c), (40, 16, 30), .1)], i, 14)
    f = sc.ridge(229, 4, C(0x7A4420), 72, C(0x2C180E), .9, 36)
    for x, y, q, a, b in ((94, 201, 18, 0xB03018, 0xFF7A30), (142, 206, 14, 0xC07010, 0xFFD050), (284, 205, 15, 0xC05010, 0xFFA83C), (338, 201, 18, 0xA02818, 0xF25C34)):
        trunk(sc, x, y + q * .3, f(x) + 3, q * .24, C(0x3A2018))
        crown(sc, x, y, q, [C(a), C(b)], x, 60)
    rg = random.Random(31)

    def leaves(d, P):
        cols = (0xE8602C, 0xFFB03C, 0xC83A24, 0xFFD45A, 0xB8702C)
        for _ in range(130):
            x = rg.uniform(0, 440)
            leaf(d, P, x, f(x) + rg.random() * 18, rg.uniform(1.6, 3), rg.uniform(0, 3), mix(C(rg.choice(cols)), (30, 16, 10), .25))
        for _ in range(48):
            x, y = rg.uniform(4, 436), rg.uniform(8, 220)
            text = 165 < x < 370 and 10 < y < 148
            leaf(d, P, x, y, rg.uniform(1.8, 3.4), rg.uniform(0, 3), C(rg.choice(cols)) + ((55 if text else 225),))
    sc.paint(leaves)

    def shroom(d, P):
        for x, y, q in ((219, 318, 17), (240, 319, 10)):
            d.polygon(P((x - q * .24, y - q * 1.6), (x + q * .24, y - q * 1.6), (x + q * .36, y), (x - q * .36, y)), fill=C(0xEADFCB))
            d.polygon(P((x + q * .05, y - q * 1.6), (x + q * .24, y - q * 1.6), (x + q * .36, y), (x + q * .1, y)), fill=C(0xC9B99E))
            d.ellipse(P((x - q * .92, y - q * 1.95), (x + q * .92, y - q * 1.4)), fill=C(0xD8C4A8))
            d.pieslice(P((x - q, y - q * 2.7), (x + q, y - q * .9)), 180, 360, fill=C(0xC8281E))
            d.pieslice(P((x - q * .9, y - q * 2.62), (x + q * .5, y - q * 1.1)), 180, 360, fill=C(0xE8443A))
            for u, v, k in ((-.5, -2.1, .15), (.05, -2.42, .17), (.55, -2.08, .14), (-.05, -1.95, .1), (.3, -1.97, .08)):
                d.ellipse(P((x + (u - k) * q, y + (v - k * .8) * q), (x + (u + k) * q, y + (v + k * .8) * q)), fill=C(0xFFF6E8))
    sc.paint(shroom)

    def front(d, P):
        for x, a, c in ((205, .3, 0xE8602C), (212, 2.6, 0xFFB03C), (231, .1, 0xC83A24), (246, 2.9, 0xFFC04A)):
            leaf(d, P, x, 317, 5, a, C(c))
    sc.paint(front)
    return sc


def martin():
    sc = Scene([(0, C(0x060A1E)), (120, C(0x101C44)), (200, C(0x2C3566)), (320, C(0x141A34))])
    sc.stars(150, 53, 170)
    sc.glow(338, 193, 46, C(0xA8B8E8), .5)
    sc.ell(338, 193, 9, 9, C(0xF6EFD0))
    sc.paint(lambda d, P: d.ellipse(P((332, 183), (350, 201)), fill=mix(C(0x202C5C), C(0x8090C0), .1)))
    town(sc, 224, 17, C(0x1E2448), h=(9, 20), lit=.4, w=(15, 24))

    def church(d, P):
        d.rectangle(P((280, 198), (292, 230)), fill=C(0x161B3A))
        d.polygon(P((278, 198), (286, 176), (294, 198)), fill=C(0x10142E))
        d.ellipse(P((284, 202), (288, 206)), fill=C(0xFFD88A))
    sc.paint(church)
    f = sc.ridge(232, 2, C(0x2A2C50), 81, C(0x12142C), .7, 36)
    kids = ((80, 15, 0xC8504A, 0xFF8A3C), (100, 13, 0x4A7AC8, 0xFFD24A), (121, 16, 0x5A9A5A, 0xFF5C6A), (142, 13, 0xB07AC8, 0x6CC8FF), (163, 15, 0xC89A4A, 0x8AE07A))
    for x, h, coat, lc in kids:
        y = 231
        sc.glow(x + 7, y - h - 2, 26, C(lc), .4)

        def kid(d, P):
            d.rectangle(P((x - 2.4, y - 3), (x - .6, y + 2)), fill=C(0x181428))
            d.rectangle(P((x + .6, y - 3), (x + 2.4, y + 2)), fill=C(0x181428))
            d.polygon(P((x - 1.8, y - h * .62), (x + 1.8, y - h * .62), (x + 4, y - 2), (x - 4, y - 2)), fill=mix(C(coat), (0, 0, 0), .15))
            d.ellipse(P((x - 3, y - h * 1.02), (x + 3, y - h * .62)), fill=C(0xF0C8A0))
            d.pieslice(P((x - 3.3, y - h * 1.1), (x + 3.3, y - h * .66)), 180, 360, fill=C(coat))
            d.line(P((x + 2, y - h * .45), (x + 8, y - h - 9)), fill=C(0x8A6A4A), width=max(1, int(S * .7)))
        sc.paint(kid)
        lantern(sc, x + 8.5, y - h - 3, 3.6, C(lc))
    lantern(sc, 225, 290, 19, C(0xFF8A3C), (238, 256))

    def stars(d, P):
        for x, y, q in ((217, 285, 4), (232, 296, 4.6), (228, 280, 2.6), (217, 299, 2.8)):
            d.polygon(P(*[(x + (q if k % 2 == 0 else q * .42) * math.cos(-1.571 + .6283 * k), y + (q if k % 2 == 0 else q * .42) * math.sin(-1.571 + .6283 * k)) for k in range(10)]), fill=C(0xFFF0A8))
    sc.paint(stars)
    return sc


def advent(lit):
    sc = Scene([(0, C(0x070A20)), (120, C(0x141A3E)), (200, C(0x33305C)), (320, C(0x2A3A62))])
    sc.stars(130, 63, 165)
    sc.ridge(196, 10, C(0x26305A), 91, C(0x344472), 1.2)
    f = snow_ground(sc, 4, 28)
    town(sc, 227, 5, C(0x4A3448), 78, 152, (12, 19), .75, snow=C(0xD3E0F4), foot=4)
    town(sc, 227, 9, C(0x4A3448), 270, 300, (11, 18), .75, snow=C(0xD3E0F4), foot=4)

    def church(d, P):
        d.rectangle(P((312, 212), (329, 230)), fill=C(0x392D45))       # everything left of the car's text
        d.polygon(P((310, 212), (320, 203), (331, 212)), fill=C(0xCFDDF2))
        d.rectangle(P((328, 197), (342, 230)), fill=C(0x40334C))
        d.polygon(P((325, 198), (335, 173), (345, 198)), fill=C(0xDDE8F8))
        d.ellipse(P((332.6, 201), (337.4, 206)), fill=C(0xFFD88A))
        for x in (315, 321, 333.3):
            d.rectangle(P((x, 217), (x + 3.4, 224)), fill=C(0xFFC65C))
    sc.glow(330, 214, 40, C(0xFFA040), .35)
    sc.glow(124, 222, 90, C(0xFFA040), .35)
    sc.paint(church)
    rg = random.Random(5)

    def roofs(d, P):       # snow line in front of the houses
        pts = [(x, 227 + rg.uniform(-1.2, 1.2)) for x in range(70, 345, 6)]
        d.polygon(P(*(pts + [(350, 231), (344, 234), (70, 234)])), fill=C(0x8AA6CE))
    sc.paint(roofs, blur=.6)
    # wreath, candles
    sc.ell(225, 317, 26, 6, C(0x1C2C50), blur=2)

    def wreath(d, P, front):
        rr = random.Random(9)
        for k in range(230):
            a = rr.uniform(0, 6.283)
            if (math.sin(a) > 0) != front:
                continue
            x, y = 225 + 19.5 * math.cos(a) + rr.uniform(-2, 2), 308 + 5.5 * math.sin(a) + rr.uniform(-2, 2)
            an = rr.uniform(0, 6.283)
            c = mix(C(0x14502C), C(0x4AA05A), rr.random() * (.6 if not front else 1))
            d.line(P((x, y), (x + 4.4 * math.cos(an), y + 3 * math.sin(an))), fill=c, width=S)
        for k in range(9):
            a = .2 + k * .7
            if (math.sin(a) > 0) == front:
                x, y = 225 + 20 * math.cos(a), 308 + 6 * math.sin(a)
                d.ellipse(P((x - 1.9, y - 1.9), (x + 1.9, y + 1.9)), fill=C(0xE0402E))
    sc.paint(lambda d, P: wreath(d, P, False))
    for k, (dx, dy) in enumerate(((-15, 0), (-5.4, -2), (5.4, -2), (15, 0))):
        x, y1 = 225 + dx, 308 + dy
        y0 = y1 - 25 + (k * 2 if k < lit else 0) * .8 + (0 if k < lit else -1)

        def cand(d, P):
            d.rectangle(P((x - 3.4, y0), (x + 3.4, y1)), fill=C(0xB82A24))
            d.rectangle(P((x - 3.4, y0), (x - .8, y1)), fill=C(0xE0483C))
            d.ellipse(P((x - 3.4, y0 - 1.2), (x + 3.4, y0 + 1.2)), fill=C(0xF0705C))
            d.line(P((x, y0), (x, y0 - 3)), fill=C(0x2A1A18), width=S // 2)
        sc.paint(cand)
        if k < lit:
            sc.glow(x, y0 - 6, 26, C(0xFFA030), .75)
            sc.paint(lambda d, P: d.polygon(P((x, y0 - 13), (x + 2.6, y0 - 6), (x + 1.8, y0 - 2.4), (x, y0 - 1.5), (x - 1.8, y0 - 2.4), (x - 2.6, y0 - 6)), fill=C(0xFFB638)), blur=.25)
            sc.ell(x, y0 - 4.6, 1.2, 2.4, C(0xFFF6C8))
    sc.paint(lambda d, P: wreath(d, P, True))
    flakes(sc, 120, 29)
    return sc


def silvester():
    sc = Scene([(0, C(0x05060F)), (130, C(0x0C1030)), (210, C(0x2A2050)), (320, C(0x0C0E22))])
    sc.stars(60, 73, 150)
    for x, y, q, c, a in ((76, 74, 15, 0xFF5C6A, .8), (164, 40, 16, 0x5CC8FF, .4), (404, 12, 22, 0xFFD24A, .8), (300, 82, 40, 0xB070FF, .22),
                          (220, 60, 34, 0xFFB04A, .2), (104, 205, 18, 0xFFD24A, 1), (156, 200, 13, 0x74E08A, .9), (290, 204, 17, 0xFF6CB0, 1), (340, 203, 18, 0x5CC8FF, 1)):
        burst(sc, x, y, q, C(c), x, a)
    town(sc, 238, 41, C(0x141836), h=(10, 30), lit=.45, roof=False, w=(13, 24))
    sc.poly([(0, 238), (440, 238), (440, 320), (0, 320)], C(0x0A0D22))
    rg = random.Random(6)

    def water(d, P):
        for _ in range(230):
            x, y = rg.uniform(0, 440), 238 + rg.random() ** 1.4 * 80
            c = C(rg.choice((0xFFD24A, 0xFF6CB0, 0x5CC8FF, 0x74E08A, 0xFFB347)))
            w = rg.uniform(2, 8)
            d.line(P((x - w, y), (x + w, y)), fill=c + (int(80 * (1 - (y - 238) / 95)),), width=max(1, S // 2))
    sc.paint(water)
    sc.glow(225, 284, 52, C(0xFFD060), .5)

    def glass(d, P):
        for x, m in ((213, 1), (237, -1)):
            t = m * .13
            R = lambda u, v: (x + u * math.cos(t) - v * math.sin(t), 290 + u * math.sin(t) + v * math.cos(t))
            d.polygon(P(R(-7, -26), R(7, -26), R(5.2, -4), R(1.4, 2), R(-1.4, 2), R(-5.2, -4)), fill=C(0x8090B8) + (120,))
            d.polygon(P(R(-6.2, -18), R(6.2, -18), R(4.8, -4.4), R(1.2, 1), R(-1.2, 1), R(-4.8, -4.4)), fill=C(0xF6C850))
            d.polygon(P(R(-6.4, -20), R(6.4, -20), R(6.2, -17), R(-6.2, -17)), fill=C(0xFFF0C0))
            d.line(P(R(-7, -26), R(-5.2, -4), R(-1.4, 2)), fill=C(0xE8F0FF), width=max(1, int(S * .8)))
            d.line(P(R(7, -26), R(5.2, -4), R(1.4, 2)), fill=C(0xB8C8E8), width=max(1, int(S * .8)))
            d.line(P(R(0, 1), R(0, 23)), fill=C(0xD0DCF4), width=int(1.6 * S))
            d.line(P(R(-7, 24), R(7, 24)), fill=C(0xD0DCF4), width=int(1.8 * S))
            for u, v in ((-2, -8), (1.5, -12), (-.5, -4), (3, -7), (-3, -14)):
                b = R(u, v)
                d.ellipse(P((b[0] - .7, b[1] - .7), (b[0] + .7, b[1] + .7)), fill=C(0xFFF8E0))
    sc.paint(glass)
    return sc


SCENES = [("winter", winter), ("valentin", valentin), ("fasching", fasching), ("fruehling", fruehling), ("ostern", ostern),
          ("sommer", sommer), ("erntedank", erntedank), ("herbst", herbst), ("halloween", halloween), ("martin", martin)] + \
         [(f"advent{n}", lambda n=n: advent(n)) for n in (1, 2, 3, 4)] + [("weihnachten", weihnachten), ("silvester", silvester)]


# ---------------------------------------------------------------- user interface layer
class HiDraw:
    """ImageDraw stand-in for render.Painter: same coordinates, drawn S times larger; black = hole."""

    def __init__(self, img): self.d = ImageDraw.Draw(img)

    @staticmethod
    def c(v): return None if v is None else ((0, 0, 0, 0) if tuple(v) == (0, 0, 0) else tuple(v) + (255,))

    def polygon(self, pts, fill=None): self.d.polygon([(x * S, y * S) for x, y in pts], fill=self.c(fill))

    def rectangle(self, b, fill=None, outline=None, width=1):
        box = [b[0] * S, b[1] * S, (b[2] + 1) * S - 1, (b[3] + 1) * S - 1]
        if outline:
            self.d.rounded_rectangle(box, 6 * S, outline=self.c(outline), width=width * S)
        else:
            self.d.rectangle(box, fill=self.c(fill))

    def line(self, pts, fill=None, width=1):
        self.d.line([(x * S, y * S) for x, y in pts], fill=self.c(fill), width=int(width * S * .8), joint="curve")

    def ellipse(self, b, fill=None): self.d.ellipse([v * S for v in b], fill=self.c(fill))


UI_GREY = (206, 213, 224)     # lighter than the grey of the black layout: icons sit on a picture


def ui_layer(active):
    big = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    p = r.Painter(Image.new("RGB", (1, 1)))
    p.d = HiDraw(big)
    grey, r.GREY = r.GREY, UI_GREY
    try:
        for x in (r.BAT_L_X, r.BAT_R_X):
            p.battery(x, r.BAT_Y, r.BAT_W, r.BAT_H)
        p.house(r.BAT_L_X + r.BAT_W // 2, r.ICON_Y, 1.6)
        p.car(r.BAT_R_X + r.BAT_W // 2, r.ICON_Y, 1.6)
        p.solar(r.IX, 26, 1.9)
        p.wallbox(r.IX + 2, 92, 2.0, r.CHARGE if active else UI_GREY)
        for i in range(3):
            p.bolt(r.CX - r.BOLT_DX + i * r.BOLT_DX - 10, r.BOLT_Y, r.BOLT_K, active)
    finally:
        r.GREY = grey
    return big.resize((W, H), Image.LANCZOS)


UI = {a: ui_layer(a) for a in (False, True)}


# ---------------------------------------------------------------- preview
ORIG = r.background


def ui_over(pic, active):
    """Picture with icons, battery frames and bar track; the values are drawn on it at runtime."""
    ui = UI[active]
    shadow = ui.getchannel("A").filter(ImageFilter.GaussianBlur(2.2)).point(lambda v: int(v * .55))
    dark = Image.new("L", pic.size)                         # empty battery: dark glass
    k = ImageDraw.Draw(dark)
    for n in ("jHome", "jCar"):
        x, y, w, h = r.COMP[n][:4]
        k.rectangle([x - 1, y - 1, x + w, y + h], fill=175)
    out = Image.composite(Image.new("RGB", pic.size), pic, ImageChops.lighter(shadow, dark))
    out.paste(ui.convert("RGB"), (0, 0), ui.getchannel("A"))
    x, y, w, h = r.BAR
    ImageDraw.Draw(out).rectangle([x, y, x + w - 1, y + h - 1], fill=r.TRACK)
    return out


def preview(pic):
    r.background = lambda active: ui_over(pic, active)
    try:
        img = r.render_preview(dict(pv=7400, charge=11000, max_kw=22, charging=True, phases=3, batt_soc=65,
                                    car_soc=42, mode=1, vehicle="Zoe", limit="80 %", limit_set=True))
    finally:
        r.background = ORIG
    d, base = ImageDraw.Draw(img), ui_over(pic, False)
    for n, s in (("tModeCap", "Modus"), ("tLimitCap", "Ladelimit"), ("tVehicle", "Zoe"), ("tHomeSoc", "65 %"), ("tCarSoc", "42 %")):
        x, y, w, h, f, c, xc, _ = r.COMP[n]
        img.paste(base.crop((x, y, x + w, y + h)), (x, y))
        for dx, dy, col in ((1, 1, (0, 0, 0)), (0, 0, LIGHT), (1, 0, LIGHT)):   # shadow, fake bold
            r.draw_text(d, (x + dx, y + dy, w, h), s, r.font_for(f), col, xc)
    return img.crop((0, 0, r.VW, H))


TFT = OUT.parent / "tft"
FIRST = 2                     # picture ids 0 and 1: bg.png, bg_active.png
MAGIC = 100 + len(SCENES)     # "int scenes=..." in Program.s, tells the firmware that the pictures exist


def clean_active(pic):
    """Second picture of a scene: side columns without battery and icon, green wallbox, filled bolts."""
    out = ui_over(pic, True)
    for x, y, w, h in (r.HOME_COL, r.CAR_COL):
        out.paste(pic.crop((x, y, x + w, y + h)), (x, y))
    return out


def sparkles(pic, n=8):
    """Bright spots (stars, lights, windows) outside every area the firmware draws on."""
    g = np.asarray(pic.convert("L"), dtype=float)
    free = np.zeros(g.shape, bool)
    free[4:H - 4, 4:r.VW - 4] = True
    for x, y, w, h in [v[:4] for v in r.COMP.values()] + list(r.CROPS.values()) + [r.HOME_COL, r.CAR_COL, (84, 18, 56, 48)]:
        free[max(0, y - 3):y + h + 3, max(0, x - 3):x + w + 3] = False
    soft = np.asarray(pic.convert("L").filter(ImageFilter.GaussianBlur(6)), dtype=float)
    score = np.where(free, g - soft, -1)
    out = []
    while len(out) < n:
        y, x = divmod(int(score.argmax()), W)
        if score[y, x] < 12:
            break
        out.append((x, y))
        score[max(0, y - 14):y + 15, max(0, x - 14):x + 15] = -1
    return out


def render(name):
    pic = dict(SCENES)[name]().picture()
    pic.save(OUT / f"scene-{name}.png")
    p = preview(pic)
    p.resize((r.VW * 2, H * 2), Image.LANCZOS).save(OUT / f"scene-{name}-vorschau.png")
    ui = ui_over(pic, False)
    return p, ui, clean_active(pic), sparkles(ui)


def export(names, res):
    """out/tft/NN-name.png in the order of the picture list, plus standalone/src/scenes.h."""
    TFT.mkdir(exist_ok=True)
    for f in TFT.glob("*.png"):
        f.unlink()
    pics, rows = [("grund", Image.open(OUT.parent / "bg.png")), ("grund-aktiv", Image.open(OUT.parent / "bg_active.png"))], []
    for n, (_, ui, _a, _s) in zip(names, res):
        pics.append((n, ui))
    act = {}
    used = [r.HOME_COL, r.CAR_COL, *r.CROPS.values()]       # only these parts of the second picture are shown
    ids = []
    for n, (_, _ui, a, _s) in zip(names, res):
        k = b"".join(a.crop((x, y, x + w, y + h)).tobytes() for x, y, w, h in used)
        if k not in act:                                    # the four Advent scenes share one
            act[k] = len(pics)
            pics.append((n + "-aktiv", a))
        ids.append(act[k])
    for i, (n, im) in enumerate(pics):
        im.convert("RGB").save(TFT / f"{i:02d}-{n}.png")
    for i, (n, (*_, sp)) in enumerate(zip(names, res)):
        pts = ", ".join("{%d, %d}" % q for q in sp)
        rows.append(f"  {{{FIRST + i}, {ids[i]}, {len(sp)}, {{{pts}}}}},   // {n}")
    (r.ROOT / "standalone" / "src" / "scenes.h").write_text("\n".join([
        "// GENERATED by tools/scenes.py - do not edit.",
        "// Full-screen seasonal pictures in the TFT, same order as DecoId in season_data.h.",
        "#pragma once", "#include <stdint.h>", "",
        "struct SceneSpot { uint16_t x, y; };",
        "// bg: scene with icons; act: green wallbox, filled bolts, side columns without battery; spot: sparkling lights",
        "struct Scene { uint8_t bg, act, nspot; SceneSpot spot[8]; };",
        f"static const int SCENES_MAGIC = {MAGIC};    // \"int scenes={MAGIC}\" in Program.s of the HMI",
        f"static const uint16_t C_LIGHT = {r.rgb565(LIGHT)};",
        f"static const Scene SCENES[{len(rows)}] = {{", *rows, "};", ""]), encoding="utf-8")
    return len(pics)


def main():
    only = sys.argv[1:]
    names = [n for n, _ in SCENES if not only or n in only]
    with multiprocessing.Pool(4) as pool:
        res = pool.map(render, names)
    prev = [x[0] for x in res]
    if not only:
        print(export(names, res), "pictures ->", TFT)
    cols = 2
    sheet = Image.new("RGB", ((r.VW + 8) * cols, (H + 8) * -(-len(prev) // cols)), (30, 30, 30))
    for i, p in enumerate(prev):
        sheet.paste(p, (4 + i % cols * (r.VW + 8), 4 + i // cols * (H + 8)))
    sheet.save(OUT / ("scenes-auswahl.png" if only else "scenes-vorschau.png"))
    print(len(prev), "scenes ->", OUT)


if __name__ == "__main__":
    main()
