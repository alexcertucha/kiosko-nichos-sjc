"""Reel Allegro v8 (final): la v7 con la foto nueva del salón con mesas (mesas.jpg).
La v7 es la v6 reproducida un 13% más lenta (26 s -> 30 s) para que se lean mejor los textos.
Las escenas siguen en el tiempo de la v6; render() convierte el tiempo de salida al de la v6.
26 s, 1080x1920 @30fps. Misma línea de tiempo y música que la v3/v4.
Reutiliza render.py (utilitarios) y render2.py (escenas de marca).
  python3 render8.py frames 2.5 6.0 ...  |  python3 render8.py cues cues8.json  |  python3 render8.py video out.mp4
  música: REEL_DUR=26 REEL_STRETCH=1.1538462 python3 music3.py cues8.json  (cues en el tiempo de la v6)
"""
import sys, os, json, math, subprocess
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw
import render as R
import render2 as R2
from render import (W, H, FPS, LILITA, PBLACK, PXB, PSB, INK, WHITE, clamp, prog, e_out, e_in, e_inout, e_back, lerp,
                    beat_pulse, txt, emoji, place, label, card, circle_badge, Burst, Rain, draw_particles)
from render2 import (B_OR, B_LIME, B_GREEN, B_NAVY, B_PURP, B_RED, B_CYAN, DATA, logo3d, kids_bounce)

SALON = os.environ.get("REEL_SALON", "/tmp/claude-0/s/962267432072/scratchpad/media/salon/")
DUR = 26.0
DUR_OUT = float(os.environ.get("REEL_DUR_OUT", "30"))   # duración final (más lenta)
SPEED = DUR / DUR_OUT                    # 26/30: cada segundo de salida avanza 0.867 s de la v6
NF = int(DUR_OUT * FPS)
CLAIM = "¡El más grande e interactivo!"
DATA["lema"] = CLAIM          # el cierre (render2.s_cta) muestra este texto bajo el logo

# ---------- material real ----------
@lru_cache(maxsize=12)
def photo(name):
    return Image.open(SALON + f"prep/{name}.jpg").convert("RGB")

@lru_cache(maxsize=12)
def blurred(name, tint, amt):
    im = Image.open(SALON + f"prep/{name}_blur.jpg").convert("RGB")
    return Image.blend(im, Image.new("RGB", (W, H), tint), amt).convert("RGBA")

def shot(name, lt, dur, f0, f1, z0=1.0, z1=1.1):
    """Ken Burns: f0/f1 = (fx, fy) foco inicial/final en fracciones de la foto; z = zoom."""
    im = photo(name)
    w, h = im.size
    k = clamp(lt / dur)
    k = 0.5 * k + 0.5 * e_inout(k)  # movimiento casi constante, suave en los extremos
    z = lerp(z0, z1, k)
    fx, fy = lerp(f0[0], f1[0], k), lerp(f0[1], f1[1], k)
    vw, vh = W / z, H / z
    cx = clamp(fx * w, vw / 2, w - vw / 2)
    cy = clamp(fy * h, vh / 2, h - vh / 2)
    a = 1 / z
    return im.transform((W, H), Image.AFFINE, (a, 0, cx - W / 2 * a, 0, a, cy - H / 2 * a), resample=Image.BICUBIC).convert("RGBA")

@lru_cache(maxsize=4)
def band_src(name, x0, x1, y0, y1):
    """recorte de la foto original (sin escalar a cubrir) con el mismo color que prep/."""
    from PIL import ImageEnhance
    im = Image.open(SALON + f"{name}.jpg").convert("RGB")
    im = ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.14)).enhance(1.06)
    w, h = im.size
    return im.crop((round(x0 * w), round(y0 * h), round(x1 * w), round(y1 * h)))

