"""Reel publicitario Allegro Fiestas Infantiles - motor de animación 1080x1920 @30fps.
Uso:  python3 render.py video  out.mp4        (render completo, sin audio)
      python3 render.py frames 0.0 2.5 ...    (PNG de control)
      python3 render.py cues   cues.json      (exporta efectos de sonido sincronizados)
"""
import sys, os, json, math, subprocess
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

# ======================= CONFIGURACIÓN DE MARCA =======================
BRAND = {
    "name": "Allegro",
    "tagline": "FIESTAS INFANTILES",
    "handle": "@allegro_fiestas_infantiles",
    "whatsapp": "Tu número aquí",     # <- poner el WhatsApp real
}
W, H, FPS, DUR = 1080, 1920, 30, 24.0
NF = int(FPS * DUR)

FD = os.environ.get("REEL_FONTS", "/tmp/claude-0/s/962267432072/scratchpad/fonts/")
LILITA = FD + "LilitaOne-Regular.ttf"
PBLACK = FD + "Poppins-Black.ttf"
PXB = FD + "Poppins-ExtraBold.ttf"
PSB = FD + "Poppins-SemiBold.ttf"
EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"

PINK = (255, 61, 139)
YELLOW = (255, 210, 63)
TURQ = (24, 196, 196)
PURPLE = (108, 52, 160)
DPURPLE = (52, 22, 86)
ORANGE = (255, 138, 61)
INK = (40, 16, 60)
WHITE = (255, 255, 255)
RED = (235, 45, 60)
GRAYBLUE = (58, 72, 104)
WA = (37, 211, 102)
WA_DARK = (7, 94, 84)
CHATBG = (236, 229, 221)
OUTBUB = (220, 248, 198)
CONF = [PINK, YELLOW, TURQ, ORANGE, (140, 90, 230), WHITE, (90, 220, 120)]

# ======================= utilidades =======================
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x

def prog(t, t0, d):
    return clamp((t - t0) / d)

def e_out(x):
    return 1 - (1 - x) ** 3

def e_in(x):
    return x ** 3

def e_inout(x):
    return 0.5 - 0.5 * math.cos(math.pi * x)

def e_back(x, s=1.9):
    if x <= 0: return 0.0
    if x >= 1: return 1.0
    c3 = s + 1
    return 1 + c3 * (x - 1) ** 3 + s * (x - 1) ** 2

def e_elastic(x):
    if x <= 0: return 0.0
    if x >= 1: return 1.0
    return 2 ** (-10 * x) * math.sin((x * 10 - 0.75) * (2 * math.pi) / 3) + 1

def lerp(a, b, x):
    return a + (b - a) * x

def beat_pulse(t, start=2.0, k=9.0):
    if t < start: return 0.0
    return math.exp(-((t - start) % 0.5) * k)

@lru_cache(maxsize=64)
def font(path, size):
    return ImageFont.truetype(path, size)

def is_emoji(ch):
    o = ord(ch)
    return o >= 0x1F000 or o in (0x2728, 0x2B50, 0x23F0, 0x274C, 0x2705, 0x2764, 0x261D)

