"""Reel Allegro v2: marca real (logo 3D, colores, siluetas, datos reales). 26 s, 1080x1920 @30fps.
Usa los utilitarios de render.py.
  python3 render2.py frames 0.5 2.8 ...   |   python3 render2.py cues cues2.json   |   python3 render2.py video out.mp4
"""
import sys, os, json, math, subprocess
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import render as R
from render import (W, H, FPS, LILITA, PBLACK, PXB, PSB, INK, WHITE, RED, GRAYBLUE, WA, WA_DARK, CHATBG,
                    clamp, prog, e_out, e_in, e_inout, e_back, lerp, beat_pulse, txt, emoji, place, label, pill,
                    card, ss_sprite, with_alpha, sunburst, dots_bg, stripes_bg, gradient, balloon, big_x, no_sign,
                    circle_badge, dot_sprite, stamp_sprite, calendar_base, bubble, typing, sparkle_sprite,
                    Burst, Rain, draw_particles, dir_blur, rich, YY, XX, vignette, font)

MEDIA = os.environ.get("REEL_MEDIA", "/tmp/claude-0/s/962267432072/scratchpad/media/")
DUR = 26.0
NF = int(DUR * FPS)

# ---------- marca ----------
B_OR = (250, 150, 20)
B_LIME = (175, 225, 20)
B_GREEN = (110, 175, 35)
B_NAVY = (35, 45, 170)
B_PURP = (150, 30, 150)
B_RED = (235, 40, 35)
B_CYAN = (10, 200, 235)
R.CONF = [B_OR, B_LIME, B_NAVY, B_PURP, B_RED, B_CYAN, WHITE]
DATA = {
    "telefono": "662 218 1819",
    "lema": "¡El mejor lugar para tus piñatas!",
    "direccion": "Dr. José Miró Abella #14, Las Quintas",
    "handle": "@allegro_fiestas_infantiles",
    "seguidores": 35755,
    "visitas": 6856,
}

@lru_cache(maxsize=4)
def asset(name):
    return Image.open(MEDIA + name).convert("RGBA")

@lru_cache(maxsize=16)
def logo3d(width):
    im = asset("logo3d_sticker.png")
    return im.resize((width, int(im.size[1] * width / im.size[0])), Image.LANCZOS)

@lru_cache(maxsize=32)
def kid(i, color, height):
    k = asset(f"kid_{i}.png")
    k = k.resize((int(k.size[0] * height / k.size[1]), height), Image.LANCZOS)
    c = Image.new("RGBA", k.size, color + (255,))
    c.putalpha(k.getchannel("A"))
    return c

def kids_bounce(c, t, spots, t0=0.0, period=1.0, hjump=110):
    for j, (i, col, x, y, h, ph) in enumerate(spots):
        p = ((t - t0 + ph) % period) / period
        lift = math.sin(math.pi * p) * hjump
        sq = 1 - 0.08 * max(0, math.cos(math.pi * p)) ** 8
        place(c, kid(i, col, h), x, y - lift, sq, 6 * math.sin(2 * math.pi * p + j))

# ---------- fondo de ondas (estilo de la imagen de perfil) ----------
WAVE_COLS = np.array([B_OR, B_PURP, B_LIME, B_GREEN, B_CYAN], np.float32)
XN, YN = XX / W, YY / H

def waves(t, cols=WAVE_COLS, speed=0.10, vig=0.3):
    n = len(cols)
    u = (XN * 0.45 + YN * 1.0) + 0.05 * np.sin(XN * 2 * np.pi * 1.2 + t * 1.6) + 0.02 * np.sin(YN * 2 * np.pi * 2 - t * 1.1)
    v = u * n / 1.45 - t * speed * n
    fl = np.floor(v)
    frac = v - fl
    idx = fl.astype(np.int32) % n
    e = (n / 1.45) / H * 2.0
    w = np.clip((frac - (1 - e)) / e, 0, 1)[..., None]
    img = cols[idx] * (1 - w) + cols[(idx + 1) % n] * w
    img = img * vignette(vig)
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert("RGBA")

