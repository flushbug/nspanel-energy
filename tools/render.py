"""
NSPanel EU (480x320) - simple wallbox layout in the style of the T-Display
variant of wallbox-knob-display.

Single source of truth for all coordinates. Generates:
  out/bg.png          Nextion picture 0: static background (icons grey, bolts outlined)
  out/bg_active.png   Nextion picture 1: wallbox icon green, phase bolts filled
  out/preview.png     background + sample values (what the panel will look like)
  out/preview_2x.png  same, scaled x2
  out/preview_states.png  charging next to idle without a car (README)
  ../HMI-SETUP.md     one-time Nextion Editor setup (images, fonts, page)
  ../esphome/nspanel-garage.yaml  ESPHome config, only if the (local) template tools/nspanel-garage.in.yaml exists
  ../standalone/src/layout.h      same layout for the standalone firmware

Run:  python tools/render.py
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
OUT.mkdir(exist_ok=True)

W, H = 480, 320
# The NSPanel EU bezel hides roughly the last 30-40 px on the right (car side).
# All content stays within VW; the rest of the screen stays black.
VW = 440
# Montserrat, the font of the evcc web UI (SIL OFL 1.1, see fonts/OFL.txt): free to
# redistribute, so the fonts built from it may ship inside the published TFT.
FONT_DIR = ROOT / "fonts"


# ---- colours (same as the knob / T-Display) ---------------------------------
def hexc(v): return ((v >> 16) & 255, (v >> 8) & 255, v & 255)


BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
PV = hexc(0xFFC107)
CHARGE = hexc(0x4CAF50)
GREY = hexc(0x9E9E9E)
TRACK = hexc(0x2A2A2A)
OFF = hexc(0x757575)
SMART = hexc(0x2196F3)
NOW = hexc(0xF44336)
PHASE = hexc(0xFFD600)
BATT_LOW = hexc(0xF44336)
BATT_MID = hexc(0xFFC107)
BATT_HIGH = hexc(0x4CAF50)


def rgb565(c):
    r, g, b = c
    return ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)


# Nextion fonts (Tools > Font Generator, ISO-8859-1). "height" = full cell
# height in steps of 8; xstr centres the cell in its box.
# "name" is the font name entered in the Nextion Font Generator; "face" the installed font.
# Windows lists the Bold file as "Montserrat" (with Bold ticked) and Medium as "Montserrat Medium".
FONTS = {  # id: (name, cell height, face, file)
    0: ("montserrat24", 24, "Montserrat Medium", "Montserrat-Medium.ttf"),
    1: ("montserrat40b", 40, "Montserrat + Bold", "Montserrat-Bold.ttf"),
    2: ("montserrat64b", 64, "Montserrat + Bold", "Montserrat-Bold.ttf"),
}


def font_for(i):
    _, cell, _, file = FONTS[i]
    size = cell
    while True:
        f = ImageFont.truetype(str(FONT_DIR / file), size)
        if sum(f.getmetrics()) <= cell:
            return f
        size -= 1


# ---- geometry -----------------------------------------------------------------
# side batteries (house left, car right)
BAT_W, BAT_Y, BAT_H = 44, 22, 158
BAT_L_X, BAT_R_X = 16, VW - 16 - BAT_W
ICON_Y = 192                     # house / car icon top
# centre column
IX = 112                         # centre x of the PV / wallbox icons
VX = BAT_R_X - 14                # right edge of the values
BAR = (90, 166, VW - 180, 16)    # charge bar x, y, w, h
CX = BAR[0] + BAR[2] // 2        # phases + mode centred under the bar
BOLT_Y, BOLT_K, BOLT_DX = 196, 1.6, 32
# Bottom row, one card above each button (variant B, issue #2): caption + value box.
# Left = mode, right = charge limit (swapped by the firmware with "Tasten tauschen").
# The cards cover the arrows of the background picture, so the TFT stays unchanged.
CAP_Y, CARD_Y, CARD_W = 254, 278, 180
LEFT_X, RIGHT_X = 20, 250
ARROW_Y = 284                    # arrows in the background picture (covered by the cards)

MODES = [("off", "Aus", OFF), ("smart", "Smart", SMART), ("now", "Sofort", NOW)]

# Dynamic areas drawn by the firmware: name -> (x, y, w, h, font, colour, xcen, sample)
# font None = filled area (bar / battery), not text. Samples are worst cases.
COMP = {
    "tPv": (140, 10, VX - 140, 64, 2, PV, 2, "24,4 kW"),
    "tCharge": (140, 86, VX - 140, 64, 2, CHARGE, 2, "24,4 kW"),
    "jCharge": (*BAR, None, CHARGE, None, 50),
    "jHome": (BAT_L_X + 4, BAT_Y + 4, BAT_W - 8, BAT_H - 8, None, BATT_HIGH, None, 65),
    "jCar": (BAT_R_X + 4, BAT_Y + 4, BAT_W - 8, BAT_H - 8, None, BATT_MID, None, 42),
    "tHomeSoc": (0, 220, BAT_L_X * 2 + BAT_W, 24, 0, GREY, 1, "100 %"),
    # 20 px wider than the car column (reaches left of it) for "44,4 kWh" (#6, #11: one decimal
    # below 100 kWh); cleared separately
    "tCarSoc": (VW - (16 * 2 + BAT_W) - 20, 220, 16 * 2 + BAT_W + 20, 24, 0, GREY, 1, "44,4 kWh"),
    "tLimitCap": (RIGHT_X, CAP_Y, CARD_W, 24, 0, GREY, 1, "Ladelimit"),
    "tLimit": (RIGHT_X, CARD_Y, CARD_W, 40, 1, WHITE, 1, "100 kWh"),
    "tModeCap": (LEFT_X, CAP_Y, CARD_W, 24, 0, GREY, 1, "Modus"),
    "tMode": (LEFT_X, CARD_Y, CARD_W, 40, 1, WHITE, 1, "Sofort"),
    # name of the connected vehicle (evcc vehicleTitle), between phase bolts and mode box
    # 6 px narrower than the bar on each side (still centred): room for tCarSoc
    "tVehicle": (BAR[0] + 6, 229, BAR[2] - 12, 24, 0, GREY, 1, "Mein Elektroauto"),
}
# drawn twice, the second time 1 px to the right without background (xstr sta=3):
# looks bold without an extra font in the TFT
FAKE_BOLD = {"tVehicle"}
# picture crops (picq from picture 0 or 1)
CROPS = {
    "qBox": (IX - 20, 88, 40, 50),                  # wallbox icon: grey (0) / green (1)
}
# whole house column (battery, icon, %): blanked with fill when there is no home
# battery, restored with picq from picture 0. Deliberately overlaps jHome/tHomeSoc,
# so it is not part of CROPS (overlap check).
HOME_COL = (0, BAT_Y - 12, BAT_L_X * 2 + BAT_W, 246 - (BAT_Y - 12))
# whole car column (battery, icon, %): blanked while no vehicle SoC is known
# (starts right of the value boxes, which reach x = VW - 74)
CAR_COL = (VW - 74, BAT_Y - 12, 74, 246 - (BAT_Y - 12))
for _p in range(3):
    CROPS[f"qPh{_p + 1}"] = (CX - BOLT_DX + _p * BOLT_DX - 12, BOLT_Y - 2, 24, 34)


# ---- icons ----------------------------------------------------------------------
class Painter:
    def __init__(self, img):
        self.d = ImageDraw.Draw(img)

    def poly(self, pts, c): self.d.polygon(pts, fill=c)
    def rect(self, x, y, w, h, c): self.d.rectangle([x, y, x + w - 1, y + h - 1], fill=c)

    def battery(self, x, y, w, h):
        cap_w, cap_h = w // 2, 8
        self.rect(x + (w - cap_w) // 2, y - cap_h, cap_w, cap_h, GREY)
        self.d.rectangle([x, y, x + w - 1, y + h - 1], outline=GREY, width=3)

    def solar(self, mx, ty, k):
        tl, tr, bl, br, h = mx - 8 * k, mx + 12 * k, mx - 12 * k, mx + 8 * k, 12 * k
        self.poly([(tl, ty), (tr, ty), (br, ty + h), (bl, ty + h)], PV)
        for i in (1, 2):
            yy = ty + i * h / 3
            off = (yy - ty) * 4 * k / h
            self.d.line([(tl - off, yy), (tr - off, yy)], fill=BLACK, width=max(1, int(k)))
            xt, xb = tl + i * (tr - tl) / 3, bl + i * (br - bl) / 3
            self.d.line([(xt, ty), (xb, ty + h)], fill=BLACK, width=max(1, int(k)))
        self.d.line([(mx, ty + h), (mx, ty + h + 4 * k)], fill=PV, width=int(k))
        self.d.line([(mx - 4 * k, ty + h + 4 * k), (mx + 4 * k, ty + h + 4 * k)], fill=PV, width=int(k))

    def wallbox(self, mx, ty, k, col):
        def R(x, y, w, h): self.rect(mx + x * k, ty + y * k, w * k, h * k, col)
        R(-8, 0, 11, 18); R(-10, 18, 15, 2)
        self.poly([(mx - 1 * k, ty + 3 * k), (mx - 6 * k, ty + 10 * k), (mx - 2 * k, ty + 10 * k)], BLACK)
        self.poly([(mx - 4 * k, ty + 8 * k), (mx + 1 * k, ty + 8 * k), (mx - 5 * k, ty + 15 * k)], BLACK)
        R(3, 5, 5, 2); R(6, 5, 2, 9); R(5, 13, 4, 5)

    def house(self, mx, ty, k):
        self.poly([(mx - 9 * k, ty + 7 * k), (mx, ty), (mx + 9 * k, ty + 7 * k)], GREY)
        self.rect(mx - 6 * k, ty + 7 * k, 13 * k, 8 * k, GREY)
        self.rect(mx - 1 * k, ty + 10 * k, 3 * k, 5 * k, BLACK)

    def car(self, mx, ty, k):
        self.rect(mx - 9 * k, ty + 5 * k, 19 * k, 6 * k, GREY)
        self.poly([(mx - 6 * k, ty + 5 * k), (mx - 3 * k, ty + 1 * k), (mx - 3 * k, ty + 5 * k)], GREY)
        self.rect(mx - 3 * k, ty + 1 * k, 7 * k, 4 * k, GREY)
        self.poly([(mx + 4 * k, ty + 1 * k), (mx + 7 * k, ty + 5 * k), (mx + 4 * k, ty + 5 * k)], GREY)
        for cx in (mx - 5 * k, mx + 6 * k):
            self.d.ellipse([cx - 3 * k, ty + 8 * k, cx + 3 * k, ty + 14 * k], fill=BLACK)
            self.d.ellipse([cx - 2 * k, ty + 9 * k, cx + 2 * k, ty + 13 * k], fill=GREY)

    def bolt(self, x0, y0, k, filled):
        pts = [(x0 + bx * k, y0 + by * k) for bx, by in
               zip([5, 12, 7, 12, 2, 5, 0], [0, 0, 7, 7, 18, 10, 10])]
        if filled:
            self.poly(pts, PHASE)
        self.d.line(pts + [pts[0]], fill=PHASE, width=2)

    def arrow(self, cx, cy, left):
        s = 14
        if left:
            self.poly([(cx - s, cy), (cx + s * 0.8, cy - s), (cx + s * 0.8, cy + s)], GREY)
        else:
            self.poly([(cx + s, cy), (cx - s * 0.8, cy - s), (cx - s * 0.8, cy + s)], GREY)


def background(active):
    """active=False: picture 0, active=True: picture 1 (lit wallbox icon + bolts)."""
    img = Image.new("RGB", (W, H), BLACK)
    p = Painter(img)
    p.battery(BAT_L_X, BAT_Y, BAT_W, BAT_H)
    p.battery(BAT_R_X, BAT_Y, BAT_W, BAT_H)
    p.house(BAT_L_X + BAT_W // 2, ICON_Y, 1.6)
    p.car(BAT_R_X + BAT_W // 2, ICON_Y, 1.6)
    p.solar(IX, 26, 1.9)
    p.wallbox(IX + 2, 92, 2.0, CHARGE if active else GREY)
    for i in range(3):
        p.bolt(CX - BOLT_DX + i * BOLT_DX - 10, BOLT_Y, BOLT_K, active)
    p.rect(*BAR, TRACK)
    p.arrow(34, ARROW_Y, True)
    p.arrow(VW - 34, ARROW_Y, False)
    return img


def draw_text(d, box, text, f, col, xcen):
    x, y, w, h = box
    tw = d.textlength(text, font=f)
    asc, desc = f.getmetrics()
    ty = y + (h - (asc + desc)) // 2
    tx = x if xcen == 0 else (x + (w - tw) / 2 if xcen == 1 else x + w - tw)
    d.text((tx, ty), text, font=f, fill=col)


def batt_colour(soc):
    return BATT_LOW if soc < 20 else (BATT_MID if soc < 50 else BATT_HIGH)


def render_preview(state):
    """Mirror of the firmware drawing code (standalone/src/nextion.cpp) with sample values."""
    bg, act = background(False), background(True)
    img = bg.copy()
    d = ImageDraw.Draw(img)

    def text(name, s, col=None, solid=None):
        x, y, w, h, f, c, xcen, _ = COMP[name]
        if solid is not None:
            d.rectangle([x, y, x + w - 1, y + h - 1], fill=solid)
        draw_text(d, (x, y, w, h), s, font_for(f), col or c, xcen)
        if name in FAKE_BOLD:
            draw_text(d, (x + 1, y, w, h), s, font_for(f), col or c, xcen)

    def vfill(name, soc):
        x, y, w, h = COMP[name][:4]
        f = int(h * soc / 100 + 0.5)
        if f:
            d.rectangle([x, y + h - f, x + w - 1, y + h - 1], fill=batt_colour(soc))

    def crop(name, lit):
        x, y, w, h = CROPS[name]
        img.paste((act if lit else bg).crop((x, y, x + w, y + h)), (x, y))

    def kw(w):   # default: one decimal; setting off: whole kW, below 1 kW one decimal
        v = round(w / 100) / 10
        if state.get("power_decimal", True) or v < 1:
            return ("%.1f kW" % v).replace(".", ",")
        return "%d kW" % round(w / 1000)
    text("tPv", kw(state["pv"]))
    text("tCharge", kw(state["charge"]), None if state["charging"] else GREY)
    crop("qBox", state["charging"])
    x, y, w, h = BAR
    lit = int(w * min(max(state["charge"] / 1000 / state["max_kw"], 0), 1) + 0.5)
    if lit:
        d.rectangle([x, y, x + lit - 1, y + h - 1], fill=CHARGE)
    if state["batt_soc"] is None:
        x, y, w, h = HOME_COL
        d.rectangle([x, y, x + w - 1, y + h - 1], fill=BLACK)
    else:
        vfill("jHome", state["batt_soc"])
        text("tHomeSoc", "%d %%" % state["batt_soc"])
    def kwh(e):   # charged energy: one decimal rounded down, whole kWh from 100 on (kwhNum)
        t = int(e * 10 + 0.001)
        return ("%d" % (t // 10) if t >= 1000 else "%d,%d" % (t // 10, t % 10)) + " kWh"
    if state["car_soc"] is None and state.get("limit_kwh"):
        # #6: no SoC but a kWh limit -> battery = charged / limit in green, text = charged kWh
        e, lim = state["charged_kwh"], state["limit_kwh"]
        x, y, w, h = COMP["jCar"][:4]
        f = int(h * min(e / lim, 1) + 0.5)
        if f:
            d.rectangle([x, y + h - f, x + w - 1, y + h - 1], fill=BATT_HIGH)
        text("tCarSoc", kwh(e))
    elif state["car_soc"] is None and state.get("limit_kwh") == 0:
        # #11: no SoC, limit "voll" -> column black, only the charged kWh
        x, y, w, h = CAR_COL
        d.rectangle([x, y, x + w - 1, y + h - 1], fill=BLACK)
        text("tCarSoc", kwh(state["charged_kwh"]))
    elif state["car_soc"] is None:
        x, y, w, h = CAR_COL
        d.rectangle([x, y, x + w - 1, y + h - 1], fill=BLACK)
    else:
        vfill("jCar", state["car_soc"])
        text("tCarSoc", "%d %%" % state["car_soc"])
    for i in range(3):
        crop(f"qPh{i + 1}", state["charging"] and i < state["phases"])
    if state.get("vehicle"):
        text("tVehicle", state["vehicle"])
    key, label, col = MODES[state["mode"]]
    text("tLimitCap", "Ladelimit", solid=BLACK)
    text("tLimit", state["limit"], None if state["limit_set"] else GREY, solid=TRACK)
    text("tModeCap", "Modus", solid=BLACK)
    text("tMode", label, solid=col)
    return img


def check_layout():
    """Fail on overlapping areas, fonts taller than their box, or samples that overflow."""
    errors = []
    items = [(n, v[:4]) for n, v in COMP.items()] + list(CROPS.items())
    for n, (x, y, w, h, f, *_r) in COMP.items():
        if f is not None and FONTS[f][1] > h:
            errors.append(f"{n}: font {f} ({FONTS[f][1]} px) higher than box ({h} px)")
        if f is not None and font_for(f).getlength(str(_r[-1])) > w:
            errors.append(f"{n}: sample '{_r[-1]}' wider than {w} px")
    for n, (x, y, w, h) in items:
        if x < 0 or y < 0 or x + w > VW or y + h > H:
            errors.append(f"{n}: outside the screen")
    for i, (n1, a) in enumerate(items):
        for n2, b in items[i + 1:]:
            if a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]:
                errors.append(f"{n1} overlaps {n2}")
    for area, (hx, hy, hw, hh), own in (("HOME_COL", HOME_COL, ("jHome", "tHomeSoc")), ("CAR_COL", CAR_COL, ("jCar", "tCarSoc"))):
        for n, (x, y, w, h) in items:
            if n not in own and x < hx + hw and hx < x + w and y < hy + hh and hy < y + h:
                errors.append(f"{area} overlaps {n}")
    if errors:
        raise SystemExit("layout errors:\n  " + "\n  ".join(errors))


# ---- generated files --------------------------------------------------------------
PALETTE = {"BLACK": BLACK, "WHITE": WHITE, "PV": PV, "CHARGE": CHARGE, "GREY": GREY,
           "TRACK": TRACK, "OFF": OFF, "SMART": SMART, "NOW": NOW,
           "BATT_LOW": BATT_LOW, "BATT_MID": BATT_MID, "BATT_HIGH": BATT_HIGH}


def layout_cpp():
    """Layout constants as C++, pasted into the draw lambda of the YAML."""
    L = ["// ---- layout, generated by tools/render.py",
         "struct Box { int x, y, w, h, font, xcen; };",
         "static const int PIC_BG = 0;      // icons grey, bolts outlined",
         "static const int PIC_ACTIVE = 1;  // wallbox icon green, bolts filled"]
    L += [f"static const uint16_t C_{k} = {rgb565(v)};" for k, v in PALETTE.items()]
    for n, (x, y, w, h, f, c, xcen, _) in COMP.items():
        L.append(f"static const Box {n}{{{x}, {y}, {w}, {h}, {-1 if f is None else f}, "
                 f"{0 if xcen is None else xcen}}};")
    L.append("static const Box qHomeCol{%d, %d, %d, %d, -1, 0};" % HOME_COL)
    L.append("static const Box qCarCol{%d, %d, %d, %d, -1, 0};" % CAR_COL)
    for n, (x, y, w, h) in CROPS.items():
        L.append(f"static const Box {n}{{{x}, {y}, {w}, {h}, -1, 0}};")
    L.append("static const Box *const qPhase[3] = {&qPh1, &qPh2, &qPh3};")
    return L


def layout_h():
    """Same layout constants for the standalone firmware (standalone/src/layout.h)."""
    lines = ["// GENERATED by tools/render.py - do not edit.", "#pragma once", "#include <stdint.h>", ""]
    return "\n".join(lines + layout_cpp()) + "\n"


def device_yaml():
    tpl = (ROOT / "tools" / "nspanel-garage.in.yaml").read_text(encoding="utf-8")
    marker = "          // @LAYOUT@"
    assert marker in tpl
    tpl = tpl.replace(marker, "\n".join("          " + l for l in layout_cpp()))
    return tpl.replace("# @GENERATED@",
                       "# GENERATED by tools/render.py from tools/nspanel-garage.in.yaml - edit those.")


def setup_md():
    fonts = "\n".join(f"| {i} | {face} | {cell} | `{n}` |" for i, (n, cell, face, _f) in FONTS.items())
    return f"""# HMI-Einrichtung im Nextion Editor (einmalig)