def band_shot(name, lt, dur, box, cy=700, z0=1.0, z1=1.05, pan=0.0):
    """toma abierta: la foto apaisada como franja a todo el ancho, con la misma foto desenfocada de fondo."""
    c = blurred(name, (40, 10, 50), 0.45).copy()
    src = band_src(name, *box)
    k = clamp(lt / dur); k = 0.5 * k + 0.5 * e_inout(k)
    z = lerp(z0, z1, k)
    bw, bh = W, round(W * src.size[1] / src.size[0])
    sw, sh = src.size[0] / z, src.size[1] / z
    sx = (src.size[0] - sw) / 2 + pan * (k - 0.5) * (src.size[0] - sw)
    sy = (src.size[1] - sh) / 2
    a = sw / bw
    band = src.transform((bw, bh), Image.AFFINE, (a, 0, sx, 0, a, sy), resample=Image.BICUBIC)
    sh_ = Image.new("RGBA", (bw, bh + 80), (0, 0, 0, 0))
    from PIL import ImageFilter
    ImageDraw.Draw(sh_).rectangle((0, 40, bw, bh + 40), fill=(0, 0, 0, 150))
    sh_ = sh_.filter(ImageFilter.GaussianBlur(22))
    c.alpha_composite(sh_, (0, round(cy - bh / 2 - 40 + 14)))
    c.paste(band, (0, round(cy - bh / 2)))
    d = ImageDraw.Draw(c)
    d.rectangle((0, round(cy - bh / 2) - 6, W, round(cy - bh / 2)), fill=WHITE)
    d.rectangle((0, round(cy + bh / 2), W, round(cy + bh / 2) + 6), fill=WHITE)
    return c

@lru_cache(maxsize=80)
def vframe(i):
    i = max(1, min(71, i))
    return Image.open(SALON + f"vid/f_{i:03d}.jpg").convert("RGBA")

@lru_cache(maxsize=4)
def shade(top=True, strength=170, span=620, color=INK):
    """degradado para legibilidad del texto sobre fotos."""
    a = np.zeros((H, 1), np.float32)
    y = np.arange(H, dtype=np.float32)[:, None]
    a = np.clip((span - y) / span, 0, 1) if top else np.clip((y - (H - span)) / span, 0, 1)
    a = (a ** 1.6 * strength).astype(np.uint8)
    img = np.zeros((H, W, 4), np.uint8)
    img[..., :3] = color
    img[..., 3] = np.repeat(a, W, axis=1)
    return Image.fromarray(img, "RGBA")

# ---------- 2-4 s: logo sobre el video de la resbaladilla ----------
BURST_LOGO = [Burst(2.0, W / 2, 470, 130, 1800, 41), Burst(2.0, -20, 1300, 60, 2300, 42, (-80, -40)),
              Burst(2.0, W + 20, 1300, 60, 2300, 43, (-140, -100))]

def s_logo(t):
    lt = t - 2.0
    c = vframe(1 + int(lt * 30 * 1.07 + 4)).copy()
    c.alpha_composite(shade(True, 190, 760, (60, 10, 70)))
    c.alpha_composite(shade(False, 150, 420, (60, 10, 70)))
    draw_particles(c, t, BURST_LOGO)
    k = e_back(prog(t, 2.0, 0.25))
    place(c, label("¡Mejor celébralo en", PBLACK, 50, WHITE, B_PURP, padx=40, pady=14, ow=6, shadow=8), W / 2, 250, k, -2)
    kl = prog(t, 2.0, 0.45)
    place(c, logo3d(920), W / 2, 470, lerp(0.25, 1.0, R.e_elastic(kl)) * (1 + 0.035 * beat_pulse(t)),
          lerp(-12, 0, e_out(kl)) + 1.5 * math.sin(t * 3))
    k2 = prog(t, 2.75, 0.3)
    if k2 > 0:
        place(c, label("¡El salón más", PBLACK, 60, WHITE, B_RED, padx=40, pady=14, ow=7, shadow=10),
              W / 2 + lerp(800, 0, e_back(k2)), 1335, 1 + 0.03 * beat_pulse(t), -2)
    k3 = prog(t, 2.95, 0.3)
    if k3 > 0:
        place(c, label("GRANDE e INTERACTIVO!", LILITA, 84, INK, B_LIME, padx=40, pady=12, ow=8, shadow=12, radius=30),
              W / 2 - lerp(900, 0, e_back(k3)), 1462, 1 + 0.03 * beat_pulse(t + 0.25), 2)
    return c

# ---------- 5.5-11.5 s: razones con fotos reales ----------
REASONS = [
    dict(t0=5.5, l1="El salón más", l2="GRANDE", col=B_PURP,
         shots=[("mesas", (0.24, 0.5), (0.70, 0.5), 1.0, 1.04), ("torre", (0.45, 0.62), (0.45, 0.4), 1.02, 1.1)]),
    dict(t0=7.5, l1="El más", l2="INTERACTIVO", col=B_RED,
         shots=[("trampolin_ninos", (0.5, 0.62), (0.5, 0.5), 1.0, 1.1), ("BAND:carritos", (0.17, 0.87), (0.2, 1.0), 1.0, 1.06)]),
    dict(t0=9.5, l1="Juegos para", l2="TODAS LAS EDADES", col=B_OR,
         shots=[("casita", (0.45, 0.5), (0.5, 0.47), 1.0, 1.1), ("cuerdas", (0.5, 0.45), (0.5, 0.33), 1.0, 1.1)],
         tags=["Para los más peques", "Para los más grandes"]),
]

