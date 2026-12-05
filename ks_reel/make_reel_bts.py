"""KS Studio — reel BTS concept Hoàng Thùy Linh (the lotus concept).

Nhịp dựng theo video mẫu: cảnh hậu trường (video thật) -> ảnh final bật
ra trong khung trắng kiểu polaroid trên nền BTS làm mờ -> cảnh BTS tiếp.
Chữ tiếng Anh, font theo bộ nhận diện KS: Bodoni (logo), script tím
(tên concept), italic serif, mono cho nhãn nhỏ. Không dùng nền đặc.

Chạy: python3 make_reel_bts.py <bts_proxy_dir> <img_dir> <font_dir> <out.mp4>
"""
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

W, H, FPS = 1080, 1920, 30
BTS, IMG, FONTS, OUT = map(Path, sys.argv[1:5])

# ---- Bộ nhận diện (lấy từ poster the lotus concept) ----
WHITE = (255, 255, 255)
LILAC = (214, 186, 245)
VIOLET = (106, 44, 158)
ONYX = (28, 22, 30)
PAPER = (247, 244, 238)


def F(name, size, var=None):
    f = ImageFont.truetype(str(FONTS / name), size)
    if var:
        try:
            f.set_variation_by_axes(var)
        except Exception:
            pass
    return f


BODONI = "BodoniModa%5Bopsz,wght%5D.ttf"
BODONI_IT = "BodoniModa-Italic%5Bopsz,wght%5D.ttf"
SCRIPT = "GreatVibes-Regular.ttf"
MONO = "SpaceMono-Regular.ttf"


def style(kind, size):
    if kind == "r":
        return F(BODONI, size, [28, 500]), WHITE
    if kind == "i":
        return F(BODONI_IT, size, [28, 500]), LILAC
    if kind == "s":
        return F(SCRIPT, size), LILAC
    if kind == "m":
        return F(MONO, size), WHITE
    raise ValueError(kind)


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def back_out(t):
    t = max(0.0, min(1.0, t))
    c = 1.6
    return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2


def soft_shadow_text(runs, size, color_override=None, shadow=True, tracking=0):
    """runs: [(kind, text)] -> RGBA 1 dòng, bóng mềm (không nền đặc)."""
    parts, tw, asc, desc = [], 0, 0, 0
    for kind, text in runs:
        sz = int(size * (1.35 if kind == "s" else 1.0))
        f, col = style(kind, sz)
        if color_override:
            col = color_override
        a, d = f.getmetrics()
        w = f.getlength(text) + tracking * len(text)
        parts.append((f, text, col, w))
        tw += w
        asc, desc = max(asc, a), max(desc, d)
    pad = 70
    lay = Image.new("RGBA", (int(tw) + 2 * pad, asc + desc + 2 * pad), (0, 0, 0, 0))
    mask = Image.new("L", lay.size, 0)
    d, dm = ImageDraw.Draw(lay), ImageDraw.Draw(mask)
    x = pad
    for f, text, col, w in parts:
        if tracking:
            for ch in text:
                d.text((x, pad + asc), ch, font=f, fill=col + (255,), anchor="ls")
                dm.text((x, pad + asc), ch, font=f, fill=255, anchor="ls")
                x += f.getlength(ch) + tracking
        else:
            d.text((x, pad + asc), text, font=f, fill=col + (255,), anchor="ls")
            dm.text((x, pad + asc), text, font=f, fill=255, anchor="ls")
            x += w
    out = Image.new("RGBA", lay.size, (0, 0, 0, 0))
    if shadow:
        wide = mask.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(24))
        tight = mask.filter(ImageFilter.GaussianBlur(4))
        out.paste((20, 10, 26, 140), (0, 0), wide)
        sh2 = Image.new("RGBA", lay.size, (12, 6, 16, 0))
        sh2.putalpha(tight.point(lambda v: int(v * 0.85)))
        out.alpha_composite(sh2, (0, 3))
    out.alpha_composite(lay)
    return out