@lru_cache(maxsize=256)
def emoji(ch, px):
    f = font(EMOJI, 109)
    im = Image.new("RGBA", (180, 180), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((90, 90), ch, font=f, embedded_color=True, anchor="mm")
    im = im.crop(im.getbbox())
    s = px / max(im.size)
    im = im.resize((max(1, round(im.size[0] * s)), max(1, round(im.size[1] * s))), Image.LANCZOS)
    return im.filter(ImageFilter.UnsharpMask(1.2, 60, 2)) if s > 1.5 else im

@lru_cache(maxsize=1024)
def txt(text, path=LILITA, size=100, fill=WHITE, stroke=0, sfill=INK, shadow=0, shfill=INK, track=0):
    f = font(path, size)
    pad = stroke + shadow + int(size * 0.25) + 4
    if track:
        widths = [f.getlength(c) + track for c in text]
        tw = sum(widths) - track
    else:
        tw = f.getlength(text)
    asc, desc = f.getmetrics()
    im = Image.new("RGBA", (int(tw + 2 * pad), int(asc + desc + 2 * pad)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    def put(x, y, col, scol):
        if track:
            cx = x
            for c, wdt in zip(text, widths):
                d.text((cx, y), c, font=f, fill=col, stroke_width=stroke, stroke_fill=scol)
                cx += wdt
        else:
            d.text((x, y), text, font=f, fill=col, stroke_width=stroke, stroke_fill=scol)

    if shadow:
        put(pad, pad + shadow, shfill, shfill)
    put(pad, pad, fill, sfill)
    return im.crop(im.getbbox())

def ss_sprite(w, h, fn, ss=3):
    """Dibuja con supermuestreo (antialias) y reduce."""
    im = Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0))
    fn(ImageDraw.Draw(im), ss, im)
    return im.resize((w, h), Image.LANCZOS)

def with_alpha(im, a):
    if a >= 0.999: return im
    im = im.copy()
    al = im.getchannel("A").point(lambda v: int(v * a))
    im.putalpha(al)
    return im

def place(canvas, im, cx, cy, scale=1.0, rot=0.0, alpha=1.0, anchor="c"):
    if im is None or scale <= 0.01 or alpha <= 0.01: return
    if abs(scale - 1) > 0.002:
        im = im.resize((max(1, int(im.size[0] * scale)), max(1, int(im.size[1] * scale))), Image.BICUBIC)
    if abs(rot) > 0.05:
        im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
    im = with_alpha(im, alpha)
    w, h = im.size
    if anchor == "c":
        x, y = int(round(cx - w / 2)), int(round(cy - h / 2))
    elif anchor == "l":
        x, y = int(round(cx)), int(round(cy - h / 2))
    else:
        x, y = int(round(cx - w)), int(round(cy - h / 2))
    x0, y0 = max(x, 0), max(y, 0)
    x1, y1 = min(x + w, canvas.size[0]), min(y + h, canvas.size[1])
    if x1 <= x0 or y1 <= y0: return
    src = im.crop((x0 - x, y0 - y, x1 - x, y1 - y))
    canvas.alpha_composite(src, (x0, y0))

def rich(text, path, size, fill, max_w=10000, line_gap=1.18, emoji_scale=1.12, align="l"):
    """Texto con emojis mezclados y salto de línea automático."""
    f = font(path, size)
    space = f.getlength(" ")
    toks = text.split(" ")
    def tw(tok):
        return sum(size * emoji_scale if is_emoji(c) else f.getlength(c) for c in tok if ord(c) != 0xFE0F)
    lines, cur, cw = [], [], 0
    for tk in toks:
        w = tw(tk)
        if cur and cw + space + w > max_w:
            lines.append((cur, cw)); cur, cw = [tk], w
        else:
            cw = cw + space + w if cur else w; cur.append(tk)
    if cur: lines.append((cur, cw))
    lh = int(size * line_gap)
    Wd = int(max(c for _, c in lines)) + 8
    im = Image.new("RGBA", (Wd, lh * len(lines) + int(size * 0.35)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    asc, _ = f.getmetrics()
    for i, (tk, cw) in enumerate(lines):
        x = 4 if align == "l" else (Wd - cw) / 2
        y = i * lh
        for j, tok in enumerate(tk):
            for c in tok:
                if ord(c) == 0xFE0F: continue
                if is_emoji(c):
                    e = emoji(c, int(size * emoji_scale))
                    im.alpha_composite(e, (int(x), int(y + asc * 0.55 - e.size[1] / 2 + size * 0.12)))
                    x += size * emoji_scale
                else:
                    d.text((x, y), c, font=f, fill=fill)
                    x += f.getlength(c)
            x += space
    return im

# ======================= fondos =======================
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)

@lru_cache(maxsize=8)
def polar(cx, cy):
    return np.arctan2(YY - cy, XX - cx), np.hypot(XX - cx, YY - cy)

@lru_cache(maxsize=8)
def vignette(strength=0.38):
    r = np.hypot((XX - W / 2) / (W * 0.75), (YY - H / 2) / (H * 0.6))
    return (1 - strength * np.clip(r, 0, 1.4) ** 2)[..., None]

def sunburst(c1, c2, rot, cx=W / 2, cy=H * 0.45, n=18, vig=0.38):
    ang, r = polar(cx, cy)
    f = ((ang + rot) / (2 * np.pi) * n) % 1.0
    tri = np.abs(f - 0.5)
    w = 1.2 * n / (2 * np.pi * (r + 1))
    m = np.clip((0.25 - tri) / w + 0.5, 0, 1)[..., None]
    a = np.array(c1, np.float32); b = np.array(c2, np.float32)
    img = (b + (a - b) * m) * vignette(vig)
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert("RGBA")

@lru_cache(maxsize=16)
def dots_tex(bg, dot, period=180, r=20):
    tile = Image.new("RGB", (period, period), bg)
    def fn(d, s, im):
        for (x, y) in ((period / 2, period / 2), (0, 0), (period, 0), (0, period), (period, period)):
            d.ellipse(((x - r) * s, (y - r) * s, (x + r) * s, (y + r) * s), fill=dot + (255,))
    spr = ss_sprite(period, period, fn)
    tile.paste(spr, (0, 0), spr)
    big = Image.new("RGB", (W + period, H + period))
    for x in range(0, W + period, period):
        for y in range(0, H + period, period):
            big.paste(tile, (x, y))
    arr = np.asarray(big).astype(np.float32)
    vg = np.ones((H + period, W + period, 1), np.float32)
    vg[:H, :W] = vignette(0.3)
    return arr, period

def dots_bg(bg, dot, t, speed=60):
    arr, p = dots_tex(bg, dot)
    o = int(t * speed) % p
    crop = arr[o:o + H, o:o + W] * vignette(0.3)
    return Image.fromarray(np.clip(crop, 0, 255).astype(np.uint8)).convert("RGBA")

@lru_cache(maxsize=4)
def stripes_tex(c1, c2, period=120):
    big = (W + H + period * 2)
    yy, xx = np.mgrid[0:H + period, 0:W + period].astype(np.float32)
    f = ((xx + yy) / period) % 1.0
    m = np.clip((np.abs(f - 0.5) - 0.25) * 60 + 0.5, 0, 1)[..., None]
    a = np.array(c1, np.float32); b = np.array(c2, np.float32)
    return (a + (b - a) * m), period

def stripes_bg(c1, c2, t, speed=80):
    arr, p = stripes_tex(c1, c2)
    o = int(t * speed) % p
    crop = arr[o:o + H, 0:W] * vignette(0.45)
    return Image.fromarray(np.clip(crop, 0, 255).astype(np.uint8)).convert("RGBA")

@lru_cache(maxsize=8)
def gradient(c1, c2):
    k = (YY / H)[..., None]
    a = np.array(c1, np.float32); b = np.array(c2, np.float32)
    img = (a + (b - a) * k) * vignette(0.25)
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert("RGBA")

# ======================= sprites dibujados =======================
@lru_cache(maxsize=16)
def balloon(color, size=170):
    w, h = size, int(size * 1.25)
    tot_h = h + int(size * 1.1)
    def fn(d, s, im):
        c = color
        dark = tuple(int(v * 0.72) for v in c)
        d.ellipse((4 * s, 4 * s, (w - 4) * s, (h - 4) * s), fill=dark + (255,))
        d.ellipse((4 * s, 4 * s, (w - 14) * s, (h - 16) * s), fill=c + (255,))
        d.ellipse((w * 0.22 * s, h * 0.14 * s, w * 0.42 * s, h * 0.38 * s), fill=(255, 255, 255, 150))
        kx = w / 2
        d.polygon([((kx - 12) * s, (h + 10) * s), ((kx + 12) * s, (h + 10) * s), (kx * s, (h - 8) * s)], fill=dark + (255,))
        pts = []
        for i in range(30):
            yy = h + 10 + i / 29 * (tot_h - h - 14)
            pts.append(((kx + 10 * math.sin(i / 29 * 3 * math.pi)) * s, yy * s))
        d.line(pts, fill=(255, 255, 255, 200), width=3 * s)
    return ss_sprite(w, tot_h, fn)

@lru_cache(maxsize=8)
def sparkle_sprite(color=WHITE, size=90):
    def fn(d, s, im):
        c = size * s / 2
        r1, r2 = size * s / 2, size * s * 0.1
        pts = []
        for i in range(8):
            a = i * math.pi / 4 - math.pi / 2
            r = r1 if i % 2 == 0 else r2
            pts.append((c + r * math.cos(a), c + r * math.sin(a)))
        d.polygon(pts, fill=color + (255,))
    return ss_sprite(size, size, fn)

@lru_cache(maxsize=4)
def big_x(size=620, th=86):
    def fn(d, s, im):
        m = 60 * s
        for col, wdt in ((INK, th + 26), (RED, th)):
            for (a, b) in (((m, m), (size * s - m, size * s - m)), ((size * s - m, m), (m, size * s - m))):
                d.line([a, b], fill=col + (255,), width=wdt * s)
                for p in (a, b):
                    d.ellipse((p[0] - wdt * s / 2, p[1] - wdt * s / 2, p[0] + wdt * s / 2, p[1] + wdt * s / 2), fill=col + (255,))
    spr = ss_sprite(size, size, fn, ss=2)
    sh = Image.new("RGBA", spr.size, INK + (0,))
    sh.putalpha(spr.getchannel("A"))
    out = Image.new("RGBA", (size + 20, size + 20), (0, 0, 0, 0))
    out.alpha_composite(sh, (0, 18)); out.alpha_composite(spr, (0, 0))
    return out

@lru_cache(maxsize=32)
def pill(w, h, fill, outline=INK, ow=8, shadow=12, radius=None):
    r = h / 2 if radius is None else radius
    def fn(d, s, im):
        if shadow:
            d.rounded_rectangle((0, shadow * s, w * s, (h + shadow) * s - 1), r * s, fill=outline + (255,))
        d.rounded_rectangle((0, 0, w * s - 1, h * s - 1), r * s, fill=outline + (255,))
        d.rounded_rectangle((ow * s, ow * s, (w - ow) * s, (h - ow) * s), max(1, (r - ow)) * s, fill=fill + (255,))
    return ss_sprite(w, h + shadow, fn, ss=2)

def label(text, path, size, fg, bg, padx=46, pady=22, ow=7, shadow=10, track=0, radius=None):
    t = txt(text, path, size, fg, track=track)
    pw, ph = t.size[0] + padx * 2, t.size[1] + pady * 2
    p = pill(pw, ph, bg, INK, ow, shadow, radius).copy()
    p.alpha_composite(t, (padx, pady))
    return p

@lru_cache(maxsize=8)
def card(w, h, fill=WHITE, r=56, shadow=18):
    def fn(d, s, im):
        d.rounded_rectangle((0, shadow * s, w * s, (h + shadow) * s - 1), r * s, fill=INK + (255,))
        d.rounded_rectangle((0, 0, w * s - 1, h * s - 1), r * s, fill=INK + (255,))
        d.rounded_rectangle((8 * s, 8 * s, (w - 8) * s, (h - 8) * s), (r - 8) * s, fill=fill + (255,))
    return ss_sprite(w, h + shadow, fn, ss=2)

@lru_cache(maxsize=8)
def circle_badge(d_, fill, text):
    def fn(d, s, im):
        d.ellipse((0, 12 * s, d_ * s, (d_ + 12) * s - 1), fill=INK + (255,))
        d.ellipse((0, 0, d_ * s - 1, d_ * s - 1), fill=INK + (255,))
        d.ellipse((8 * s, 8 * s, (d_ - 8) * s, (d_ - 8) * s), fill=fill + (255,))
    b = ss_sprite(d_, d_ + 12, fn)
    t = txt(text, LILITA, int(d_ * 0.62), WHITE, stroke=0)
    b.alpha_composite(t, (int(d_ / 2 - t.size[0] / 2), int(d_ / 2 - t.size[1] / 2)))
    return b

@lru_cache(maxsize=4)
def no_sign(size=300):
    def fn(d, s, im):
        th = size * 0.11
        d.ellipse((th / 2 * s, th / 2 * s, (size - th / 2) * s, (size - th / 2) * s), outline=RED + (255,), width=int(th * s))
        c = size / 2; r = size / 2 - th
        a = math.radians(45)
        d.line([((c - r * math.cos(a)) * s, (c - r * math.sin(a)) * s), ((c + r * math.cos(a)) * s, (c + r * math.sin(a)) * s)], fill=RED + (255,), width=int(th * s))
    return ss_sprite(size, size, fn)

# ======================= confeti =======================
class Burst:
    def __init__(self, t0, x, y, n, speed, seed, ang=(0, 360), g=1500, size=1.0):
        r = np.random.default_rng(seed)
        self.t0, self.g = t0, g
        a = np.radians(r.uniform(ang[0], ang[1], n))
        sp = r.uniform(0.35, 1.0, n) * speed
        self.x0, self.y0 = np.full(n, x, float), np.full(n, y, float)
        self.vx, self.vy = np.cos(a) * sp, np.sin(a) * sp
        self.rot0 = r.uniform(0, 6.28, n); self.vrot = r.uniform(-9, 9, n)
        self.flip = r.uniform(5, 14, n)
        self.col = [CONF[i] for i in r.integers(0, len(CONF), n)]
        self.w = r.uniform(12, 20, n) * size; self.h = r.uniform(22, 36, n) * size
        self.kind = r.integers(0, 3, n)

    def draw(self, d, t):
        tt = t - self.t0
        if tt < 0 or tt > 4: return
        k = 2.2
        dec = (1 - math.exp(-k * tt)) / k
        xs = self.x0 + self.vx * dec + 40 * np.sin(self.flip * tt * 0.3)
        ys = self.y0 + self.vy * dec + 0.5 * self.g * tt * tt * 0.55
        for i in range(len(xs)):
            x, y = xs[i], ys[i]
            if y > H + 50 or x < -50 or x > W + 50: continue
            rot = self.rot0[i] + self.vrot[i] * tt
            if self.kind[i] == 2:
                rr = self.w[i] * 0.55 * abs(math.cos(self.flip[i] * tt)) + 3
                d.ellipse((x - self.w[i] * 0.55, y - rr, x + self.w[i] * 0.55, y + rr), fill=self.col[i])
                continue
            hw = self.w[i] / 2 * (0.25 + 0.75 * abs(math.cos(self.flip[i] * tt)))
            hh = self.h[i] / 2
            c, s = math.cos(rot), math.sin(rot)
            pts = [(x + c * dx - s * dy, y + s * dx + c * dy) for dx, dy in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh))]
            d.polygon(pts, fill=self.col[i])

