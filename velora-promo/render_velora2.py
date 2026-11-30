import json, sys, math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops

FPS = 30
W, H = 3840, 2160
K = W / 1920.0
FB = "/home/appuser/.local/lib/python3.12/site-packages/matplotlib/mpl-data/fonts/ttf/DejaVuSans-Bold.ttf"
TLJ = json.load(open("audio/scene_timeline_velora.json"))
TOTAL = TLJ["total"]
STARTS = TLJ["starts"]
ENDS = TLJ["ends"]
GAP = 0.45
NS = 9

VIOLET = (108, 77, 255)
VIOLET_HI = (156, 134, 255)
MAGENTA = (255, 46, 196)
CORAL = (255, 90, 110)
INK = (17, 17, 22)
WHITE = (255, 255, 255)
GRAY = (142, 142, 152)
GRAYL = (228, 228, 234)
GREEN = (48, 190, 110)
DARK_BG = (7, 7, 12)
LIGHT_BG = (255, 255, 255)

def U(v): return v * K
def clamp(v, a, b): return max(a, min(b, v))
def mixc(c1, c2, f): return tuple(int(a + (b - a) * f) for a, b in zip(c1, c2))

def ease_expo(p):
    p = clamp(p, 0, 1)
    return 1.0 if p >= 1 else 1 - 2 ** (-10 * p)

def ease_back(p):
    p = clamp(p, 0, 1)
    c = 1.8
    return 1 + (c + 1) * (p - 1) ** 3 + c * (p - 1) ** 2

def spring(p):
    p = clamp(p, 0, 1)
    return 1 - math.exp(-7 * p) * math.cos(9 * p) * (1 - p)

# ---------- background ----------
def bg(dark, t):
    res = 480
    x = np.linspace(0, 1, res)
    xx, yy = np.meshgrid(x, x)
    d = np.sqrt((xx - 0.5) ** 2 + (yy - 0.45) ** 2)
    if dark:
        img = np.zeros((res, res, 3))
        for i in range(3):
            img[..., i] = DARK_BG[i] + ((32, 28, 58)[i] - DARK_BG[i]) * np.clip(1 - d / 0.8, 0, 1)
        gx1 = 0.5 + 0.05 * math.sin(t * 0.21)
        gy1 = 0.28 + 0.04 * math.cos(t * 0.17)
        g1 = np.exp(-((xx - gx1) ** 2 + (yy - gy1) ** 2) / 0.075)
        img += np.array(VIOLET)[None, None, :] * g1[..., None] * 0.40
        gx2 = 0.74 + 0.05 * math.cos(t * 0.15)
        gy2 = 0.78 + 0.04 * math.sin(t * 0.19)
        g2 = np.exp(-((xx - gx2) ** 2 + (yy - gy2) ** 2) / 0.09)
        img += np.array(MAGENTA)[None, None, :] * g2[..., None] * 0.26
    else:
        img = np.zeros((res, res, 3))
        for i in range(3):
            img[..., i] = LIGHT_BG[i] + ((243, 242, 252)[i] - LIGHT_BG[i]) * np.clip(1 - d / 0.85, 0, 1)
        g1 = np.exp(-((xx - 0.16) ** 2 + (yy - 0.10) ** 2) / 0.05)
        g2 = np.exp(-((xx - 0.86) ** 2 + (yy - 0.92) ** 2) / 0.055)
        g3 = np.exp(-((xx - 0.82) ** 2 + (yy - 0.10) ** 2) / 0.04)
        img += np.array(VIOLET)[None, None, :] * g1[..., None] * 0.10
        img += np.array(CORAL)[None, None, :] * g2[..., None] * 0.07
        img += np.array(MAGENTA)[None, None, :] * g3[..., None] * 0.05
    img = np.clip(img, 0, 255).astype(np.uint8)
    return Image.fromarray(img).resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(2))

# ---------- text ----------
_fcache = {}
def font(sz):
    sz = max(8, int(sz))
    if sz not in _fcache:
        _fcache[sz] = ImageFont.truetype(FB, sz)
    return _fcache[sz]

_tcache = {}
def text_img(txt, size, color=INK, ls=0.02, shadow=False):
    key = (txt, int(size * K), color, ls, shadow)
    if key in _tcache:
        return _tcache[key]
    f = font(size * K)
    tmp = Image.new("L", (10, 10)); td = ImageDraw.Draw(tmp)
    widths = [td.textlength(c, font=f) for c in txt]
    sp = size * K * ls
    Wd = int(sum(widths) + sp * max(0, len(txt) - 1)) + 80
    Hd = int(size * K * 1.7)
    mask = Image.new("L", (Wd, Hd), 0)
    d = ImageDraw.Draw(mask)
    x = 40.0
    for c, wd in zip(txt, widths):
        d.text((x, size * K * 0.25), c, font=f, fill=255)
        x += wd + sp
    bb = mask.getbbox()
    if bb:
        pad = int(12 * K)
        bb = (max(0, bb[0] - pad), max(0, bb[1] - pad), min(Wd, bb[2] + pad), min(Hd, bb[3] + pad))
        mask = mask.crop(bb)
    im = Image.new("RGBA", mask.size, color + (255,))
    im.putalpha(mask)
    if shadow:
        sh = Image.new("RGBA", mask.size, (0, 0, 0, 0))
        sh.paste(Image.new("RGBA", mask.size, (0, 0, 0, 55)), (0, int(9 * K)), mask)
        sh = sh.filter(ImageFilter.GaussianBlur(int(9 * K)))
        base = Image.new("RGBA", (mask.size[0], mask.size[1] + int(12 * K)), (0, 0, 0, 0))
        base.paste(sh, (0, 0), sh)
        base.alpha_composite(im, (0, 0))
        im = base
    _tcache[key] = im
    return im