# ======================= ESCENAS =======================
MESS = ["🍕", "🥤", "🧽", "🧹", "🧁", "🍕", "🥤", "🧽", "🎈", "🧹"]
RAIN_A = Rain(26, 11)
RAIN_B = Rain(34, 12)

def s_hook(t):
    c = stripes_bg(GRAYBLUE, (66, 82, 118), t, 70)
    r = np.random.default_rng(3)
    for i, ch in enumerate(MESS):
        x = 90 + (i * 197) % 900 + r.uniform(-30, 30)
        sp = r.uniform(380, 620)
        y = -150 + ((t + i * 0.37) * sp) % (H + 300)
        place(c, emoji(ch, int(r.uniform(110, 170))), x, y, 1.0, t * r.uniform(-140, 140) + i * 40, 0.55)
    s = e_back(prog(t, -0.1, 0.25))
    tag = label("PAPÁS DE HERMOSILLO:", PBLACK, 46, INK, B_LIME, padx=36, pady=15, ow=6, shadow=8)
    place(c, tag, W / 2 - 45, 400, s)
    place(c, emoji("👀", 88), W / 2 - 45 + tag.size[0] / 2 + 52, 395, s, math.sin(t * 9) * 8)
    s1 = lerp(1.1, 1.0, e_back(prog(t, -0.02, 0.24), 2.4))
    place(c, txt("¿OTRA FIESTA", LILITA, 142, WHITE, stroke=10, shadow=16), W / 2, 610, s1)
    if t >= 0.5:
        s2 = lerp(1.7, 1.0, e_back(prog(t, 0.5, 0.26), 2.6))
        place(c, label("EN CASA?", LILITA, 168, INK, B_OR, padx=48, pady=10, ow=10, shadow=16, radius=40), W / 2, 830, s2, -3)
    if t >= 0.9:
        k = prog(t, 0.9, 0.35)
        place(c, emoji("😩", 250), W / 2, 1130 + 20 * math.sin(t * 14), e_back(k, 2.6), math.sin(t * 12) * 10)
    if t >= 1.5:
        k = prog(t, 1.5, 0.18)
        place(c, big_x(), W / 2, 760, lerp(2.2, 1.0, e_out(k)), -4, clamp(k * 3))
    return c

BURST_LOGO = [Burst(2.0, W / 2, 820, 150, 1900, 21),
              Burst(2.0, -20, 1500, 70, 2300, 22, (-80, -40)),
              Burst(2.0, W + 20, 1500, 70, 2300, 23, (-140, -100))]
BALLOONS = [(-0.1, 120, B_OR, 520, 1.0), (0.15, 900, B_CYAN, 600, 0.9), (0.35, 300, B_LIME, 480, 0.8),
            (0.5, 760, B_PURP, 560, 1.05), (0.8, 560, B_RED, 500, 0.85), (1.0, 980, B_NAVY, 540, 0.95)]
KIDS_LOGO = [(0, WHITE, 180, 1530, 210, 0.0), (1, WHITE, 540, 1500, 250, 0.33), (2, WHITE, 900, 1530, 220, 0.66)]

def s_logo(t):
    c = waves(t)
    for (t0, x, col, sp, sc) in BALLOONS:
        tt = t - 2.0 - t0
        if tt > -0.2:
            place(c, balloon(col), x + 30 * math.sin(tt * 2 + x), H + 220 - sp * tt, sc, 6 * math.sin(tt * 1.7 + x))
    kids_bounce(c, t, KIDS_LOGO, 2.0)
    draw_particles(c, t, BURST_LOGO)
    k = e_back(prog(t, 2.0, 0.25))
    place(c, label("¡Mejor celébralo en", PBLACK, 52, WHITE, B_PURP, padx=40, pady=14, ow=6, shadow=8), W / 2, 560, k, -2)
    kl = prog(t, 2.0, 0.45)
    sc = lerp(0.25, 1.0, R.e_elastic(kl)) * (1 + 0.035 * beat_pulse(t))
    place(c, logo3d(980), W / 2, 820, sc, lerp(-12, 0, e_out(kl)) + 1.5 * math.sin(t * 3))
    k2 = prog(t, 2.9, 0.3)
    if k2 > 0:
        place(c, label(DATA["lema"], PBLACK, 44, WHITE, B_RED, padx=34, pady=14, ow=6, shadow=10),
              W / 2 + lerp(800, 0, e_back(k2)), 1080, 1 + 0.03 * beat_pulse(t), 2)
    return c

