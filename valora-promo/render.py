import json, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageEnhance

FPS = 30
S = 1080
FB = "/home/appuser/.local/lib/python3.12/site-packages/matplotlib/mpl-data/fonts/ttf/DejaVuSans-Bold.ttf"
TL = json.load(open("audio/scene_timeline.json"))
TOTAL = TL["total"]
STARTS = TL["starts"]
ENDS = TL["ends"]
NAMES = ["s1", "s2", "s3", "s4", "s5", "s6"]
GAP = 0.35

GRADS = {
    "hero": [(240, 171, 252), (129, 140, 248)],
    "cyan": [(125, 249, 255), (167, 139, 250)],
    "lime": [(212, 255, 94), (94, 234, 212)],
}
ACCENT = (125, 249, 255)

def clamp(v, a, b): return max(a, min(b, v))

def ease_expo(p):
    p = clamp(p, 0, 1)
    return 1.0 if p >= 1 else 1 - 2 ** (-10 * p)

def ease_back(p):
    p = clamp(p, 0, 1)
    c = 1.9
    return 1 + (c + 1) * (p - 1) ** 3 + c * (p - 1) ** 2

# ---------------- background ----------------
BG_RES = 256
def bg_frame(t):
    x = np.linspace(0, 1, BG_RES)
    xx, yy = np.meshgrid(x, x)
    base_top = np.array([16, 8, 48]); base_bot = np.array([34, 14, 74])
    img = base_top[None, None, :] * (1 - yy[..., None]) + base_bot[None, None, :] * yy[..., None]
    blobs = [
        ((0.25 + 0.18 * math.sin(t * 0.55 + 1.0), 0.30 + 0.16 * math.cos(t * 0.42)), (124, 58, 237), 0.45),
        ((0.78 + 0.15 * math.sin(t * 0.38 + 3.0), 0.24 + 0.20 * math.cos(t * 0.51 + 1.5)), (236, 72, 153), 0.38),
        ((0.72 + 0.20 * math.cos(t * 0.47 + 2.0), 0.78 + 0.15 * math.sin(t * 0.44 + 4.0)), (34, 211, 238), 0.40),
        ((0.22 + 0.16 * math.cos(t * 0.36 + 5.0), 0.80 + 0.14 * math.sin(t * 0.49 + 0.4)), (251, 146, 60), 0.28),
    ]
    for (cx, cy), col, rad in blobs:
        d2 = (xx - cx) ** 2 + (yy - cy) ** 2
        img += np.array(col, dtype=float)[None, None, :] * np.exp(-d2 / (rad * rad * 0.5))[..., None]
    img = np.clip(img, 0, 255).astype(np.uint8)
    bg = Image.fromarray(img).resize((S, S), Image.BICUBIC).filter(ImageFilter.GaussianBlur(2))
    return bg

VIG = None
def vignette():
    global VIG
    if VIG is None:
        y, x = np.mgrid[0:S, 0:S]
        d = np.sqrt((x - S / 2) ** 2 + (y - S / 2) ** 2) / (S * 0.72)
        a = np.clip((d - 0.55) / 0.65, 0, 1) ** 1.6 * 150
        v = np.zeros((S, S, 4), np.uint8)
        v[..., 3] = a.astype(np.uint8)
        VIG = Image.fromarray(v)
    return VIG

