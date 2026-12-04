import math, subprocess, wave, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 2560, 1440
SS = 1                     # native supersampled canvas
OW, OH = 1920, 1080        # output size
CW, CH = W * SS, H * SS
FPS = 25
DUR = 48.0
N_FRAMES = int(DUR * FPS)
FF = subprocess.run(["python3", "-c", "import imageio_ffmpeg;print(imageio_ffmpeg.get_ffmpeg_exe())"],
                    capture_output=True, text=True).stdout.strip()

random.seed(7)

# ---------- audio envelope for lip sync ----------
w = wave.open("/workspace/narration_final_48s.wav")
assert w.getframerate() == 22050
audio = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
hop = 22050 // FPS
n_au = len(audio) // hop
env = np.array([np.sqrt(np.mean(audio[i*hop:(i+1)*hop] ** 2)) for i in range(n_au)])
env = np.pad(env, (0, N_FRAMES - len(env)))
p95 = np.percentile(env[env > 0], 95) if (env > 0).any() else 1.0
env = env / max(p95, 1e-6)
kernel = np.ones(3) / 3
env = np.convolve(env, kernel, mode="same")

def mouth_openness(fi):
    return float(np.clip((env[min(fi, len(env)-1)] - 0.02) * 3.0, 0.0, 1.0))

BLINKS = [3.1, 6.7, 10.2, 14.5, 19.8, 23.3, 27.1, 31.6, 35.2, 39.9, 44.3, 46.6]
def blink_amount(t):
    for b in BLINKS:
        if b - 0.07 < t < b + 0.07:
            return 1.0 - abs(t - b) / 0.07
    return 0.0

def scene_of(t):
    if t < 12: return 1
    if t < 24: return 2
    if t < 36: return 3
    return 4
TRANS = [(11.6, 12.4), (23.6, 24.4), (35.6, 36.4)]
def blend_alpha(t):
    for (a, b) in TRANS:
        if a <= t <= b:
            return (t - a) / (b - a)
    return 0.0

# ---------- palette ----------
SKIN   = (242, 196, 155); SKIN_D = (222, 168, 124)
HAIR   = (107, 66, 38);   HAIR_D = (85, 51, 28)
TEAL   = (42, 122, 124);  CREAM  = (245, 236, 214)
SHORT  = (58, 74, 98);    CHEEK  = (240, 150, 130)
PURP   = (155, 123, 212); PURP_D = (128, 96, 186)
GRASS  = (127, 168, 91);  ROAD   = (138, 143, 163)
WALL   = (245, 227, 200); WOOD   = (146, 100, 62)
SCREEN = (24, 92, 48);    CODE   = (120, 230, 140)

def rounded(d, box, r, fill, outline=None, width=1):
    d.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)