def s_intro3(t):
    c = dots_bg(B_PURP, (172, 62, 172), t, 70)
    draw_particles(c, t, [RAIN_A])
    k = prog(t, 4.0, 0.4)
    place(c, txt("3", LILITA, 520, B_OR, stroke=16, shadow=26), W / 2, 640,
          e_back(k, 2.2) * (1 + 0.05 * beat_pulse(t)), lerp(-200, 0, e_out(k)) + 4 * math.sin(t * 5))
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

REASONS = [
    dict(t0=5.5, bg=B_CYAN, dot=(70, 220, 245), l1="Un espacio hecho", l2="PARA NIÑOS", col=B_PURP, kids=True,
         icons=[("🎈", -300, -90, 140, -12), ("🎉", 300, -100, 120, 10), ("✨", -250, 130, 80, 0), ("✨", 280, 120, 80, 0)]),
    dict(t0=7.5, bg=B_OR, dot=(255, 176, 70), l1="Tú no limpias", l2="¡NADA!", col=B_RED,
         icons=[("🧹", -40, -10, 230, -10), ("🧽", 190, 40, 150, 12), ("✨", 230, -120, 110, 0), ("✨", -230, 90, 80, 0)], no=True),
    dict(t0=9.5, bg=B_PURP, dot=(176, 66, 176), l1="Tú solo llegas y", l2="DISFRUTAS", col=B_OR,
         icons=[("🥳", 0, -10, 250, 0), ("🎂", -255, 60, 150, -8), ("🎁", 255, 50, 150, 8), ("🎊", -200, -140, 110, 0), ("🎉", 210, -140, 110, 0)]),
]

def reason_card(t, i, Rr):
    cw = 880
    cd = card(cw, 960).copy()
    lt = t - Rr["t0"]
    if Rr.get("kids"):
        spots = [(0, B_OR, cw / 2 - 170, 400, 190, 0.0), (1, B_NAVY, cw / 2, 380, 230, 0.33), (2, B_GREEN, cw / 2 + 170, 400, 200, 0.66)]
        kk = prog(lt, 0.1, 0.3)
        if kk > 0:
            tmp = Image.new("RGBA", cd.size, (0, 0, 0, 0))
            kids_bounce(tmp, t, spots, Rr["t0"], 1.0, 70)
            cd.alpha_composite(with_alpha(tmp, clamp(kk * 2)))
    for j, (e, dx, dy, sz, rot) in enumerate(Rr["icons"]):
        kk = prog(lt, 0.12 + j * 0.07, 0.3)
        if kk > 0:
            place(cd, emoji(e, sz), cw / 2 + dx, 330 + dy + 12 * math.sin(t * 5 + j), e_back(kk, 2.5), rot + 5 * math.sin(t * 4 + j))
    if Rr.get("no"):
        kk = prog(lt, 0.45, 0.22)
        if kk > 0:
            place(cd, no_sign(330), cw / 2 - 30, 320, lerp(1.8, 1, e_out(kk)), 0, clamp(kk * 3))
    place(cd, txt(Rr["l1"], PXB, 74, INK), cw / 2, 640)
    kk = prog(lt, 0.45, 0.3)
    if kk > 0:
        place(cd, txt(Rr["l2"], LILITA, 150, Rr["col"], stroke=10, shadow=14), cw / 2, 790,
              lerp(1.6, 1, e_back(kk, 2.4)) * (1 + 0.04 * beat_pulse(t)), -2 + 2 * math.sin(t * 6))
    for j in range(3):
        place(cd, dot_sprite(INK if j <= i else (215, 205, 225), 30 if j == i else 22), cw / 2 + (j - 1) * 56, 905)
    return cd