# ---------------- glass ----------------
def glass(cv, rect, radius=42, frost=0.045, tint=None, t=None, shine=None, border=120):
    x0, y0, x1, y1 = [int(v) for v in rect]
    sh = Image.new("RGBA", cv.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([x0 + 4, y0 + 16, x1 + 4, y1 + 16], radius, fill=(0, 0, 0, 110))
    sh = sh.filter(ImageFilter.GaussianBlur(16))
    cv.paste(sh, (0, 0), sh)
    reg = cv.crop(rect).filter(ImageFilter.GaussianBlur(16))
    reg = ImageEnhance.Brightness(reg).enhance(1.12)
    if tint:
        reg = Image.blend(reg, Image.new("RGB", reg.size, tint), 0.10)
    reg = Image.blend(reg, Image.new("RGB", reg.size, (255, 255, 255)), frost)
    mask = Image.new("L", reg.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, x1 - x0 - 1, y1 - y0 - 1], radius, fill=255)
    cv.paste(reg, (x0, y0), mask)
    bd = Image.new("RGBA", cv.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(bd)
    d.rounded_rectangle(rect, radius, outline=(255, 255, 255, border), width=2)
    d.line([x0 + radius, y0 + 2, x1 - radius, y0 + 2], fill=(255, 255, 255, 160), width=2)
    cv.paste(bd, (0, 0), bd)
    if shine is not None:
        w, h = x1 - x0, y1 - y0
        bw = max(60, int(w * 0.34))
        prof = np.exp(-((np.linspace(-1, 1, bw)) ** 2) / 0.18) * 95
        band = np.zeros((h, bw, 4), np.uint8)
        band[..., :3] = 255
        band[..., 3] = np.tile(prof.astype(np.uint8), (h, 1))
        band = Image.fromarray(band).rotate(18, expand=True)
        bw2, bh2 = band.size
        px = int(x0 - bw2 + shine * (w + 2 * bw2))
        if -bw2 < px < x1:
            tmp = Image.new("RGBA", cv.size, (0, 0, 0, 0))
            tmp.paste(band, (px, y0 - (bh2 - h) // 2))
            card_mask_full = Image.new("L", cv.size, 0)
            card_mask_full.paste(mask, (x0, y0))
            from PIL import ImageChops
            combined = ImageChops.multiply(tmp.split()[3], card_mask_full)
            wht = Image.new("RGBA", cv.size, (255, 255, 255, 0))
            wht.putalpha(combined)
            cv.paste(wht, (0, 0), wht)

# ---------------- text / helpers ----------------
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
def text_img(txt, size, grad_key=None, ls=0.06, color=(255, 255, 255), shadow=True):
    key = (txt, size, grad_key, ls, color)
    if key in _tcache:
        return _tcache[key]
    f = font(size)
    tmp = Image.new("L", (10, 10)); td = ImageDraw.Draw(tmp)
    widths = [td.textlength(c, font=f) for c in txt]
    sp = size * ls
    W = int(sum(widths) + sp * max(0, len(txt) - 1)) + 60
    H = int(size * 1.6)
    mask = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(mask)
    x = 30.0
    for c, wd in zip(txt, widths):
        d.text((x, size * 0.22), c, font=f, fill=255)
        x += wd + sp
    bb = mask.getbbox()
    if bb:
        pad = 10
        bb = (max(0, bb[0] - pad), max(0, bb[1] - pad), min(W, bb[2] + pad), min(H, bb[3] + pad))
        mask = mask.crop(bb)
    W, H = mask.size
    if grad_key:
        im = gradient(W, H, grad_key)
    else:
        im = Image.new("RGB", (W, H), color)
    im.putalpha(mask)
    if shadow:
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sh.paste(Image.new("RGBA", (W, H), (0, 0, 0, 140)), (0, 6), mask)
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
    im2 = im.resize((nw, nh), Image.LANCZOS)
    if alpha < 255:
        a = im2.split()[3].point(lambda v: v * alpha // 255)
        im2.putalpha(a)
    cv.paste(im2, (int(center[0] - nw / 2), int(center[1] - nh / 2)), im2)

def icon(name, sz, color=(255, 255, 255)):
    key = (name, sz, color)
    im = Image.new("RGBA", (sz * 2, sz * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    s = sz * 2
    w = max(6, s // 11)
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
    im = im.resize((sz, sz), Image.LANCZOS)
    return im

# ---------------- scenes ----------------
def chip(cv, txt, center, size=44, tl=0.0, delay=0.0, pad=36, grad_key=None):
    if tl < delay:
        return
    p = ease_back((tl - delay) / 0.35)
    a = int(255 * ease_expo((tl - delay) / 0.25))
    ti = text_img(txt, size, grad_key=grad_key, ls=0.10, color=(255, 255, 255))
    w, h = ti.size
    rect = (center[0] - w / 2 - pad, center[1] - h / 2 - pad * 0.55,
            center[0] + w / 2 + pad, center[1] + h / 2 + pad * 0.55)
    stage = Image.new("RGB", cv.size, (0, 0, 0))
    glass(stage, rect, radius=int((rect[3] - rect[1]) / 2), frost=0.07)
    st = stage.crop([int(v) for v in rect])
    full = Image.new("RGBA", (int(rect[2] - rect[0]), int(rect[3] - rect[1])), (0, 0, 0, 0))
    full.paste(st, (0, 0))
    full.alpha_composite(ti, (int(w / 2 - ti.width / 2), int(h / 2 - ti.height / 2)))
    pop(cv, full, center, scale=0.6 + 0.4 * p, alpha=a)

def scene1(cv, tl):
    cx = S / 2
    for i, ch in enumerate("VALORA"):
        d = 0.12 + i * 0.06
        if tl < d: continue
        p = ease_back((tl - d) / 0.42)
        li = text_img(ch, 190, grad_key="hero", ls=0.0)
        pop(cv, li, (cx - 500 + i * 178 + 89, 470), scale=0.4 + 0.6 * p)
    if tl > 0.15:
        gl = Image.new("RGB", cv.size, (0, 0, 0))
        glass(gl, (140, 330, 940, 610), radius=60, frost=0.05, t=tl, shine=(tl - 0.15) / 1.1 if tl < 1.25 else None)
        gmask = Image.new("L", cv.size, 0)
        ImageDraw.Draw(gmask).rounded_rectangle([140, 330, 940, 610], 60, fill=90)
        cv.paste(gl, (0, 0), gmask)
    chip(cv, "SHOP  •  SAVE  •  REPEAT", (cx, 760), 40, tl, 0.95)

def scene2(cv, tl):
    h = text_img("CRAZY-CHEAP.", 110, grad_key="lime", ls=0.02)
    p = ease_back(tl / 0.4)
    pop(cv, h, (S / 2, 230), scale=0.5 + 0.5 * p)
    gl = Image.new("RGB", cv.size, (0, 0, 0))
    glass(gl, (170, 360, 910, 780), radius=56, frost=0.05, t=tl)
    gm = Image.new("L", cv.size, 0)
    ImageDraw.Draw(gm).rounded_rectangle([170, 360, 910, 780], 56, fill=110)
    cv.paste(gl, (0, 0), gm)
    if tl > 0.35:
        pp = ease_expo((tl - 0.35) / 0.3)
        old = text_img("WAS  ₦12,000", 62, color=(255, 255, 255))
        pop(cv, old, (S / 2, 470), scale=1, alpha=int(230 * pp))
        if tl > 0.7:
            ln = ImageDraw.Draw(cv)
            aa = int(255 * ease_expo((tl - 0.7) / 0.25))
            xw = 340 * ease_expo((tl - 0.7) / 0.3)
            ln.line([S / 2 - xw / 2, 470, S / 2 + xw / 2, 470], fill=(255, 80, 90, aa), width=8)
    if tl > 1.0:
        p2 = ease_back((tl - 1.0) / 0.45)
        now = text_img("NOW  ₦3,600", 130, grad_key="cyan", ls=0.02)
        pop(cv, now, (S / 2, 645), scale=0.5 + 0.5 * p2)
    chip(cv, "SAME PRODUCTS.  TINY PRICES.", (S / 2, 930), 40, tl, 1.5)

def scene3(cv, tl):
    chip(cv, "INVITE  FRIENDS", (S / 2, 165), 46, tl, 0.0, grad_key="cyan")
    p = ease_back(tl / 0.42)
    big = text_img("70% OFF", 210, grad_key="hero", ls=0.0)
    pop(cv, big, (S / 2, 430), scale=0.45 + 0.55 * p)
    if tl > 0.9:
        gl = Image.new("RGB", cv.size, (0, 0, 0))
        glass(gl, (250, 580, 830, 730), radius=48, frost=0.06, t=tl)
        gm = Image.new("L", cv.size, 0)
        ImageDraw.Draw(gm).rounded_rectangle([250, 580, 830, 730], 48, fill=110)
        cv.paste(gl, (0, 0), gm)
        sub = text_img("WITH  ₦1,000  ONLY", 72, grad_key="lime", ls=0.04)
        p2 = ease_back((tl - 0.9) / 0.4)
        pop(cv, sub, (S / 2, 655), scale=0.5 + 0.5 * p2)
    d1, d2 = 1.5, 1.9
    if tl > d1:
        pa = ease_back((tl - d1) / 0.4)
        pop(cv, icon("person", 110), (S / 2 - 190, 905), scale=0.5 + 0.5 * pa)
    if tl > d1 + 0.2:
        pa = ease_back((tl - d1 - 0.2) / 0.4)
        pop(cv, icon("plus", 90, color=ACCENT), (S / 2 - 60, 905), scale=0.5 + 0.5 * pa)
    if tl > d2:
        pa = ease_back((tl - d2) / 0.4)
        pop(cv, icon("person", 110), (S / 2 + 90, 905), scale=0.5 + 0.5 * pa)
    if tl > d2 + 0.2:
        pa = ease_back((tl - d2 - 0.2) / 0.4)
        pop(cv, icon("arrow", 90, color=ACCENT), (S / 2 + 230, 905), scale=0.5 + 0.5 * pa)

def scene4(cv, tl):
    h = text_img("THE MOVE", 100, grad_key="cyan", ls=0.04)
    pop(cv, h, (S / 2, 185), scale=0.5 + 0.5 * ease_back(tl / 0.4))
    rows = [("01", "REGISTER", None, 1.30),
            ("02", "FUND YOUR CARD", "card", 2.75),
            ("03", "PLACE YOUR ORDER", "box", 4.15)]
    y = 360
    for num, label, ic, dl in rows:
        if tl < dl: y += 190; continue
        p = ease_expo((tl - dl) / 0.35)
        pb = ease_back((tl - dl) / 0.4)
        gl = Image.new("RGB", cv.size, (0, 0, 0))
        rect = (150, y, 930, y + 150)
        off = int((1 - p) * 500)
        glass(gl, (rect[0] + off, rect[1], rect[2] + off, rect[3]), radius=44, frost=0.05, t=tl)
        gm = Image.new("L", cv.size, 0)
        ImageDraw.Draw(gm).rounded_rectangle([rect[0] + off, rect[1], rect[2] + off, rect[3]], 44, fill=110)
        cv.paste(gl, (0, 0), gm)
        numi = text_img(num, 64, grad_key="lime", ls=0.0)
        pop(cv, numi, (rect[0] + 85 + off, y + 75), scale=0.6 + 0.4 * pb)
        lab = text_img(label, 62, color=(255, 255, 255), ls=0.05)
        pop(cv, lab, (rect[0] + 470 + off, y + 75), scale=0.6 + 0.4 * pb)
        if ic:
            pop(cv, icon(ic, 80, color=ACCENT), (rect[2] - 90 + off, y + 75), scale=0.6 + 0.4 * pb)
        y += 190

def scene5(cv, tl):
    h = text_img("THEN RELAX.", 100, grad_key="cyan", ls=0.03)
    pop(cv, h, (S / 2, 205), scale=0.5 + 0.5 * ease_back(tl / 0.4))
    gl = Image.new("RGB", cv.size, (0, 0, 0))
    glass(gl, (180, 340, 900, 810), radius=56, frost=0.05, t=tl)
    gm = Image.new("L", cv.size, 0)
    ImageDraw.Draw(gm).rounded_rectangle([180, 340, 900, 810], 56, fill=110)
    cv.paste(gl, (0, 0), gm)
    if tl > 0.3:
        pop(cv, icon("box", 130, color=(255, 255, 255)), (S / 2, 480), scale=0.6 + 0.4 * ease_back((tl - 0.3) / 0.4))
    prog = ease_expo((tl - 0.6) / 1.6)
    d = ImageDraw.Draw(cv)
    d.rounded_rectangle([260, 600, 820, 640], 20, fill=(255, 255, 255, 40))
    if prog > 0.01:
        d.rounded_rectangle([260, 600, 260 + int(560 * prog), 640], 20, fill=(125, 249, 255, 255))
    at = text_img("AT YOUR DOOR IN", 54, color=(255, 255, 255), ls=0.08)
    pop(cv, at, (S / 2, 715), scale=1.0)
    if tl > 2.4:
        p = ease_back((tl - 2.4) / 0.45)
        big = text_img("30 DAYS", 120, grad_key="lime", ls=0.02)
        pop(cv, big, (S / 2, 690 + 155), scale=0.5 + 0.5 * p)

def scene6(cv, tl):
    pop(cv, text_img("VALORA", 170, grad_key="hero", ls=0.05), (S / 2, 400),
        scale=0.5 + 0.5 * ease_back(tl / 0.45))
    chip(cv, "SHOP SMART.  LIVE LOUD.", (S / 2, 620), 46, tl, 0.5)
    if tl > 1.1:
        btn_w, btn_h = 480, 140
        pulse = 1 + 0.02 * math.sin(tl * 6)
        gl = Image.new("RGB", (S, S), (0, 0, 0))
        rect = (S / 2 - btn_w / 2, 760, S / 2 + btn_w / 2, 760 + btn_h)
        cyc = ((tl - 1.1) % 1.6) / 1.6
        glass(gl, rect, radius=70, frost=0.08, t=tl, tint=(124, 58, 237), shine=cyc)
        gm = Image.new("L", (S, S), 0)
        ImageDraw.Draw(gm).rounded_rectangle([int(v) for v in rect], 70, fill=255)
        stage = gl.crop([int(v) for v in rect])
        bt = text_img("SHOP NOW  →", 66, grad_key="cyan", ls=0.04, shadow=False)
        st = Image.new("RGBA", stage.size, (0, 0, 0, 0))
        st.paste(stage, (0, 0))
        st.alpha_composite(bt, (int(stage.width / 2 - bt.width / 2), int(stage.height / 2 - bt.height / 2)))
        pop(cv, st, (S / 2, 760 + btn_h / 2), scale=pulse)

SCENES = [scene1, scene2, scene3, scene4, scene5, scene6]

def frame_at(t):
    bounds = [0.0] + [STARTS[i] - GAP / 2 for i in range(1, 6)] + [TOTAL + 1]
    idx = 0
    for i in range(6):
        if bounds[i] <= t < bounds[i + 1]:
            idx = i
            break
        idx = 5
    tl = t - bounds[idx]
    cv = bg_frame(t + idx * 7.3).convert("RGB")
    SCENES[idx](cv, tl)
    cv.paste(vignette(), (0, 0), vignette())
    if tl < 0.22:
        z = 1 + 0.05 * (1 - ease_expo(tl / 0.22))
        w = int(S / z)
        off = (S - w) // 2
        cv = cv.crop((off, off, off + w, off + w)).resize((S, S), Image.BILINEAR)
    if tl < 2.2 / FPS:
        fl = Image.new("RGB", (S, S), (255, 255, 255))
        a = int(200 * (1 - tl / (2.2 / FPS)))
        cv = Image.blend(cv, fl, a / 255 * 0.55)
    return cv

if __name__ == "__main__":
    if sys.argv[1] == "stills":
        for t in [0.8, 1.6, 5.6, 6.6, 11.5, 12.8, 17.5, 19.0, 23.0, 25.6, 28.5, 31.5]:
            frame_at(t).save(f"stills/still_{t:05.1f}.png")
        print("stills done")
    else:
        import imageio
        n_frames = int(TOTAL * FPS)
        wr = imageio.get_writer("valora_silent.mp4", fps=FPS, codec="libx264",
                                macro_block_size=1,
                                ffmpeg_params=["-pix_fmt", "yuv420p", "-crf", "18", "-preset", "medium"])
        for i in range(n_frames):
            wr.append_data(np.asarray(frame_at(i / FPS)))
            if i % 150 == 0:
                print(f"frame {i}/{n_frames}", flush=True)
        wr.close()
        print("video done")