# ---------- character ----------
def draw_boy(d, cx, cy, t, talk, pose="sit", look=(0.0, 0.0), scale=1.0):
    """cx, cy = head center (canvas coords, already supersampled)."""
    s = scale
    openness = mouth_openness(int(t * FPS)) * talk
    bob = math.sin(t * 6.5) * 6 * SS * talk          # talking head bob
    breathe = math.sin(t * 1.8) * 3 * SS
    cy = cy + bob

    hr = 170 * SS * s                                 # head radius
    body_top = cy + int(hr * 0.82)
    # ---- legs / shorts ----
    if pose == "jump":
        by = cy + int(hr * 1.9) - int(abs(math.sin(t * 3.2)) * 80 * SS * s)
    else:
        by = cy + int(hr * 1.9)
    if pose in ("sit", "type"):
        # crossed legs
        d.ellipse([cx - 240*SS*s, by + 40*SS*s, cx + 240*SS*s, by + 150*SS*s], fill=SHORT)
        d.ellipse([cx - 150*SS*s, by + 110*SS*s, cx + 150*SS*s, by + 200*SS*s], fill=(74, 92, 120))
    else:
        d.rounded_rectangle([cx-90*SS*s, by, cx+90*SS*s, by+180*SS*s], 40*SS*s, fill=SHORT)
        d.ellipse([cx-120*SS*s, by+150*SS*s, cx-10*SS*s, by+260*SS*s], fill=(74, 92, 120))
        d.ellipse([cx+10*SS*s, by+150*SS*s, cx+120*SS*s, by+260*SS*s], fill=(74, 92, 120))

    # ---- torso with striped tee ----
    tw = 260 * SS * s
    torso = [cx - tw, body_top + breathe, cx + tw, by + 60*SS*s]
    d.rounded_rectangle(torso, 80*SS*s, fill=CREAM)
    d.rounded_rectangle(torso, 80*SS*s, outline=(200, 188, 160), width=3)
    clip = d
    stripe_h = 34 * SS * s
    y0 = torso[1] + 40*SS*s
    for i in range(6):
        y = y0 + i * stripe_h * 2
        if y + stripe_h < torso[3]:
            clip.rectangle([torso[0]+8, y, torso[2]-8, y + stripe_h], fill=TEAL)

    # ---- neck ----
    d.rounded_rectangle([cx-46*SS*s, cy+int(hr*0.55), cx+46*SS*s, body_top+30*SS*s], 20*SS*s, fill=SKIN_D)
    # ---- arms ----
    if pose == "sit":
        for side in (-1, 1):
            ex = cx + side * 280*SS*s; ey = body_top + 330*SS*s
            d.line([cx + side*190*SS*s, body_top+110*SS*s, ex, ey], fill=SKIN, width=int(44*SS*s))
            d.ellipse([ex-28*SS*s, ey-28*SS*s, ex+28*SS*s, ey+28*SS*s], fill=SKIN)
    elif pose == "type":
        for side in (-1, 1):
            ph = math.sin(t * 9 + (0 if side < 0 else 1.6))
            ex = cx + side * (330*SS*s + 20*SS*s * ph)
            ey = body_top + (300 + 25 * ph) * SS * s
            d.line([cx + side*200*SS*s, body_top+120*SS*s, ex, ey], fill=SKIN, width=int(46*SS*s))
            d.ellipse([ex-30*SS*s, ey-30*SS*s, ex+30*SS*s, ey+30*SS*s], fill=SKIN)
    elif pose == "read":
        for side in (-1, 1):
            ex = cx + side * 300*SS*s; ey = body_top + 330*SS*s
            d.line([cx + side*200*SS*s, body_top+120*SS*s, ex, ey], fill=SKIN, width=int(46*SS*s))
            d.ellipse([ex-28*SS*s, ey-28*SS*s, ex+28*SS*s, ey+28*SS*s], fill=SKIN)
    elif pose == "jump":
        ang = -0.7 + 0.25 * math.sin(t * 3.2)
        for side in (-1, 1):
            ex = cx + side * (400*SS*s); ey = body_top - int(200*SS*s) + int(side * ang * 100 * SS * s)
            d.line([cx + side*200*SS*s, body_top+100*SS*s, ex, ey], fill=SKIN, width=int(48*SS*s))
            d.ellipse([ex-32*SS*s, ey-32*SS*s, ex+32*SS*s, ey+32*SS*s], fill=SKIN)

    # ---- head ----
    hx, hy = cx, cy
    d.ellipse([hx-hr, hy-hr, hx+hr, hy+hr], fill=SKIN)
    # ears
    d.ellipse([hx-hr-28*SS*s, hy-20*SS*s, hx-hr+30*SS*s, hy+60*SS*s], fill=SKIN)
    d.ellipse([hx+hr-30*SS*s, hy-20*SS*s, hx+hr+28*SS*s, hy+60*SS*s], fill=SKIN)
    # messy hair: overlapping blobs
    hair_blobs = [(-0.75, -0.75, 0.62), (-0.3, -1.0, 0.58), (0.2, -1.02, 0.6),
                  (0.68, -0.8, 0.55), (-0.95, -0.35, 0.4), (0.95, -0.4, 0.42),
                  (0.0, -1.12, 0.5), (-0.55, -0.95, 0.45), (0.5, -0.95, 0.46)]
    for fx, fy, fr in hair_blobs:
        r2 = fr * hr
        d.ellipse([hx+fx*hr-r2, hy+fy*hr-r2, hx+fx*hr+r2, hy+fy*hr+r2], fill=HAIR)
    # fringe/hair cap over forehead
    d.ellipse([hx-hr*1.02, hy-hr*1.05, hx+hr*1.02, hy-hr*0.10], fill=HAIR)
    for fx in (-0.55, -0.2, 0.15, 0.5):
        r2 = 34 * SS * s
        d.ellipse([hx+fx*hr-r2, hy-hr*0.18-r2, hx+fx*hr+r2, hy-hr*0.18+r2], fill=HAIR)

    # ---- eyes ----
    bl = blink_amount(t)
    eo = 52 * SS * s        # eye half-width
    eh = 62 * SS * s        # eye half-height
    for side in (-1, 1):
        ecx = hx + side * 72*SS*s + int(look[0] * 18 * SS * s)
        ecy = hy - 15*SS*s + int(look[1] * 14 * SS * s)
        eh_now = max(int(eh * (1.0 - bl * 0.92)), int(3 * SS * s))
        d.ellipse([ecx-eo, ecy-eh_now, ecx+eo, ecy+eh_now], fill=(255, 255, 255))
        if bl < 0.6:
            pr = 26 * SS * s
            px = ecx + int(look[0] * 16 * SS * s)
            py = ecy + int(look[1] * 12 * SS * s)
            d.ellipse([px-pr, py-pr, px+pr, py+pr], fill=(52, 38, 28))
            d.ellipse([px-9*SS*s-6*SS*s, py-9*SS*s-8*SS*s, px+6*SS*s, py+2*SS*s], fill=(255,255,255))
    # eyebrows
    for side in (-1, 1):
        bx = hx + side * 75*SS*s
        byy = hy - 95*SS*s - int(talk * 6 * SS * s * abs(math.sin(t*6.5+1)))
        d.rounded_rectangle([bx-52*SS*s, byy-10*SS*s, bx+52*SS*s, byy+10*SS*s], 10*SS*s, fill=HAIR_D)
    # cheeks
    for side in (-1, 1):
        chx = hx + side * 125*SS*s
        chy = hy + 62*SS*s
        d.ellipse([chx-40*SS*s, chy-24*SS*s, chx+40*SS*s, chy+24*SS*s], fill=CHEEK)
    # nose
    d.ellipse([hx-16*SS*s, hy+8*SS*s, hx+16*SS*s, hy+44*SS*s], fill=SKIN_D)

    # ---- MOUTH (lip sync) ----
    mw = (70 + 30 * openness) * SS * s
    mh = max((8 + 62 * openness) * SS * s, 8 * SS * s)
    my = hy + 105*SS*s
    box = [hx-mw, my-mh, hx+mw, my+mh]
    if openness < 0.12:
        d.arc(box, 15, 165, fill=(120, 60, 50), width=int(8*SS*s))
    else:
        d.ellipse(box, fill=(94, 40, 40))
        d.ellipse([hx-mw*0.82, my-mh*0.30, hx+mw*0.82, my+mh*0.95], fill=(214, 110, 110))
        d.ellipse([hx-mw*0.8, my-mh, hx+mw*0.8, my-mh*0.55], fill=(255, 255, 255))

