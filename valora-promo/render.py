import json, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FPS = 60
S = 1080
FB = "/home/appuser/.local/lib/python3.12/site-packages/matplotlib/mpl-data/fonts/ttf/DejaVuSans-Bold.ttf"
TL = json.load(open("audio/scene_timeline.json"))
TOTAL = TL["total"]
STARTS = TL["starts"]
ENDS = TL["ends"]
GAP = 0.15

INK = (10, 10, 12)
WHITE = (255, 255, 255)
GRAY_BG = (243, 243, 245)
GRAY_CARD = (228, 228, 232)
DARK_CARD = (28, 28, 32)
ORANGE = (255, 90, 31)
BLUE = (45, 127, 249)
GREEN = (34, 197, 94)
CYAN = (6, 182, 212)
PURPLE = (139, 92, 246)
RED = (235, 61, 72)

def clamp(v, a, b): return max(a, min(b, v))

def ease_expo(p):
    p = clamp(p, 0, 1)
    return 1.0 if p >= 1 else 1 - 2 ** (-10 * p)

def ease_back(p):
    p = clamp(p, 0, 1)
    c = 2.2
    return 1 + (c + 1) * (p - 1) ** 3 + c * (p - 1) ** 2

# ---------------- flat background ----------------
def flat_bg(color, t, decor=()):
    cv = Image.new("RGB", (S, S), color)
    if decor:
        d = ImageDraw.Draw(cv)
        for i, (cx, cy, r, col, amp) in enumerate(decor):
            ox = amp * math.sin(t * 0.5 + i * 2.1)
            oy = amp * math.cos(t * 0.42 + i * 1.3)
            d.ellipse([cx - r + ox, cy - r + oy, cx + r + ox, cy + r + oy], fill=col)
    return cv

def deco_light(t):
    return [(S - 120, 80, 300, (255, 205, 180), 26),
            (60, S - 60, 260, (187, 214, 255), 22)]

def deco_dark(t):
    return [(S - 100, 60, 280, (36, 34, 44), 24),
            (50, S - 50, 250, (32, 40, 58), 20)]

