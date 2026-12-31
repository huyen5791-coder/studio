"""KS Studio — 2 reel cho concept váy đen nền đỏ, theo 2 video mẫu TikTok.

  inspo : "the inspos" (thẻ ảnh inspo hiện quanh người mẫu) -> "the pics" -> ảnh cắt nhanh -> 📍 địa điểm
  beat  : giữ 1 ảnh cận có hiệu ứng lấp lánh ~6s, rồi cắt theo nhịp ~0.63s, zoom giật, chớp trắng

Chạy: python3 make_reel_redgown.py <inspo|beat> <img_dir> <inspo_dir> <font_dir> <out.mp4>
"""
import math
import os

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
    x = 20
    for ch in txt:  # chữ đậm, khoảng cách chữ khít như mẫu
        d.text((x, 20 + size * 0.8), ch, font=f, fill=color, anchor="ls", stroke_width=2, stroke_fill=color)
        x += f.getlength(ch) - size * 0.045
    if shadow:
        m = lay.getchannel("A").filter(ImageFilter.GaussianBlur(6))
        out = Image.new("RGBA", lay.size, (0, 0, 0, 0))
        out.paste((0, 0, 0, 110), (0, 0), m)
        out.alpha_composite(lay)
        return out
    return lay


def pin_text(txt, size, color):
    """📍 vẽ tay + chữ."""
    t = text_img(txt, size, color)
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
    return im.convert("RGBA")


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
        ("lean.png", 260, 80, 470, 0.4),
        ("blazer.png", 260, 690, 250, 0.6),
        ("twirl.png", 250, 190, 1300, 0.8),
        ("arms.png", 250, 680, 1150, 1.2),
    ]
    cards = [(card(f, w), x, y, t) for f, w, x, y, t in cards]
    lbl = text_img("the inspos", 52, (255, 255, 255, 255))
    dur = 4.833
    n = int(round(dur * FPS))
    bts = os.environ.get("BTS")  # video hậu trường (đã chuyển HDR->SDR, 1080x1920, 30fps)
    if bts:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", bts, "-frames:v", str(n), "-f", "rawvideo",
                              "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
        fsz = W * H * 3
        bgs = [Image.frombytes("RGB", (W, H), raw[k * fsz:(k + 1) * fsz]).convert("RGBA") for k in range(n)]
    else:
        bgs = [frame_of("7795", 1.0).convert("RGBA")] * n
    for i in range(n):
        t = i / FPS
        fr = bgs[i].copy()
        for c, x, y, at in cards:
            if t >= at:
                fr.alpha_composite(c, (x, y))
        fr.alpha_composite(lbl, ((W - lbl.width) // 2, 920))
        put(fr)
    # 2) the pics
    pics = text_img("the pics", 52, (255, 255, 255, 255))
    # mốc cắt lấy đúng theo video mẫu (khớp nhạc)
    marks = [4.833, 6.067, 6.867, 7.6, 8.5, 9.2, 10.433, 11.633]
    keys = ["8185", "7902", "7979", "7910", "8202", "7984", "8266"]
    overs = [pics, None, None, None, None, None, pin_text("KS Studio, Anaheim", 42, (255, 255, 255, 255))]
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
                fr.alpha_composite(over, ((W - over.width) // 2, 280))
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


KO = None


def lyric_sprites(ko, en, diamond):
    """Tách từng ký tự thành sprite để hiện lần lượt / bay tung ra."""
    fko = ImageFont.truetype(str(FONTS / "NotoSansKR.ttf"), 54)
    fko.set_variation_by_axes([500])
    fen = ImageFont.truetype(str(FONTS / "PlayfairDisplay-Italic%5Bwght%5D.ttf"), 50)
    fen.set_variation_by_axes([700])
    out = []
    for txt, f, y in ((ko, fko, 905), (en, fen, 985)):
        w = f.getlength(txt)
        x = (W - w) / 2
        for k, ch in enumerate(txt):
            cw = f.getlength(ch)
            if ch.strip():
                im = Image.new("RGBA", (int(cw) + 24, 100), (0, 0, 0, 0))
                ImageDraw.Draw(im).text((12, 72), ch, font=f, fill=(255, 255, 255, 255), anchor="ls")
                gl = im.filter(ImageFilter.GaussianBlur(5))
                spr = Image.new("RGBA", im.size, (0, 0, 0, 0))
                spr.paste((40, 20, 30, 120), (0, 0), gl.getchannel("A"))
                spr.alpha_composite(im)
                out.append((spr, x - 12, y - 72, k / max(1, len(txt) - 1)))
            x += cw
        if diamond and f is fko:
            d = glint(16)
            out.append((d, x + 6, y - 50, 1.0))
    return out


def draw_lyric(fr, sp, t, dur, scatter):
    for k, (im, x, y, order) in enumerate(sp):
        appear = 0.05 + order * 0.55
        if t < appear:
            continue
        a = min(1.0, (t - appear) / 0.12)
        if not scatter and t > dur:
            a *= max(0.0, 1 - (t - dur) / 0.15)
        img_ = im
        px, py = x, y
        if scatter and t > dur:  # chữ bay tung theo vòng cung
            u = t - dur
            rnd = random.Random(k * 31 + 7)
            cx, cy = W / 2, 960
            r0 = math.hypot(x - cx, y - cy) + 20
            ang0 = math.atan2(y - cy, x - cx)
            ang = ang0 + u * (1.6 + rnd.random()) * (1 if rnd.random() > 0.5 else -1)
            r = r0 + u * (420 + 300 * rnd.random())
            px, py = cx + r * math.cos(ang), cy + r * 0.8 * math.sin(ang)
            img_ = im.rotate(u * rnd.uniform(-260, 260), expand=True, resample=Image.BILINEAR)
            a *= max(0.0, 1 - u / 1.1)
        if a <= 0.02:
            continue
        if a < 1:
            img_ = img_.copy()
            img_.putalpha(img_.getchannel("A").point(lambda v: int(v * a)))
        fr.alpha_composite(img_, (int(px), int(py)))


FL = None


def flare(strength):
    """Loé sáng xanh-trắng (lens flare) như lúc đổi câu trong mẫu."""
    global FL
    if FL is None:
        yy, xx = np.mgrid[0:H, 0:W]
        cx, cy = 0.44 * W, 0.47 * H
        d = np.hypot(xx - cx, (yy - cy) * 1.1)
        core = np.exp(-(d / 70) ** 2)
        halo = np.exp(-(d / 330) ** 2)
        streak = np.exp(-((yy - cy) / 10) ** 2) * np.exp(-((xx - cx) / 420) ** 2)
        a = np.clip(core * 1.0 + halo * 0.55 + streak * 0.7, 0, 1)
        rgb = np.zeros((H, W, 4), np.float32)
        rgb[..., 0] = 170 + 85 * core
        rgb[..., 1] = 200 + 55 * core
        rgb[..., 2] = 255
        rgb[..., 3] = a * 255
        FL = rgb
    arr = FL.copy()
    arr[..., 3] *= strength
    return Image.fromarray(arr.astype(np.uint8), "RGBA")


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
    # 1) giữ ảnh cận + lời bài hát (tiếng Hàn + dịch tiếng Anh), y như mẫu
    hold = 7.133
    G = glint(30)
    spots = [(random.uniform(0.15, 0.85), random.uniform(0.15, 0.65), random.uniform(0, 6.28),
              random.uniform(0.4, 0.9)) for _ in range(7)]
    LINES = [  # (bắt đầu, kết thúc, tiếng Hàn, tiếng Anh, có kim cương)
        (0.05, 1.45, "거울아 거울아", "\u201cMirror, mirror!\u201d", True),
        (1.60, 3.05, "세상에서", "\u201cIn this whole world\u201d", False),
        (3.25, 5.15, "누가 제1 예쁘지", "\u201cWho\u2019s prettier than me?\u201d", False),
    ]
    sprites = [lyric_sprites(ko, en, dia) for _, _, ko, en, dia in LINES]
    FLASH = [0.0, 1.5, 3.2]
    base_hold = frame_of("8266", 1.6, 0.42, 0.27)
    n = int(round(hold * FPS))
    for i in range(n):
        t = i / FPS
        fr = zoom(base_hold, 1.0 + 0.08 * t / hold)
        # nhoè + loé sáng lúc đổi câu
        fl = max([max(0.0, 1 - abs(t - f0 - 0.12) / 0.22) for f0 in FLASH])
        if t < 0.3:
            fr = Image.blend(fr.filter(ImageFilter.GaussianBlur(40 * (1 - t / 0.3))),
                             Image.new("RGB", (W, H), (255, 255, 255)), 0.75 * (1 - t / 0.3))
        elif fl > 0:
            fr = fr.filter(ImageFilter.GaussianBlur(6 * fl))
        fr = fr.convert("RGBA")
        if fl > 0:
            fr.alpha_composite(flare(fl))
        for x, y, ph, sc in spots:
            a_ = max(0.0, math.sin(t * 3.0 + ph))
            if a_ < 0.1:
                continue
            g = G.resize((max(2, int(G.width * sc * a_)),) * 2, Image.BILINEAR)
            fr.alpha_composite(g, (int(x * W - g.width / 2), int(y * H - g.height / 2)))
        for (t0, t1, *_), sp in zip(LINES, sprites):
            last = sp is sprites[-1]
            if t < t0 or (t > t1 + 0.15 and not last) or t > 6.4:
                continue
            draw_lyric(fr, sp, t - t0, t1 - t0, last)
        put(fr)
    # 2) cắt theo nhịp: mốc lấy đúng theo video mẫu
    marks = [7.133, 7.733, 8.333, 9.033, 9.6, 10.3, 10.9, 11.533, 12.167, 12.767, 13.4, 14.067,
             14.667, 15.3, 15.933, 16.567, 17.167, 17.833, 18.133]
    cuts = [("7795", 1), ("7795", 2.0), ("7833", 1), ("7902", 1), ("7902", 2.4), ("7910", 1),
            ("7979", 1), ("7979", 1.9), ("7984", 1), ("7984", 1.8), ("8185", 1), ("8185", 1.6),
            ("8202", 1), ("8202", 1.8), ("8234", 1), ("8234", 1.6), ("7833", 3.0), ("8266", 1)]
    total = hold
    done = n
    prev = zoom(base_hold, 1.08)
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