# ---------- scene 1: street ----------
def draw_scene1(d, t):
    # sky
    for y in range(0, CH):
        k = y / CH
        d.line([(0, y), (CW, y)], fill=(int(255-30*k), int(223-40*k), int(163-60*k)))
    d.ellipse([CW-420*SS, 120*SS, CW-220*SS, 320*SS], fill=(255, 214, 120))
    for i in range(12):
        a = t * 0.3 + i * math.pi / 6
        x1 = CW - 320*SS + math.cos(a) * 230*SS; y1 = 220*SS + math.sin(a) * 230*SS
        x2 = CW - 320*SS + math.cos(a) * 290*SS; y2 = 220*SS + math.sin(a) * 290*SS
        d.line([x1, y1, x2, y2], fill=(255, 200, 100), width=8*SS)
    # distant hills
    d.ellipse([-300*SS, 700*SS, 900*SS, 1250*SS], fill=(170, 195, 130))
    d.ellipse([600*SS, 660*SS, 2000*SS, 1300*SS], fill=(160, 188, 122))
    # houses
    for hx, hw, hh, col in [(-100, 560, 420, (208, 152, 110)), (1250, 640, 460, (198, 140, 100)),
                            (2450, 560, 400, (214, 160, 118))]:
        d.rectangle([hx*SS, (1150-hh)*SS, (hx+hw)*SS, 1150*SS], fill=col)
        d.polygon([(hx-40)*SS, (1150-hh)*SS, (hx+hw/2)*SS, (1150-hh-150)*SS, (hx+hw+40)*SS, (1150-hh)*SS],
                  fill=(150, 78, 62))
        d.rectangle([(hx+70)*SS, (1150-hh+120)*SS, (hx+160)*SS, (1150-hh+240)*SS], fill=(120, 170, 200))
        d.rectangle([(hx+hw-170)*SS, (1150-hh+120)*SS, (hx+hw-70)*SS, (1150-hh+240)*SS], fill=(120, 170, 200))
    # road
    d.rectangle([0, 1150*SS, CW, 1250*SS], fill=ROAD)
    for x in range(0, CW, 260*SS):
        xa = x + ((t*120*SS) % (260*SS))
        d.rectangle([xa, 1190*SS, xa + 130*SS, 1210*SS], fill=(235, 230, 210))
    d.rectangle([0, 1250*SS, CW, CH], fill=GRASS)
    # jacaranda trees (swaying)
    for tx, ts in [(420, 1.15), (980, 0.95), (1900, 1.25), (2380, 0.9)]:
        sw = math.sin(t * 1.4 + tx) * 6 * SS
        d.rounded_rectangle([(tx-22)*SS, (1150-320*ts)*SS, (tx+22)*SS, 1160*SS], 20*SS, fill=(96, 66, 44))
        for bx, by, br in [(-90, -430, 130), (0, -520, 150), (95, -425, 125), (-45, -360, 110), (55, -350, 112)]:
            bx2 = bx + sw
            r = br * ts * SS
            d.ellipse([(tx+bx2)*SS-r, (1150+by*ts)*SS-r, (tx+bx2)*SS+r, (1150+by*ts)*SS+r], fill=PURP)
            r2 = r * 0.55
            d.ellipse([(tx+bx2-20)*SS-r2*0.6, (1150+by*ts-20)*SS-r2*0.6,
                       (tx+bx2-20)*SS+r2*0.6, (1150+by*ts-20)*SS+r2*0.6], fill=(176, 148, 226))
    # vintage car driving by (spinning wheels)
    car_t = (t - 1.2) / 9.0
    if 0.0 <= car_t <= 1.35:
        cx2 = int(-400 + (CW + 900) * car_t)
        cy2 = 1120 * SS + int(abs(math.sin(t * 7)) * 3 * SS)
        bod = [(cx2-380, cy2-60), (cx2-380, cy2-170), (cx2-260, cy2-170), (cx2-180, cy2-280),
               (cx2+120, cy2-280), (cx2+220, cy2-170), (cx2+390, cy2-165), (cx2+390, cy2-60)]
        d.polygon([(x*SS, y*SS) for x, y in bod], fill=(178, 62, 58))
        d.polygon([((cx2-150)*SS, (cy2-180)*SS), ((cx2-100)*SS, (cy2-255)*SS),
                   ((cx2+95)*SS, (cy2-255)*SS), ((cx2+120)*SS, (cy2-180)*SS)], fill=(190, 210, 225))
        for wx in (cx2-220, cx2+220):
            wy = cy2 - 40
            d.ellipse([(wx-80)*SS, (wy-80)*SS, (wx+80)*SS, (wy+80)*SS], fill=(40, 40, 44))
            d.ellipse([(wx-45)*SS, (wy-45)*SS, (wx+45)*SS, (wy+45)*SS], fill=(190, 190, 195))
            a = t * 9
            for k in range(4):
                aa = a + k * math.pi / 4
                d.line([(wx - math.cos(aa)*38)*SS, (wy - math.sin(aa)*38)*SS,
                        (wx + math.cos(aa)*38)*SS, (wy + math.sin(aa)*38)*SS], fill=(110, 110, 118), width=6*SS)