class Rain:
    """Confeti cayendo suave (ambiental)."""
    def __init__(self, n, seed, size=0.8):
        r = np.random.default_rng(seed)
        self.x = r.uniform(0, W, n); self.y0 = r.uniform(-H, H, n)
        self.v = r.uniform(140, 260, n); self.sw = r.uniform(20, 60, n); self.ph = r.uniform(0, 6.28, n)
        self.col = [CONF[i] for i in r.integers(0, len(CONF), n)]
        self.w = r.uniform(10, 16, n) * size; self.h = r.uniform(18, 28, n) * size
        self.vrot = r.uniform(-4, 4, n); self.flip = r.uniform(3, 8, n)

    def draw(self, d, t):
        for i in range(len(self.x)):
            y = (self.y0[i] + self.v[i] * t) % (H + 200) - 100
            x = self.x[i] + self.sw[i] * math.sin(t * 1.5 + self.ph[i])
            rot = self.ph[i] + self.vrot[i] * t
            hw = self.w[i] / 2 * (0.25 + 0.75 * abs(math.cos(self.flip[i] * t)))
            hh = self.h[i] / 2
            c, s = math.cos(rot), math.sin(rot)
            d.polygon([(x + c * dx - s * dy, y + s * dx + c * dy) for dx, dy in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh))], fill=self.col[i])