# ---------------- flat components ----------------
def flat_card(cv, rect, radius=36, fill=GRAY_CARD, shadow=True, shadow_col=(0, 0, 0, 45)):
    x0, y0, x1, y1 = [int(v) for v in rect]
    if shadow:
        sh = Image.new("RGBA", cv.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle([x0 + 4, y0 + 10, x1 + 4, y1 + 10], radius, fill=shadow_col)
        sh = sh.filter(ImageFilter.GaussianBlur(8))
        cv.paste(sh, (0, 0), sh)
    d = ImageDraw.Draw(cv)
    d.rounded_rectangle(rect, radius, fill=fill)

def pill(cv, txt, center, size=44, tl=0.0, delay=0.0, pad=40, fill=WHITE, fg=INK,
         bg_for_shadow=INK, slide=0.0):
    if tl < delay: return
    p = ease_back((tl - delay) / 0.3)
    a = int(255 * ease_expo((tl - delay) / 0.2))
    ti = text_img(txt, size, color=fg, ls=0.10)
    w, h = ti.size
    rect = (center[0] - w / 2 - pad, center[1] - h / 2 - pad * 0.5,
            center[0] + w / 2 + pad, center[1] + h / 2 + pad * 0.5)
    stage = Image.new("RGBA", cv.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(stage)
    off = slide * (1 - ease_expo((tl - delay) / 0.3))
    r = [v + (off if i % 2 == 0 else 0) for i, v in enumerate(rect)]
    r = (rect[0] + off, rect[1], rect[2] + off, rect[3])
    rad = (r[3] - r[1]) / 2
    sd.rounded_rectangle(r, rad, fill=fill + (a,))
    st = stage.crop([int(v) for v in r])
    full = Image.new("RGBA", (int(r[2] - r[0]), int(r[3] - r[1])), (0, 0, 0, 0))
    full.paste(st, (0, 0))
    full.alpha_composite(ti, (int(w / 2 - ti.width / 2), int(h / 2 - ti.height / 2)))
    pop(cv, full, (r[0] + (r[2] - r[0]) / 2, center[1]), scale=0.6 + 0.4 * p, alpha=a)

def num_chip(cv, center, num, size=64, fill=ORANGE, fg=WHITE, tl=0.0, delay=0.0):
    if tl < delay: return
    p = ease_back((tl - delay) / 0.32)
    box = int(size * 1.3)
    im = Image.new("RGBA", (box, box), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle([0, 0, box - 1, box - 1], box * 0.32, fill=fill + (255,))
    ti = text_img(num, size, color=fg, ls=0.0, shadow=False)
    im.alpha_composite(ti, (int(box / 2 - ti.width / 2), int(box / 2 - ti.height / 2)))
    pop(cv, im, center, scale=0.5 + 0.5 * p)

# ---------------- text ----------------
_fcache = {}
def font(sz):
    if sz not in _fcache:
        _fcache[sz] = ImageFont.truetype(FB, sz)
    return _fcache[sz]

_tcache = {}
def text_img(txt, size, color=(255, 255, 255), ls=0.04, shadow=False):
    key = (txt, size, color, ls, shadow)
    if key in _tcache:
        return _tcache[key]
    f = font(size)
    tmp = Image.new("L", (10, 10)); td = ImageDraw.Draw(tmp)
    widths = [td.textlength(c, font=f) for c in txt]
    sp = size * ls
    W = int(sum(widths) + sp * max(0, len(txt) - 1)) + 60
    H = int(size * 1.7)
    mask = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(mask)
    x = 30.0
    for c, wd in zip(txt, widths):
        d.text((x, size * 0.25), c, font=f, fill=255)
        x += wd + sp
    bb = mask.getbbox()
    if bb:
        pad = 12
        bb = (max(0, bb[0] - pad), max(0, bb[1] - pad), min(W, bb[2] + pad), min(H, bb[3] + pad))
        mask = mask.crop(bb)
    W, H = mask.size
    im = Image.new("RGBA", (W, H), color + (255,))
    im.putalpha(mask)
    if shadow:
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sh.paste(Image.new("RGBA", (W, H), (0, 0, 0, 60)), (0, 10), mask)
        sh = sh.filter(ImageFilter.GaussianBlur(9))
        base = Image.new("RGBA", (W, H + 14), (0, 0, 0, 0))
        base.paste(sh, (0, 0), sh)
        base.alpha_composite(im, (0, 0))
        im = base
    _tcache[key] = im
    return im

def pop(cv, im, center, scale=1.0, alpha=255):
    w, h = im.size
    nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
    im2 = im.resize((nw, nh), Image.BILINEAR)
    if alpha < 255:
        a = im2.split()[3].point(lambda v: v * alpha // 255)
        im2.putalpha(a)
    cv.paste(im2, (int(center[0] - nw / 2), int(center[1] - nh / 2)), im2)

def icon(name, sz, color=(255, 255, 255)):
    im = Image.new("RGBA", (sz * 2, sz * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    s = sz * 2
    w = max(7, s // 9)
    if name == "person":
        d.ellipse([s * 0.32, s * 0.10, s * 0.68, s * 0.46], fill=color)
        d.rounded_rectangle([s * 0.20, s * 0.52, s * 0.80, s * 1.0], s * 0.28, fill=color)
    elif name == "card":
        d.rounded_rectangle([s * 0.08, s * 0.22, s * 0.92, s * 0.80], s * 0.10, outline=color, width=w)
        d.rectangle([s * 0.08, s * 0.36, s * 0.92, s * 0.48], fill=color)
    elif name == "box":
        d.rounded_rectangle([s * 0.14, s * 0.28, s * 0.86, s * 0.94], s * 0.06, outline=color, width=w)
        d.rectangle([s * 0.46, s * 0.28, s * 0.54, s * 0.94], fill=color)
        d.line([s * 0.10, s * 0.28, s * 0.50, s * 0.08], fill=color, width=w)
        d.line([s * 0.90, s * 0.28, s * 0.50, s * 0.08], fill=color, width=w)
    elif name == "bag":
        d.rounded_rectangle([s * 0.16, s * 0.32, s * 0.84, s * 0.92], s * 0.10, outline=color, width=w)
        d.arc([s * 0.30, s * 0.06, s * 0.70, s * 0.52], 180, 360, fill=color, width=w)
    elif name == "plus":
        d.line([s * 0.5, s * 0.18, s * 0.5, s * 0.82], fill=color, width=w)
        d.line([s * 0.18, s * 0.5, s * 0.82, s * 0.5], fill=color, width=w)
    elif name == "arrow":
        d.line([s * 0.15, s * 0.5, s * 0.80, s * 0.5], fill=color, width=w)
        d.line([s * 0.58, s * 0.28, s * 0.80, s * 0.5], fill=color, width=w)
        d.line([s * 0.58, s * 0.72, s * 0.80, s * 0.5], fill=color, width=w)
    elif name == "check":
        d.line([s * 0.20, s * 0.52, s * 0.44, s * 0.76], fill=color, width=w)
        d.line([s * 0.44, s * 0.76, s * 0.82, s * 0.26], fill=color, width=w)
    return im.resize((sz, sz), Image.LANCZOS)

# ---------------- fx ----------------
def ring(cv, center, p, color=ORANGE, max_r=560, width0=18):
    if p <= 0 or p >= 1: return
    e = ease_expo(p)
    r = 90 + e * (max_r - 90)
    a = int(220 * (1 - p) ** 1.4)
    w = max(2, int(width0 * (1 - p)))
    lay = Image.new("RGBA", cv.size, (0, 0, 0, 0))
    ImageDraw.Draw(lay).ellipse([center[0] - r, center[1] - r, center[0] + r, center[1] + r],
                                outline=color + (a,), width=w)
    cv.paste(lay, (0, 0), lay)

def speed_lines(cv, p, color=(120, 120, 130)):
    if p <= 0 or p >= 1: return
    lay = Image.new("RGBA", cv.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    a = int(150 * (1 - p))
    for k in range(18):
        ang = k * math.pi / 9 + 0.13
        r0 = 300 + 340 * p
        r1 = 520 + 380 * p
        x0, y0 = S / 2 + r0 * math.cos(ang), S / 2 + r0 * math.sin(ang)
        x1, y1 = S / 2 + r1 * math.cos(ang), S / 2 + r1 * math.sin(ang)
        d.line([x0, y0, x1, y1], fill=color + (a,), width=4)
    cv.paste(lay, (0, 0), lay)

def confetti(cv, t0, t, center):
    dt = t - t0
    if dt < 0 or dt > 1.5: return
    rng = np.random.default_rng(99)
    lay = Image.new("RGBA", cv.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    cols = [ORANGE, BLUE, GREEN, CYAN, PURPLE, WHITE]
    for i in range(60):
        ang = rng.uniform(0, 2 * math.pi)
        sp = rng.uniform(280, 760)
        dec = rng.uniform(2.2, 3.4)
        dist = sp * (1 - math.exp(-dec * dt)) / dec
        x = center[0] + dist * math.cos(ang)
        y = center[1] + dist * math.sin(ang) - 70 * dt * dt
        rw, rh = rng.uniform(4, 8), rng.uniform(10, 18)
        a = int(235 * clamp(1 - dt / 1.5, 0, 1))
        c = cols[i % 6]
        d.rectangle([x - rw, y - rh, x + rw, y + rh], fill=c + (a,))
    cv.paste(lay, (0, 0), lay)

# ---------------- scenes ----------------
def logo_block(cv, tl, cy, word_color=WHITE, chip_col=ORANGE, scale_delay=0.05):
    p = ease_back((tl - scale_delay) / 0.36)
    cp = ease_back((tl - scale_delay - 0.12) / 0.34) if tl > scale_delay + 0.12 else 0.0
    if cp > 0:
        pop(cv, icon("bag", 120, color=WHITE), (S / 2, cy - 235), scale=0.4 + 0.6 * cp)
    word = text_img("VALORA", 165, color=word_color, ls=0.06)
    pop(cv, word, (S / 2, cy), scale=0.4 + 0.6 * p)

def scene1(cv, tl):
    logo_block(cv, tl, 520)
    if tl > 0.12 and tl < 0.55:
        ring(cv, (S / 2, 520), (tl - 0.12) / 0.45, max_r=650)
    chip_visible = tl > 0.7
    if chip_visible:
        sub = text_img("SHOP  •  SAVE  •  REPEAT", 42, color=WHITE, ls=0.14)
        a = int(255 * ease_expo((tl - 0.7) / 0.25))
        pop(cv, sub, (S / 2, 760), alpha=a)

def scene2(cv, tl):
    h = text_img("CRAZY-CHEAP.", 108, color=INK, ls=0.02, shadow=True)
    pop(cv, h, (S / 2, 210), scale=0.4 + 0.6 * ease_back(tl / 0.35))
    flat_card(cv, (150, 340, 930, 800), radius=48, fill=GRAY_CARD)
    d = ImageDraw.Draw(cv)
    if tl > 0.3:
        old = text_img("WAS  ₦12,000", 62, color=(120, 120, 128), ls=0.04)
        pop(cv, old, (S / 2, 465), alpha=int(255 * ease_expo((tl - 0.3) / 0.25)))
        if tl > 0.5:
            aa = int(255 * ease_expo((tl - 0.5) / 0.2))
            xw = 350 * ease_expo((tl - 0.5) / 0.25)
            d.line([S / 2 - xw / 2, 465, S / 2 + xw / 2, 465], fill=RED + (aa,), width=10)
    if tl > 0.75:
        p = ease_back((tl - 0.75) / 0.38)
        ce = ease_expo((tl - 0.75) / 0.45)
        val = int(3600 * (round(ce * 18) / 18))
        now = text_img(f"NOW  ₦{val:,}", 128, color=INK, ls=0.02)
        pop(cv, now, (S / 2, 640), scale=0.45 + 0.55 * p)
        tag = text_img("CHEAPEST ONLINE", 34, color=WHITE, ls=0.10)
        tagp = ease_back((tl - 1.05) / 0.3) if tl > 1.05 else 0
        if tagp > 0:
            tw, th = tag.size
            tx0, ty0 = S / 2 - tw / 2 - 26, 725 - th / 2 - 16
            d.rounded_rectangle([tx0, ty0, S / 2 + tw / 2 + 26, 725 + th / 2 + 16], 26, fill=ORANGE)
            pop(cv, tag, (S / 2, 725), scale=0.5 + 0.5 * tagp)
        if 0.75 <= tl < 1.35:
            ring(cv, (S / 2, 640), (tl - 0.75) / 0.5, max_r=520)
    btn = text_img("ADD TO CART", 46, color=WHITE, ls=0.08)
    bp = ease_back((tl - 1.5) / 0.3) if tl > 1.5 else 0
    if bp > 0:
        bw, bh = btn.size
        bx0, by0 = S / 2 - bw / 2 - 44, 920 - bh / 2 - 26
        popb = 0.6 + 0.4 * bp
        ar = icon("arrow", 44, color=WHITE)
        bim = Image.new("RGBA", (int(bw + 88 + 70), int(bh + 52)), (0, 0, 0, 0))
        ImageDraw.Draw(bim).rounded_rectangle([0, 0, bim.width - 1, bim.height - 1], 40, fill=BLUE + (255,))
        bim.alpha_composite(btn, (44, int(bh / 2 - btn.height / 2) + 0))
        bim.alpha_composite(ar, (44 + bw + 14, int(bh / 2 - 22)))
        pop(cv, bim, (S / 2, 920), scale=popb)

def scene3(cv, tl):
    pill(cv, "INVITE  FRIENDS", (S / 2, 150), 46, tl, 0.02, fill=BLUE, fg=WHITE)
    p = ease_back(tl / 0.36)
    big1 = text_img("70%", 230, color=WHITE, ls=0.0)
    pop(cv, big1, (S / 2 - 210, 430), scale=0.4 + 0.6 * p)
    if tl > 0.35:
        off = text_img("OFF", 150, color=ORANGE, ls=0.0)
        po = ease_back((tl - 0.35) / 0.34)
        pop(cv, off, (S / 2 + 230, 425), scale=0.4 + 0.6 * po)
    if tl < 0.6:
        ring(cv, (S / 2, 430), tl / 0.6, max_r=700)
    if tl > 0.8:
        flat_card(cv, (250, 590, 830, 740), radius=44, fill=WHITE)
        sub = text_img("WITH  ₦1,000  ONLY", 70, color=INK, ls=0.04)
        pop(cv, sub, (S / 2, 665), scale=0.5 + 0.5 * ease_back((tl - 0.8) / 0.35))
    d1, d2 = 1.7, 2.05
    if tl > d1:
        pop(cv, icon("person", 115, color=WHITE), (S / 2 - 190, 900), scale=0.5 + 0.5 * ease_back((tl - d1) / 0.35))
    if tl > d1 + 0.15:
        pop(cv, icon("plus", 90, color=ORANGE), (S / 2 - 60, 900), scale=0.5 + 0.5 * ease_back((tl - d1 - 0.15) / 0.35))
    if tl > d2:
        pop(cv, icon("person", 115, color=WHITE), (S / 2 + 90, 900), scale=0.5 + 0.5 * ease_back((tl - d2) / 0.35))
    if tl > d2 + 0.15:
        pop(cv, icon("arrow", 90, color=ORANGE), (S / 2 + 235, 900), scale=0.5 + 0.5 * ease_back((tl - d2 - 0.15) / 0.35))

def scene4(cv, tl):
    h = text_img("THE MOVE", 105, color=INK, ls=0.04, shadow=True)
    pop(cv, h, (S / 2, 180), scale=0.4 + 0.6 * ease_back(tl / 0.35))
    rows = [("01", "REGISTER", None, ORANGE, 1.15),
            ("02", "FUND YOUR CARD", "card", BLUE, 2.35),
            ("03", "PLACE YOUR ORDER", "box", PURPLE, 3.45)]
    y = 340
    for num, label, ic, col, dl in rows:
        if tl < dl:
            y += 195; continue
        p = ease_expo((tl - dl) / 0.28)
        pb = ease_back((tl - dl) / 0.34)
        off = int((1 - p) * 620)
        rect = (150 + off, y, 930 + off, y + 158)
        flat_card(cv, rect, radius=44, fill=GRAY_CARD, shadow=False)
        num_chip(cv, (rect[0] + 95, y + 79), num, size=60, fill=col, delay=dl + 0.05, tl=tl)
        pop(cv, text_img(label, 60, color=INK, ls=0.05), (rect[0] + 480, y + 79), scale=0.55 + 0.45 * pb)
        if ic:
            pop(cv, icon(ic, 84, color=col), (rect[2] - 95, y + 79), scale=0.55 + 0.45 * pb)
        else:
            pop(cv, icon("check", 84, color=GREEN), (rect[2] - 95, y + 79), scale=0.55 + 0.45 * pb)
        y += 195

def scene5(cv, tl):
    h = text_img("THEN RELAX.", 105, color=WHITE, ls=0.03)
    pop(cv, h, (S / 2, 195), scale=0.4 + 0.6 * ease_back(tl / 0.35))
    flat_card(cv, (180, 330, 900, 820), radius=52, fill=DARK_CARD, shadow=False)
    if tl > 0.3:
        pop(cv, icon("box", 130, color=WHITE), (S / 2, 470), scale=0.55 + 0.45 * ease_back((tl - 0.3) / 0.34))
    prog = ease_expo((tl - 0.5) / 1.3)
    d = ImageDraw.Draw(cv)
    d.rounded_rectangle([255, 600, 825, 644], 22, fill=(52, 52, 60))
    if prog > 0.01:
        d.rounded_rectangle([255, 600, 255 + int(570 * prog), 644], 22, fill=GREEN)
        gx = 255 + int(570 * prog)
        d.ellipse([gx - 24, 622 - 24, gx + 24, 622 + 24], fill=(34, 197, 94, 90))
    at = text_img("AT YOUR DOOR IN", 56, color=(200, 200, 208), ls=0.08)
    pop(cv, at, (S / 2, 715))
    if tl > 2.5:
        p = ease_back((tl - 2.5) / 0.38)
        big = text_img("30 DAYS", 122, color=WHITE, ls=0.02)
        pop(cv, big, (S / 2, 860 - 155), scale=0.45 + 0.55 * p)
        if tl < 3.0:
            ring(cv, (S / 2, 705), (tl - 2.5) / 0.5, max_r=520, color=GREEN)

def scene6(cv, tl):
    logo_block(cv, tl, 400, scale_delay=0.05)
    if tl < 0.55:
        ring(cv, (S / 2, 400), tl / 0.55, max_r=680)
    pill(cv, "SHOP SMART.  LIVE LOUD.", (S / 2, 620), 46, tl, 0.5, fill=GRAY_CARD, fg=INK, bg_for_shadow=INK)
    if tl > 0.95:
        p = ease_back((tl - 0.95) / 0.34)
        pulse = 1 + 0.02 * math.sin(tl * 8)
        bt = text_img("SHOP NOW", 64, color=WHITE, ls=0.06, shadow=False)
        ar = icon("arrow", 52, color=WHITE)
        bw, bh = bt.size
        bim = Image.new("RGBA", (bw + 190, bh + 40), (0, 0, 0, 0))
        ImageDraw.Draw(bim).rounded_rectangle([0, 0, bim.width - 1, bim.height - 1], (bh + 40) / 2, fill=ORANGE + (255,))
        bim.alpha_composite(bt, (50, 20))
        bim.alpha_composite(ar, (50 + bw + 18, int(bh / 2 - 26 + 20)))
        pop(cv, bim, (S / 2, 830), scale=(0.6 + 0.4 * p) * pulse)
        confetti(cv, 1.0, tl, (S / 2, 830))

SCENES = [scene1, scene2, scene3, scene4, scene5, scene6]

def frame_at(t):
    bounds = [0.0] + [STARTS[i] - GAP / 2 for i in range(1, 6)] + [TOTAL + 1]
    idx = 5
    for i in range(6):
        if bounds[i] <= t < bounds[i + 1]:
            idx = i
            break
    tl = t - bounds[idx]
    dark = idx in (0, 2, 4, 5)
    cv = flat_bg(INK if dark else GRAY_BG, t,
                 deco_dark(t) if dark else deco_light(t))
    SCENES[idx](cv, tl)
    cv = cv.convert("RGB")
    shake = 0.0
    for hit, amp in [(0.0, 8.0), (0.75, 6.0), (2.5, 6.0), (1.15, 5.0), (2.35, 5.0), (3.45, 5.0)]:
        dt = tl - hit
        if 0 <= dt < 0.35:
            shake += amp * math.exp(-dt * 14)
    z = 1.045 + 0.045 * (1 - ease_expo(tl / 0.2)) + 0.012 * math.sin(t * 0.9 + idx)
    w = S / z
    dx = (math.sin(t * 91.7) + math.sin(t * 47.3) * 0.6) * shake
    dy = (math.cos(t * 83.1) + math.sin(t * 53.7) * 0.6) * shake * 0.7
    cx = S / 2 + dx + 5 * math.sin(t * 0.5 + idx * 2)
    cy = S / 2 + dy
    x0, y0 = cx - w / 2, cy - w / 2
    box = (clamp(x0, 0, S - w), clamp(y0, 0, S - w))
    cv = cv.crop((int(box[0]), int(box[1]), int(box[0] + w), int(box[1] + w))).resize((S, S), Image.BILINEAR)
    if tl < 1.6 / FPS:
        a = (1 - tl / (1.6 / FPS)) * 0.5
        flash_col = (255, 255, 255) if dark else (255, 255, 255)
        cv = Image.blend(cv, Image.new("RGB", (S, S), flash_col), a)
    return cv

if __name__ == "__main__":
    if sys.argv[1] == "stills":
        import os
        os.makedirs("stills", exist_ok=True)
        for t in [0.6, 1.2, 4.6, 5.3, 9.4, 10.6, 15.3, 16.8, 20.9, 22.0, 26.5, 28.6]:
            frame_at(t).save(f"stills/still_{t:05.1f}.png")
        print("stills done")
    else:
        import imageio
        n_frames = int(TOTAL * FPS)
        wr = imageio.get_writer("valora_silent.mp4", fps=FPS, codec="libx264",
                                macro_block_size=1,
                                ffmpeg_params=["-pix_fmt", "yuv420p", "-crf", "17", "-preset", "medium"])
        for i in range(n_frames):
            wr.append_data(np.asarray(frame_at(i / FPS)))
            if i % 300 == 0:
                print(f"frame {i}/{n_frames}", flush=True)
        wr.close()
        print("video done")
