"""Prepara el material del salón para render3.py.
Uso: python3 prep_salon.py /ruta/salon/
La carpeta debe tener las fotos (casita, torre, salon_mesas, mesas (v8), decoracion_minions, pinata,
trampolin_ninos, cuerdas, carritos .jpg), video.mp4 (la resbaladilla, vertical)
y, para la v5 y la v6, pastel.mp4 (la mesa del pastel con su decoración).
Crea prep/ (fotos con color y fondos desenfocados) y vid/ (cuadros del video a 1080x1920).
"""
import sys, os, glob, subprocess
from PIL import Image, ImageEnhance, ImageFilter
D = sys.argv[1].rstrip("/") + "/"
W, H = 1080, 1920
os.makedirs(D + "prep", exist_ok=True)
os.makedirs(D + "vid", exist_ok=True)
subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", D + "video.mp4", "-vf",
                "scale=1080:1920:flags=lanczos,unsharp=5:5:0.6,eq=saturation=1.12:contrast=1.04",
                "-q:v", "2", D + "vid/f_%03d.jpg"], check=True)
if os.path.exists(D + "pastel.mp4"):   # v5: tramo del pastel (segundos 8.4 a 10.6 del video)
    os.makedirs(D + "pastel", exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", "8.4", "-t", "2.2", "-i", D + "pastel.mp4",
                    "-vf", "scale=1080:1920:flags=lanczos,unsharp=5:5:0.7,eq=saturation=1.12:contrast=1.04",
                    "-q:v", "2", D + "pastel/f_%04d.jpg"], check=True)
    os.makedirs(D + "deco", exist_ok=True)   # v6: recorrido por la decoración (segundos 0.8 a 6.0)
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", "0.8", "-t", "5.2", "-i", D + "pastel.mp4",
                    "-vf", "scale=1080:1920:flags=lanczos,unsharp=5:5:0.6,eq=saturation=1.12:contrast=1.04",
                    "-q:v", "2", D + "deco/f_%04d.jpg"], check=True)
for f in sorted(glob.glob(D + "*.jpg")):
    n = os.path.basename(f)[:-4]
    im = Image.open(f).convert("RGB")
    im = ImageEnhance.Color(im).enhance(1.14)
    im = ImageEnhance.Contrast(im).enhance(1.06)
    s = max(W / im.size[0], H / im.size[1])
    cov = im.resize((round(im.size[0] * s), round(im.size[1] * s)), Image.LANCZOS)
    cov.save(D + f"prep/{n}.jpg", quality=95)
    x0, y0 = (cov.size[0] - W) // 2, (cov.size[1] - H) // 2
    bl = (cov.crop((x0, y0, x0 + W, y0 + H)).resize((W // 6, H // 6), Image.BILINEAR)
          .filter(ImageFilter.GaussianBlur(6)).resize((W, H), Image.BICUBIC))
    bl.save(D + f"prep/{n}_blur.jpg", quality=92)
    print(n, im.size, "->", cov.size)