def draw_particles(canvas, t, items):
    d = ImageDraw.Draw(canvas)
    for it in items:
        it.draw(d, t)

# ======================= ESCENAS =======================
RAIN_A = Rain(26, 11)
RAIN_B = Rain(34, 12)

# ---------- 1. GANCHO 0-2 s ----------
MESS = ["🍕", "🥤", "🧽", "🧹", "🧁", "🍕", "🥤", "🧽", "🎈", "🧹"]

def s_hook(t):
    c = stripes_bg(GRAYBLUE, (66, 82, 118), t, 70)
    # objetos de "desorden" cayendo
    r = np.random.default_rng(3)
    for i, ch in enumerate(MESS):
        x = 90 + (i * 197) % 900 + r.uniform(-30, 30)
        sp = r.uniform(380, 620)
        y = -150 + ((t + i * 0.37) * sp) % (H + 300)
        rot = (t * r.uniform(-140, 140) + i * 40)
        place(c, emoji(ch, int(r.uniform(110, 170))), x, y, 1.0, rot, 0.55)
    # etiqueta "MAMÁ, PAPÁ 👀"
    s = e_back(prog(t, -0.1, 0.25))
    tag = label("MAMÁ, PAPÁ:", PBLACK, 50, INK, YELLOW, padx=40, pady=16, ow=6, shadow=8)
    place(c, tag, W / 2 - 40, 400, s)
    place(c, emoji("👀", 92), W / 2 + tag.size[0] / 2 + 15, 395, s, math.sin(t * 9) * 8)
    # "¿OTRA FIESTA"
    s1 = lerp(1.1, 1.0, e_back(prog(t, -0.02, 0.24), 2.4))
    l1 = txt("¿OTRA FIESTA", LILITA, 142, WHITE, stroke=10, shadow=16)
    place(c, l1, W / 2, 610, s1)
    # "EN CASA?" con resaltado
    if t >= 0.5:
        s2 = lerp(1.7, 1.0, e_back(prog(t, 0.5, 0.26), 2.6))
        l2 = label("EN CASA?", LILITA, 168, INK, YELLOW, padx=48, pady=10, ow=10, shadow=16, radius=40)
        place(c, l2, W / 2, 830, s2, -3)
    # 😩 con resbalón
    if t >= 0.9:
        k = prog(t, 0.9, 0.35)
        place(c, emoji("😩", 250), W / 2, 1130 + 20 * math.sin(t * 14), e_back(k, 2.6), math.sin(t * 12) * 10)
    # gran X roja
    if t >= 1.5:
        k = prog(t, 1.5, 0.18)
        place(c, big_x(), W / 2, 760, lerp(2.2, 1.0, e_out(k)), -4, clamp(k * 3))
    return c

# ---------- 2. LOGO 2-4 s ----------
LOGO_COLS = [PINK, YELLOW, TURQ, ORANGE, (140, 90, 230), PINK, TURQ]
BURST_LOGO = [Burst(2.0, W / 2, 860, 150, 1900, 21),
              Burst(2.0, -20, 1500, 70, 2300, 22, (-80, -40)),
              Burst(2.0, W + 20, 1500, 70, 2300, 23, (-140, -100))]
BALLOONS = [(-0.1, 120, PINK, 520, 1.0), (0.15, 900, TURQ, 600, 0.9), (0.35, 300, YELLOW, 480, 0.8),
            (0.5, 760, ORANGE, 560, 1.05), (0.8, 560, (140, 90, 230), 500, 0.85), (1.0, 980, PINK, 540, 0.95)]

def wordmark(c, t, cx, cy, start, size=250, spacing=0.125):
    name = BRAND["name"]
    f = font(LILITA, size)
    widths = [f.getlength(ch) for ch in name]
    total = sum(widths) + 6 * (len(name) - 1)
    x = cx - total / 2
    for i, ch in enumerate(name):
        t0 = start + i * spacing
        k = prog(t, t0, 0.32)
        if k > 0:
            y = cy - lerp(260, 0, e_back(k, 2.2))
            rot = lerp(-25 if i % 2 else 25, (-4 if i % 2 else 4) * math.sin(t * 4 + i), e_out(k))
            bob = 6 * math.sin(t * 5 + i * 0.8) if k >= 1 else 0
            g = txt(ch, LILITA, size, LOGO_COLS[i % len(LOGO_COLS)], stroke=12, shadow=18)
            place(c, g, x + widths[i] / 2, y + bob, lerp(0.4, 1, e_back(k)) * (1 + 0.04 * beat_pulse(t)), rot)
        x += widths[i] + 6

def s_logo(t):
    c = sunburst(YELLOW, ORANGE, t * 0.35)
    # globos subiendo
    for (t0, x, col, sp, sc) in BALLOONS:
        tt = t - 2.0 - t0
        if tt > -0.2:
            y = H + 220 - sp * tt
            place(c, balloon(col), x + 30 * math.sin(tt * 2 + x), y, sc, 6 * math.sin(tt * 1.7 + x))
    draw_particles(c, t, BURST_LOGO)
    k = e_back(prog(t, 2.0, 0.25))
    place(c, label("¡Mejor celébralo en", PBLACK, 52, WHITE, PURPLE, padx=40, pady=14, ow=6, shadow=8), W / 2, 590, k, -2)
    wordmark(c, t, W / 2, 860, 2.05)
    k2 = prog(t, 3.0, 0.3)
    if k2 > 0:
        lab = label(BRAND["tagline"], PBLACK, 56, WHITE, PINK, padx=44, pady=16, ow=7, shadow=10, track=4)
        place(c, lab, W / 2 + lerp(700, 0, e_back(k2)), 1085, 1 + 0.03 * beat_pulse(t), 2)
    for (t0, ch, x, y) in ((3.25, "🎉", 150, 1280), (3.4, "🎂", W - 160, 1290), (3.55, "🥳", W / 2, 1330)):
        kk = prog(t, t0, 0.3)
        if kk > 0:
            place(c, emoji(ch, 170), x, y + 10 * math.sin(t * 6 + x), e_back(kk, 2.6), 10 * math.sin(t * 5 + x))
    return c