def reason_panel(t, i, Rr):
    lt = t - Rr["t0"]
    cw, chh = 900, 330
    cd = card(cw, chh).copy()
    place(cd, txt(Rr["l1"], PXB, 62, INK), cw / 2, 95)
    kk = prog(lt, 0.4, 0.3)
    if kk > 0:
        t2 = txt(Rr["l2"], LILITA, 140, Rr["col"], stroke=10, shadow=13)
        fit = min(1.0, 830 / t2.size[0])          # textos largos se ajustan al ancho de la tarjeta
        place(cd, t2, cw / 2, 228, fit * lerp(1.6, 1, e_back(kk, 2.4)) * (1 + 0.04 * beat_pulse(t)),
              -2 + 2 * math.sin(t * 6))
    return cd

def s_reasons(t):
    i = min(2, int((t - 5.5) // 2))
    Rr = REASONS[i]
    lt = t - Rr["t0"]
    shots = Rr["shots"]
    seg = 2.0 / len(shots)
    j = min(len(shots) - 1, int(lt // seg))
    name, f0, f1, z0, z1 = shots[j]
    if name.startswith("BAND:"):
        c = band_shot(name[5:], lt - j * seg, seg, (f0[0], f0[1], f1[0], f1[1]), 690, z0, z1)
    else:
        c = shot(name, lt - j * seg, seg, f0, f1, z0, z1)
    c.alpha_composite(shade(False, 200, 820))
    c.alpha_composite(shade(True, 120, 360))
    yin = lerp(560, 0, e_back(prog(lt, 0.05, 0.32), 1.5))
    place(c, reason_panel(t, i, Rr), W / 2, 1315 + yin, 1.0, lerp(6, 0, e_out(prog(lt, 0.05, 0.35))) + 0.8 * math.sin(t * 3))
    place(c, circle_badge(150, B_NAVY, str(i + 1)), W / 2 - 410, 1155 + yin, e_back(prog(lt, 0.18, 0.3), 2.6) * (1 + 0.06 * beat_pulse(t)), -8)
    # puntos de progreso arriba
    for q in range(3):
        place(c, R.dot_sprite(WHITE if q <= i else (150, 140, 160), 30 if q == i else 22), W / 2 + (q - 1) * 56, 1545 + yin)
    if "tags" in Rr:                    # etiqueta por foto (edades)
        kt = prog(lt - j * seg, 0.05, 0.25)
        if kt > 0:
            place(c, label(Rr["tags"][j], PBLACK, 50, INK, B_LIME, padx=36, pady=14, ow=6, shadow=10),
                  W / 2, 330, e_back(kt, 2.4) * (1 + 0.03 * beat_pulse(t)), -3 if j == 0 else 3)
    if j > 0 and lt - j * seg < 0.08:   # destello en el corte de foto
        c = Image.blend(c.convert("RGB"), Image.new("RGB", (W, H), WHITE), 0.55 * (1 - (lt - j * seg) / 0.08)).convert("RGBA")
    return c

# ---------- 14-17 s: "¡Y MUCHO MÁS!" (recorrido con etiquetas) ----------
MONTAGE = [(14.0, "VIDEO", "Resbaladillas", B_CYAN, None, None, 1.0, 1.06),
           (14.75, "pinata", "Piñatas", B_OR, (0.48, 0.6), (0.52, 0.52), 1.1, 1.17),
           (15.5, "DECO", "Decoración temática", B_PURP, None, None, 1.06, 1.0)]
MONTAGE_END = 17.0
# recorrido por la decoración: cuadros de deco/ (segundos 0.8 a 6.0 del video de la mesa), acelerado
DECO_START = int(os.environ.get("REEL_DECO_START", "6"))    # primer cuadro (≈ segundo 1.0 del video)
DECO_SPEED = 2.6

@lru_cache(maxsize=60)
def dframe(i):
    import glob
    n = len(glob.glob(SALON + "deco/f_*.jpg"))
    return Image.open(SALON + f"deco/f_{max(1, min(n, i)):04d}.jpg").convert("RGB")

def dshot(lt, z):
    """recorrido acelerado por la decoración (cuadros nítidos, sin promediar)."""
    im = dframe(DECO_START + int(round(lt * 30 * DECO_SPEED))).convert("RGBA")
    if z <= 1.001:
        return im
    a = 1 / z
    return im.transform((W, H), Image.AFFINE, (a, 0, W / 2 - W / 2 * a, 0, a, H / 2 - H / 2 * a), resample=Image.BICUBIC)

def vshot(lt, z):
    """cuadro del video de la resbaladilla con zoom centrado."""
    im = vframe(18 + int(lt * 30 * 1.4))
    if z <= 1.001:
        return im.copy()
    a = 1 / z
    return im.transform((W, H), Image.AFFINE, (a, 0, W / 2 - W / 2 * a, 0, a, H / 2 - H / 2 * a), resample=Image.BICUBIC)

def s_montage(t):
    for n_, (t0, name, lab, col, f0, f1, z0, z1) in enumerate(MONTAGE):
        t1 = MONTAGE[n_ + 1][0] if n_ + 1 < len(MONTAGE) else MONTAGE_END
        if t0 <= t < t1 or n_ == len(MONTAGE) - 1:
            break
    lt, dur = t - t0, t1 - t0
    zp = 1 + 0.10 * (1 - e_out(prog(lt, 0, 0.35)))   # golpe de zoom al entrar
    if name == "VIDEO":
        c = vshot(lt, lerp(z0, z1, lt / dur) * zp)
    elif name == "DECO":
        c = dshot(lt, lerp(z0, z1, e_out(clamp(lt / dur))) * (1 + 0.6 * (zp - 1)))
    else:
        c = shot(name, lt, dur, f0, f1, z0 * zp, z1)
    deco = name == "DECO"
    c.alpha_composite(shade(True, 110 if deco else 150, 520))
    c.alpha_composite(shade(False, 130 if deco else 170, 640))
    kt = prog(t, 14.0, 0.25)
    place(c, label("¡Y MUCHO MÁS!", LILITA, 84, INK, B_LIME, padx=44, pady=12, ow=8, shadow=12, radius=30), W / 2, 300,
          e_back(kt, 2.2) * (1 + 0.03 * beat_pulse(t)), -3)
    kl = prog(lt, 0.08, 0.25)
    if kl > 0:
        lb = label(lab, LILITA, 96, WHITE, col, padx=46, pady=16, ow=9, shadow=14, radius=36)
        s0 = min(1.7, 0.98 * W / lb.size[0])          # que la entrada no se salga de la pantalla
        place(c, lb, W / 2, 1380, lerp(s0, 1, e_back(kl, 2.2)), 3 if n_ % 2 else -3)
    for q in range(3):
        place(c, R.dot_sprite(WHITE if MONTAGE[q][0] <= t else (150, 140, 160), 22), W / 2 + (q - 1) * 46, 1500)
    if lt < 0.07 and t0 > 14.0:
        c = Image.blend(c.convert("RGB"), Image.new("RGB", (W, H), WHITE), 0.6 * (1 - lt / 0.07)).convert("RGBA")
    return c

# ---------- fondos reales para las escenas de marca de la v2 ----------
def _gradient_real(c1, c2):
    if c1 == (40, 50, 170):      # prueba social
        return blurred("mesas", (26, 30, 110), 0.72)
    return blurred("torre", (90, 14, 96), 0.74)   # urgencia

def _sunburst_real(*a, **k):
    return blurred("carritos", (110, 16, 112), 0.70).copy()

R2.gradient = _gradient_real
R2.sunburst = _sunburst_real

def s_proof(t):
    return R2.s_proof(t)

def s_urgency(t):
    return R2.s_urgency(t - 3.0)          # 17-20 s (3 s = 6 tiempos: el pulso queda en fase)

def s_cta(t):
    return R2.s_cta(t)

SCENES = [(0.0, 2.0, R2.s_hook), (2.0, 4.0, s_logo), (4.0, 5.5, R2.s_intro3), (5.5, 11.5, s_reasons),
          (11.5, 14.0, s_proof), (14.0, 17.0, s_montage), (17.0, 20.0, s_urgency), (20.0, 26.01, s_cta)]
R.SCENES = SCENES

def camera(t):
    z = 1.0 + 0.022 * beat_pulse(t, 2.0, 10)
    for a, b, f in SCENES:
        if a <= t < b and f not in (s_reasons, s_montage, s_logo):
            z += 0.03 * (t - a) / (b - a)
    if 1.5 <= t < 2.0:
        z += 0.25 * e_in(prog(t, 1.55, 0.45))
    if 19.1 <= t < 20.0:
        z += 0.05 * e_in(prog(t, 19.1, 0.9))
    dx = dy = 0.0
    for t0, amp in ((0.0, 26), (0.5, 22), (1.5, 34), (2.0, 20), (19.0, 14), (24.0, 18)):
        if t0 <= t < t0 + 0.35:
            kk = math.exp(-(t - t0) * 12)
            dx += amp * kk * math.sin(t * 97); dy += amp * kk * math.cos(t * 83)
    z = max(z, 1 + 2.2 * max(abs(dx) / W, abs(dy) / H))
    return z, dx, dy

def render(fi):
    t = fi / FPS * SPEED
    im = None
    for T, hz in ((4.0, True), (5.5, True), (7.5, True), (9.5, True), (14.0, False), (17.0, False)):
        im = im or R.whip(t, T, hz)
    if im is None:
        im = R.scene_at(t)
    rgb = im.convert("RGB")
    if 11.38 <= t < 11.5:
        rgb = Image.blend(rgb, Image.new("RGB", (W, H), WHITE), 0.8 * e_in(prog(t, 11.38, 0.12)))
    rgb = R2.flash(rgb, t, 11.5, 0.12)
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
    rgb = R2.flash(rgb, t, 2.0, 0.13, 0.85)
    rgb = R2.flash(rgb, t, 24.0, 0.1, 0.85)
    return rgb.tobytes()

def cues():
    c = [dict(t=0.0, s="stamp", g=0.5), dict(t=0.5, s="stamp", g=0.45), dict(t=0.9, s="slide", g=0.7),
         dict(t=1.5, s="stamp", g=0.9), dict(t=2.0, s="sparkle", g=0.35), dict(t=2.05, s="pop", g=0.55),
         dict(t=2.75, s="whoosh_s", g=0.45), dict(t=2.95, s="whoosh_s", g=0.4), dict(t=3.9, s="whoosh", g=0.6), dict(t=4.0, s="pop", g=0.5),
         dict(t=4.25, s="whoosh_s", g=0.35), dict(t=4.9, s="pop", g=0.4)]
    for T in (5.5, 7.5, 9.5):
        c += [dict(t=T - 0.1, s="whoosh", g=0.55), dict(t=T + 0.4, s="pop", g=0.5)]
    c += [dict(t=6.5, s="whoosh_s", g=0.4), dict(t=8.5, s="whoosh_s", g=0.4), dict(t=7.9, s="stamp", g=0.4),
          dict(t=11.38, s="whoosh", g=0.55), dict(t=11.55, s="pop", g=0.45)]
    for i in range(8):
        c.append(dict(t=11.8 + i * 0.1, s="tick", g=0.22, p=-0.2))
        c.append(dict(t=12.55 + i * 0.1, s="tick", g=0.22, p=0.2))
    c += [dict(t=12.65, s="pop", g=0.45), dict(t=13.4, s="pop", g=0.45), dict(t=13.3, s="pop", g=0.35),
          dict(t=13.9, s="whoosh", g=0.6), dict(t=14.05, s="pop", g=0.45)]
    for T in (14.0, 14.75, 15.5):
        if T > 14.0: c.append(dict(t=T - 0.05, s="whoosh_s", g=0.5))
        c.append(dict(t=T + 0.1, s="pop", g=0.45, p=0.2))
    c += [dict(t=15.55, s="sparkle", g=0.4), dict(t=15.8, s="whoosh", g=0.3)]
    c += [dict(t=16.9, s="whoosh", g=0.6), dict(t=17.3, s="pop", g=0.4)]
    for i in range(8):
        c.append(dict(t=17.4 + i * 0.2, s="tick", g=0.5, p=-0.3 + 0.6 * (i % 2)))
    c += [dict(t=19.0, s="stamp", g=0.7), dict(t=19.8, s="whoosh", g=0.55), dict(t=20.0, s="pop", g=0.4),
          dict(t=20.75, s="ding", g=0.55), dict(t=21.0, s="whoosh_s", g=0.35),
          dict(t=24.0, s="sparkle", g=0.45), dict(t=24.0, s="stamp", g=0.45)]
    return c

if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "cues":
        json.dump(cues(), open(sys.argv[2], "w"))
    elif mode == "frames":
        os.makedirs("check8", exist_ok=True)
        for s in sys.argv[2:]:
            Image.frombytes("RGB", (W, H), render(int(round(float(s) * FPS)))).save(f"check8/f_{float(s):05.2f}.png")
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