def with_alpha(im, a):
    if a >= 0.999:
        return im
    im = im.copy()
    im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
    return im


class Caption:
    """lines: [(runs, size)]; mỗi dòng fade + trượt lên lần lượt."""

    def __init__(self, lines, start, end, y, gap=1.0, stagger=0.2):
        self.items = [(soft_shadow_text(r, s), s) for r, s in lines]
        self.start, self.end, self.y, self.gap, self.stagger = start, end, y, gap, stagger

    def draw(self, fr, t):
        if not (self.start <= t <= self.end):
            return
        out = ease((self.end - t) / 0.3)
        y = self.y
        for i, (lay, s) in enumerate(self.items):
            p = (t - self.start - i * self.stagger) / 0.45
            a = ease(p) * out
            if a > 0:
                dy = int((1 - ease(p)) * 30)
                fr.alpha_composite(with_alpha(lay, a), ((W - lay.width) // 2, y + dy - 70))
            y += int(s * 1.25 * self.gap)


# ---- Logo KS (dựng lại theo logo: K & S Bodoni chồng nhau + "Studio") ----
def ks_logo(color, scale=1.0, shadow=False):
    s = scale
    lay = Image.new("RGBA", (int(320 * s), int(330 * s)), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    fk = F(BODONI, int(200 * s), [96, 500])
    fs = F(BODONI, int(200 * s), [96, 500])
    fst = F(BODONI, int(58 * s), [28, 400])
    d.text((int(40 * s), int(190 * s)), "K", font=fk, fill=color + (255,), anchor="ls")
    d.text((int(130 * s), int(235 * s)), "S", font=fs, fill=color + (255,), anchor="ls")
    d.text((int(160 * s), int(305 * s)), "Studio", font=fst, fill=color + (255,), anchor="ms")
    if not shadow:
        return lay
    m = lay.getchannel("A").filter(ImageFilter.GaussianBlur(12))
    out = Image.new("RGBA", lay.size, (0, 0, 0, 0))
    out.paste((15, 8, 20, 150), (0, 0), m)
    out.alpha_composite(lay)
    return out


# ---- Ảnh final ----
P = {
    "stand": "mcp-Google_Drive-blob-1796463004065-ex9g9l.jpg",
    "close": "mcp-Google_Drive-blob-1796463003427-761oud.jpg",
    "arms": "mcp-Google_Drive-blob-1796463005046-v4mstc.jpg",
    "sit": "mcp-Google_Drive-blob-1796463006041-z24vq0.jpg",
    "recline": "mcp-Google_Drive-blob-1796463006714-jgmkvc.jpg",
    "floor": "mcp-Google_Drive-blob-1796463009997-pj0m24.jpg",
    "liehair": "mcp-Google_Drive-blob-1796463009196-onh9um.jpg",
}


def polaroid(name, max_w, max_h, angle):
    im = ImageOps.exif_transpose(Image.open(IMG / name)).convert("RGB")
    im.thumbnail((max_w, max_h), Image.LANCZOS)
    b, bb = 22, 22
    card = Image.new("RGBA", (im.width + 2 * b, im.height + b + bb), PAPER + (255,))
    card.paste(im, (b, b))
    card = card.rotate(angle, Image.BICUBIC, expand=True)
    sh = card.getchannel("A").filter(ImageFilter.GaussianBlur(26))
    out = Image.new("RGBA", (card.width + 80, card.height + 80), (0, 0, 0, 0))
    out.paste((0, 0, 0, 150), (40, 58), sh)
    out.alpha_composite(card, (40, 40))
    return out


# ---- Đọc video BTS ----
def read_clip(name, ss, dur):
    p = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-ss", str(ss), "-i", str(BTS / f"{name}.mp4"),
         "-t", str(dur), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        stdout=subprocess.PIPE)
    n = int(round(dur * FPS))
    last = None
    for _ in range(n):
        buf = p.stdout.read(W * H * 3)
        if len(buf) < W * H * 3:
            yield last
            continue
        last = Image.frombytes("RGB", (W, H), buf)
        yield last
    p.stdout.close()
    p.wait()


def blur_bg(fr):
    small = fr.resize((W // 8, H // 8), Image.BILINEAR).filter(ImageFilter.GaussianBlur(4))
    big = small.resize((W, H), Image.BILINEAR)
    return Image.blend(big, Image.new("RGB", (W, H), ONYX), 0.35)


# ---- Kịch bản ----
# ("bts", clip, in_point, dur)  |  ("card", clip_bg, in_point, dur, photo, angle)
TIMELINE = [
    ("bts", "015359", 2.6, 3.2),
    ("bts", "005344", 1.5, 2.0),
    ("bts", "012932", 0.6, 1.8),
    ("card", "012932", 2.4, 1.7, "stand", -3),
    ("bts", "013929", 24.5, 2.6),
    ("bts", "014021", 3.0, 1.8),
    ("card", "014021", 4.8, 1.7, "recline", 3),
    ("bts", "014055", 6.5, 2.0),
    ("card", "014055", 8.5, 1.7, "liehair", -2),
    ("bts", "015023", 1.0, 1.8),
    ("card", "015023", 2.8, 1.6, "sit", 2),
    ("bts", "015501", 1.0, 1.5),
    ("card", "015501", 2.5, 1.6, "close", -2),
    ("end", None, 0, 3.6, "stand", 0),
]

CAPTIONS = [
    Caption([([("m", "THE LOTUS CONCEPT  ·  KS STUDIO")], 30),
             ([("r", "Ever wanted to be")], 66),
             ([("s", "Hoàng Thùy Linh")], 92),
             ([("r", "for a day?")], 66)],
            0.25, 5.1, 1150, gap=1.05),
    Caption([([("r", "Real set. Real light.")], 62),
             ([("i", "Real magic.")], 70)],
            5.35, 6.95, 1300),
    Caption([([("r", "Not every studio gives you")], 58),
             ([("i", "a user manual")], 70),
             ([("i", "for your beauty")], 70),
             ([("r", "like KS does")], 58)],
            8.8, 13.0, 1180),
    Caption([([("r", "From a paper backdrop…")], 60)], 14.9, 16.75, 1330),
    Caption([([("r", "…to "), ("i", "your magazine cover")], 62)], 16.85, 18.45, 1500),
    Caption([([("r", "Signs you've found")], 60),
             ([("i", "the studio")], 72),
             ([("r", "that makes you glow")], 60)],
            18.6, 24.9, 1440),
]


def end_card(t_local, dur, photo_name):
    """Kết: bố cục như poster — người mẫu bên phải, chữ bên trái."""
    im = ImageOps.exif_transpose(Image.open(IMG / P[photo_name])).convert("RGB")
    z = 1.0 + 0.04 * (t_local / dur)
    ph = int(H * z)
    pw = int(im.width * ph / im.height)
    photo = im.resize((pw, ph), Image.BILINEAR)
    bgcol = photo.getpixel((40, 40))
    fr = Image.new("RGB", (W, H), bgcol)
    x0 = 330 - (pw - int(im.width * H / im.height)) // 2
    y0 = (H - ph) // 2 + 170
    mask = Image.new("L", (pw, ph), 255)
    md = ImageDraw.Draw(mask)
    for i in range(260):
        md.line((i, 0, i, ph), fill=int(255 * ease(i / 260)))
    for j in range(200):
        md.line((0, j, pw, j), fill=0 if j == 0 else min(255, int(255 * ease(j / 200))))
    fr.paste(photo, (x0, y0), mask)
    return fr.convert("RGBA")


def build_end_layers():
    L = {}
    L["kicker"] = soft_shadow_text([("i", "the lotus concept")], 64, color_override=VIOLET, shadow=False)
    L["name1"] = soft_shadow_text([("s", "Hoàng")], 170, color_override=VIOLET, shadow=False)
    L["name2"] = soft_shadow_text([("s", "Thùy Linh")], 170, color_override=VIOLET, shadow=False)
    L["mono"] = soft_shadow_text([("m", "MAKEUP  ·  STYLING  ·  PHOTO")], 34,
                                 color_override=(70, 52, 84), shadow=False)
    L["cta"] = soft_shadow_text([("m", "BOOK YOUR CONCEPT  →  KS STUDIO")], 30,
                                color_override=(70, 52, 84), shadow=False)
    L["logo"] = ks_logo(ONYX, 0.75)
    return L


def main():
    end_layers = build_end_layers()
    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
         "-movflags", "+faststart", str(OUT)],
        stdin=subprocess.PIPE)
    t0 = 0.0
    fi_global = 0
    for seg in TIMELINE:
        kind, clip, ss, dur = seg[:4]
        n = int(round(dur * FPS))
        if kind == "end":
            for i in range(n):
                tl = i / FPS
                t = t0 + tl
                fr = end_card(tl, dur, seg[4])
                L = end_layers

                def put(key, x, y, delay, dy=24):
                    p = ease((tl - delay) / 0.6)
                    if p > 0:
                        fr.alpha_composite(with_alpha(L[key], p), (int(x), int(y + (1 - p) * dy)))
                put("logo", W - L["logo"].width - 40, 50, 0.1, 0)
                put("kicker", 10, 120, 0.2)
                put("name1", -20, 980, 0.45)
                put("name2", 20, 1180, 0.7)
                put("mono", 0, 1640, 1.0)
                put("cta", 0, 1700, 1.3)
                # mở màn từ trắng
                if tl < 0.25:
                    fr = Image.blend(fr.convert("RGB"), Image.new("RGB", (W, H), WHITE), 1 - tl / 0.25).convert("RGBA")
                ff.stdin.write(fr.convert("RGB").tobytes())
                fi_global += 1
            t0 += dur
            continue

        card = polaroid(P[seg[4]], 820, 1020, seg[5]) if kind == "card" else None
        for i, fr in enumerate(read_clip(clip, ss, dur)):
            tl = i / FPS
            t = t0 + tl
            if kind == "card":
                bg = blur_bg(fr).convert("RGBA")
                p = back_out(tl / 0.38)
                sc = 0.82 + 0.18 * p
                sc *= 1.0 + 0.03 * (tl / dur)  # zoom rất nhẹ
                cw, ch = int(card.width * sc), int(card.height * sc)
                c2 = card.resize((cw, ch), Image.BILINEAR)
                bg.alpha_composite(with_alpha(c2, ease(tl / 0.2)), ((W - cw) // 2, int(H * 0.36 - ch / 2)))
                fr = bg
            else:
                fr = fr.convert("RGBA")
                # logo nhỏ góc phải trên khung BTS
                fr.alpha_composite(LOGO_SMALL, (W - LOGO_SMALL.width - 28, 70))
            # flash trắng rất ngắn khi ảnh final bật ra
            if kind == "card" and tl < 0.1:
                fr = Image.blend(fr.convert("RGB"), Image.new("RGB", (W, H), WHITE), 0.6 * (1 - tl / 0.1)).convert("RGBA")
            fr.alpha_composite(GRAD)
            for c in CAPTIONS:
                c.draw(fr, t)
            ff.stdin.write(fr.convert("RGB").tobytes())
            fi_global += 1
        t0 += dur
    ff.stdin.close()
    ff.wait()
    print("done", OUT, f"{t0:.1f}s")


def _grad():
    import numpy as np
    a = np.zeros((H, W), dtype="uint8")
    ys = np.arange(H)
    v = np.clip((ys - H * 0.5) / (H * 0.5), 0, 1) ** 1.5 * 120
    a[:] = v[:, None].astype("uint8")
    g = Image.new("RGBA", (W, H), (18, 10, 24, 0))
    g.putalpha(Image.fromarray(a))
    return g


GRAD = _grad()
LOGO_SMALL = ks_logo(WHITE, 0.42, shadow=True)

if __name__ == "__main__":
    main()