# ---------- 3. "3 RAZONES" 4-5.5 s ----------
def s_intro3(t):
    c = dots_bg(PINK, (255, 96, 162), t, 70)
    draw_particles(c, t, [RAIN_A])
    k = prog(t, 4.0, 0.4)
    three = txt("3", LILITA, 520, YELLOW, stroke=16, shadow=26)
    place(c, three, W / 2, 640, e_back(k, 2.2) * (1 + 0.05 * beat_pulse(t)), lerp(-200, 0, e_out(k)) + 4 * math.sin(t * 5))
    k2 = prog(t, 4.25, 0.3)
    if k2 > 0:
        place(c, txt("RAZONES", LILITA, 170, WHITE, stroke=11, shadow=16), W / 2, 980 + lerp(300, 0, e_back(k2)), 1, 0, clamp(k2 * 3))
    k3 = prog(t, 4.6, 0.3)
    if k3 > 0:
        place(c, label("para celebrar con nosotros", PXB, 54, INK, WHITE, padx=36, pady=14, ow=6, shadow=8), W / 2, 1160, e_back(k3), -2)
    k4 = prog(t, 4.9, 0.25)
    if k4 > 0:
        place(c, emoji("👇", 160), W / 2, 1340 + 25 * abs(math.sin(t * 8)), e_back(k4, 2.6))
    return c

# ---------- 4. RAZONES 5.5-11.5 s ----------
REASONS = [
    dict(t0=5.5, bg=TURQ, dot=(58, 214, 214), l1="Un espacio hecho", l2="PARA NIÑOS", col=PINK,
         icons=[("🏰", 0, -20, 250, 0), ("🎈", -250, -60, 150, -12), ("🎠", 250, -30, 160, 8), ("✨", -170, 110, 90, 0), ("🎉", 200, 120, 110, 10)]),
    dict(t0=7.5, bg=(255, 176, 50), dot=(255, 196, 92), l1="Tú no limpias", l2="¡NADA!", col=RED,
         icons=[("🧹", -40, -10, 230, -10), ("🧽", 190, 40, 150, 12), ("✨", 230, -120, 110, 0), ("✨", -230, 90, 80, 0)], no=True),
    dict(t0=9.5, bg=PURPLE, dot=(128, 72, 182), l1="Tú solo llegas y", l2="DISFRUTAS", col=TURQ,
         icons=[("🥳", 0, -10, 250, 0), ("🎂", -255, 60, 150, -8), ("🎁", 255, 50, 150, 8), ("🎊", -200, -140, 110, 0), ("🎉", 210, -140, 110, 0)]),
]

def reason_card(t, i, R):
    cw, ch = 880, 960
    cd = card(cw, ch).copy()
    lt = t - R["t0"]
    # íconos
    for j, (e, dx, dy, sz, rot) in enumerate(R["icons"]):
        kk = prog(lt, 0.12 + j * 0.07, 0.3)
        if kk > 0:
            bob = 12 * math.sin(t * 5 + j)
            place(cd, emoji(e, sz), cw / 2 + dx, 330 + dy + bob, e_back(kk, 2.5), rot + 5 * math.sin(t * 4 + j))
    if R.get("no"):
        kk = prog(lt, 0.45, 0.22)
        if kk > 0:
            place(cd, no_sign(330), cw / 2 - 30, 320, lerp(1.8, 1, e_out(kk)), 0, clamp(kk * 3))
    place(cd, txt(R["l1"], PXB, 74, INK), cw / 2, 640)
    kk = prog(lt, 0.45, 0.3)
    if kk > 0:
        w2 = txt(R["l2"], LILITA, 150, R["col"], stroke=10, shadow=14)
        place(cd, w2, cw / 2, 790, lerp(1.6, 1, e_back(kk, 2.4)) * (1 + 0.04 * beat_pulse(t)), -2 + 2 * math.sin(t * 6))
    # puntos de progreso
    for j in range(3):
        col = INK if j <= i else (215, 205, 225)
        place(cd, dot_sprite(col, 30 if j == i else 22), cw / 2 + (j - 1) * 56, 905)
    return cd

@lru_cache(maxsize=8)
def dot_sprite(col, d_):
    return ss_sprite(d_, d_, lambda d, s, im: d.ellipse((0, 0, d_ * s - 1, d_ * s - 1), fill=col + (255,)))

