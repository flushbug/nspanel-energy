"""Runs the real display code on the PC (sim.cpp) and draws what the display would show.

    python tools/sim/run.py            (needs the MSVC build tools or g++)

Checks: number formats, no buffer overrun, old TFT gets no scene commands, final screens -> out/sim/*.png.
"""
import re, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import render as r
HERE, SRC, OUT = Path(__file__).parent, r.ROOT / "standalone" / "src", r.ROOT / "out" / "sim"
VC = r"C:\Program Files (x86)\Microsoft Visual Studio\2019\BuildTools\VC\Auxiliary\Build\vcvars64.bat"


def build(src, exe):
    args = [str(HERE / "sim.cpp"), str(src / "nextion.cpp"), str(src / "format.cpp")]
    if shutil.which("g++"):
        subprocess.run(["g++", "-std=c++17", "-I", str(HERE / "stub"), "-I", str(src), "-o", str(exe), *args], check=True)
        return
    work = exe.with_suffix("")
    work.mkdir(exist_ok=True)
    bat = work / "build.bat"
    bat.write_text(f'@call "{VC}" >nul\n@cl /nologo /utf-8 /std:c++17 /EHsc /w /I"{HERE / "stub"}" /I"{src}" /Fe"{exe}" ' + " ".join(f'"{a}"' for a in args) + "\n")
    p = subprocess.run(["cmd", "/c", str(bat)], cwd=work, capture_output=True, text=True, errors="replace")
    if p.returncode:
        raise SystemExit(p.stdout + p.stderr)


def rgb(c): return ((c >> 11) * 255 // 31, (c >> 5 & 63) * 255 // 63, (c & 31) * 255 // 31)


PICS = {}


def pic(i):
    if i not in PICS:
        PICS[i] = Image.open(next((r.ROOT / "out" / "tft").glob(f"{i:02d}-*.png"))).convert("RGB")
    return PICS[i]


def draw(log):
    img = pic(0).copy()
    for line in log.splitlines():
        c = line.split(" ", 1)[-1]
        d = ImageDraw.Draw(img)
        op, _, rest = c.partition(" ")
        a = rest.split(",")
        if c == "page 0":
            img = pic(0).copy()
        elif op == "pic":
            img.paste(pic(int(a[2])), (int(a[0]), int(a[1])))
        elif op == "picq":
            x, y, w, h, i = map(int, a)
            img.paste(pic(i).crop((x, y, x + w, y + h)), (x, y))
        elif op == "fill":
            x, y, w, h, col = map(int, a)
            d.rectangle([x, y, x + w - 1, y + h - 1], fill=rgb(col))
        elif op == "xstr":
            x, y, w, h, f, col, bg, xc, _yc, sta = map(int, a[:10])
            t = rest.split('"', 1)[1].rsplit('"', 1)[0]
            if sta == 0:
                img.paste(pic(bg).crop((x, y, x + w, y + h)), (x, y))
            elif sta == 1:
                d.rectangle([x, y, x + w - 1, y + h - 1], fill=rgb(bg))
            area = img.crop((x, y, x + w, y + h))      # text is clipped to its box
            r.draw_text(ImageDraw.Draw(area), (0, 0, w, h), t, r.font_for(f), rgb(col), xc)
            img.paste(area, (x, y))
    return img


def sim(exe, *a):
    p = subprocess.run([str(exe), *map(str, a)], capture_output=True)
    return p.returncode, p.stdout.decode("latin1").replace("\r", "")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    exe = OUT / "sim.exe"
    build(SRC, exe)
    num = sim(exe, "num")[1].split()
    want = ("0,0 0,0 0,4 4,2 11,0 19,9 19,9 20 20 20 22 100 150 - 0 0 0,4 4 11 20 20 20 20 20 22 100 150 - "
            "0,0 3,2 19,9 20 44 104").split()
    if num != want: raise SystemExit(f"number formats: {num}")
    motifs = re.findall(r"^  \{.*// (\w+)$", (SRC / "scenes.h").read_text(encoding="utf-8"), re.M)
    jobs = [("new", m, st, 1) for m in motifs for st in ("full" if m in ("winter", "ostern") else "kwh" if m in ("sommer", "herbst") else "idle" if m in ("fruehling", "martin") else "charge",)]
    jobs += [("new", m, "kwh", 1) for m in motifs if m not in ("sommer", "herbst", "winter")]
    jobs += [("new", "winter", st, sl) for st in ("charge", "idle", "kwh", "full", "big", "change", "off") for sl in (1, 4)]
    jobs += [("mute", "advent2", "charge", 1), ("old", "winter", "charge", 1), ("old", "advent4", "kwh", 1), ("old", "-", "off", 1)]
    bad = 0
    with ThreadPoolExecutor(4) as ex:
        res = list(ex.map(lambda j: sim(exe, *j), jobs))
    for j, (code, log) in zip(jobs, res):
        name = "-".join(map(str, j))
        (OUT / f"{name}.log").write_text(log, encoding="utf-8")
        err = []
        if code: err.append(f"exit {code}: {log.splitlines()[-1]}")
        if j[0] == "old" and re.search(r" pic 0,0|,1,3,\"(Modus|Ladelimit)", log): err.append("scene commands on the old TFT")
        cmds = [l for l in log.splitlines() if l[0].isdigit()]
        full = [i for i, l in enumerate(cmds) if " pic 0,0" in l]
        info = ""
        if full:
            t0 = int(cmds[full[-1]].split()[0])
            info = f"{len(full)} x scene, values done after {max(int(l.split()[0]) for l in cmds if ' xstr' in l) - t0} ms"
        img = draw(log).crop((0, 0, r.VW, r.H))
        img.save(OUT / f"{name}.png")
        peak = re.search(r"#peak (\d+)", log)
        bad += bool(err)
        print(("FAIL " if err else "ok   ") + f"{name:26} peak {peak.group(1) if peak else '?':>5} B  {info} {'; '.join(err)}")
    print("FAILED" if bad else "all ok", len(jobs))
    return bad


if __name__ == "__main__":
    sys.exit(main())
