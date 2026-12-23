"""Animasi Natal loop: mistletoe + kado. 4K UHD (16:9), 30 fps, 15 detik, tanpa audio."""
import glob, math, os, random, subprocess, sys
from PIL import Image, ImageDraw, ImageFilter

W, H = int(os.getenv("LEBAR", 3840)), int(os.getenv("TINGGI", 2160))
FPS, DETIK = 30, 15
N = FPS * DETIK
random.seed(7)

def muat(path, maks_w, maks_h):
    im = Image.open(path).convert("RGBA")
    if im.getchannel("A").getextrema()[0] == 255:
        print(f"PERINGATAN: {path} tidak transparan")
    im = im.crop(im.getchannel("A").getbbox())
    s = min(maks_w / im.width, maks_h / im.height)
    if s > 1:
        print(f"PERINGATAN: {path} diperbesar {s:.1f}x, bisa terlihat pecah")
    return im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)

def latar():
    atas, bawah = (8, 20, 46), (24, 54, 92)          # biru malam
    g = Image.new("RGB", (1, H))
    for y in range(H):
        t = y / (H - 1)
        g.putpixel((0, y), tuple(round(a + (b - a) * t) for a, b in zip(atas, bawah)))
    bg = g.resize((W, H)).convert("RGBA")
    salju = Image.new("RGBA", (W, H))
    ImageDraw.Draw(salju).ellipse((-W * .2, H * .84, W * 1.2, H * 1.5), fill=(232, 240, 250, 255))
    bg.alpha_composite(salju.filter(ImageFilter.GaussianBlur(H * .004)))
    return bg

def titik(r, warna, blur):
    p = int(blur * 3) + 2
    im = Image.new("RGBA", (2 * (r + p), 2 * (r + p)))
    ImageDraw.Draw(im).ellipse((p, p, p + 2 * r, p + 2 * r), fill=warna)
    return im.filter(ImageFilter.GaussianBlur(blur))

def tempel(dasar, im, x, y):
    lapis = Image.new("RGBA", dasar.size)
    lapis.paste(im, (round(x), round(y)))
    dasar.alpha_composite(lapis)

def kecil(dasar, im, x, y):
    x, y = round(x - im.width / 2), round(y - im.height / 2)
    sx, sy = max(0, -x), max(0, -y)
    if sx < im.width and sy < im.height and x < W and y < H:
        dasar.alpha_composite(im, (max(0, x), max(0, y)), (sx, sy))

file_mistletoe = "gambar/mistletoe.png"
file_kado = sorted(glob.glob("gambar/kado*.png"))
if not os.path.exists(file_mistletoe) or not file_kado:
    sys.exit("Taruh gambar/mistletoe.png dan gambar/kado1.png, kado2.png, dst.")

mistletoe = muat(file_mistletoe, W * .24, H * .42)
slot = W * .84 / len(file_kado)
kado = [muat(f, min(slot * .85, W * .22), H * .34) for f in file_kado]

# poros ayunan = tengah atas mistletoe
R = int(math.hypot(mistletoe.width / 2, mistletoe.height)) + 4
kanvas = Image.new("RGBA", (2 * R, 2 * R))
kanvas.paste(mistletoe, (R - mistletoe.width // 2, R))

bg = latar()
bokeh = [(random.random() * W, random.random() * H * .75, random.random() * 6.28,
          titik(random.randint(H // 110, H // 45), (255, 205, 110, 110), H * .008))
         for _ in range(35)]
flake = [titik(max(1, round(H * r)), (255, 255, 255, a), H * r * .4)
         for r, a in ((.0016, 150), (.003, 200), (.005, 230))]
salju = [(random.random() * W, random.random(), random.random() * 6.28, k)
         for k in (0, 1, 2) for _ in range((130, 80, 30)[k])]

os.makedirs("hasil", exist_ok=True)
ff = subprocess.Popen(
    ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
     "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264",
     "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p",
     "-movflags", "+faststart", "hasil/natal_loop.mp4"], stdin=subprocess.PIPE)

for i in range(N):
    t = i / N                      # 0..1, semua gerak kembali ke awal (loop mulus)
    w = 2 * math.pi * t
    f = bg.copy()
    for x, y, fase, s in bokeh:
        kecil(f, s, x + math.sin(w + fase) * W * .006, y + math.cos(w * 2 + fase) * H * .008)
    for x, y, fase, k in salju:
        yy = ((y + t * (k + 1)) % 1) * (H * 1.1) - H * .05
        kecil(f, flake[k], x + math.sin(w * 3 + fase) * W * .008, yy)
    putar = kanvas.rotate(math.sin(w * 3) * 6, resample=Image.BICUBIC)
    tempel(f, putar, W / 2 - R, -R - H * .01)
    for j, im in enumerate(kado):
        lompat = max(0, math.sin(w * 5 - j * 1.3))
        cx = W * .08 + slot * (j + .5)
        tempel(f, im, cx - im.width / 2, H * .92 - im.height - lompat * H * .035)
    ff.stdin.write(f.convert("RGB").tobytes())
    if i % 45 == 0:
        print(f"frame {i}/{N}", flush=True)

ff.stdin.close()
if ff.wait():
    sys.exit("ffmpeg gagal")
print("Selesai: hasil/natal_loop.mp4")