# ---------- scene 2: reading room ----------
def draw_scene2(d, t):
    d.rectangle([0, 0, CW, CH], fill=WALL)
    d.rectangle([0, 1150*SS, CW, CH], fill=(176, 132, 88))
    for x in range(0, CW, 240*SS):
        d.line([x, 1150*SS, x - 200*SS, CH], fill=(150, 108, 68), width=6*SS)
    # window with blinds + sunbeams
    wx0, wy0, wx1, wy1 = 1450*SS, 150*SS, 2350*SS, 800*SS
    d.rectangle([wx0-40*SS, wy0-40*SS, wx1+40*SS, wy1+40*SS], fill=(196, 150, 104))
    d.rectangle([wx0, wy0, wx1, wy1], fill=(255, 236, 190))
    for i in range(7):
        yy = wy0 + 20*SS + i * 95*SS
        d.rectangle([wx0, yy, wx1, yy + 38*SS], fill=(226, 200, 160))
    beam = None
    ov = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    for i in range(3):
        x = wx0 - 200*SS + i * 380*SS
        od.polygon([(wx0+60*SS+i*330*SS, wy0+40*SS), (wx1-60*SS+i*0, wy0+40*SS),
                    (wx1-500*SS-i*100*SS, 1150*SS), (wx0-700*SS-i*100*SS, 1150*SS)],
                   fill=(255, 236, 170, 46))
    d._image.paste(Image.alpha_composite(d._image.crop((0, 0, CW, CH)).convert("RGBA"), ov).convert("RGB"), (0, 0))
    # dust particles in beams
    for i in range(26):
        px = (180 + i * 97) * SS % CW
        py = int((260 + i * 53 + math.sin(t * 0.7 + i) * 40 + t * 12 * (0.4 + (i % 3) * 0.3)) * SS) % (1120*SS)
        r = (3 + (i % 3)) * SS
        d.ellipse([px-r, py-r, px+r, py+r], fill=(255, 244, 214))
    # book stacks
    random.seed(11)
    for bx, n in [(150, 9), (2150, 10), (420, 5), (1900, 6)]:
        y = 1150 * SS
        for j in range(n):
            bw = (200 + random.randint(-40, 60)) * SS
            bh = 42 * SS
            col = [(196, 90, 74), (90, 130, 170), (214, 168, 84), (110, 160, 110), (150, 100, 160)][j % 5]
            d.rounded_rectangle([bx*SS, y-bh, bx*SS+bw, y], 8*SS, fill=col)
            d.rectangle([bx*SS+14*SS, y-bh+10*SS, bx*SS+bw-14*SS, y-bh+16*SS], fill=(255, 255, 255, 60))
            y -= bh + 4*SS
    # desk lamp glow (background)
    d.ellipse([2350*SS, 560*SS, 2550*SS, 760*SS], fill=(255, 214, 140))

