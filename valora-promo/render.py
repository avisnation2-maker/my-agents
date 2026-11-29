import json, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops

FPS = 60
S = 1080
FB = "/home/appuser/.local/lib/python3.12/site-packages/matplotlib/mpl-data/fonts/ttf/DejaVuSans-Bold.ttf"
TL = json.load(open("audio/scene_timeline.json"))
TOTAL = TL["total"]
STARTS = TL["starts"]
ENDS = TL["ends"]
GAP = 0.15

GRADS = {
    "hero": [(240, 171, 252), (129, 140, 248)],
    "cyan": [(125, 249, 255), (167, 139, 250)],
    "lime": [(212, 255, 94), (94, 234, 212)],
    "fire": [(255, 209, 102), (255, 87, 120)],
}
ACCENT = (125, 249, 255)

def clamp(v, a, b): return max(a, min(b, v))

def ease_expo(p):
    p = clamp(p, 0, 1)
    return 1.0 if p >= 1 else 1 - 2 ** (-10 * p)

def ease_back(p):
    p = clamp(p, 0, 1)
    c = 2.2
    return 1 + (c + 1) * (p - 1) ** 3 + c * (p - 1) ** 2

# ---------------- background ----------------
BG_RES = 256
def bg_frame(t):
    x = np.linspace(0, 1, BG_RES)
    xx, yy = np.meshgrid(x, x)
    base_top = np.array([13, 6, 42]); base_bot = np.array([30, 12, 68])
    img = base_top[None, None, :] * (1 - yy[..., None]) + base_bot[None, None, :] * yy[..., None]
    blobs = [
        ((0.25 + 0.20 * math.sin(t * 0.75 + 1.0), 0.30 + 0.18 * math.cos(t * 0.58)), (124, 58, 237), 0.46),
        ((0.78 + 0.17 * math.sin(t * 0.52 + 3.0), 0.24 + 0.22 * math.cos(t * 0.68 + 1.5)), (236, 72, 153), 0.40),
        ((0.72 + 0.22 * math.cos(t * 0.63 + 2.0), 0.78 + 0.17 * math.sin(t * 0.60 + 4.0)), (34, 211, 238), 0.42),
        ((0.22 + 0.18 * math.cos(t * 0.50 + 5.0), 0.80 + 0.16 * math.sin(t * 0.66 + 0.4)), (251, 146, 60), 0.30),
    ]
    for (cx, cy), col, rad in blobs:
        d2 = (xx - cx) ** 2 + (yy - cy) ** 2
        img += np.array(col, dtype=float)[None, None, :] * np.exp(-d2 / (rad * rad * 0.5))[..., None]
    img = np.clip(img, 0, 255).astype(np.uint8)
    return Image.fromarray(img).resize((S, S), Image.BICUBIC).filter(ImageFilter.GaussianBlur(2))

VIG = None
def vignette():
    global VIG
    if VIG is None:
        y, x = np.mgrid[0:S, 0:S]
        d = np.sqrt((x - S / 2) ** 2 + (y - S / 2) ** 2) / (S * 0.72)
        a = np.clip((d - 0.52) / 0.6, 0, 1) ** 1.5 * 170
        v = np.zeros((S, S, 4), np.uint8)
        v[..., 3] = a.astype(np.uint8)
        VIG = Image.fromarray(v)
    return VIG