def s_reasons(t):
    i = min(2, int((t - 5.5) // 2))
    Rr = REASONS[i]
    lt = t - Rr["t0"]
    c = dots_bg(Rr["bg"], Rr["dot"], t, 80)
    draw_particles(c, t, [RAIN_B])
    xin = lerp(W + 600, W / 2, e_back(prog(lt, 0, 0.32), 1.4))
    xout = lerp(0, -W - 200, e_in(prog(lt, 1.82, 0.18)))
    rot = lerp(14, 0, e_out(prog(lt, 0, 0.35))) + 1.2 * math.sin(t * 3)
    place(c, reason_card(t, i, Rr), xin + xout, 990, 1.0, rot)
    place(c, circle_badge(170, B_NAVY, str(i + 1)), xin + xout - 400, 540, e_back(prog(lt, 0.18, 0.3), 2.6) * (1 + 0.06 * beat_pulse(t)), -8)
    return c

# ---------- prueba social 11.5-14 ----------
def fmt(n):
    return f"{n:,}"

def s_proof(t):
    c = gradient((40, 50, 170), (24, 10, 70)).copy()
    for j in range(10):
        x = (j * 263 + 90) % W; y = 220 + (j * 389) % 1450
        tw = 0.5 + 0.5 * math.sin(t * 4 + j * 1.7)
        place(c, sparkle_sprite(B_LIME if j % 2 else WHITE, 60), x, y, 0.4 + 0.6 * tw, 0, 0.35 + 0.5 * tw)
    k = prog(t, 11.55, 0.3)
    place(c, txt("¡Hermosillo ya", LILITA, 104, WHITE, stroke=9, shadow=12), W / 2, 330, e_back(k), -2, clamp(k * 3))
    place(c, txt("nos conoce!", LILITA, 104, B_LIME, stroke=9, shadow=12), W / 2, 445, e_back(prog(t, 11.65, 0.3)), -2, clamp(k * 3))
    for (t0, val, col, lab, y) in ((11.8, DATA["seguidores"], B_OR, "seguidores en Facebook", 690),
                                   (12.55, DATA["visitas"], B_CYAN, "visitas registradas en el salón", 1010)):
        kk = prog(t, t0, 0.85)
        if t >= t0:
            n = int(round(val * e_out(kk)))
            place(c, txt("+" + fmt(n), LILITA, 200, col, stroke=12, shadow=18), W / 2, y,
                  e_back(prog(t, t0, 0.25), 2.2) * (1 + 0.04 * beat_pulse(t)))
            place(c, txt(lab, PXB, 54, WHITE, shadow=5), W / 2, y + 140, 1, 0, clamp(prog(t, t0 + 0.2, 0.2)))
    k3 = prog(t, 13.3, 0.25)
    if k3 > 0:
        lb = label("Las Quintas, Hermosillo", PXB, 48, INK, WHITE, padx=40, pady=14, ow=6, shadow=8)
        place(c, lb, W / 2 + 40, 1360, e_back(k3, 2.2), -2)
        place(c, emoji("📍", 96), W / 2 + 40 - lb.size[0] / 2 - 50, 1350, e_back(k3, 2.4), 8 * math.sin(t * 6))
    return c

# ---------- urgencia 14-17.5 ----------
WEEKENDS = [6, 7, 13, 14, 20, 21, 27, 28]

def s_urgency(t):
    c = gradient((120, 20, 120), (40, 8, 50)).copy()
    for j in range(9):
        x = (j * 263 + 90) % W; y = 200 + (j * 389) % 1500
        tw = 0.5 + 0.5 * math.sin(t * 4 + j * 1.7)
        place(c, sparkle_sprite(B_LIME if j % 2 else WHITE, 60), x, y, 0.4 + 0.6 * tw, 0, 0.35 + 0.5 * tw)
    k = prog(t, 14.05, 0.3)
    l1 = txt("Los fines de semana", PXB, 66, WHITE, shadow=6)
    place(c, l1, W / 2 - 50, 300, e_back(k), 0, clamp(k * 3))
    k2 = prog(t, 14.3, 0.3)
    if k2 > 0:
        place(c, txt("se llenan RÁPIDO", LILITA, 118, B_LIME, stroke=10, shadow=14), W / 2, 430, lerp(1.6, 1, e_back(k2, 2.4)) * (1 + 0.03 * beat_pulse(t)), -2)
        place(c, emoji("⏰", 110), W / 2 - 50 + l1.size[0] / 2 + 75, 292, e_back(k2), 14 * math.sin(t * 22))
    base, gx, gy, cs = calendar_base()
    kc = prog(t, 14.0, 0.35)
    cal = base.copy()
    for i, n in enumerate(WEEKENDS):
        ks = prog(t, 14.4 + i * 0.2, 0.16)
        if ks > 0:
            r_, c_ = (n - 1) // 7, (n - 1) % 7
            place(cal, stamp_sprite(), gx + cs * c_ + cs / 2, gy + 100 + r_ * 104, lerp(2.0, 1.0, e_out(ks)), -12 + (i * 37) % 24, clamp(ks * 3))
    push = 1 + 0.06 * e_inout(prog(t, 16.6, 0.9))
    place(c, cal, W / 2, 925 + lerp(700, 0, e_back(kc, 1.3)), push, lerp(-8, 0, e_out(kc)))
    ks = prog(t, 16.0, 0.22)
    if ks > 0:
        place(c, label("¡Aparta tu fecha HOY!", LILITA, 96, INK, B_LIME, padx=50, pady=18, ow=9, shadow=14, radius=34),
              W / 2, 1445, lerp(2.0, 1.0, e_back(ks, 2.0)) * (1 + 0.04 * beat_pulse(t)), -5)
    return c

# ---------- chat 17.5-20 ----------
@lru_cache(maxsize=2)
def avatar(d_=124):
    im = asset("logo_fb.jpg").resize((d_ * 3, d_ * 3), Image.LANCZOS)
    m = Image.new("L", (d_ * 3, d_ * 3), 0)
    ImageDraw.Draw(m).ellipse((0, 0, d_ * 3 - 1, d_ * 3 - 1), fill=255)
    im.putalpha(m)
    return im.resize((d_, d_), Image.LANCZOS)

@lru_cache(maxsize=2)
def chat_base():
    c = Image.new("RGBA", (W, H), CHATBG + (255,))
    d = ImageDraw.Draw(c)
    r = np.random.default_rng(5)
    for _ in range(70):
        x, y = r.uniform(0, W), r.uniform(0, H); rr = r.uniform(6, 16)
        d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=(226, 217, 206, 255))
    d.rectangle((0, 0, W, 410), fill=WA_DARK + (255,))
    c.alpha_composite(avatar(), (104, 200))
    d.text((58, 262), "‹", font=font(PSB, 90), fill=WHITE, anchor="mm")
    d.text((256, 245), "Allegro Eventos", font=font(PXB, 52), fill=WHITE, anchor="ls")
    d.text((256, 300), "Fiestas Infantiles", font=font(PSB, 38), fill=(220, 245, 238), anchor="ls")
    d.text((256, 345), "en línea", font=font(PSB, 32), fill=(170, 225, 210), anchor="ls")
    return c

def s_chat(t):
    c = chat_base().copy()
    k = prog(t, 17.7, 0.25)
    if k > 0:
        b = bubble("Hola 👋 quiero apartar fecha para la fiesta de mi hijo 🎉", True)
        place(c, b, W - 60, 640 + b.size[1] / 2 - 90, e_back(k, 2.0), 0, 1, anchor="r")
    if 18.2 <= t < 18.75:
        place(c, typing(t), 60, 960, e_back(prog(t, 18.2, 0.2)), 0, 1, anchor="l")
    k2 = prog(t, 18.75, 0.25)
    if k2 > 0:
        b2 = bubble("¡Hola! 🥳 Claro que sí, ¿qué fecha te gustaría?", False)
        place(c, b2, 60, 960 + b2.size[1] / 2 - 50, e_back(k2, 2.0), 0, 1, anchor="l")
    k3 = prog(t, 19.15, 0.25)
    if k3 > 0:
        st = label("¡Así de fácil!", LILITA, 120, WHITE, B_PURP, padx=56, pady=20, ow=10, shadow=16, radius=44)
        place(c, st, W / 2, 1390, lerp(1.8, 1, e_back(k3, 2.2)), -4)
        place(c, emoji("✨", 120), W / 2 + st.size[0] / 2 - 10, 1300, e_back(k3), 10 * math.sin(t * 8))
    return c

# ---------- CTA 20-26 ----------
BURST_END = [Burst(24.0, W / 2, 1900, 90, 2600, 31, (-115, -65)),
             Burst(24.0, -20, 1600, 80, 2400, 32, (-80, -45)),
             Burst(24.0, W + 20, 1600, 80, 2400, 33, (-135, -100))]
BAL_CTA = [(19.8, 90, B_CYAN, 260, 0.75), (20.4, 990, B_LIME, 300, 0.7), (21.3, 140, B_OR, 280, 0.65),
           (22.1, 960, B_RED, 260, 0.75), (23.0, 100, B_NAVY, 300, 0.7), (23.7, 980, B_CYAN, 300, 0.7)]
KIDS_CTA = [(0, WHITE, 140, 1700, 190, 0.0), (2, WHITE, 940, 1700, 200, 0.5)]

@lru_cache(maxsize=2)
def wa_button():
    t = txt(DATA["telefono"], LILITA, 84, WHITE)
    e = emoji("📲", 100)
    gap, padl, padr, pady = 22, 44, 56, 24
    w = padl + e.size[0] + gap + t.size[0] + padr
    h = max(e.size[1], t.size[1]) + pady * 2
    p = pill(w, h, WA, INK, 9, 14).copy()
    p.alpha_composite(e, (padl, int(h / 2 - e.size[1] / 2)))
    p.alpha_composite(t, (padl + e.size[0] + gap, int(h / 2 - t.size[1] / 2)))
    return p

def s_cta(t):
    c = sunburst(B_PURP, (122, 20, 122), t * 0.3, cy=H * 0.42, vig=0.45)
    draw_particles(c, t, [RAIN_A])
    for (t0, x, col, sp, sc) in BAL_CTA:
        tt = t - t0
        if tt > 0:
            place(c, balloon(col), x + 25 * math.sin(tt * 2 + x), H + 250 - sp * tt, sc, 6 * math.sin(tt * 1.7 + x))
    kids_bounce(c, t, KIDS_CTA, 20.0)
    draw_particles(c, t, BURST_END)
    kl = prog(t, 19.95, 0.45)
    place(c, logo3d(900), W / 2, 445, lerp(0.3, 1.0, R.e_elastic(kl)) * (1 + 0.03 * beat_pulse(t)), 1.5 * math.sin(t * 3))
    k1 = prog(t, 20.3, 0.3)
    if k1 > 0:
        place(c, label(DATA["lema"], PBLACK, 42, WHITE, B_RED, padx=32, pady=13, ow=6, shadow=9), W / 2, 690, e_back(k1), -2)
    k2 = prog(t, 20.5, 0.3)
    if k2 > 0:
        place(c, txt("Aparta tu fecha por", PXB, 62, WHITE, shadow=6), W / 2, 800, e_back(k2), 0, clamp(k2 * 3))
        place(c, txt("WhatsApp", LILITA, 136, WHITE, stroke=11, shadow=16), W / 2, 910, e_back(prog(t, 20.6, 0.3), 2.4), -2)
    k3 = prog(t, 20.75, 0.3)
    if k3 > 0:
        btn = wa_button()
        if t > 21.0:
            ph = ((t - 21.0) % 0.5) / 0.5
            place(c, pill(btn.size[0], btn.size[1] - 14, WA, WA, 0, 0), W / 2, 1085, 1 + 0.22 * ph, 0, 0.55 * (1 - ph))
        place(c, btn, W / 2, 1085, e_back(k3, 2.2) * (1 + 0.05 * beat_pulse(t, 21.0)))
    k4 = prog(t, 21.0, 0.3)
    if k4 > 0:
        place(c, emoji("👆", 110), W / 2, 1230 + 14 * abs(math.sin(t * 6.283)), e_back(k4, 2.4))
        ad = label(DATA["direccion"], PSB, 34, WHITE, INK, padx=30, pady=11, ow=0, shadow=0)
        place(c, ad, W / 2 + 28, 1335 + lerp(150, 0, e_back(k4)), 1, 0, clamp(k4 * 3))
        place(c, emoji("📍", 62), W / 2 + 28 - ad.size[0] / 2 - 30, 1330 + lerp(150, 0, e_back(k4)), 1, 0, clamp(k4 * 3))
    k5 = prog(t, 21.15, 0.3)
    if k5 > 0:
        place(c, label(DATA["handle"], PXB, 38, INK, B_LIME, padx=30, pady=11, ow=5, shadow=6), W / 2, 1420 + lerp(150, 0, e_back(k5)), 1, 0, clamp(k5 * 3))
    k6 = prog(t, 24.0, 0.25)
    if k6 > 0:
        st = label("¡Te esperamos!", LILITA, 90, INK, B_LIME, padx=46, pady=15, ow=9, shadow=14, radius=34)
        place(c, st, W / 2, 190, lerp(2.0, 0.8, e_back(k6, 2.0)) * (1 + 0.04 * beat_pulse(t)), -4)
    return c

# ======================= línea de tiempo =======================
SCENES = [(0.0, 2.0, s_hook), (2.0, 4.0, s_logo), (4.0, 5.5, s_intro3), (5.5, 11.5, s_reasons),
          (11.5, 14.0, s_proof), (14.0, 17.5, s_urgency), (17.5, 20.0, s_chat), (20.0, 26.01, s_cta)]
R.SCENES = SCENES  # para que R.whip / R.scene_at usen estas escenas

def camera(t):
    z = 1.0 + 0.025 * beat_pulse(t, 2.0, 10)
    for a, b, _ in SCENES:
        if a <= t < b:
            z += 0.035 * (t - a) / (b - a)
    if 1.5 <= t < 2.0:
        z += 0.25 * e_in(prog(t, 1.55, 0.45))
    if 16.6 <= t < 17.5:
        z += 0.05 * e_in(prog(t, 16.6, 0.9))
    dx = dy = 0.0
    for t0, amp in ((0.0, 26), (0.5, 22), (1.5, 34), (2.0, 20), (16.0, 14), (24.0, 18)):
        if t0 <= t < t0 + 0.35:
            k = math.exp(-(t - t0) * 12)
            dx += amp * k * math.sin(t * 97); dy += amp * k * math.cos(t * 83)
    z = max(z, 1 + 2.2 * max(abs(dx) / W, abs(dy) / H))
    return z, dx, dy

def flash(im, t, T, d, amt=0.8):
    if T <= t < T + d:
        return Image.blend(im, Image.new("RGB", (W, H), WHITE), amt * (1 - prog(t, T, d)))
    return im

def render(fi):
    t = fi / FPS
    im = None
    for T, hz in ((4.0, True), (5.5, True), (14.0, False), (17.5, False)):
        im = im or R.whip(t, T, hz)
    if im is None:
        im = R.scene_at(t)
    rgb = im.convert("RGB")
    if 11.38 <= t < 11.5:
        rgb = Image.blend(rgb, Image.new("RGB", (W, H), WHITE), 0.8 * e_in(prog(t, 11.38, 0.12)))
    rgb = flash(rgb, t, 11.5, 0.12)
    if 19.8 <= t < 20.0:
        k = e_in(prog(t, 19.8, 0.2)); rr = k * 1150
        mask = Image.new("L", (W, H), 0)
        ImageDraw.Draw(mask).ellipse((W / 2 - rr, H / 2 - rr, W / 2 + rr, H / 2 + rr), fill=255)
        rgb = Image.composite(s_cta(20.0).convert("RGB"), rgb, mask)
        ImageDraw.Draw(rgb).ellipse((W / 2 - rr, H / 2 - rr, W / 2 + rr, H / 2 + rr), outline=WHITE, width=int(18 + 20 * k))
    z, dx, dy = camera(t)
    if abs(z - 1) > 0.001 or dx or dy:
        a = 1 / z; cx, cy = W / 2, H / 2
        rgb = rgb.transform((W, H), Image.AFFINE, (a, 0, cx - cx * a - dx * a, 0, a, cy - cy * a - dy * a), resample=Image.BICUBIC)
    rgb = flash(rgb, t, 2.0, 0.13, 0.85)
    rgb = flash(rgb, t, 24.0, 0.1, 0.85)
    return rgb.tobytes()

def cues():
    c = [dict(t=0.0, s="stamp", g=0.5), dict(t=0.5, s="stamp", g=0.45), dict(t=0.9, s="slide", g=0.7),
         dict(t=1.5, s="stamp", g=0.9), dict(t=2.0, s="sparkle", g=0.35), dict(t=2.05, s="pop", g=0.55),
         dict(t=2.9, s="whoosh_s", g=0.45), dict(t=3.9, s="whoosh", g=0.6), dict(t=4.0, s="pop", g=0.5),
         dict(t=4.25, s="whoosh_s", g=0.35), dict(t=4.9, s="pop", g=0.4)]
    for T in (5.5, 7.5, 9.5):
        c += [dict(t=T - 0.1, s="whoosh", g=0.55), dict(t=T + 0.45, s="pop", g=0.5)]
    c += [dict(t=7.95, s="stamp", g=0.4), dict(t=11.38, s="whoosh", g=0.55), dict(t=11.55, s="pop", g=0.45)]
    for i in range(8):
        c.append(dict(t=11.8 + i * 0.1, s="tick", g=0.22, p=-0.2))
        c.append(dict(t=12.55 + i * 0.1, s="tick", g=0.22, p=0.2))
    c += [dict(t=12.65, s="pop", g=0.45), dict(t=13.4, s="pop", g=0.45), dict(t=13.3, s="pop", g=0.35),
          dict(t=13.9, s="whoosh", g=0.6), dict(t=14.3, s="pop", g=0.4)]
    for i in range(8):
        c.append(dict(t=14.4 + i * 0.2, s="tick", g=0.5, p=-0.3 + 0.6 * (i % 2)))
    c += [dict(t=16.0, s="stamp", g=0.7), dict(t=17.4, s="whoosh", g=0.6), dict(t=17.7, s="msg", g=0.55),
          dict(t=18.75, s="msg", g=0.55), dict(t=19.15, s="pop", g=0.5), dict(t=19.8, s="whoosh", g=0.55),
          dict(t=20.0, s="pop", g=0.4), dict(t=20.75, s="ding", g=0.55), dict(t=21.0, s="whoosh_s", g=0.35),
          dict(t=24.0, s="sparkle", g=0.45), dict(t=24.0, s="stamp", g=0.45)]
    return c

if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "cues":
        json.dump(cues(), open(sys.argv[2], "w"))
    elif mode == "frames":
        os.makedirs("check2", exist_ok=True)
        for s in sys.argv[2:]:
            Image.frombytes("RGB", (W, H), render(int(round(float(s) * FPS)))).save(f"check2/f_{float(s):05.2f}.png")
    elif mode == "video":
        from multiprocessing import Pool
        p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                              "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p",
                              "-profile:v", "high", "-movflags", "+faststart", sys.argv[2]], stdin=subprocess.PIPE)
        with Pool(4) as pool:
            for i, fr in enumerate(pool.imap(render, range(NF), chunksize=6)):
                p.stdin.write(fr)
                if i % 150 == 0: print("frame", i, flush=True)
        p.stdin.close(); p.wait(); print("done", sys.argv[2])
