"""KS Studio — 2 reel cho concept váy đen nền đỏ, theo 2 video mẫu TikTok.

  inspo : "the inspos" (thẻ ảnh inspo hiện quanh người mẫu) -> "the pics" -> ảnh cắt nhanh -> 📍 địa điểm
  beat  : giữ 1 ảnh cận có hiệu ứng lấp lánh ~6s, rồi cắt theo nhịp ~0.63s, zoom giật, chớp trắng

Chạy: python3 make_reel_redgown.py <inspo|beat> <img_dir> <inspo_dir> <font_dir> <out.mp4>
"""
import math

import numpy as np
import random
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

W, H, FPS = 1080, 1920, 30
MODE = sys.argv[1]
IMG, INSPO, FONTS, OUT = map(Path, sys.argv[2:6])
SANS = FONTS / "BeVietnamPro-Medium.ttf"

# vị trí mặt (tỉ lệ) của từng ảnh, để cắt cận
FACE = {
    "7795": (0.48, 0.13), "7833": (0.50, 0.23), "7902": (0.48, 0.23), "7910": (0.52, 0.17),
    "7979": (0.48, 0.17), "7984": (0.50, 0.13), "8185": (0.37, 0.40), "8202": (0.50, 0.23),
    "8234": (0.50, 0.30), "8266": (0.40, 0.28),
}
IMGS = {}


def img(k):
    if k not in IMGS:
        IMGS[k] = ImageOps.exif_transpose(Image.open(IMG / f"{k}.jpg")).convert("RGB")
    return IMGS[k]


def crop_box(src_w, src_h, aspect, zoom, cx, cy):
    if src_w / src_h > aspect:
        ch = src_h / zoom
        cw = ch * aspect
    else:
        cw = src_w / zoom
        ch = cw / aspect
    x0 = min(max(cx * src_w - cw / 2, 0), src_w - cw)
    y0 = min(max(cy * src_h - ch / 2, 0), src_h - ch)
    return (x0, y0, x0 + cw, y0 + ch)


def frame_of(k, zoom, cx=None, cy=None):
    im = img(k)
    fx, fy = FACE[k]
    cx = fx if cx is None else cx
    cy = 0.5 if cy is None else cy
    return im.resize((W, H), Image.BILINEAR, box=crop_box(im.width, im.height, W / H, zoom, cx, cy))


def tight(k, zoom):
    fx, fy = FACE[k]
    return frame_of(k, zoom, fx, fy + 0.08)