def s_reasons(t):
    i = min(2, int((t - 5.5) // 2))
    R = REASONS[i]
    lt = t - R["t0"]
    c = dots_bg(R["bg"], R["dot"], t, 80)
    draw_particles(c, t, [RAIN_B])
    # tarjeta entra desde la derecha con rebote, sale a la izquierda
    xin = lerp(W + 600, W / 2, e_back(prog(lt, 0, 0.32), 1.4))
    xout = lerp(0, -W - 200, e_in(prog(lt, 1.82, 0.18)))
    rot = lerp(14, 0, e_out(prog(lt, 0, 0.35))) + 1.2 * math.sin(t * 3)
    cd = reason_card(t, i, R)
    place(c, cd, xin + xout, 990, 1.0, rot)
    badge = circle_badge(170, PINK, str(i + 1))
    kb = prog(lt, 0.18, 0.3)
    place(c, badge, xin + xout - 400, 540, e_back(kb, 2.6) * (1 + 0.06 * beat_pulse(t)), -8)
    return c

# ---------- 5. URGENCIA 11.5-15.5 s ----------
@lru_cache(maxsize=2)
def calendar_base():
    cw, chh = 900, 760
    im = card(cw, chh).copy()
    d = ImageDraw.Draw(im)
    hdr = ss_sprite(cw - 16, 150, lambda dd, s, _: dd.rounded_rectangle((0, 0, (cw - 16) * s - 1, 200 * s), 48 * s, fill=RED + (255,)))
    im.alpha_composite(hdr.crop((0, 0, cw - 16, 142)), (8, 8))
    t = txt("AGENDA", LILITA, 92, WHITE, stroke=0, shadow=0)
    im.alpha_composite(t, (int(cw / 2 - t.size[0] / 2), int(80 - t.size[1] / 2)))
    days = "LMMJVSD"
    gx, gy, cs = 70, 190, (cw - 140) / 7
    fs = font(PBLACK, 40)
    for j, dch in enumerate(days):
        col = RED if j >= 5 else (140, 120, 160)
        d.text((gx + cs * j + cs / 2, gy + 25), dch, font=fs, fill=col, anchor="mm")
    fn = font(PXB, 46)
    for n in range(1, 32):
        r_, c_ = (n - 1) // 7, (n - 1) % 7
        d.text((gx + cs * c_ + cs / 2, gy + 100 + r_ * 104), str(n), font=fn, fill=INK, anchor="mm")
    return im, gx, gy, cs

@lru_cache(maxsize=2)
def stamp_sprite(d_=96):
    def fn(d, s, im):
        th = 11
        d.ellipse((th * s, th * s, (d_ - th) * s, (d_ - th) * s), outline=RED + (235,), width=th * s)
        m = d_ * 0.3
        d.line([(m * s, m * s), ((d_ - m) * s, (d_ - m) * s)], fill=RED + (235,), width=th * s)
        d.line([((d_ - m) * s, m * s), (m * s, (d_ - m) * s)], fill=RED + (235,), width=th * s)
    return ss_sprite(d_, d_, fn)

WEEKENDS = [6, 7, 13, 14, 20, 21, 27, 28]

def s_urgency(t):
    c = gradient((74, 30, 120), (30, 10, 56)).copy()
    # destellos
    for j in range(9):
        x = (j * 263 + 90) % W; y = 200 + (j * 389) % 1500
        tw = 0.5 + 0.5 * math.sin(t * 4 + j * 1.7)
        place(c, sparkle_sprite(YELLOW if j % 2 else WHITE, 60), x, y, 0.4 + 0.6 * tw, 0, 0.35 + 0.5 * tw)
    k = prog(t, 11.55, 0.3)
    l1 = txt("Los fines de semana", PXB, 66, WHITE, shadow=6)
    place(c, l1, W / 2 - 50, 300, e_back(k), 0, clamp(k * 3))
    k2 = prog(t, 11.85, 0.3)
    if k2 > 0:
        place(c, txt("se llenan RÁPIDO", LILITA, 118, YELLOW, stroke=10, shadow=14), W / 2, 430, lerp(1.6, 1, e_back(k2, 2.4)) * (1 + 0.03 * beat_pulse(t)), -2)
        place(c, emoji("⏰", 110), W / 2 - 50 + l1.size[0] / 2 + 75, 292, e_back(k2), 14 * math.sin(t * 22))
    base, gx, gy, cs = calendar_base()
    kc = prog(t, 11.5, 0.35)
    cal = base.copy()
    for i, n in enumerate(WEEKENDS):
        ks = prog(t, 12.0 + i * 0.25, 0.16)
        if ks > 0:
            r_, c_ = (n - 1) // 7, (n - 1) % 7
            place(cal, stamp_sprite(), gx + cs * c_ + cs / 2, gy + 100 + r_ * 104, lerp(2.0, 1.0, e_out(ks)), -12 + (i * 37) % 24, clamp(ks * 3))
    push = 1 + 0.06 * e_inout(prog(t, 14.6, 0.9))
    place(c, cal, W / 2, 925 + lerp(700, 0, e_back(kc, 1.3)), push, lerp(-8, 0, e_out(kc)))
    ks = prog(t, 14.0, 0.22)
    if ks > 0:
        st = label("¡Aparta tu fecha HOY!", LILITA, 96, INK, YELLOW, padx=50, pady=18, ow=9, shadow=14, radius=34)
        place(c, st, W / 2, 1445, lerp(2.0, 1.0, e_back(ks, 2.0)) * (1 + 0.04 * beat_pulse(t)), -5)
    return c

# ---------- 6. CHAT 15.5-18.5 s ----------
@lru_cache(maxsize=2)
def chat_base():
    c = Image.new("RGBA", (W, H), CHATBG + (255,))
    d = ImageDraw.Draw(c)
    r = np.random.default_rng(5)
    for _ in range(70):
        x, y = r.uniform(0, W), r.uniform(0, H)
        rr = r.uniform(6, 16)
        d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=(226, 217, 206, 255))
    d.rectangle((0, 0, W, 410), fill=WA_DARK + (255,))
    av = circle_badge(120, PINK, "A")
    c.alpha_composite(av, (110, 260 - 60))
    d.text((58, 262), "‹", font=font(PSB, 90), fill=WHITE, anchor="mm")
    d.text((256, 232), "Allegro Fiestas", font=font(PXB, 50), fill=WHITE, anchor="ls")
    d.text((256, 290), "Infantiles", font=font(PXB, 50), fill=WHITE, anchor="ls")
    d.text((256, 340), "en línea", font=font(PSB, 34), fill=(190, 235, 225), anchor="ls")
    return c

@lru_cache(maxsize=8)
def bubble(text, out=True, maxw=700):
    body = rich(text, PSB, 56, (20, 20, 20), max_w=maxw)
    pw, ph = body.size[0] + 70, body.size[1] + 84
    col = OUTBUB if out else WHITE
    def fn(d, s, im):
        d.rounded_rectangle((0, 6 * s, pw * s - 1, (ph + 6) * s - 1), 34 * s, fill=(0, 0, 0, 40))
        d.rounded_rectangle((0, 0, pw * s - 1, ph * s - 1), 34 * s, fill=col + (255,))
    b = ss_sprite(pw, ph + 6, fn)
    b.alpha_composite(body, (35, 38))
    tk = txt("12:30" if out else "12:31", PSB, 26, (120, 140, 120) if out else (150, 150, 150))
    xr = pw - 26
    if out:
        ck = ss_sprite(52, 26, lambda d, s, im: [d.line([((2 + o) * s, 14 * s), ((10 + o) * s, 22 * s), ((26 + o) * s, 4 * s)], fill=(52, 183, 241, 255), width=4 * s) for o in (0, 14)])
        b.alpha_composite(ck, (xr - 52, ph - 42)); xr -= 60
    b.alpha_composite(tk, (xr - tk.size[0], ph - tk.size[1] - 14))
    return b

def typing(t):
    pw, ph = 190, 100
    b = ss_sprite(pw, ph + 6, lambda d, s, im: (d.rounded_rectangle((0, 6 * s, pw * s - 1, (ph + 6) * s - 1), 34 * s, fill=(0, 0, 0, 40)),
                                                d.rounded_rectangle((0, 0, pw * s - 1, ph * s - 1), 34 * s, fill=WHITE + (255,))))
    for j in range(3):
        y = 50 - 12 * max(0, math.sin(t * 10 - j * 0.9))
        place(b, dot_sprite((150, 150, 150), 24), 55 + j * 40, y)
    return b

def s_chat(t):
    c = chat_base().copy()
    k = prog(t, 15.75, 0.25)
    if k > 0:
        b = bubble("Hola 👋 quiero apartar fecha para la fiesta de mi hijo 🎉", True)
        place(c, b, W - 60, 640 + b.size[1] / 2 - 90, e_back(k, 2.0), 0, 1, anchor="r")
    if 16.35 <= t < 17.1:
        place(c, typing(t), 60, 960, e_back(prog(t, 16.35, 0.2)), 0, 1, anchor="l")
    k2 = prog(t, 17.1, 0.25)
    if k2 > 0:
        b2 = bubble("¡Hola! 🥳 Claro que sí, ¿qué fecha te gustaría?", False)
        place(c, b2, 60, 960 + b2.size[1] / 2 - 50, e_back(k2, 2.0), 0, 1, anchor="l")
    k3 = prog(t, 17.6, 0.25)
    if k3 > 0:
        st = label("¡Así de fácil!", LILITA, 120, WHITE, PINK, padx=56, pady=20, ow=10, shadow=16, radius=44)
        place(c, st, W / 2, 1390, lerp(1.8, 1, e_back(k3, 2.2)), -4)
        place(c, emoji("✨", 120), W / 2 + st.size[0] / 2 - 10, 1300, e_back(k3), 10 * math.sin(t * 8))
    return c

# ---------- 7. CTA 18.5-24 s ----------
BURST_END = [Burst(22.0, W / 2, 1900, 90, 2600, 31, (-115, -65)),
             Burst(22.0, -20, 1600, 80, 2400, 32, (-80, -45)),
             Burst(22.0, W + 20, 1600, 80, 2400, 33, (-135, -100))]
BAL_CTA = [(18.3, 90, TURQ, 260, 0.75), (18.9, 990, YELLOW, 300, 0.7), (19.8, 140, ORANGE, 280, 0.65),
           (20.6, 960, PINK, 260, 0.75), (21.5, 100, (140, 90, 230), 300, 0.7), (22.2, 980, TURQ, 300, 0.7)]

@lru_cache(maxsize=2)
def wa_button():
    t = txt(BRAND["whatsapp"], LILITA, 78, WHITE)
    e = emoji("📲", 96)
    gap, padl, padr, pady = 22, 44, 54, 26
    w = padl + e.size[0] + gap + t.size[0] + padr
    h = max(e.size[1], t.size[1]) + pady * 2
    p = pill(w, h, WA, INK, 9, 14).copy()
    p.alpha_composite(e, (padl, int(h / 2 - e.size[1] / 2)))
    p.alpha_composite(t, (padl + e.size[0] + gap, int(h / 2 - t.size[1] / 2)))
    return p


def s_cta(t):
    c = sunburst(PINK, (236, 40, 120), t * 0.3, cy=H * 0.42, vig=0.45)
    draw_particles(c, t, [RAIN_A])
    for (t0, x, col, sp, sc) in BAL_CTA:
        tt = t - t0
        if tt > 0:
            place(c, balloon(col), x + 25 * math.sin(tt * 2 + x), H + 250 - sp * tt, sc, 6 * math.sin(tt * 1.7 + x))
    draw_particles(c, t, BURST_END)          # confeti detrás del texto
    wordmark(c, t, W / 2, 430, 18.45, size=210, spacing=0.06)
    k1 = prog(t, 18.8, 0.3)
    if k1 > 0:
        place(c, label(BRAND["tagline"], PBLACK, 46, WHITE, PURPLE, padx=38, pady=13, ow=6, shadow=8, track=4), W / 2, 615, e_back(k1), -2)
    k2 = prog(t, 19.0, 0.3)
    if k2 > 0:
        place(c, txt("Aparta tu fecha por", PXB, 62, WHITE, stroke=0, shadow=6), W / 2, 770, e_back(k2), 0, clamp(k2 * 3))
        place(c, txt("WhatsApp", LILITA, 136, WHITE, stroke=11, shadow=16), W / 2, 880, e_back(prog(t, 19.1, 0.3), 2.4), -2)
    k3 = prog(t, 19.25, 0.3)
    if k3 > 0:
        btn = wa_button()
        if t > 19.5:
            ph = ((t - 19.5) % 0.5) / 0.5
            ring = pill(btn.size[0], btn.size[1] - 14, WA, WA, 0, 0)
            place(c, ring, W / 2, 1060, 1 + 0.22 * ph, 0, 0.55 * (1 - ph))
        place(c, btn, W / 2, 1060, e_back(k3, 2.2) * (1 + 0.05 * beat_pulse(t, 19.5)))
    k4 = prog(t, 19.5, 0.3)
    if k4 > 0:
        place(c, emoji("👆", 120), W / 2, 1215 + 16 * abs(math.sin(t * 6.283)), e_back(k4, 2.4))
        place(c, label(BRAND["handle"], PXB, 42, WHITE, INK, padx=32, pady=12, ow=0, shadow=0), W / 2, 1335 + lerp(200, 0, e_back(k4)), 1, 0, clamp(k4 * 3))
    k5 = prog(t, 22.0, 0.25)
    if k5 > 0:
        st = label("¡Te esperamos!", LILITA, 96, INK, YELLOW, padx=48, pady=16, ow=9, shadow=14, radius=36)
        place(c, st, W / 2, 1480, lerp(2.0, 1, e_back(k5, 2.0)) * (1 + 0.04 * beat_pulse(t)), 4)
        place(c, emoji("🎉", 110), W / 2 + st.size[0] / 2 + 25, 1400, e_back(k5), 12 * math.sin(t * 7))
    return c

# ======================= línea de tiempo y transiciones =======================
SCENES = [(0.0, 2.0, s_hook), (2.0, 4.0, s_logo), (4.0, 5.5, s_intro3), (5.5, 11.5, s_reasons),
          (11.5, 15.5, s_urgency), (15.5, 18.5, s_chat), (18.5, 24.01, s_cta)]

def scene_at(t):
    for a, b, f in SCENES:
        if a <= t < b:
            return f(t)
    return SCENES[-1][2](t)

def dir_blur(arr, r, axis):
    """desenfoque de caja en una dirección (bordes repetidos)."""
    r = int(r)
    if r < 2: return arr
    pad = [(0, 0)] * 3
    pad[axis] = (r + 1, r)
    p = np.pad(arr, pad, mode="edge").astype(np.float32)
    cs = np.cumsum(p, axis=axis)
    n = arr.shape[axis]
    hi = np.take(cs, np.arange(2 * r + 1, 2 * r + 1 + n), axis=axis)
    lo = np.take(cs, np.arange(0, n), axis=axis)
    return (hi - lo) / (2 * r + 1)

def whip(t, T, horizontal=True, d=0.1):
    if not (T - d <= t < T + d): return None
    A = scene_at(min(t, T - 1 / FPS)).convert("RGB")
    B = scene_at(max(t, T)).convert("RGB")
    k = e_inout(prog(t, T - d, 2 * d))
    a, b = np.asarray(A), np.asarray(B)
    if horizontal:
        o = int(k * W)
        frame = np.concatenate([a[:, o:], b[:, :o]], axis=1) if o > 0 else a
        axis = 1
    else:
        o = int(k * H)
        frame = np.concatenate([a[o:], b[:o]], axis=0) if o > 0 else a
        axis = 0
    speed = math.sin(math.pi * prog(t, T - d, 2 * d))
    out = dir_blur(frame, 10 + 110 * speed, axis)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).convert("RGBA")