def draw_open_book(d, cx, cy, t, scale=1.0):
    s = scale * SS
    w2, h2 = 300 * s, 190 * s
    # cover
    d.polygon([(cx-w2*1.1, cy+h2*0.35), (cx, cy+h2*0.62), (cx+w2*1.1, cy+h2*0.35),
               (cx+w2*1.1, cy+h2*0.15), (cx, cy+h2*0.42), (cx-w2*1.1, cy+h2*0.15)], fill=(120, 60, 50))
    # pages
    d.polygon([(cx-w2, cy+h2*0.18), (cx, cy+h2*0.45), (cx, cy+h2*0.62), (cx-w2, cy+h2*0.35)], fill=(250, 246, 232))
    d.polygon([(cx+w2, cy+h2*0.18), (cx, cy+h2*0.45), (cx, cy+h2*0.62), (cx+w2, cy+h2*0.35)], fill=(244, 238, 220))
    # text lines
    for i in range(4):
        yy = cy + h2 * (0.28 + i * 0.09)
        d.line([(cx-w2*0.85, yy), (cx-w2*0.15, yy + h2*0.08)], fill=(160, 150, 130), width=int(6*s))
        d.line([(cx+w2*0.15, yy + h2*0.08), (cx+w2*0.85, yy)], fill=(160, 150, 130), width=int(6*s))
    # page turning
    pt = (t - 7.4) / 1.0
    if 0.0 <= pt <= 1.0:
        k = 0.5 - 0.5 * math.cos(pt * math.pi)
        tipx = cx - w2 * (1.0 - 2.0 * k)
        d.polygon([(cx, cy+h2*0.45), (cx - w2*0.9, cy+h2*0.2), (tipx, cy - h2*0.55*k),
                   (cx - w2*0.2, cy+h2*0.1)], fill=(255, 252, 240), outline=(200, 190, 170))