def text_img(txt, size, color, shadow=False):
    f = ImageFont.truetype(str(SANS), size)
    w = int(f.getlength(txt)) + 40
    lay = Image.new("RGBA", (w, size + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.text((20, 20 + size * 0.8), txt, font=f, fill=color, anchor="ls", stroke_width=1, stroke_fill=color)
    if shadow:
        m = lay.getchannel("A").filter(ImageFilter.GaussianBlur(6))
        out = Image.new("RGBA", lay.size, (0, 0, 0, 0))
        out.paste((0, 0, 0, 110), (0, 0), m)
        out.alpha_composite(lay)
        return out
    return lay


def pin_text(txt, size, color):
    """📍 vẽ tay + chữ."""
    t = text_img(txt, size, color, shadow=True)
    r = int(size * 0.42)
    lay = Image.new("RGBA", (t.width + 2 * r + 10, t.height), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    cx, cy = r + 6, t.height // 2 - 2
    red = (220, 40, 50, 255)
    d.polygon([(cx - r * 0.8, cy), (cx + r * 0.8, cy), (cx, cy + r * 1.6)], fill=red)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=red)
    d.ellipse((cx - r * 0.35, cy - r * 0.35, cx + r * 0.35, cy + r * 0.35), fill=(255, 255, 255, 255))
    lay.alpha_composite(t, (2 * r + 4, 0))
    return lay


def card(name, w):
    im = Image.open(INSPO / name).convert("L").convert("RGB")
    h = int(im.height * w / im.width)
    im = im.resize((w, h), Image.LANCZOS)
    b = 6
    c = Image.new("RGBA", (w + 2 * b, h + 2 * b), (255, 255, 255, 255))
    c.paste(im, (b, b))
    sh = Image.new("RGBA", (c.width + 40, c.height + 40), (0, 0, 0, 0))
    m = Image.new("L", sh.size, 0)
    ImageDraw.Draw(m).rectangle((20, 24, 20 + c.width, 24 + c.height), fill=120)
    sh.paste((0, 0, 0, 255), (0, 0), m.filter(ImageFilter.GaussianBlur(10)))
    sh.alpha_composite(c, (20, 20))
    return sh


def writer():
    return subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
         "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(OUT)], stdin=subprocess.PIPE)


def run_inspo():
    ff = writer()
    put = lambda fr: ff.stdin.write(fr.convert("RGB").tobytes())
    # 1) the inspos: ảnh nền zoom chậm + 4 thẻ inspo hiện dần
    cards = [  # (file, width, x, y, appear_s)
        ("lean.png", 250, 50, 300, 0.5),
        ("blazer.png", 230, 780, 240, 0.5),
        ("twirl.png", 240, 60, 1300, 1.0),
        ("arms.png", 230, 790, 1230, 1.0),
    ]
    cards = [(card(f, w), x, y, t) for f, w, x, y, t in cards]
    lbl = text_img("the inspos", 54, (255, 255, 255, 255), shadow=True)
    dur = 4.833
    n = int(round(dur * FPS))
    bg = frame_of("7795", 1.0).convert("RGBA")
    for i in range(n):
        t = i / FPS
        fr = bg.copy()
        for c, x, y, at in cards:
            if t >= at:
                fr.alpha_composite(c, (x, y))
        fr.alpha_composite(lbl, ((W - lbl.width) // 2, 880))
        put(fr)
    # 2) the pics
    pics = text_img("the pics", 54, (255, 255, 255, 255), shadow=True)
    # mốc cắt lấy đúng theo video mẫu (khớp nhạc)
    marks = [4.833, 6.067, 6.867, 7.6, 8.5, 9.2, 10.433, 11.633]
    keys = ["8185", "7902", "7979", "7910", "8202", "7984", "8266"]
    overs = [pics, None, None, None, None, None, pin_text("KS Studio, Anaheim", 44, (255, 255, 255, 255))]
    total = dur
    done = n
    for j, (k, over) in enumerate(zip(keys, overs)):
        n = int(round(marks[j + 1] * FPS)) - done
        done += n
        d = n / FPS
        base = frame_of(k, 1.0).convert("RGBA")
        for i in range(n):
            fr = base.copy()
            if over is not None:
                fr.alpha_composite(over, ((W - over.width) // 2, 300))
            put(fr)
        total += d
    ff.stdin.close()
    ff.wait()
    print("done", OUT, f"{total:.1f}s")


def glint(size):
    """Ngôi sao 4 cánh phát sáng."""
    s = size
    lay = Image.new("RGBA", (s * 2, s * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    c = s
    d.polygon([(c, 0), (c + s * 0.12, c - s * 0.12), (2 * s, c), (c + s * 0.12, c + s * 0.12),
               (c, 2 * s), (c - s * 0.12, c + s * 0.12), (0, c), (c - s * 0.12, c - s * 0.12)],
              fill=(255, 255, 255, 255))
    glow = lay.filter(ImageFilter.GaussianBlur(s * 0.15))
    out = Image.new("RGBA", lay.size, (0, 0, 0, 0))
    out.alpha_composite(glow)
    out.alpha_composite(glow)
    out.alpha_composite(lay)
    return out


def warp(im, amp, blur, phase):
    """Méo sóng + nhoè chuyển động (giống hiệu ứng chuyển cảnh trong mẫu)."""
    small = im.resize((W // 2, H // 2), Image.BILINEAR)
    a = np.asarray(small)
    h, w = a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    dx = (amp * np.sin(yy / 70.0 + phase) + amp * 0.3 * np.sin(yy / 30.0 + phase * 1.7)).astype(np.int32)
    dy = (amp * 0.4 * np.sin(xx / 80.0 + phase)).astype(np.int32)
    out = a[np.clip(yy + dy, 0, h - 1), np.clip(xx + dx, 0, w - 1)]
    o = Image.fromarray(out)
    if blur:
        o = o.filter(ImageFilter.BoxBlur(blur))
    return o.resize((W, H), Image.BILINEAR)


def zoom(im, s):
    if s <= 1.001:
        return im
    cw, ch = W / s, H / s
    return im.resize((W, H), Image.BILINEAR, box=((W - cw) / 2, (H - ch) / 2, (W + cw) / 2, (H + ch) / 2))


def run_beat():
    ff = writer()
    put = lambda fr: ff.stdin.write(fr.convert("RGB").tobytes())
    random.seed(7)
    # 1) giữ ảnh cận 6s + lấp lánh
    hold = 7.133
    G = glint(46)
    spots = [(random.uniform(0.15, 0.85), random.uniform(0.12, 0.7), random.uniform(0, 6.28),
              random.uniform(0.5, 1.1)) for _ in range(9)]
    n = int(round(hold * FPS))
    for i in range(n):
        t = i / FPS
        fr = tight("8266", 1.15 + 0.12 * t / hold).convert("RGBA")
        if i < 4:
            fr = Image.blend(fr, Image.new("RGBA", (W, H), (255, 255, 255, 255)), 0.6 * (1 - i / 4))
        for x, y, ph, sc in spots:
            a = max(0.0, math.sin(t * 3.2 + ph))
            if a < 0.05:
                continue
            g = G.resize((max(2, int(G.width * sc * a)),) * 2, Image.BILINEAR)
            fr.alpha_composite(g, (int(x * W - g.width / 2), int(y * H - g.height / 2)))
        put(fr)
    # 2) cắt theo nhịp: mốc lấy đúng theo video mẫu
    marks = [7.133, 7.733, 8.333, 9.033, 9.6, 10.3, 10.9, 11.533, 12.167, 12.767, 13.4, 14.067,
             14.667, 15.3, 15.933, 16.567, 17.167, 17.833, 18.133]
    cuts = [("7795", 1), ("7795", 2.0), ("7833", 1), ("7902", 1), ("7902", 2.4), ("7910", 1),
            ("7979", 1), ("7979", 1.9), ("7984", 1), ("7984", 1.8), ("8185", 1), ("8185", 1.6),
            ("8202", 1), ("8202", 1.8), ("8234", 1), ("8234", 1.6), ("7833", 3.0), ("8266", 1)]
    total = hold
    done = n
    prev = fr.convert("RGB")
    for j, (k, z) in enumerate(cuts):
        n = int(round(marks[j + 1] * FPS)) - done
        done += n
        base = frame_of(k, 1.0) if z == 1 else tight(k, z)
        for i in range(n):
            s = 1.0 + 0.14 * max(0.0, 1 - i / 8) ** 2      # zoom-out về 1.0
            cur = zoom(base, s)
            if i == 0:      # frame 1: trộn ảnh cũ/mới, méo mạnh + nhoè
                out = warp(Image.blend(prev, cur, 0.6), 18, 7, j * 1.3)
            elif i == 1:    # frame 2: ảnh mới, méo nhẹ
                out = warp(cur, 8, 3, j * 1.3 + 0.8)
            else:
                out = cur
            put(out)
        prev = zoom(base, 1.0)
        total += n / FPS
    ff.stdin.close()
    ff.wait()
    print("done", OUT, f"{total:.1f}s")


if __name__ == "__main__":
    run_inspo() if MODE == "inspo" else run_beat()