def camera(t):
    """zoom suave + pulso en cada golpe + temblor en impactos"""
    z = 1.0 + 0.025 * beat_pulse(t, 2.0, 10)
    # empuje continuo por escena
    for a, b, _ in SCENES:
        if a <= t < b:
            z += 0.035 * (t - a) / (b - a)
    if 1.5 <= t < 2.0:
        z += 0.25 * e_in(prog(t, 1.55, 0.45))
    if 14.6 <= t < 15.5:
        z += 0.05 * e_in(prog(t, 14.6, 0.9))
    dx = dy = 0.0
    for t0, amp in ((0.0, 26), (0.5, 22), (1.5, 34), (2.0, 20), (14.0, 14), (22.0, 18)):
        if t0 <= t < t0 + 0.35:
            k = math.exp(-(t - t0) * 12)
            dx += amp * k * math.sin(t * 97)
            dy += amp * k * math.cos(t * 83)
    z = max(z, 1 + 2.2 * max(abs(dx) / W, abs(dy) / H))
    return z, dx, dy

def render(fi):
    t = fi / FPS
    im = None
    for T, hz in ((4.0, True), (5.5, True), (15.5, False)):
        im = im or whip(t, T, hz)
    if im is None:
        im = scene_at(t)
    # transición zoom 11.5 (razones -> urgencia)
    if 11.38 <= t < 11.5:
        k = e_in(prog(t, 11.38, 0.12))
        im = Image.blend(im.convert("RGB"), Image.new("RGB", (W, H), WHITE), k * 0.8).convert("RGBA")
    if 11.5 <= t < 11.62:
        k = 1 - prog(t, 11.5, 0.12)
        im = Image.blend(im.convert("RGB"), Image.new("RGB", (W, H), WHITE), k * 0.8).convert("RGBA")
    # iris 18.5 (chat -> CTA)
    if 18.3 <= t < 18.5:
        k = e_in(prog(t, 18.3, 0.2))
        mask = Image.new("L", (W, H), 0)
        rr = k * 1150
        ss_ = ImageDraw.Draw(mask)
        ss_.ellipse((W / 2 - rr, H / 2 - rr, W / 2 + rr, H / 2 + rr), fill=255)
        nxt = scene_at(18.5)
        im = Image.composite(nxt, im, mask)
        ImageDraw.Draw(im).ellipse((W / 2 - rr, H / 2 - rr, W / 2 + rr, H / 2 + rr), outline=WHITE + (255,), width=int(18 + 20 * k))
    rgb = im.convert("RGB")
    z, dx, dy = camera(t)
    if abs(z - 1) > 0.001 or dx or dy:
        cx, cy = W / 2, H / 2
        a = 1 / z
        rgb = rgb.transform((W, H), Image.AFFINE, (a, 0, cx - cx * a - dx * a, 0, a, cy - cy * a - dy * a), resample=Image.BICUBIC)
    # destello blanco en el drop (2.0) y al final (22.0)
    for T, dd in ((2.0, 0.13), (22.0, 0.1)):
        if T <= t < T + dd:
            k = 1 - prog(t, T, dd)
            rgb = Image.blend(rgb, Image.new("RGB", (W, H), WHITE), 0.85 * k)
    return rgb.tobytes()