# ---------- scene 3: computer ----------
def draw_desk_computer(d, t, scene4=False):
    # desk
    d.rectangle([0, 980*SS, CW, 1050*SS], fill=(170, 120, 74))
    d.rectangle([0, 1050*SS, CW, CH], fill=(146, 100, 62))
    # bookshelf
    d.rectangle([80*SS, 240*SS, 620*SS, 900*SS], fill=(120, 80, 50))
    for row in range(3):
        yy = (320 + row * 210) * SS
        d.rectangle([100*SS, yy, 600*SS, yy + 24*SS], fill=(90, 58, 36))
        random.seed(row * 3 + 5)
        for j in range(9):
            bx = (115 + j * 52) * SS
            bh = (130 + random.randint(-20, 30)) * SS
            col = [(196, 90, 74), (90, 130, 170), (214, 168, 84), (110, 160, 110)][(j + row) % 4]
            d.rectangle([bx, yy - bh, bx + 40*SS, yy], fill=col)
    # lamp
    d.line([(850)*SS, 980*SS, (850)*SS, 640*SS], fill=(90, 90, 96), width=14*SS)
    d.pieslice([740*SS, 560*SS, 960*SS, 720*SS], 200, 340, fill=(120, 120, 128))
    ov = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.polygon([(850*SS, 660*SS), (1250*SS, 980*SS), (450*SS, 980*SS)], fill=(255, 220, 150, 40))
    d._image.paste(Image.alpha_composite(d._image.crop((0, 0, CW, CH)).convert("RGBA"), ov).convert("RGB"), (0, 0))
    # monitor
    mx0, my0, mx1, my1 = 1150*SS, 260*SS, 2050*SS, 830*SS
    d.rounded_rectangle([mx0-50*SS, my0-50*SS, mx1+50*SS, my1+50*SS], 30*SS, fill=(216, 202, 170))
    d.rectangle([mx0, my0, mx1, my1], fill=SCREEN if not scene4 else (10, 40, 22))
    if not scene4:
        rows = int(min((t - 0.5) * 3.0, 12))
        for i in range(rows):
            yy = my0 + 40*SS + i * 58*SS
            random.seed(40 + i)
            x = mx0 + 40*SS
            for seg in range(random.randint(2, 4)):
                segw = random.randint(60, 200) * SS
                d.rectangle([x, yy, x + segw, yy + 26*SS], fill=CODE)
                x += segw + 30*SS
        if (t * 2) % 2 < 1:
            yy = my0 + 40*SS + rows * 58*SS
            if yy < my1 - 40*SS:
                d.rectangle([mx0+40*SS, yy, mx0+70*SS, yy+30*SS], fill=(230, 255, 230))
    else:
        # pixel-art space game
        random.seed(3)
        for i in range(30):
            sx = mx0 + (random.randint(0, 880)) * SS
            sy = my0 + (random.randint(0, 500)) * SS
            tw2 = 2 + (i % 3)
            d.rectangle([sx, sy, sx + 6*SS*tw2//2, sy + 6*SS*tw2//2], fill=(200, 255, 200))
        gx = mx0 + 120*SS + int((math.sin(t * 2.2) * 0.5 + 0.5) * (780*SS - 120*SS))
        gy = my0 + 90*SS + int((math.cos(t * 1.3) * 0.5 + 0.5) * 120*SS)
        d.polygon([(gx, gy-40*SS), (gx+44*SS, gy+34*SS), (gx, gy+14*SS), (gx-44*SS, gy+34*SS)], fill=(120, 255, 140))
        d.rectangle([gx-10*SS, gy-60*SS+int(((t*8) % 3))*6*SS, gx+10*SS, gy-34*SS], fill=(255, 220, 120))
        for i in range(4):
            ex = mx0 + 80*SS + i * 200*SS + math.sin(t*3+i)*30*SS
            ey = my0 + 300*SS + ((t*40 + i*80) % 160)*SS
            d.rectangle([ex-20*SS, ey, ex+20*SS, ey+26*SS], fill=(160, 230, 170))
    # monitor stand
    d.rectangle([1500*SS, 830*SS, 1700*SS, 910*SS], fill=(200, 186, 154))
    # keyboard (in front of the boy, left of centre)
    d.rounded_rectangle([350*SS, 940*SS, 1180*SS, 1010*SS], 16*SS, fill=(226, 212, 180))
    for r in range(2):
        for k in range(14):
            d.rectangle([370*SS + k*56*SS + r*14*SS, 950*SS + r*26*SS,
                         396*SS + k*56*SS + r*14*SS, 966*SS + r*26*SS], fill=(180, 168, 140))

# ---------- scene 4 extras ----------
def draw_bills_and_sparkles(d, t):
    for i in range(7):
        ph = i * 1.31
        bx = (200 + i * 340 + math.sin(t * 1.4 + ph) * 60) * SS
        by = ((t * 55 + ph * 210) % 1500) * SS - 100*SS
        ang = math.cos(t * 2.0 + ph)
        bw, bh = 110 * SS * max(abs(ang), 0.25), 60 * SS
        col = (150, 210, 130) if ang > 0 else (120, 178, 105)
        d.rounded_rectangle([bx-bw, by-bh, bx+bw, by+bh], 12*SS, fill=col, outline=(90, 140, 80), width=4*SS)
        d.ellipse([bx-bw*0.35, by-bh*0.5, bx+bw*0.35, by+bh*0.5], outline=(90, 140, 80), width=3*SS)
    for i in range(10):
        ph = i * 0.77
        sx = (120 + i * 251 + math.sin(t + ph) * 40) * SS
        sy = (150 + (i * 331 + t * 30) % 1200) * SS
        r = (10 + 8 * (0.5 + 0.5 * math.sin(t * 5 + ph))) * SS
        col = (255, 240, 170)
        d.polygon([(sx, sy-r), (sx+r*0.3, sy-r*0.3), (sx+r, sy), (sx+r*0.3, sy+r*0.3),
                   (sx, sy+r), (sx-r*0.3, sy+r*0.3), (sx-r, sy), (sx-r*0.3, sy-r*0.3)], fill=col)

def draw_parents(d, t):
    dx0, dx1, dy0, dy1 = 2180*SS, 2620*SS, 260*SS, 1160*SS
    d.rectangle([dx0-30*SS, dy0-30*SS, dx1+30*SS, dy1+30*SS], fill=(150, 108, 68))
    d.rectangle([dx0, dy0, dx1, dy1], fill=(255, 234, 200))
    for i, (px, col, hair) in enumerate([(dx0+140*SS, (168, 96, 88), (80, 60, 45)),
                                          (dx0+320*SS, (96, 118, 150), (50, 42, 38))]):
        hr2 = 62*SS
        py = dy0 + 200*SS + math.sin(t * 2 + i) * 6*SS
        d.rounded_rectangle([px-80*SS, py+hr2, px+80*SS, py+hr2+330*SS], 40*SS, fill=col)
        d.ellipse([px-hr2, py-hr2, px+hr2, py+hr2], fill=SKIN)
        d.ellipse([px-hr2-8*SS, py-hr2-20*SS, px+hr2+8*SS, py+10*SS], fill=hair)
        d.ellipse([px-18*SS, py-6*SS, px+18*SS, py+8*SS], fill=(120, 60, 50))
        # waving arm
        a = math.sin(t * 4.5 + i * 2) * 0.5
        ax = px + (80 if i == 0 else -80)*SS
        d.line([ax, py+hr2+60*SS, ax + math.cos(-1.2 + a*(1 if i==0 else -1))*150*SS,
                py + hr2 + 60*SS + math.sin(-1.2 + a)*150*SS], fill=col, width=int(40*SS))
        d.ellipse([ax-24*SS, py+hr2+20*SS, ax+24*SS, py+hr2+68*SS], fill=SKIN)

# ---------- frame ----------
def render_frame(fi):
    t = fi / FPS
    sc = scene_of(t)
    alpha = blend_alpha(t)
    def paint(scn):
        img = Image.new("RGB", (CW, CH))
        d = ImageDraw.Draw(img)
        if scn == 1:
            draw_scene1(d, t)
            sh = ImageDraw.Draw(d._image)
            sh.ellipse([700*SS-260*SS, 1120*SS, 700*SS+260*SS, 1180*SS], fill=(96, 130, 70))
            draw_boy(d, 700*SS, 690*SS, t, talk=True, pose="sit", look=(0.3, 0.1), scale=0.7)
        elif scn == 2:
            draw_scene2(d, t)
            draw_boy(d, 900*SS, 620*SS, t, talk=True, pose="read", look=(0.0, 0.45), scale=0.8)
            draw_open_book(d, 900*SS, 1180*SS, t, scale=1.25)
        elif scn == 3:
            draw_desk_computer(d, t)
            draw_boy(d, 760*SS, 610*SS, t, talk=True, pose="type", look=(0.5, 0.25), scale=0.8)
            d2 = d
            d2.rectangle([0, 1050*SS, CW, CH], fill=(146, 100, 62))
            d2.rounded_rectangle([350*SS, 940*SS, 1180*SS, 1010*SS], 16*SS, fill=(226, 212, 180))
            for r in range(2):
                for k in range(14):
                    d2.rectangle([370*SS + k*56*SS + r*14*SS, 950*SS + r*26*SS,
                                  396*SS + k*56*SS + r*14*SS, 966*SS + r*26*SS], fill=(180, 168, 140))
        else:
            draw_desk_computer(d, t, scene4=True)
            draw_parents(d, t)
            draw_bills_and_sparkles(d, t)
            draw_boy(d, 760*SS, 640*SS, t, talk=True, pose="jump", look=(0.4, -0.2), scale=0.82)
            d2 = d
            d2.rectangle([0, 1050*SS, CW, CH], fill=(146, 100, 62))
            d2.rounded_rectangle([350*SS, 940*SS, 1180*SS, 1010*SS], 16*SS, fill=(226, 212, 180))
            for r in range(2):
                for k in range(14):
                    d2.rectangle([370*SS + k*56*SS + r*14*SS, 950*SS + r*26*SS,
                                  396*SS + k*56*SS + r*14*SS, 966*SS + r*26*SS], fill=(180, 168, 140))
        return img
    if alpha > 0:
        a = paint(sc)
        b = paint(sc + 1 if sc < 4 else sc)
        img = Image.blend(a, b, alpha) if sc < 4 else a
    else:
        img = paint(sc)
    return img.resize((OW, OH), Image.LANCZOS)

# ---------- encode ----------
cmd = [FF, "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{OW}x{OH}", "-r", str(FPS), "-i", "-",
       "-i", "/workspace/narration_final_48s.wav",
       "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
       "-c:a", "aac", "-b:a", "160k", "-t", str(DUR), "-movflags", "+faststart",
       "/workspace/elon_cartoon_animated.mp4"]
proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
import time as _tm
t0 = _tm.time()
for fi in range(N_FRAMES):
    proc.stdin.write(render_frame(fi).tobytes())
    if fi % 100 == 0:
        print(f"frame {fi}/{N_FRAMES} elapsed {_tm.time()-t0:.0f}s", flush=True)
proc.stdin.close()
proc.wait()
print("done rc=", proc.returncode, "elapsed", _tm.time()-t0)