Automatisch erzeugt von `tools/render.py` - nicht von Hand bearbeiten.

Die HMI-Datei enthält **keine Komponenten**. Die Firmware zeichnet alle Werte zur Laufzeit
mit `xstr`, `fill` und `picq` an die Positionen aus `tools/render.py`.

## 1. Neues Projekt

- Device: **NX4832F035_011** (Discovery, 3.5", 480 x 320)
- Display Direction: **270 (Horizontal)** – beim NSPanel EU steht das Bild mit 90 auf dem Kopf
- Character encoding: **iso-8859-1**

## 2. Bilder (Picture-Liste, Reihenfolge = ID)

Alle Dateien aus `out/tft/` in der Reihenfolge ihrer Nummer hinzufügen. Die Nummer im Dateinamen
muss mit der ID in der Picture-Liste übereinstimmen. Erzeugt werden sie mit `python tools/scenes.py`.

| ID | Datei | Zweck |
|---|---|---|
| 0 | `00-grund.png` (= `out/bg.png`) | Seitenhintergrund (Wallbox-Symbol grau, Phasen-Blitze leer) |
| 1 | `01-grund-aktiv.png` (= `out/bg_active.png`) | Quelle für Wallbox-Symbol grün und gefüllte Blitze |
| 2–17 | `02-winter.png` … `17-silvester.png` | Szenen des Spezial-Designs |
| 18–30 | `18-winter-aktiv.png` … `30-silvester-aktiv.png` | dazu je Szene: aktive Symbole, leere Seitenspalten |

## 3. Fonts (Tools > Font Generator, Code page **ISO-8859-1**, Reihenfolge = ID)

| ID | Font | Height | Font name |
|---|---|---|---|
{fonts}

Vorher die beiden Dateien aus `fonts/` in Windows installieren (Rechtsklick → *Installieren*):
der Font Generator bietet nur installierte Schriften an. Windows zeigt sie als
*Montserrat Medium* (Häkchen bei *Bold* aus) und *Montserrat* (das ist die Bold-Datei,
Häkchen bei *Bold* an – es werden die echten Bold-Glyphen genommen, nichts künstlich verfettet).
Montserrat ist die Schrift der evcc-Oberfläche,
Lizenz SIL Open Font License 1.1 (`fonts/OFL.txt`).

## 4. Program.s

Die Zeile `baud=9600` in **`baud=115200`** ändern. Die Firmware spricht das Display mit 115200 Baud an;
passt die Zeile nicht, bleibt es beim Hintergrundbild ohne Werte
und das Display zeigt nur den Hintergrund.

Ganz oben, direkt unter `int sys0=0,sys1=0,sys2=0`, eine eigene Zeile **`int scenes=116`** ergänzen
(Variablen müssen vor allen Befehlen wie `baud=` stehen, sonst bricht der Compiler ab). Daran erkennt die Firmware ab v0.7.0, dass
die Szenen im TFT sind. Fehlt die Zeile, zeigt sie das einfachere Spezial-Design aus v0.6.

## 5. Seite

- Seite `page0` in **`main`** umbenennen
- `sta` = **image**, `pic` = **0**
- Event *Postinitialize*: `sendme`
  (meldet der Firmware jedes Neuladen der Seite, danach wird alles neu gezeichnet)

## 6. Kompilieren

*File > TFT file output* → `nspanel-garage.tft`, danach auf der Webseite des Panels unter
*Display-TFT hochladen* einspielen. Für eine Veröffentlichung HMI und TFT als
`tft/nspanel-garage.HMI` und `tft/nspanel-garage.tft` ablegen: Die Release-Action hängt das TFT
an jedes Release.

Ein neues TFT ist nur nötig, wenn sich Bilder oder Fonts ändern.
"""


if __name__ == "__main__":
    check_layout()
    background(False).save(OUT / "bg.png")
    background(True).save(OUT / "bg_active.png")
    prev = render_preview(dict(pv=7400, charge=11000, max_kw=22, charging=True, phases=3,
                               batt_soc=65, car_soc=42, mode=1, vehicle="Zoe",
                               limit="80 %", limit_set=True))
    prev.save(OUT / "preview.png")
    prev.resize((W * 2, H * 2), Image.NEAREST).save(OUT / "preview_2x.png")
    idle = render_preview(dict(pv=2300, charge=4200, max_kw=11, charging=True, phases=1,
                               batt_soc=88, car_soc=None, mode=2, vehicle="Corsa",
                               limit="10 kWh", limit_set=True, limit_kwh=10, charged_kwh=3.4))
    states = Image.new("RGB", (W * 2 + 16, H), (40, 40, 40))   # README image: charging | no car
    states.paste(prev, (0, 0))
    states.paste(idle, (W + 16, 0))
    states.save(OUT / "preview_states.png")
    full = render_preview(dict(pv=2300, charge=10600, max_kw=22, charging=True, phases=3,
                               batt_soc=None, car_soc=None, mode=2, vehicle="Q4 e-tron",
                               limit="voll", limit_set=True, limit_kwh=0, charged_kwh=44.4))
    full.save(OUT / "preview_full.png")   # #11: limit "voll", widest charged-energy text
    (ROOT / "HMI-SETUP.md").write_text(setup_md(), encoding="utf-8")
    if (ROOT / "tools" / "nspanel-garage.in.yaml").exists():   # ESPHome variant, not part of the repo
        (ROOT / "esphome").mkdir(exist_ok=True)
        (ROOT / "esphome" / "nspanel-garage.yaml").write_text(device_yaml(), encoding="utf-8")
    (ROOT / "standalone" / "src" / "layout.h").write_text(layout_h(), encoding="utf-8")
    print("ok")