# ======================= efectos de sonido =======================
def cues():
    c = [dict(t=0.0, s="stamp", g=0.5), dict(t=0.5, s="stamp", g=0.45), dict(t=0.9, s="slide", g=0.7),
         dict(t=1.5, s="stamp", g=0.9), dict(t=2.0, s="sparkle", g=0.35)]
    for i in range(len(BRAND["name"])):
        c.append(dict(t=2.05 + i * 0.125, s="pop", g=0.32, p=-0.4 + 0.8 * i / 6))
    c += [dict(t=3.0, s="whoosh_s", g=0.45), dict(t=3.9, s="whoosh", g=0.6), dict(t=4.0, s="pop", g=0.5),
          dict(t=4.25, s="whoosh_s", g=0.35), dict(t=4.9, s="pop", g=0.4)]
    for T in (5.5, 7.5, 9.5):
        c += [dict(t=T - 0.1, s="whoosh", g=0.55), dict(t=T + 0.45, s="pop", g=0.5)]
    c.append(dict(t=7.95, s="stamp", g=0.4))
    c += [dict(t=11.38, s="whoosh", g=0.55), dict(t=11.85, s="pop", g=0.45)]
    for i in range(len(WEEKENDS)):
        c.append(dict(t=12.0 + i * 0.25, s="tick", g=0.5, p=-0.3 + 0.6 * (i % 2)))
    c += [dict(t=14.0, s="stamp", g=0.7), dict(t=15.4, s="whoosh", g=0.6), dict(t=15.75, s="msg", g=0.55),
          dict(t=17.1, s="msg", g=0.55), dict(t=17.6, s="pop", g=0.5), dict(t=18.3, s="whoosh", g=0.55),
          dict(t=18.5, s="pop", g=0.35), dict(t=19.25, s="ding", g=0.55), dict(t=19.5, s="whoosh_s", g=0.35),
          dict(t=22.0, s="sparkle", g=0.45), dict(t=22.0, s="stamp", g=0.45)]
    return c

if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "cues":
        json.dump(cues(), open(sys.argv[2], "w"))
    elif mode == "frames":
        os.makedirs("check", exist_ok=True)
        for s in sys.argv[2:]:
            fi = int(round(float(s) * FPS))
            Image.frombytes("RGB", (W, H), render(fi)).save(f"check/f_{float(s):05.2f}.png")
    elif mode == "video":
        from multiprocessing import Pool
        out = sys.argv[2]
        p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                              "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow",
                              "-crf", "16", "-pix_fmt", "yuv420p", "-profile:v", "high", "-movflags", "+faststart", out],
                             stdin=subprocess.PIPE)
        with Pool(4) as pool:
            for i, fr in enumerate(pool.imap(render, range(NF), chunksize=6)):
                p.stdin.write(fr)
                if i % 90 == 0: print("frame", i, flush=True)
        p.stdin.close(); p.wait()
        print("done", out)