def pop(cv, im, center, scale=1.0, alpha=255):
    if scale <= 0.01 or alpha <= 0: return
    w, h = im.size
    nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
    im2 = im.resize((nw, nh), Image.BILINEAR)
    if alpha < 255:
        a = im2.split()[3].point(lambda v: v * alpha // 255)
        im2.putalpha(a)
    cv.paste(im2, (int(center[0] - nw / 2), int(center[1] - nh / 2)), im2)

def headline2(cv, parts, y_frac, tl, dark, size=96, delay=0.15):
    if tl < delay: return
    tis = [text_img(wd, size, color=c, ls=0.015) for wd, c in parts]
    gapu = U(22)
    total_w = sum(t.width for t in tis) + gapu * (len(tis) - 1)
    yc = U(y_frac * 1080)
    if dark:
        bloom(cv, (W / 2, yc), total_w * 0.30, VIOLET, 85)
    x = W / 2 - total_w / 2
    for wi, ti in enumerate(tis):
        d0 = delay + wi * 0.08
        if tl < d0:
            x += ti.width + gapu
            continue
        e = spring((tl - d0) / 0.55)
        a = int(255 * clamp(e, 0, 1))
        pop(cv, ti, (x + ti.width / 2, yc + (1 - clamp(e, 0, 1.3)) * U(46)), scale=0.55 + 0.45 * e, alpha=a)
        x += ti.width + gapu

# ---------- sprite helpers ----------
_spr = {}
def bloom_sprite(rad, color, peak):
    key = ("bs", int(rad), color, int(peak))
    if key in _spr: return _spr[key]
    s = max(8, int(rad))
    yy, xx = np.mgrid[0:s, 0:s]
    c = (s - 1) / 2.0
    r2 = (xx - c) ** 2 + (yy - c) ** 2
    sig = s * 0.24
    a = np.exp(-r2 / (2 * sig * sig)) * peak
    a = np.clip(a, 0, 255).astype(np.uint8)
    im = Image.new("RGBA", (s, s), color + (0,))
    im.putalpha(Image.fromarray(a))
    _spr[key] = im
    return im

def bloom(cv, center, rad, color, peak):
    spr = bloom_sprite(max(8, int(rad * 2)), color, peak)
    cv.paste(spr, (int(center[0] - spr.width / 2), int(center[1] - spr.height / 2)), spr)

def dust(cv, t, seed=0, dark=True):
    rng = np.random.default_rng(seed)
    lay = Image.new("RGBA", cv.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    col = (190, 175, 255) if dark else (150, 130, 240)
    for i in range(42):
        bx = rng.uniform(0, 1); by = rng.uniform(0, 1)
        sp = rng.uniform(0.006, 0.020)
        ph = rng.uniform(0, 6.28)
        r = U(rng.uniform(1.6, 4.2))
        x = ((bx + 0.008 * math.sin(t * 0.4 + ph)) % 1.0) * W
        y = ((by - t * sp) % 1.0) * H
        a = max(18, int((55 if dark else 70) + 40 * math.sin(t * 1.3 + ph)))
        d.ellipse([x - r, y - r, x + r, y + r], fill=col + (a,))
    for i in range(5):
        bx = rng.uniform(0.05, 0.95); by = rng.uniform(0.05, 0.95)
        sp = rng.uniform(0.004, 0.010)
        rr = U(rng.uniform(26, 60))
        x = ((bx + 0.01 * math.sin(t * 0.3 + i)) % 1.0) * W
        y = ((by - t * sp) % 1.0) * H
        spr = bloom_sprite(int(rr * 2), VIOLET_HI if dark else VIOLET, 36 if dark else 30)
        lay.paste(spr, (int(x - spr.width / 2), int(y - spr.height / 2)), spr)
    cv.paste(lay, (0, 0), lay)

def fg_bokeh(cv, t, seed=0, dark=True):
    rng = np.random.default_rng(seed + 500)
    for i in range(3):
        bx = rng.uniform(0.06, 0.94); by = rng.uniform(0.10, 0.92)
        rr = U(rng.uniform(230, 380))
        x = (bx + 0.015 * math.sin(t * 0.22 + i * 2.1)) * W
        y = (by + 0.012 * math.cos(t * 0.18 + i * 1.7)) * H
        col = [VIOLET, MAGENTA, CORAL][i]
        spr = bloom_sprite(int(rr * 2), col, 30 if dark else 26)
        cv.paste(spr, (int(x - spr.width / 2), int(y - spr.height / 2)), spr)

def gradient_pill(w, h, radius, c1, c2, horizontal=True):
    w = max(2, int(w)); h = max(2, int(h))
    g = np.zeros((h, w, 3), np.uint8)
    n = w if horizontal else h
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    if n > 1:
        for i in range(3):
            line = np.linspace(c1[i], c2[i], n).astype(np.uint8)
            if horizontal:
                g[..., i] = np.tile(line, (h, 1))
            else:
                g[..., i] = np.tile(line[:, None], (1, w))
        im = Image.fromarray(g).convert("RGBA")
    else:
        im = Image.new("RGBA", (w, h), c1 + (255,))
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], min(radius, h // 2, w // 2), fill=255)
    im.putalpha(m)
    return im

# ---------- glossy card ----------
def gloss_card(cv, rect, radius, dark=False, tint=None, sheen=None, shadow=True, grad=False):
    x0, y0, x1, y1 = [U(v) for v in rect]
    r = U(radius)
    wq, hq = int(x1 - x0), int(y1 - y0)
    if shadow:
        pad = 160
        hs = (max(2, (wq + pad) // 2), max(2, (hq + pad) // 2))
        base_x, base_y = int(x0 - pad / 2), int(y0 - pad / 2)
        sh1 = Image.new("L", hs, 0)
        ImageDraw.Draw(sh1).rounded_rectangle([(x0 - base_x) / 2 + 2, (y0 + U(14) - base_y) / 2,
                                               (x1 - base_x) / 2, (y1 + U(14) - base_y) / 2], r / 2, fill=150)
        sh1 = sh1.filter(ImageFilter.GaussianBlur(max(2, int(7 * K))))
        sh2 = Image.new("L", hs, 0)
        ImageDraw.Draw(sh2).rounded_rectangle([(x0 - base_x) / 2 + 6, (y0 + U(30) - base_y) / 2,
                                               (x1 - base_x) / 2 + 6, (y1 + U(30) - base_y) / 2], r / 2, fill=80)
        sh2 = sh2.filter(ImageFilter.GaussianBlur(max(2, int(12 * K))))
        comb = ImageChops.lighter(sh1, sh2).resize((wq + pad, hq + pad), Image.BILINEAR)
        shl = Image.new("L", cv.size, 0)
        shl.paste(comb, (base_x, base_y))
        cv.paste(Image.new("RGB", cv.size, (14, 12, 34) if not dark else (2, 2, 6)), (0, 0), shl)
    d = ImageDraw.Draw(cv, "RGBA")
    d.rounded_rectangle([x0 - 5 * K, y0 + 7 * K, x1 - 5 * K, y1 + 7 * K], r,
                        fill=(10, 8, 26, 255) if not dark else (3, 3, 9, 255))
    grad_arr = np.zeros((max(2, hq), max(2, wq), 3), np.uint8)
    if grad:
        hy = np.linspace(0, 1, max(2, hq))[:, None]
        hx = np.linspace(0, 1, max(2, wq))[None, :]
        f = np.clip(hy * 0.65 + hx * 0.35, 0, 1)
        for i in range(3):
            grad_arr[..., i] = (VIOLET[i] + (MAGENTA[i] - VIOLET[i]) * f).astype(np.uint8)
    else:
        top = (255, 255, 255) if not dark else (46, 44, 66)
        bot = (238, 238, 244) if not dark else (25, 23, 40)
        if tint:
            top = mixc(top, tint, 0.12); bot = mixc(bot, tint, 0.16)
        for i in range(3):
            grad_arr[..., i] = np.linspace(top[i], bot[i], max(2, hq))[:, None].astype(np.uint8)
    body = Image.fromarray(grad_arr)
    mask = Image.new("L", body.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, wq - 1, hq - 1], r, fill=255)
    cv.paste(body, (int(x0), int(y0)), mask)
    spr = bloom_sprite(int(r * 3.4), WHITE, 58)
    tmp = Image.new("RGBA", cv.size, (0, 0, 0, 0))
    tmp.paste(spr, (int(x0 + wq * 0.20 - spr.width / 2), int(y0 - spr.height * 0.30)))
    cmf = Image.new("L", cv.size, 0)
    cmf.paste(mask, (int(x0), int(y0)))
    spec_a = ImageChops.multiply(tmp.split()[3], cmf)
    wht = Image.new("RGBA", cv.size, (255, 255, 255, 0))
    wht.putalpha(spec_a)
    cv.paste(wht, (0, 0), wht)
    d.rounded_rectangle(rect_uf(rect), r, outline=VIOLET_HI + (70,) if dark else VIOLET + (60,), width=max(2, int(6 * K)))
    d.rounded_rectangle(rect_uf(rect), r, outline=(205, 185, 255, 230) if dark else (255, 255, 255, 130), width=max(1, int(2 * K)))
    d.line([x0 + r, y0 + max(1, int(1.2 * K)), x1 - r, y0 + max(1, int(1.2 * K))],
           fill=(255, 255, 255, 200 if not dark else 130), width=max(1, int(1.2 * K)))
    if sheen is not None:
        bw = max(60, int(wq * 0.38))
        prof = np.exp(-((np.linspace(-1, 1, bw)) ** 2) / 0.14) * 70
        band = np.zeros((hq, bw, 4), np.uint8)
        band[..., :3] = 255
        band[..., 3] = np.tile(prof.astype(np.uint8), (hq, 1))
        band = Image.fromarray(band).rotate(16, expand=True)
        bw2, bh2 = band.size
        px = int(x0 - bw2 + sheen * (wq + 2 * bw2))
        if -bw2 < px < x1:
            tmp2 = Image.new("RGBA", cv.size, (0, 0, 0, 0))
            tmp2.paste(band, (px, int(y0 - (bh2 - hq) / 2)))
            comb = ImageChops.multiply(tmp2.split()[3], cmf)
            wht2 = Image.new("RGBA", cv.size, (255, 255, 255, 0))
            wht2.putalpha(comb)
            cv.paste(wht2, (0, 0), wht2)
    return cv

def rect_uf(rect):
    return [U(rect[0]), U(rect[1]), U(rect[2]), U(rect[3])]

def icon(name, sz, color=WHITE):
    key = (name, int(sz * K), color)
    s = int(sz * K)
    im = Image.new("RGBA", (s * 2, s * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    sc = s * 2
    w = max(4, int(sc / 11))
    if name == "bag":
        d.rounded_rectangle([sc * 0.16, sc * 0.34, sc * 0.84, sc * 0.92], sc * 0.10, outline=color, width=w)
        d.arc([sc * 0.30, sc * 0.08, sc * 0.70, sc * 0.56], 180, 360, fill=color, width=w)
    elif name == "person":
        d.ellipse([sc * 0.32, sc * 0.08, sc * 0.68, sc * 0.44], fill=color)
        d.rounded_rectangle([sc * 0.20, sc * 0.50, sc * 0.80, sc * 0.98], sc * 0.26, fill=color)
    elif name == "check":
        d.line([sc * 0.20, sc * 0.52, sc * 0.44, sc * 0.76], fill=color, width=w)
        d.line([sc * 0.44, sc * 0.76, sc * 0.82, sc * 0.26], fill=color, width=w)
    elif name == "box":
        d.rounded_rectangle([sc * 0.14, sc * 0.30, sc * 0.86, sc * 0.94], sc * 0.06, outline=color, width=w)
        d.rectangle([sc * 0.46, sc * 0.30, sc * 0.54, sc * 0.94], fill=color)
        d.line([sc * 0.10, sc * 0.30, sc * 0.50, sc * 0.10], fill=color, width=w)
        d.line([sc * 0.90, sc * 0.30, sc * 0.50, sc * 0.10], fill=color, width=w)
    elif name == "heart":
        d.ellipse([sc * 0.12, sc * 0.16, sc * 0.52, sc * 0.56], fill=color)
        d.ellipse([sc * 0.48, sc * 0.16, sc * 0.88, sc * 0.56], fill=color)
        d.polygon([(sc * 0.14, sc * 0.42), (sc * 0.86, sc * 0.42), (sc * 0.5, sc * 0.9)], fill=color)
    elif name == "bell":
        d.pieslice([sc * 0.22, sc * 0.14, sc * 0.78, sc * 0.86], 180, 360, fill=color)
        d.rectangle([sc * 0.22, sc * 0.5, sc * 0.78, sc * 0.66], fill=color)
        d.rounded_rectangle([sc * 0.14, sc * 0.64, sc * 0.86, sc * 0.74], sc * 0.05, fill=color)
        d.ellipse([sc * 0.44, sc * 0.78, sc * 0.56, sc * 0.9], fill=color)
    elif name == "lock":
        d.arc([sc * 0.3, sc * 0.08, sc * 0.7, sc * 0.48], 180, 360, fill=color, width=w)
        d.rounded_rectangle([sc * 0.20, sc * 0.36, sc * 0.80, sc * 0.88], sc * 0.10, fill=color)
        d.ellipse([sc * 0.46, sc * 0.54, sc * 0.54, sc * 0.66], fill=(0, 0, 0, 160))
    elif name == "chat":
        d.rounded_rectangle([sc * 0.12, sc * 0.16, sc * 0.88, sc * 0.72], sc * 0.12, fill=color)
        d.polygon([(sc * 0.28, sc * 0.7), (sc * 0.28, sc * 0.92), (sc * 0.5, sc * 0.7)], fill=color)
        for i, cx in enumerate([0.32, 0.5, 0.68]):
            d.ellipse([sc * (cx - 0.045), sc * 0.38, sc * (cx + 0.045), sc * 0.52], fill=(0, 0, 0, 140))
    elif name == "shield":
        pts = [(sc * 0.5, sc * 0.06), (sc * 0.88, sc * 0.2), (sc * 0.88, sc * 0.52),
               (sc * 0.5, sc * 0.94), (sc * 0.12, sc * 0.52), (sc * 0.12, sc * 0.2)]
        d.polygon(pts, fill=color)
    elif name == "card":
        d.rounded_rectangle([sc * 0.08, sc * 0.24, sc * 0.92, sc * 0.80], sc * 0.09, outline=color, width=w)
        d.rectangle([sc * 0.08, sc * 0.38, sc * 0.92, sc * 0.50], fill=color)
    elif name == "arrow":
        d.line([sc * 0.15, sc * 0.5, sc * 0.80, sc * 0.5], fill=color, width=w)
        d.line([sc * 0.58, sc * 0.28, sc * 0.80, sc * 0.5], fill=color, width=w)
        d.line([sc * 0.58, sc * 0.72, sc * 0.80, sc * 0.5], fill=color, width=w)
    return im.resize((s, s), Image.LANCZOS)

def ring(cv, center, p, color=VIOLET, max_r=560, width0=16):
    if p <= 0 or p >= 1: return
    e = ease_expo(p)
    r = U(60) + e * (U(max_r) - U(60))
    a = int(190 * (1 - p) ** 1.5)
    wd = max(2, int(U(width0) * (1 - p)))
    lay = Image.new("RGBA", cv.size, (0, 0, 0, 0))
    ImageDraw.Draw(lay).ellipse([center[0] - r, center[1] - r, center[0] + r, center[1] + r],
                                outline=color + (a,), width=wd)
    cv.paste(lay, (0, 0), lay)

def logo_tile(cv, center, size, tl, delay=0.0, sheen=True):
    if tl < delay: return None
    p = ease_back((tl - delay) / 0.5)
    sq = U(size)
    S = int(sq)
    im = Image.new("RGBA", (S + 80, S + 80), (0, 0, 0, 0))
    d = ImageDraw.Draw(im, "RGBA")
    d.rounded_rectangle([40 - 5 * K, 40 + 7 * K, 40 + S - 1 - 5 * K, 40 + S - 1 + 7 * K],
                        S * 0.24, fill=(14, 8, 44, 255))
    g = np.zeros((S, S, 3), np.uint8)
    hy = np.linspace(0, 1, S)[:, None]
    hx = np.linspace(0, 1, S)[None, :]
    f = np.clip(hy * 0.6 + hx * 0.4, 0, 1)
    for i in range(3):
        g[..., i] = (VIOLET[i] + (MAGENTA[i] - VIOLET[i]) * f).astype(np.uint8)
    tile = Image.fromarray(g)
    tmask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(tmask).rounded_rectangle([0, 0, S - 1, S - 1], S * 0.24, fill=255)
    im.paste(tile, (40, 40), tmask)
    d.rounded_rectangle([40, 40, 40 + S - 1, 40 + S - 1], S * 0.24, outline=VIOLET_HI + (85,), width=max(2, int(5 * K)))
    d.rounded_rectangle([40, 40, 40 + S - 1, 40 + S - 1], S * 0.24, outline=(255, 255, 255, 225), width=max(1, int(2 * K)))
    d.line([40 + S * 0.24, 42, 40 + S * 0.76, 42], fill=(255, 255, 255, 190), width=max(1, int(1.5 * K)))
    vi = text_img("V", size * 0.52, color=WHITE, ls=0.0)
    im.alpha_composite(vi, (int(40 + S / 2 - vi.width / 2), int(40 + S / 2 - vi.height / 2)))
    spr = bloom_sprite(int(S * 0.7), WHITE, 70)
    specm = Image.new("L", im.size, 0)
    specm.paste(tmask, (40, 40))
    tmp = Image.new("RGBA", im.size, (0, 0, 0, 0))
    tmp.paste(spr, (int(40 + S * 0.22 - spr.width / 2), int(40 - spr.height * 0.22)))
    comb = ImageChops.multiply(tmp.split()[3], specm)
    wht = Image.new("RGBA", im.size, (255, 255, 255, 0))
    wht.putalpha(comb)
    im.alpha_composite(wht)
    if sheen:
        cyc = ((tl - delay) % 2.4) / 2.4
        if cyc < 0.45:
            bw = int(S * 0.5)
            prof = np.exp(-((np.linspace(-1, 1, bw)) ** 2) / 0.12) * 90
            band = np.zeros((S, bw, 4), np.uint8)
            band[..., :3] = 255
            band[..., 3] = np.tile(prof.astype(np.uint8), (S, 1))
            band = Image.fromarray(band).rotate(14, expand=True)
            bw2, bh2 = band.size
            px = int(40 - bw2 + (cyc / 0.45) * (S + 2 * bw2))
            if -bw2 < px < 40 + S:
                tmp2 = Image.new("RGBA", im.size, (0, 0, 0, 0))
                tmp2.paste(band, (px, 40 - (bh2 - S) // 2))
                comb = ImageChops.multiply(tmp2.split()[3], specm)
                wht2 = Image.new("RGBA", im.size, (255, 255, 255, 0))
                wht2.putalpha(comb)
                im.alpha_composite(wht2)
    pop(cv, im, center, scale=0.5 + 0.5 * p)
    return (center, p)

def coin_im(sz):
    key = ("coin2", int(sz * K))
    if key in _tcache:
        return _tcache[key]
    s = int(sz * K)
    g = np.zeros((s, s, 3), np.uint8)
    hy = np.linspace(0, 1, s)[:, None]
    hx = np.linspace(0, 1, s)[None, :]
    f = np.clip(hy * 0.6 + hx * 0.4, 0, 1)
    for i in range(3):
        g[..., i] = (VIOLET[i] + (MAGENTA[i] - VIOLET[i]) * f).astype(np.uint8)
    im = Image.fromarray(g).convert("RGBA")
    mask = Image.new("L", (s, s), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, s - 1, s - 1], fill=255)
    im.putalpha(mask)
    d = ImageDraw.Draw(im)
    d.ellipse([s * 0.06, s * 0.06, s * 0.94, s * 0.94], outline=(222, 208, 255, 255), width=max(2, s // 16))
    d.ellipse([int(s * 0.16), int(s * 0.12), int(s * 0.40), int(s * 0.30)], fill=(255, 255, 255, 110))
    ni = text_img("\u20a6", sz * 0.5, color=WHITE, ls=0.0)
    im.alpha_composite(ni, (int(s / 2 - ni.width / 2), int(s / 2 - ni.height / 2)))
    _tcache[key] = im
    return im

def confetti_burst(cv, t0, t, center, slow=0.6, n=70):
    dt = (t - t0) * slow
    if dt < 0 or dt > 2.0: return
    rng = np.random.default_rng(99)
    lay = Image.new("RGBA", cv.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    cols = [VIOLET, MAGENTA, CORAL, WHITE, GREEN, (255, 200, 90)]
    for i in range(n):
        ang = rng.uniform(0, 2 * math.pi)
        sp = rng.uniform(U(220), U(640))
        dec = rng.uniform(1.6, 2.6)
        dist = sp * (1 - math.exp(-dec * dt)) / dec
        x = center[0] + dist * math.cos(ang)
        y = center[1] + dist * math.sin(ang) - U(90) * dt * dt
        rw, rh = U(4), U(9)
        a = int(240 * clamp(1 - dt / 2.0, 0, 1))
        d.rectangle([x - rw, y - rh, x + rw, y + rh], fill=cols[i % 6] + (a,))
    cv.paste(lay, (0, 0), lay)
    for i in range(10):
        ang = i * 2 * math.pi / 10 + 0.4
        sp = U(300 + 40 * (i % 3))
        dist = sp * (1 - math.exp(-2.0 * dt)) / 2.0
        if dt > 1.8: continue
        c = coin_im(34)
        pop(cv, c, (center[0] + dist * math.cos(ang), center[1] + dist * math.sin(ang)),
            scale=clamp(1.2 - dt * 0.5, 0.2, 1.2), alpha=int(255 * clamp(1.4 - dt, 0, 1)))

def bez(p0, p1, p2, f):
    x = (1 - f) ** 2 * p0[0] + 2 * (1 - f) * f * p1[0] + f ** 2 * p2[0]
    y = (1 - f) ** 2 * p0[1] + 2 * (1 - f) * f * p1[1] + f ** 2 * p2[1]
    return (x, y)

# ---------- scenes ----------
def scene1(cv, tl):
    rng = np.random.default_rng(42)
    n = 130
    cx, cy = W / 2, H * 0.42
    vs = U(260)
    targets = []
    for i in range(n):
        f = i / n
        if f < 0.5:
            f2 = f / 0.5
            tx = cx - vs * 0.55 + vs * 1.1 * f2
            ty = cy - vs * 0.5 + vs * f2
        else:
            f2 = (f - 0.5) / 0.5
            tx = cx + vs * 0.55 - vs * 1.1 * f2
            ty = cy - vs * 0.5 + vs * f2
        targets.append((tx + rng.uniform(-U(14), U(14)), ty + rng.uniform(-U(14), U(14))))
    lay = Image.new("RGBA", cv.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    conv = ease_expo((tl - 0.1) / 1.15)
    for i in range(n):
        sx, sy = rng.uniform(0, W), rng.uniform(0, H)
        f = conv if tl >= 0.1 else 0
        px = sx + (targets[i][0] - sx) * f
        py = sy + (targets[i][1] - sy) * f
        r = U(2.2 + 2.2 * rng.uniform(0, 1)) * (1 - 0.4 * f)
        a = int((120 + 100 * rng.uniform(0, 1)) * (1 - conv * 0.55))
        col = WHITE if i % 4 else VIOLET_HI
        d.ellipse([px - r, py - r, px + r, py + r], fill=col + (a,))
    cv.paste(lay, (0, 0), lay)
    dust(cv, tl, seed=1)
    bloom(cv, (cx, cy), U(380), VIOLET, 95)
    lt = logo_tile(cv, (cx, cy), 300, tl, delay=1.05)
    if 1.05 <= tl < 1.7:
        ring(cv, (cx, cy), (tl - 1.05) / 0.65, color=VIOLET_HI, max_r=520)
    headline2(cv, [("Velora.", WHITE), ("Shop", WHITE), ("smarter.", VIOLET_HI)],
              0.76, tl, dark=True, size=104, delay=1.7)

def scene2(cv, tl):
    pcx, pcy = W * 0.5, H * 0.44
    dust(cv, tl, seed=2, dark=False)
    bloom(cv, (pcx, pcy), U(460), VIOLET, 60)
    ang = (1 - ease_expo(tl / 0.8)) * -62
    sq = abs(math.cos(math.radians(ang)))
    pw, ph = U(350), U(700)
    sw = max(U(30), pw * sq)
    sh = Image.new("L", (int(sw) + 4, int(ph) + 4), 0)
    ImageDraw.Draw(sh).rounded_rectangle([0, 0, sw, ph], U(54), fill=255)
    sh = sh.filter(ImageFilter.GaussianBlur(int(10 * K)))
    shl = Image.new("L", cv.size, 0)
    shl.paste(sh, (int(pcx - sw / 2), int(pcy - ph / 2 + U(26))))
    cv.paste(Image.new("RGB", cv.size, (16, 14, 36)), (0, 0), shl)
    body = Image.new("RGB", (int(sw), int(ph)), (32, 32, 40))
    bd = ImageDraw.Draw(body)
    bd.rounded_rectangle([0, 0, sw, ph], U(54), fill=(32, 32, 40))
    scr_in = U(20)
    sws, shs = sw - 2 * scr_in, ph - 2 * scr_in
    scr = Image.new("RGB", (max(2, int(sws)), max(2, int(shs))), (246, 246, 250))
    if tl > 0.5:
        cwd = int(sws - U(50))
        cht = int(shs * 0.62)
        card = Image.new("RGB", (max(2, cwd), max(2, cht)), (252, 252, 254))
        cd = ImageDraw.Draw(card)
        cd.rounded_rectangle([0, 0, cwd, cht], U(28), fill=(252, 252, 254))
        ti = text_img("Sign up", 34, color=INK, ls=0.02)
        card.paste(ti, (int(U(30)), int(U(30))), ti)
        fields = [("Ada Obi", 0.9, 1.3), ("\u2022\u2022\u2022\u2022\u2022\u2022\u2022\u2022", 1.4, 1.8)]
        for fi, (val, d0, d1) in enumerate(fields):
            fy = U(110) + fi * U(88)
            cd.rounded_rectangle([U(30), fy, cwd - U(30), fy + U(64)], U(14), fill=(238, 238, 244))
            if tl > d0:
                fe = ease_expo((tl - d0) / (d1 - d0))
                ft = text_img(val, 30, color=(90, 90, 100), ls=0.02)
                frac = 0.25 + 0.75 * fe
                ft2 = ft.crop((0, 0, min(ft.width, int(ft.width * frac)), ft.height))
                card.paste(ft2, (int(U(48)), int(fy + U(32) - ft2.height / 2)), ft2)
        if tl > 0.75:
            bp = ease_expo((tl - 0.75) / 0.4)
            press = 1.0 - (0.04 if 1.9 <= tl < 2.15 else 0.0)
            bw, bh = int(cwd - U(60)), int(U(70))
            bim = gradient_pill(bw, bh, U(16), VIOLET, MAGENTA)
            bt = text_img("Create Account", 30, color=WHITE, ls=0.02)
            bim.alpha_composite(bt, (int(bw / 2 - bt.width / 2), int(bh / 2 - bt.height / 2)))
            if bp < 1:
                ba = bim.split()[3].point(lambda v: v * int(255 * bp) // 255)
                bim.putalpha(ba)
            bim = bim.resize((max(2, int(bw * press)), max(2, int(bh * press))), Image.BILINEAR)
            card.paste(bim, (int(U(30) + (cwd - U(60) - bim.width) / 2), int(U(300))), bim)
        if tl > 2.2:
            cp = ease_back((tl - 2.2) / 0.4)
            cs = U(64)
            chk = Image.new("RGBA", (int(cs), int(cs)), (0, 0, 0, 0))
            ImageDraw.Draw(chk).ellipse([0, 0, cs - 1, cs - 1], fill=GREEN + (255,))
            ci = icon("check", 30, color=WHITE)
            chk.alpha_composite(ci, (int(cs / 2 - ci.width / 2), int(cs / 2 - ci.height / 2)))
            pop(card, chk, (cwd - U(55), U(55)), scale=0.5 + 0.5 * cp)
        scr_m = Image.new("L", scr.size, 0)
        ImageDraw.Draw(scr_m).rounded_rectangle([0, 0, scr.width - 1, scr.height - 1], U(38), fill=255)
        card_x, card_y = int((sws - cwd) / 2), int(shs * 0.30)
        scr.paste(card, (card_x, card_y))
    body.paste(scr, (int(scr_in), int(scr_in)))
    body_m = Image.new("L", body.size, 0)
    ImageDraw.Draw(body_m).rounded_rectangle([0, 0, body.width - 1, body.height - 1], U(54), fill=255)
    body.putalpha(body_m)
    pop(cv, body, (pcx, pcy), scale=1.0)
    headline2(cv, [("Create", INK), ("your", INK), ("account", INK), ("in", INK), ("seconds.", VIOLET)],
              0.87, tl, dark=False, size=88, delay=0.9)

def scene3(cv, tl):
    wcx, wcy = W / 2, H * 0.52
    dust(cv, tl, seed=3)
    bloom(cv, (wcx, wcy), U(520), VIOLET, 85)
    val = int(50000 * (round(ease_expo((tl - 0.6) / 2.0) * 24) / 24)) if tl > 0.6 else 0
    bal = text_img(f"\u20a6{val:,}", 150, color=WHITE, ls=0.02)
    pop(cv, bal, (W / 2, H * 0.24), scale=0.6 + 0.4 * ease_back(tl / 0.4))
    bw_, bh_ = U(560), U(320)
    gloss_card(cv, (560, 400, 560 + 560, 400 + 320), 44, dark=True, tint=VIOLET, shadow=True)
    d = ImageDraw.Draw(cv, "RGBA")
    d.rounded_rectangle([wcx - bw_ / 2, wcy - bh_ / 2 + U(90), wcx + bw_ / 2, wcy - bh_ / 2 + U(120)], U(15), fill=(30, 18, 90, 255))
    if tl > 0.25:
        fa = ease_expo((tl - 0.25) / 0.6)
        flap_w, flap_h = int(bw_ * 0.92), int(bh_ * 0.42)
        flap = Image.new("RGBA", (flap_w, flap_h), (0, 0, 0, 0))
        ImageDraw.Draw(flap).rounded_rectangle([0, 0, flap_w - 1, flap_h - 1], U(30), fill=(138, 108, 255, 255))
        ImageDraw.Draw(flap).rounded_rectangle([0, 0, flap_w - 1, flap_h - 1], U(30), outline=(255, 255, 255, 60), width=max(1, int(1.5 * K)))
        ang = -75 * fa
        flap = flap.rotate(ang, expand=True, resample=Image.BICUBIC)
        hinge = (int(wcx - bw_ * 0.46), int(wcy - bh_ / 2 - U(6)))
        fl = Image.new("RGBA", cv.size, (0, 0, 0, 0))
        fl.paste(flap, hinge)
        cv.paste(fl, (0, 0), fl)
    rng = np.random.default_rng(9)
    for i in range(14):
        d0 = 0.5 + i * 0.11
        if tl < d0: continue
        fe = ease_expo((tl - d0) / 0.55)
        if fe >= 1 and tl > d0 + 0.6: continue
        cx0 = wcx + U(-180 + (i % 7) * 60) + U(10 * math.sin(i * 2.2))
        y0 = -U(120)
        y1 = wcy - bh_ / 2 + U(40)
        py = y0 + (y1 - y0) * fe
        a = 255 if fe < 0.92 else int(255 * (1 - (fe - 0.92) / 0.08))
        pop(cv, coin_im(44 + (i % 3) * 10), (cx0, py), scale=1.0, alpha=a)
    headline2(cv, [("Fund", WHITE), ("your", WHITE), ("wallet.", VIOLET_HI)],
              0.87, tl, dark=True, size=96, delay=0.7)

def scene4(cv, tl):
    prods = ["sneaker", "phone", "watch", "bag"]
    labels = ["SNEAKERS", "PHONE", "WATCH", "BAG"]
    cy = H * 0.42
    dust(cv, tl, seed=4, dark=False)
    if tl < 1.25:
        off = 1.0 * (1 - ease_expo(tl / 1.0))
        for i in range(4):
            rel = i - 1.5 + off
            if abs(rel) > 2.2: continue
            sc = 1 - 0.16 * abs(rel)
            x = W / 2 + rel * U(400)
            y = cy + abs(rel) * U(46)
            draw_prod_card(cv, prods[i], labels[i], (x, y), sc, 255)
    else:
        p = ease_expo((tl - 1.25) / 0.55)
        for i in (3, 2, 1):
            rel0 = i - 1.5
            rel = rel0 + (1.1 * p if rel0 > 0 else -1.1 * p)
            x = W / 2 + rel * U(400)
            y = cy + abs(rel0) * U(46)
            sc = 1 - 0.16 * abs(rel0)
            draw_prod_card(cv, prods[i], labels[i], (x, y), sc, int(255 * (1 - p * 0.85)))
        x = W / 2 + (-0.5 + 0.5 * p) * U(400)
        y = cy + (0.5 * (1 - p)) * U(46) - U(30) * p
        sc = (1 - 0.16 * 0.5) + 0.5 * p
        bloom(cv, (x, y), U(320) * (0.6 + 0.4 * p), VIOLET, int(120 * p))
        draw_prod_card(cv, "sneaker", "SNEAKERS", (x, y), sc, 255)
        if 1.25 <= tl < 1.9:
            ring(cv, (W / 2, cy - U(30)), (tl - 1.25) / 0.65, color=VIOLET, max_r=430)
    headline2(cv, [("Pick", INK), ("what", INK), ("you", INK), ("love.", CORAL)],
              0.85, tl, dark=False, size=92, delay=0.5)

def draw_prod_card(cv, kind, label, center, sc, alpha, glow=0.0):
    cwd, chg = U(320), U(400)
    if glow > 0:
        bloom(cv, center, U(300) * (0.5 + 0.5 * glow), VIOLET, int(130 * glow))
    grad = np.zeros((int(chg), int(cwd), 3), np.uint8)
    for i in range(3):
        grad[..., i] = np.linspace((255, 255, 255)[i], (238, 238, 244)[i], int(chg))[:, None].astype(np.uint8)
    card = Image.fromarray(grad).convert("RGBA")
    cd = ImageDraw.Draw(card)
    cd.rounded_rectangle([0, 0, cwd - 1, chg - 1], U(36), fill=None, outline=(255, 255, 255, 140), width=max(1, int(1.5 * K)))
    zone = (int(cwd / 2), int(chg * 0.38))
    if kind == "sneaker":
        cd.rounded_rectangle([zone[0] - U(120), zone[1] + U(30), zone[0] + U(120), zone[1] + U(62)], U(14), fill=VIOLET + (255,))
        cd.polygon([(zone[0] - U(105), zone[1] + U(34)), (zone[0] - U(75), zone[1] - U(52)),
                    (zone[0] - U(25), zone[1] - U(62)), (zone[0] + U(5), zone[1] - U(30)),
                    (zone[0] + U(115), zone[1] + U(2)), (zone[0] + U(115), zone[1] + U(34))], fill=(34, 34, 44, 255))
        for li in range(3):
            cd.line([zone[0] - U(60 + li * 4), zone[1] - U(30 - li * 14), zone[0] - U(20 + li * 12), zone[1] - U(22 - li * 10)], fill=WHITE + (255,), width=max(2, int(3 * K)))
        cd.ellipse([zone[0] + U(70), zone[1] - U(20), zone[0] + U(88), zone[1] - U(2)], fill=CORAL + (255,))
    elif kind == "phone":
        cd.rounded_rectangle([zone[0] - U(55), zone[1] - U(105), zone[0] + U(55), zone[1] + U(105)], U(20), fill=(34, 34, 44, 255))
        cd.rounded_rectangle([zone[0] - U(45), zone[1] - U(93), zone[0] + U(45), zone[1] + U(93)], U(12), fill=(180, 165, 255, 255))
        cd.rounded_rectangle([zone[0] - U(16), zone[1] - U(101), zone[0] + U(16), zone[1] - U(88)], U(6), fill=(34, 34, 44, 255))
    elif kind == "watch":
        cd.rounded_rectangle([zone[0] - U(24), zone[1] - U(115), zone[0] + U(24), zone[1] - U(50)], U(12), fill=(34, 34, 44, 255))
        cd.rounded_rectangle([zone[0] - U(24), zone[1] + U(50), zone[0] + U(24), zone[1] + U(115)], U(12), fill=(34, 34, 44, 255))
        cd.ellipse([zone[0] - U(72), zone[1] - U(72), zone[0] + U(72), zone[1] + U(72)], fill=VIOLET + (255,))
        cd.ellipse([zone[0] - U(56), zone[1] - U(56), zone[0] + U(56), zone[1] + U(56)], fill=(252, 252, 254, 255))
        cd.line([zone[0], zone[1] - U(30), zone[0], zone[1]], fill=INK + (255,), width=max(2, int(4 * K)))
        cd.line([zone[0], zone[1], zone[0] + U(22), zone[1] + U(14)], fill=CORAL + (255,), width=max(2, int(4 * K)))
    elif kind == "bag":
        cd.polygon([(zone[0] - U(80), zone[1] - U(20)), (zone[0] + U(80), zone[1] - U(20)),
                    (zone[0] + U(62), zone[1] + U(95)), (zone[0] - U(62), zone[1] + U(95))], fill=CORAL + (255,))
        cd.arc([zone[0] - U(42), zone[1] - U(95), zone[0] + U(42), zone[1] - U(5)], 180, 360, fill=(34, 34, 44, 255), width=max(2, int(6 * K)))
    lab = text_img(label, 26, color=GRAY, ls=0.10)
    card.alpha_composite(lab, (int(cwd / 2 - lab.width / 2), int(chg * 0.78)))
    if alpha < 255:
        card.putalpha(card.split()[3].point(lambda v: v * alpha // 255))
    sh = Image.new("L", (card.width // 2, card.height // 2), 0)
    ImageDraw.Draw(sh).rounded_rectangle([0, int(20 / K * 2), card.width // 2, card.height // 2 - 6], U(36) / 2, fill=90)
    sh = sh.filter(ImageFilter.GaussianBlur(int(8 * K)))
    shl = Image.new("L", cv.size, 0)
    shl.paste(sh.resize(card.size, Image.BILINEAR), (int(center[0] - cwd / 2), int(center[1] - chg / 2 + U(24))))
    cv.paste(Image.new("RGB", cv.size, (18, 16, 40)), (0, 0), shl)
    pop(cv, card, center, scale=sc)

def scene5(cv, tl):
    cx, cy = W / 2, H * 0.44
    dust(cv, tl, seed=5)
    gloss_card(cv, (560, 340, 1360, 800), 48, dark=False)
    lab = text_img("VELORA WALLET", 34, color=GRAY, ls=0.14)
    pop(cv, lab, (cx, U(340) + U(70)), alpha=int(255 * ease_expo(tl / 0.4)))
    if tl > 0.4:
        if tl < 1.9:
            frac = round(ease_expo((tl - 0.4) / 1.4) * 20) / 20
            val = int(50000 - 28000 * frac)
        else:
            val = 22000
        bal = text_img(f"\u20a6{val:,}", 110, color=INK, ls=0.02)
        pop(cv, bal, (cx, U(340) + U(185)))
    if tl > 1.4:
        ded = text_img("\u2212  \u20a628,000", 44, color=CORAL, ls=0.03)
        pop(cv, ded, (cx, U(340) + U(285)), alpha=int(255 * ease_expo((tl - 1.4) / 0.35)))
    if tl > 0.8:
        press = 0.96 if 1.9 <= tl < 2.15 else 1.0
        bp = ease_back((tl - 0.8) / 0.35)
        bw, bh = int(U(320)), int(U(96))
        bim = gradient_pill(bw, bh, U(24), VIOLET, MAGENTA)
        bt = text_img("Pay  \u20a628,000", 40, color=WHITE, ls=0.02)
        bim.alpha_composite(bt, (int(bw / 2 - bt.width / 2), int(bh / 2 - bt.height / 2)))
        bim = bim.resize((max(2, int(bw * press)), max(2, int(bh * press))), Image.BILINEAR)
        pop(cv, bim, (cx, U(340) + U(392)), scale=0.6 + 0.4 * bp)
    if tl > 2.3:
        sp = ease_back((tl - 2.3) / 0.45)
        ssz = U(150)
        sc_c = (cx, U(340) - U(120))
        bloom(cv, sc_c, U(190), GREEN, 95)
        shim = Image.new("RGBA", (int(ssz), int(ssz)), (0, 0, 0, 0))
        pts = [(ssz * 0.5, ssz * 0.05), (ssz * 0.88, ssz * 0.2), (ssz * 0.88, ssz * 0.52),
               (ssz * 0.5, ssz * 0.95), (ssz * 0.12, ssz * 0.52), (ssz * 0.12, ssz * 0.2)]
        sd = ImageDraw.Draw(shim)
        sd.polygon(pts, fill=GREEN + (255,))
        sd.polygon([(ssz * 0.5, ssz * 0.05), (ssz * 0.88, ssz * 0.2), (ssz * 0.5, ssz * 0.52)],
                   fill=(255, 255, 255, 52))
        ci = icon("check", 62, color=WHITE)
        shim.alpha_composite(ci, (int(ssz / 2 - ci.width / 2), int(ssz * 0.42)))
        pop(cv, shim, sc_c, scale=0.5 + 0.5 * sp)
        if 2.3 <= tl < 2.9:
            ring(cv, sc_c, (tl - 2.3) / 0.6, color=GREEN, max_r=380)
    headline2(cv, [("Pay", WHITE), ("instantly.", VIOLET_HI), ("Safely.", WHITE)],
              0.85, tl, dark=True, size=96, delay=0.6)

def scene6(cv, tl):
    cal_c = (W * 0.26, H * 0.42)
    map_c = (W * 0.72, H * 0.42)
    cwd, chg = U(360), U(420)
    dust(cv, tl, seed=6, dark=False)
    gloss_card(cv, (0.26 * 1920 - 180, 0.42 * 1080 - 210, 0.26 * 1920 + 180, 0.42 * 1080 + 210), 40)
    d = ImageDraw.Draw(cv, "RGBA")
    hd_h = U(96)
    hd_w, hdh = int(cwd + 2), int(hd_h + U(30))
    hg = gradient_pill(hd_w, hdh, U(40), VIOLET, MAGENTA)
    hm = Image.new("L", (hd_w, hdh), 0)
    hm_d = ImageDraw.Draw(hm)
    hm_d.rounded_rectangle([0, 0, hd_w - 1, hdh - 1], U(40), fill=255)
    hm_d.rectangle([0, hdh - U(40), hd_w, hdh], fill=255)
    hg.putalpha(hm)
    cv.paste(hg, (int(cal_c[0] - cwd / 2), int(cal_c[1] - chg / 2)), hg)
    flips = [(0.6, "1"), (1.4, "15"), (2.2, "30")]
    cur = "1"
    for ft, num in flips:
        if tl > ft: cur = num
    if 0.5 <= tl < 3.0:
        nf = None
        for ft, num in flips:
            if ft - 0.4 <= tl < ft:
                nf = (num, (tl - (ft - 0.4)) / 0.4)
        if nf:
            sq = abs(math.cos(math.pi * nf[1]))
        else:
            sq = 1.0
        num_i = text_img(cur, 120, color=INK if cur != "30" else VIOLET, ls=0.0)
        num_i2 = num_i.resize((num_i.width, max(2, int(num_i.height * sq))), Image.BILINEAR)
        cv.paste(num_i2, (int(cal_c[0] - num_i2.width / 2), int(cal_c[1] - num_i2.height / 2 + U(20))), num_i2)
        for gx in range(7):
            for gy in range(3):
                d.ellipse([cal_c[0] - U(140) + gx * U(46) - U(5), cal_c[1] + U(120) + gy * U(46) - U(5),
                           cal_c[0] - U(140) + gx * U(46) + U(5), cal_c[1] + U(120) + gy * U(46) + U(5)],
                          fill=(210, 210, 218, 255))
        if cur == "30":
            d.ellipse([cal_c[0] + U(52) - U(16), cal_c[1] + U(212) - U(16),
                       cal_c[0] + U(52) + U(16), cal_c[1] + U(212) + U(16)], fill=GREEN + (255,))
    mwd, mhg = U(760), U(520)
    gloss_card(cv, (0.72 * 1920 - 380, 0.42 * 1080 - 260, 0.72 * 1920 + 380, 0.42 * 1080 + 260), 40)
    d = ImageDraw.Draw(cv, "RGBA")
    for i in range(1, 5):
        y = map_c[1] - mhg / 2 + i * mhg / 5
        d.line([map_c[0] - mwd / 2 + U(20), y, map_c[0] + mwd / 2 - U(20), y], fill=(226, 226, 232, 255), width=max(1, int(2 * K)))
    for i in range(1, 7):
        x = map_c[0] - mwd / 2 + i * mwd / 7
        d.line([x, map_c[1] - mhg / 2 + U(20), x, map_c[1] + mhg / 2 - U(20)], fill=(226, 226, 232, 255), width=max(1, int(2 * K)))
    p0 = (map_c[0] - U(300), map_c[1] + U(160))
    p2 = (map_c[0] + U(280), map_c[1] - U(140))
    p1 = (map_c[0] - U(20), map_c[1] + U(240))
    prog = ease_expo((tl - 0.5) / 1.6)
    if prog > 0.01:
        steps = 64
        pts = [bez(p0, p1, p2, prog * (i / steps)) for i in range(int(steps * prog) + 1)]
        if len(pts) > 1:
            for wd, col, al in [(int(20 * K), VIOLET_HI, 60), (int(10 * K), VIOLET, 140), (int(5 * K), WHITE, 255)]:
                d.line(pts, fill=col + (al,), width=wd, joint="curve")
    d.ellipse([p0[0] - U(14), p0[1] - U(14), p0[0] + U(14), p0[1] + U(14)], fill=CORAL + (255,))
    if tl > 2.6:
        dp = ease_back((tl - 2.6) / 0.4)
        dw = U(64) * dp
        dh = U(96) * dp
        d.rounded_rectangle([p2[0] - dw / 2, p2[1] - dh, p2[0] + dw / 2, p2[1]], radius=U(10), fill=(252, 252, 254, 255), outline=INK + (255,), width=max(1, int(3 * K)))
        d.ellipse([p2[0] + dw / 2 - U(26), p2[1] - dh / 2 - U(6), p2[0] + dw / 2 - U(12), p2[1] - dh / 2 + U(8)], fill=INK + (255,))
    if 0.5 < tl:
        pp = ease_expo((tl - 0.5) / 2.2)
        if pp < 1.0:
            pos = bez(p0, p1, p2, pp)
            bloom(cv, pos, U(80), VIOLET, 120)
            pop(cv, icon("box", 44, color=INK), pos, scale=1.0)
        else:
            if tl < 3.6:
                drop = ease_back((tl - 2.7) / 0.5) if tl > 2.7 else 0
                pos = (p2[0], p2[1] + U(30) + U(24) * drop)
                bloom(cv, pos, U(80), VIOLET, 120)
                pop(cv, icon("box", 44, color=INK), pos, scale=1.0)
            if 2.7 <= tl < 3.4:
                ring(cv, (p2[0], p2[1] + U(40)), (tl - 2.7) / 0.7, color=GREEN, max_r=260)
    headline2(cv, [("Sit", INK), ("back.", INK), ("It", INK), ("arrives", INK), ("at", INK), ("your", INK), ("doorstep", INK)],
              0.845, tl, dark=False, size=76, delay=0.7)
    if tl > 1.0:
        headline2(cv, [("in", INK), ("30", VIOLET), ("days.", VIOLET)],
                  0.845 * 1080 / 1080 + 78 / 1080, tl, dark=False, size=76, delay=1.0)

def scene7(cv, tl):
    a1 = (W * 0.31, H * 0.36)
    a2 = (W * 0.69, H * 0.36)
    dust(cv, tl, seed=7)
    for (c, col, dl), bcol in [((a1, VIOLET, 0.05), VIOLET), ((a2, CORAL, 0.2), CORAL)]:
        if tl > dl:
            p = ease_back((tl - dl) / 0.45)
            bloom(cv, c, U(230) * (0.5 + 0.5 * p), bcol, 80)
            asz = U(190)
            av = Image.new("RGBA", (int(asz), int(asz)), (0, 0, 0, 0))
            g = np.zeros((int(asz), int(asz), 3), np.uint8)
            cc = mixc(col, (255, 255, 255), 0.12)
            for i in range(3):
                g[..., i] = np.linspace(mixc(cc, WHITE, 0.15)[i], col[i], int(asz))[:, None].astype(np.uint8)
            mask = Image.new("L", av.size, 0)
            ImageDraw.Draw(mask).ellipse([0, 0, asz - 1, asz - 1], fill=255)
            av.paste(Image.fromarray(g), (0, 0), mask)
            pi = icon("person", 70, color=WHITE)
            av.alpha_composite(pi, (int(asz / 2 - pi.width / 2), int(asz * 0.28)))
            pop(cv, av, c, scale=0.5 + 0.5 * p)
    if tl > 0.7:
        lp = ease_expo((tl - 0.7) / 0.7)
        p0, p2 = a1, a2
        p1 = (W / 2, H * 0.36 + U(180))
        lay = Image.new("RGBA", cv.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        steps = 60
        pts = [bez(p0, p1, p2, lp * (i / steps)) for i in range(int(steps * lp) + 1)]
        if len(pts) > 1:
            for wdt, al in [(int(26 * K), 35), (int(12 * K), 90), (int(5 * K), 220)]:
                d.line(pts, fill=(185, 160, 255, al), width=wdt, joint="curve")
        cv.paste(lay, (0, 0), lay)
        if lp >= 1.0 and tl < 3.2:
            f = (tl * 0.55) % 1.0
            pos = bez(p0, p1, p2, f)
            bloom(cv, pos, U(50), VIOLET_HI, 130)
            pop(cv, coin_im(30), pos, scale=1.0)
    if tl > 1.5:
        bp = ease_back((tl - 1.5) / 0.5)
        bloom(cv, (W / 2, U(945)), U(430), MAGENTA, 55)
        gloss_card(cv, (550, 760, 1370, 1130), 48, dark=False)
        if bp > 0.2:
            l1 = text_img("Invite a friend.", 46, color=GRAY, ls=0.02)
            pop(cv, l1, (W / 2, U(760) + U(70)), scale=0.6 + 0.4 * bp)
            e2 = spring((tl - 1.7) / 0.5) if tl > 1.7 else 0.0
            if e2 > 0:
                t1 = text_img("Get", 96, color=INK, ls=0.01)
                t2 = text_img("70% OFF", 96, color=VIOLET, ls=0.01)
                tw = t1.width + U(18) + t2.width
                x = W / 2 - tw / 2
                pop(cv, t1, (x + t1.width / 2, U(760) + U(190)), scale=0.6 + 0.4 * e2, alpha=int(255 * clamp(e2, 0, 1)))
                pop(cv, t2, (x + t1.width + U(18) + t2.width / 2, U(760) + U(190)), scale=0.6 + 0.4 * e2, alpha=int(255 * clamp(e2, 0, 1)))
        if tl > 2.0:
            pill = text_img("+  \u20a61,000  in your wallet", 42, color=CORAL, ls=0.02)
            pp = ease_back((tl - 2.0) / 0.4)
            pw, ph = pill.width + int(U(60)), pill.height + int(U(20))
            pim = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
            ImageDraw.Draw(pim).rounded_rectangle([0, 0, pw - 1, ph - 1], ph / 2, fill=(255, 235, 238, 255))
            pim.alpha_composite(pill, (int(U(30)), int(U(10))))
            pop(cv, pim, (W / 2, U(760) + U(310)), scale=0.6 + 0.4 * pp)
        if 2.2 <= tl < 4.5:
            confetti_burst(cv, 2.2, tl - 2.2, (W / 2, U(760) + U(60)), slow=0.6)
            if tl < 2.9:
                ring(cv, (W / 2, U(760) + U(180)), (tl - 2.2) / 0.7, color=MAGENTA, max_r=520)

def scene8(cv, tl):
    feats = [("box", "Order Tracking", VIOLET), ("heart", "Wishlist", CORAL),
             ("check", "Verified Sellers", GREEN), ("bell", "Price-Drop Alerts", (255, 160, 40)),
             ("lock", "Secure Payments", (45, 110, 240)), ("chat", "24/7 Support", VIOLET)]
    cwd, chg = U(380), U(250)
    gapx, gapy = U(60), U(70)
    x0 = W / 2 - (3 * cwd + 2 * gapx) / 2
    y0 = H * 0.46 - (2 * chg + gapy) / 2
    dust(cv, tl, seed=8, dark=False)
    for i, (ic, lab, col) in enumerate(feats):
        row, colI = divmod(i, 3)
        cx = x0 + colI * (cwd + gapx) + cwd / 2
        cy = y0 + row * (chg + gapy) + chg / 2
        dl = 0.15 + i * 0.38
        if tl < dl: continue
        p = ease_back((tl - dl) / 0.4)
        gloss_card(cv, ((cx - cwd / 2) / K, (cy - chg / 2) / K, (cx + cwd / 2) / K, (cy + chg / 2) / K), 36)
        ccd = ImageDraw.Draw(cv, "RGBA")
        csz = U(110)
        bloom(cv, (cx, cy - U(30)), U(120) * (0.5 + 0.5 * p), col, 70)
        circ = Image.new("RGBA", (int(csz), int(csz)), (0, 0, 0, 0))
        ImageDraw.Draw(circ).ellipse([0, 0, csz - 1, csz - 1], fill=mixc(col, WHITE, 0.88) + (255,))
        icv = icon(ic, 44, color=col)
        circ.alpha_composite(icv, (int(csz / 2 - icv.width / 2), int(csz / 2 - icv.height / 2)))
        pop(cv, circ, (cx, cy - U(30)), scale=0.5 + 0.5 * p)
        lb = text_img(lab, 30, color=INK, ls=0.01)
        pop(cv, lb, (cx, cy + U(62)), scale=0.6 + 0.4 * p)

def scene9(cv, tl):
    cx, cy = W / 2, H * 0.44
    dust(cv, tl, seed=9)
    feats = [("box", VIOLET), ("heart", CORAL), ("check", GREEN),
             ("bell", (255, 160, 40)), ("lock", (45, 110, 240)), ("chat", VIOLET)]
    positions = [(0, 0), (1, 0), (2, 0), (0, 1), (1, 1), (2, 1)]
    cwd, chg = U(380), U(250)
    gapx, gapy = U(60), U(70)
    x0 = W / 2 - (3 * cwd + 2 * gapx) / 2
    y0 = H * 0.46 - (2 * chg + gapy) / 2
    for i, (ic, col) in enumerate(feats):
        dl = i * 0.06
        if tl < dl: continue
        p = ease_expo((tl - dl) / 0.55)
        row, colI = positions[i]
        sx = x0 + colI * (cwd + gapx) + cwd / 2
        sy = y0 + row * (chg + gapy) + chg / 2
        px = sx + (cx - sx) * p
        py = sy + (cy - sy) * p
        sc = (1 - 0.85 * p)
        if sc <= 0.05: continue
        asz = U(150) * sc
        tile = Image.new("RGBA", (max(2, int(asz)), max(2, int(asz))), (0, 0, 0, 0))
        ImageDraw.Draw(tile).rounded_rectangle([0, 0, asz - 1, asz - 1], asz * 0.24, fill=mixc(col, WHITE, 0.88) + (255,))
        icv = icon(ic, 24 * sc + 4, color=col)
        tile.alpha_composite(icv, (int(asz / 2 - icv.width / 2), int(asz / 2 - icv.height / 2)))
        pop(cv, tile, (px, py))
    bloom(cv, (cx, cy - U(40)), U(420), VIOLET, 95)
    lt = logo_tile(cv, (cx, cy - U(40)), 260, tl, delay=0.75)
    if 0.75 <= tl < 1.4:
        ring(cv, (cx, cy - U(40)), (tl - 0.75) / 0.65, color=VIOLET_HI, max_r=560)
    if tl > 1.2:
        wm = text_img("VELORA", 120, color=WHITE, ls=0.10)
        e = ease_expo((tl - 1.2) / 0.5)
        pop(cv, wm, (cx, cy + U(230) + (1 - e) * U(40)), alpha=int(255 * e))
    headline2(cv, [("Velora.", WHITE), ("Shop", WHITE), ("the", WHITE), ("future.", VIOLET_HI)],
              0.78, tl, dark=True, size=92, delay=2.0)
    if tl > 3.0:
        p = ease_back((tl - 3.0) / 0.45)
        pulse = 1 + 0.02 * math.sin(tl * 7)
        bw, bh = int(U(420)), int(U(110))
        bp_c = (cx, U(0.78 * 1080) + U(210))
        bloom(cv, bp_c, U(300), MAGENTA, 70)
        bim = gradient_pill(bw, bh, bh // 2, VIOLET, MAGENTA)
        bt = text_img("Download now", 44, color=WHITE, ls=0.02)
        bim.alpha_composite(bt, (int(bw / 2 - bt.width / 2), int(bh / 2 - bt.height / 2)))
        cyc = ((tl - 3.0) % 1.8) / 1.8
        if cyc < 0.5:
            bwid = int(bw * 0.35)
            band = np.zeros((bh, bwid, 4), np.uint8)
            band[..., :3] = 255
            prof = np.exp(-((np.linspace(-1, 1, bwid)) ** 2) / 0.14) * 90
            band[..., 3] = np.tile(prof.astype(np.uint8), (bh, 1))
            bm = Image.new("L", (bw, bh), 0)
            ImageDraw.Draw(bm).rounded_rectangle([0, 0, bw - 1, bh - 1], bh // 2, fill=255)
            tmp = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
            px = int(-bwid + (cyc / 0.5) * (bw + 2 * bwid))
            tmp.paste(Image.fromarray(band), (px, 0))
            comb = ImageChops.multiply(tmp.split()[3], bm)
            wht = Image.new("RGBA", (bw, bh), (255, 255, 255, 0))
            wht.putalpha(comb)
            bim.alpha_composite(wht)
        pop(cv, bim, bp_c, scale=(0.6 + 0.4 * p) * pulse)

SCENES = [scene1, scene2, scene3, scene4, scene5, scene6, scene7, scene8, scene9]
DARKS = [True, False, True, False, True, False, True, False, True]

_vigm = None
def vignette(cv):
    global _vigm
    if _vigm is None:
        rw = int(270 * W / H)
        yy, xx = np.mgrid[0:270, 0:rw]
        cxn, cyn = rw / 2.0, 135.0
        rr = np.sqrt(((xx - cxn) / cxn) ** 2 + ((yy - cyn) / cyn) ** 2)
        a = np.clip(rr - 0.62, 0, 1) ** 2.0 * 70
        _vigm = Image.fromarray(a.astype(np.uint8)).resize((W, H), Image.BILINEAR)
    cv.paste(Image.new("RGB", cv.size, (0, 0, 0)), (0, 0), _vigm)

def frame_at(t):
    bounds = [0.0] + [STARTS[i] - GAP / 2 for i in range(1, NS)] + [TOTAL + 1]
    idx = NS - 1
    for i in range(NS):
        if bounds[i] <= t < bounds[i + 1]:
            idx = i
            break
    tl = t - bounds[idx]
    cv = bg(DARKS[idx], t)
    SCENES[idx](cv, tl)
    fg_bokeh(cv, t, seed=idx, dark=DARKS[idx])
    shake = 0.0
    for hit, amp in [(1.05, 5.0), (2.2, 4.0), (1.25, 4.0), (2.3, 4.0), (1.5, 4.0), (0.75, 4.0)]:
        dt = tl - hit
        if 0 <= dt < 0.3:
            shake += amp * math.exp(-dt * 15)
    z = 1.028 + 0.035 * (1 - ease_expo(tl / 0.35)) + 0.012 * math.sin(t * 0.33 + idx)
    w = W / z
    hh = H / z
    dx = (math.sin(t * 71.7) + math.sin(t * 37.3) * 0.6) * U(shake)
    dy = (math.cos(t * 63.1)) * U(shake) * 0.7
    cx = W / 2 + dx + U(10) * math.sin(t * 0.21 + idx * 2)
    cy = H / 2 + dy + U(6) * math.cos(t * 0.17 + idx)
    box = (clamp(cx - w / 2, 0, W - w), clamp(cy - hh / 2, 0, H - hh))
    cv = cv.crop((int(box[0]), int(box[1]), int(box[0] + w), int(box[1] + hh))).resize((W, H), Image.BILINEAR)
    nxt_dark = DARKS[(idx + 1) % NS] if idx + 1 < NS else True
    cur_dark = DARKS[idx]
    fade_dur = 0.28
    if tl < fade_dur:
        a = (1 - tl / fade_dur)
        fcol = DARK_BG if cur_dark else LIGHT_BG
        cv = Image.blend(cv, Image.new("RGB", (W, H), fcol), a * 0.9)
    remain = bounds[idx + 1] - t
    if idx + 1 < NS and remain < fade_dur:
        a = 1 - remain / fade_dur
        fcol = DARK_BG if nxt_dark else LIGHT_BG
        cv = Image.blend(cv, Image.new("RGB", (W, H), fcol), a * 0.9)
    vignette(cv)
    return cv

if __name__ == "__main__":
    if sys.argv[1] == "stills":
        os.makedirs("stills3", exist_ok=True)
        for t in [1.6, 2.8, 5.2, 7.5, 9.8, 12.5, 15.2, 17.5, 20.5, 23.5, 26.5, 29.5, 32.5, 35.5, 38.5]:
            frame_at(t).save(f"stills3/v_{t:05.1f}.png")
        print("stills done")
    else:
        import imageio, time
        seg = int(sys.argv[2]) if len(sys.argv) > 2 else 0
        nseg = int(sys.argv[3]) if len(sys.argv) > 3 else 1
        n_frames = int(TOTAL * FPS)
        lo = n_frames * seg // nseg
        hi = n_frames * (seg + 1) // nseg
        out = f"velora_seg_{seg:02d}.mp4" if nseg > 1 else "velora_silent.mp4"
        wr = imageio.get_writer(out, fps=FPS, codec="libx264",
                                macro_block_size=1,
                                ffmpeg_params=["-pix_fmt", "yuv420p", "-crf", "15", "-preset", "faster"])
        t0 = time.time()
        for i in range(lo, hi):
            wr.append_data(np.asarray(frame_at(i / FPS)))
            if (i - lo) % 40 == 0:
                el = time.time() - t0
                print(f"[{out}] frame {i - lo}/{hi - lo} elapsed {el:.0f}s eta {el / max(1, i - lo) * (hi - i):.0f}s", flush=True)
        wr.close()
        print("segment done", out)