# ---------------- glass ----------------
def glass(cv, rect, radius=42, frost=0.05, tint=None, shine=None, border=125):
    x0, y0, x1, y1 = [int(v) for v in rect]
    sh = Image.new("RGBA", cv.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([x0 + 4, y0 + 16, x1 + 4, y1 + 16], radius, fill=(0, 0, 0, 115))
    sh = sh.filter(ImageFilter.GaussianBlur(16))
    cv.paste(sh, (0, 0), sh)
    reg = cv.crop(rect).filter(ImageFilter.GaussianBlur(15))
    reg = ImageEnhance_Brightness(reg, 1.14)
    if tint:
        reg = Image.blend(reg, Image.new("RGB", reg.size, tint), 0.10)
    reg = Image.blend(reg, Image.new("RGB", reg.size, (255, 255, 255)), frost)
    mask = Image.new("L", reg.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, x1 - x0 - 1, y1 - y0 - 1], radius, fill=255)
    cv.paste(reg, (x0, y0), mask)
    bd = Image.new("RGBA", cv.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(bd)
    d.rounded_rectangle(rect, radius, outline=(255, 255, 255, border), width=2)
    d.line([x0 + radius, y0 + 2, x1 - radius, y0 + 2], fill=(255, 255, 255, 170), width=2)
    d.line([x0 + radius, y1 - 3, x1 - radius, y1 - 3], fill=(255, 255, 255, 55), width=2)
    cv.paste(bd, (0, 0), bd)
    if shine is not None:
        w, h = x1 - x0, y1 - y0
        bw = max(60, int(w * 0.34))
        prof = np.exp(-((np.linspace(-1, 1, bw)) ** 2) / 0.16) * 105
        band = np.zeros((h, bw, 4), np.uint8)
        band[..., :3] = 255
        band[..., 3] = np.tile(prof.astype(np.uint8), (h, 1))
        band = Image.fromarray(band).rotate(18, expand=True)
        bw2, bh2 = band.size
        px = int(x0 - bw2 + shine * (w + 2 * bw2))
        if -bw2 < px < x1:
            tmp = Image.new("RGBA", cv.size, (0, 0, 0, 0))
            tmp.paste(band, (px, y0 - (bh2 - h) // 2))
            cmf = Image.new("L", cv.size, 0)
            cmf.paste(mask, (x0, y0))
            combined = ImageChops.multiply(tmp.split()[3], cmf)
            wht = Image.new("RGBA", cv.size, (255, 255, 255, 0))
            wht.putalpha(combined)
            cv.paste(wht, (0, 0), wht)

def ImageEnhance_Brightness(img, f):
    from PIL import ImageEnhance
    return ImageEnhance.Brightness(img).enhance(f)

# ---------------- text ----------------
_fcache = {}
def font(sz):
    if sz not in _fcache:
        _fcache[sz] = ImageFont.truetype(FB, sz)
    return _fcache[sz]

def gradient(w, h, key):
    c0, c1 = GRADS[key]
    g = np.zeros((h, w, 3), np.uint8)
    for i in range(3):
        g[..., i] = np.linspace(c0[i], c1[i], h)[:, None].astype(np.uint8)
    return Image.fromarray(g)

_tcache = {}
def text_img(txt, size, grad_key=None, ls=0.06, color=(255, 255, 255), shadow=True, glow=False):
    key = (txt, size, grad_key, ls, color, glow)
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
        pad = 14
        bb = (max(0, bb[0] - pad), max(0, bb[1] - pad), min(W, bb[2] + pad), min(H, bb[3] + pad))
        mask = mask.crop(bb)
    W, H = mask.size
    if grad_key:
        im = gradient(W, H, grad_key)
    else:
        im = Image.new("RGB", (W, H), color)
    im.putalpha(mask)
    extra = 0
    if glow and grad_key:
        gcol = GRADS[grad_key][0]
        gl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        gl.paste(Image.new("RGBA", (W, H), gcol + (200,)), (0, 0), mask)
        gl = gl.filter(ImageFilter.GaussianBlur(16))
        base = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        base.alpha_composite(gl)
        base.alpha_composite(im)
        im = base
    if shadow:
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sh.paste(Image.new("RGBA", (W, H), (0, 0, 0, 150)), (0, 8), im.split()[3])
        sh = sh.filter(ImageFilter.GaussianBlur(10))
        base = Image.new("RGBA", (W, H + 12), (0, 0, 0, 0))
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
    w = max(6, s // 10)
    if name == "person":
        d.ellipse([s * 0.32, s * 0.10, s * 0.68, s * 0.46], fill=color)
        d.rounded_rectangle([s * 0.20, s * 0.52, s * 0.80, s * 1.0], s * 0.28, fill=color)
    elif name == "card":
        d.rounded_rectangle([s * 0.08, s * 0.22, s * 0.92, s * 0.80], s * 0.10, outline=color, width=w)
        d.rectangle([s * 0.08, s * 0.36, s * 0.92, s * 0.48], fill=color)
        d.rounded_rectangle([s * 0.18, s * 0.58, s * 0.36, s * 0.70], 4, outline=color, width=max(3, w // 2))
    elif name == "box":
        d.rounded_rectangle([s * 0.14, s * 0.28, s * 0.86, s * 0.94], s * 0.06, outline=color, width=w)
        d.rectangle([s * 0.46, s * 0.28, s * 0.54, s * 0.94], fill=color)
        d.line([s * 0.10, s * 0.28, s * 0.50, s * 0.08], fill=color, width=w)
        d.line([s * 0.90, s * 0.28, s * 0.50, s * 0.08], fill=color, width=w)
    elif name == "plus":
        d.line([s * 0.5, s * 0.18, s * 0.5, s * 0.82], fill=color, width=w)
        d.line([s * 0.18, s * 0.5, s * 0.82, s * 0.5], fill=color, width=w)
    elif name == "arrow":
        d.line([s * 0.15, s * 0.5, s * 0.80, s * 0.5], fill=color, width=w)
        d.line([s * 0.58, s * 0.28, s * 0.80, s * 0.5], fill=color, width=w)
        d.line([s * 0.58, s * 0.72, s * 0.80, s * 0.5], fill=color, width=w)
    return im.resize((sz, sz), Image.LANCZOS)

# ---------------- fx ----------------
def ring(cv, center, p, color=ACCENT, max_r=560, width0=16):
    if p <= 0 or p >= 1: return
    e = ease_expo(p)
    r = 90 + e * (max_r - 90)
    a = int(200 * (1 - p) ** 1.4)
    w = max(2, int(width0 * (1 - p)))
    lay = Image.new("RGBA", cv.size, (0, 0, 0, 0))
    ImageDraw.Draw(lay).ellipse([center[0] - r, center[1] - r, center[0] + r, center[1] + r],
                                outline=color + (a,), width=w)
    cv.paste(lay, (0, 0), lay)

def speed_lines(cv, p):
    if p <= 0 or p >= 1: return
    lay = Image.new("RGBA", cv.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    a = int(130 * (1 - p))
    for k in range(18):
        ang = k * math.pi / 9 + 0.13
        r0 = 300 + 340 * p
        r1 = 520 + 380 * p
        x0, y0 = S / 2 + r0 * math.cos(ang), S / 2 + r0 * math.sin(ang)
        x1, y1 = S / 2 + r1 * math.cos(ang), S / 2 + r1 * math.sin(ang)
        d.line([x0, y0, x1, y1], fill=(255, 255, 255, a), width=4)
    cv.paste(lay, (0, 0), lay)

def particles(cv, t, seed, n=26):
    rng = np.random.default_rng(seed)
    lay = Image.new("RGBA", cv.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for i in range(n):
        x0 = rng.uniform(0, S)
        y0 = rng.uniform(0, S)
        r = rng.uniform(3, 13)
        vy = rng.uniform(40, 110)
        vx = rng.uniform(-24, 24)
        a = int(rng.uniform(40, 95))
        col = (255, 255, 255) if i % 3 else ACCENT
        yy = (y0 - t * vy) % (S + 60) - 30
        xx = (x0 + t * vx) % S
        d.ellipse([xx - r, yy - r, xx + r, yy + r], fill=col + (a,))
    lay = lay.filter(ImageFilter.GaussianBlur(2))
    cv.paste(lay, (0, 0), lay)

def confetti(cv, t0, t, center):
    dt = t - t0
    if dt < 0 or dt > 1.4: return
    rng = np.random.default_rng(99)
    lay = Image.new("RGBA", cv.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    cols = [(240, 171, 252), (125, 249, 255), (212, 255, 94), (255, 209, 102)]
    for i in range(46):
        ang = rng.uniform(0, 2 * math.pi)
        sp = rng.uniform(260, 720)
        dec = rng.uniform(2.2, 3.4)
        dist = sp * (1 - math.exp(-dec * dt)) / dec
        x = center[0] + dist * math.cos(ang)
        y = center[1] + dist * math.sin(ang) - 60 * dt * dt
        r = rng.uniform(4, 9)
        a = int(230 * clamp(1 - dt / 1.4, 0, 1))
        c = cols[i % 4]
        d.ellipse([x - r, y - r, x + r, y + r], fill=c + (a,))
    lay = lay.filter(ImageFilter.GaussianBlur(1))
    cv.paste(lay, (0, 0), lay)

# ---------------- scenes ----------------
def chip(cv, txt, center, size=44, tl=0.0, delay=0.0, pad=36, grad_key=None):
    if tl < delay: return
    p = ease_back((tl - delay) / 0.3)
    a = int(255 * ease_expo((tl - delay) / 0.2))
    ti = text_img(txt, size, grad_key=grad_key, ls=0.10)
    w, h = ti.size
    rect = (center[0] - w / 2 - pad, center[1] - h / 2 - pad * 0.55,
            center[0] + w / 2 + pad, center[1] + h / 2 + pad * 0.55)
    stage = Image.new("RGB", cv.size, (0, 0, 0))
    glass(stage, rect, radius=int((rect[3] - rect[1]) / 2), frost=0.07)
    st = stage.crop([int(v) for v in rect])
    full = Image.new("RGBA", (int(rect[2] - rect[0]), int(rect[3] - rect[1])), (0, 0, 0, 0))
    full.paste(st, (0, 0))
    full.alpha_composite(ti, (int(w / 2 - ti.width / 2), int(h / 2 - ti.height / 2)))
    pop(cv, full, center, scale=0.5 + 0.5 * p, alpha=a)

def scene1(cv, tl):
    cx = S / 2
    slab_done = tl > 0.1
    if slab_done:
        gl = Image.new("RGB", cv.size, (0, 0, 0))
        shine = (tl - 0.1) / 0.9 if tl < 1.0 else None
        glass(gl, (130, 320, 950, 620), radius=64, frost=0.05, shine=shine)
        gm = Image.new("L", cv.size, 0)
        ImageDraw.Draw(gm).rounded_rectangle([130, 320, 950, 620], 64, fill=255)
        cv.paste(gl, (0, 0), gm)
    for i, ch in enumerate("VALORA"):
        d = 0.05 + i * 0.045
        if tl < d: continue
        p = ease_back((tl - d) / 0.32)
        li = text_img(ch, 195, grad_key="hero", ls=0.0, glow=True)
        pop(cv, li, (cx - 505 + i * 180 + 90, 470), scale=0.35 + 0.65 * p)
    chip(cv, "SHOP  •  SAVE  •  REPEAT", (cx, 770), 42, tl, 0.65)
    if tl > 0.12 and tl < 0.5:
        ring(cv, (cx, 470), (tl - 0.12) / 0.45, max_r=640)

def scene2(cv, tl):
    h = text_img("CRAZY-CHEAP.", 115, grad_key="lime", ls=0.02, glow=True)
    pop(cv, h, (S / 2, 225), scale=0.4 + 0.6 * ease_back(tl / 0.35))
    gl = Image.new("RGB", cv.size, (0, 0, 0))
    glass(gl, (170, 360, 910, 790), radius=56, frost=0.05)
    gm = Image.new("L", cv.size, 0)
    ImageDraw.Draw(gm).rounded_rectangle([170, 360, 910, 790], 56, fill=110)
    cv.paste(gl, (0, 0), gm)
    if tl > 0.3:
        old = text_img("WAS  ₦12,000", 64)
        pop(cv, old, (S / 2, 470), alpha=int(230 * ease_expo((tl - 0.3) / 0.25)))
        if tl > 0.5:
            d = ImageDraw.Draw(cv)
            aa = int(255 * ease_expo((tl - 0.5) / 0.2))
            xw = 360 * ease_expo((tl - 0.5) / 0.25)
            d.line([S / 2 - xw / 2, 470, S / 2 + xw / 2, 470], fill=(255, 70, 90, aa), width=9)
    if tl > 0.75:
        p = ease_back((tl - 0.75) / 0.38)
        ce = ease_expo((tl - 0.75) / 0.45)
        val = int(3600 * (round(ce * 18) / 18))
        now = text_img(f"NOW  ₦{val:,}", 132, grad_key="cyan", ls=0.02, glow=True)
        pop(cv, now, (S / 2, 650), scale=0.45 + 0.55 * p)
        if 0.75 <= tl < 1.35:
            ring(cv, (S / 2, 650), (tl - 0.75) / 0.5, max_r=520)
    chip(cv, "SAME PRODUCTS.  TINY PRICES.", (S / 2, 935), 40, tl, 1.6)

def scene3(cv, tl):
    chip(cv, "INVITE  FRIENDS", (S / 2, 160), 46, tl, 0.02, grad_key="cyan")
    p = ease_back(tl / 0.36)
    big = text_img("70% OFF", 215, grad_key="hero", ls=0.0, glow=True)
    pop(cv, big, (S / 2, 425), scale=0.4 + 0.6 * p)
    if tl < 0.6:
        ring(cv, (S / 2, 425), tl / 0.6, max_r=700)
    if tl > 0.7:
        gl = Image.new("RGB", cv.size, (0, 0, 0))
        glass(gl, (250, 575, 830, 730), radius=48, frost=0.06)
        gm = Image.new("L", cv.size, 0)
        ImageDraw.Draw(gm).rounded_rectangle([250, 575, 830, 730], 48, fill=110)
        cv.paste(gl, (0, 0), gm)
        sub = text_img("WITH  ₦1,000  ONLY", 74, grad_key="lime", ls=0.04)
        pop(cv, sub, (S / 2, 652), scale=0.5 + 0.5 * ease_back((tl - 0.7) / 0.35))
    d1, d2 = 1.6, 1.95
    if tl > d1:
        pop(cv, icon("person", 115), (S / 2 - 190, 900), scale=0.5 + 0.5 * ease_back((tl - d1) / 0.35))
    if tl > d1 + 0.15:
        pop(cv, icon("plus", 92, color=ACCENT), (S / 2 - 60, 900), scale=0.5 + 0.5 * ease_back((tl - d1 - 0.15) / 0.35))
    if tl > d2:
        pop(cv, icon("person", 115), (S / 2 + 90, 900), scale=0.5 + 0.5 * ease_back((tl - d2) / 0.35))
    if tl > d2 + 0.15:
        pop(cv, icon("arrow", 92, color=ACCENT), (S / 2 + 235, 900), scale=0.5 + 0.5 * ease_back((tl - d2 - 0.15) / 0.35))

def scene4(cv, tl):
    h = text_img("THE MOVE", 105, grad_key="cyan", ls=0.04, glow=True)
    pop(cv, h, (S / 2, 180), scale=0.4 + 0.6 * ease_back(tl / 0.35))
    rows = [("01", "REGISTER", None, 1.15),
            ("02", "FUND YOUR CARD", "card", 2.35),
            ("03", "PLACE YOUR ORDER", "box", 3.45)]
    y = 340
    for num, label, ic, dl in rows:
        if tl < dl:
            y += 195; continue
        p = ease_expo((tl - dl) / 0.28)
        pb = ease_back((tl - dl) / 0.34)
        off = int((1 - p) * 620)
        gl = Image.new("RGB", cv.size, (0, 0, 0))
        rect = (150, y, 930, y + 158)
        glass(gl, (rect[0] + off, rect[1], rect[2] + off, rect[3]), radius=44, frost=0.05)
        gm = Image.new("L", cv.size, 0)
        ImageDraw.Draw(gm).rounded_rectangle([rect[0] + off, rect[1], rect[2] + off, rect[3]], 44, fill=110)
        cv.paste(gl, (0, 0), gm)
        pop(cv, text_img(num, 66, grad_key="lime", ls=0.0), (rect[0] + 85 + off, y + 79), scale=0.55 + 0.45 * pb)
        pop(cv, text_img(label, 62, ls=0.05), (rect[0] + 470 + off, y + 79), scale=0.55 + 0.45 * pb)
        if ic:
            pop(cv, icon(ic, 84, color=ACCENT), (rect[2] - 90 + off, y + 79), scale=0.55 + 0.45 * pb)
        y += 195

def scene5(cv, tl):
    h = text_img("THEN RELAX.", 105, grad_key="cyan", ls=0.03, glow=True)
    pop(cv, h, (S / 2, 200), scale=0.4 + 0.6 * ease_back(tl / 0.35))
    gl = Image.new("RGB", cv.size, (0, 0, 0))
    glass(gl, (180, 335, 900, 815), radius=56, frost=0.05)
    gm = Image.new("L", cv.size, 0)
    ImageDraw.Draw(gm).rounded_rectangle([180, 335, 900, 815], 56, fill=110)
    cv.paste(gl, (0, 0), gm)
    if tl > 0.3:
        pop(cv, icon("box", 135), (S / 2, 475), scale=0.55 + 0.45 * ease_back((tl - 0.3) / 0.34))
    prog = ease_expo((tl - 0.5) / 1.3)
    d = ImageDraw.Draw(cv)
    d.rounded_rectangle([255, 598, 825, 642], 22, fill=(255, 255, 255, 40))
    if prog > 0.01:
        d.rounded_rectangle([255, 598, 255 + int(570 * prog), 642], 22, fill=(125, 249, 255, 255))
        gx = 255 + int(570 * prog)
        d.ellipse([gx - 26, 620 - 26, gx + 26, 620 + 26], fill=(125, 249, 255, 90))
    at = text_img("AT YOUR DOOR IN", 56, ls=0.08)
    pop(cv, at, (S / 2, 712))
    if tl > 2.5:
        p = ease_back((tl - 2.5) / 0.38)
        big = text_img("30 DAYS", 125, grad_key="lime", ls=0.02, glow=True)
        pop(cv, big, (S / 2, 845 - 155), scale=0.45 + 0.55 * p)
        if tl < 3.0:
            ring(cv, (S / 2, 690), (tl - 2.5) / 0.5, max_r=520, color=(212, 255, 94))

def scene6(cv, tl):
    pop(cv, text_img("VALORA", 175, grad_key="hero", ls=0.05, glow=True), (S / 2, 395),
        scale=0.4 + 0.6 * ease_back(tl / 0.4))
    if tl < 0.55:
        ring(cv, (S / 2, 395), tl / 0.55, max_r=680)
    chip(cv, "SHOP SMART.  LIVE LOUD.", (S / 2, 615), 46, tl, 0.5)
    if tl > 0.95:
        btn_w, btn_h = 500, 145
        pulse = 1 + 0.025 * math.sin(tl * 8)
        gl = Image.new("RGB", (S, S), (0, 0, 0))
        rect = (S / 2 - btn_w / 2, 770, S / 2 + btn_w / 2, 770 + btn_h)
        cyc = ((tl - 0.95) % 1.3) / 1.3
        glass(gl, rect, radius=72, frost=0.08, tint=(124, 58, 237), shine=cyc)
        stage = gl.crop([int(v) for v in rect])
        st = Image.new("RGBA", stage.size, (0, 0, 0, 0))
        st.paste(stage, (0, 0))
        bt = text_img("SHOP NOW  →", 68, grad_key="cyan", ls=0.04, shadow=False)
        st.alpha_composite(bt, (int(stage.width / 2 - bt.width / 2), int(stage.height / 2 - bt.height / 2)))
        pop(cv, st, (S / 2, 770 + btn_h / 2), scale=pulse)
        confetti(cv, 1.0, tl, (S / 2, 842))

SCENES = [scene1, scene2, scene3, scene4, scene5, scene6]

def frame_at(t):
    bounds = [0.0] + [STARTS[i] - GAP / 2 for i in range(1, 6)] + [TOTAL + 1]
    idx = 5
    for i in range(6):
        if bounds[i] <= t < bounds[i + 1]:
            idx = i
            break
    tl = t - bounds[idx]
    cv = bg_frame(t * 1.4 + idx * 7.3).convert("RGB")
    SCENES[idx](cv, tl)
    particles(cv, t + idx * 3.1, seed=100 + idx)
    cv.paste(vignette(), (0, 0), vignette())
    if tl < 0.2:
        speed_lines(cv, tl / 0.2)
    shake = 0.0
    for hit, amp in [(0.0, 9.0), (0.75, 7.0), (2.5, 7.0), (1.15, 6.0), (2.35, 6.0), (3.45, 6.0)]:
        dt = tl - hit
        if 0 <= dt < 0.35:
            shake += amp * math.exp(-dt * 14)
    z = 1.05 + 0.05 * (1 - ease_expo(tl / 0.2)) + 0.018 * math.sin(t * 0.9 + idx)
    w = S / z
    dx = (math.sin(t * 91.7) + math.sin(t * 47.3) * 0.6) * shake
    dy = (math.cos(t * 83.1) + math.sin(t * 53.7) * 0.6) * shake * 0.7
    cx = S / 2 + dx + 6 * math.sin(t * 0.5 + idx * 2)
    cy = S / 2 + dy
    x0, y0 = cx - w / 2, cy - w / 2
    box = (clamp(x0, 0, S - w), clamp(y0, 0, S - w))
    cv = cv.crop((int(box[0]), int(box[1]), int(box[0] + w), int(box[1] + w))).resize((S, S), Image.BILINEAR)
    if tl < 1.6 / FPS:
        a = (1 - tl / (1.6 / FPS)) * 0.65
        cv = Image.blend(cv, Image.new("RGB", (S, S), (255, 255, 255)), a)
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
