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
        y = self.y
        for lay, s in self.items:   # chữ hiện ngay, không fade
            fr.alpha_composite(lay, ((W - lay.width) // 2, y - 70))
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
    "htl": "htl_boxibo.jpg",
    "mannequin": "mannequin_front.jpg",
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
# Cắt cảnh mỗi 2s, chọn đúng khoảnh khắc có hành động.
# (kind, clip, in, dur, inset_photo|None, inset_angle, inset_label, pop_at)
TIMELINE = [
    ("bts", "015359", 1.5, 2.0, "htl", -4, "HOÀNG THÙY LINH  ·  MV BO XÌ BO", 0.0),   # mẫu quay mặt khoe makeup
    ("bts", "015359", 7.5, 2.0, "mannequin", 3, "SEWN IN OUR ATELIER", 0.0),           # cúi nhìn áo hoa
    ("bts", "005322", 3.5, 2.0, None, 0, None, 0),                                      # ekip dựng set
    ("bts", "013929", 24.6, 2.0, None, 0, None, 0),                                     # photographer sửa tóc
    ("bts", "014055", 6.0, 2.0, None, 0, None, 0),                                      # photographer nằm sàn chụp
    ("bts", "014021", 19.0, 2.0, "recline", 3, None, 0.9),                              # mẫu đổi dáng -> ảnh final bật ra
    ("end", None, 0, 2.5, "stand", 0),
]

CAPTIONS = [
    Caption([([("r", "Her iconic look in")], 60),
             ([("s", "Bo Xì Bo")], 96),
             ([("r", "— we rebuilt it from scratch")], 50)], 0.0, 2.0, 1330),
    Caption([([("m", "01  ·  THE DRESS")], 32),
             ([("i", "hand-sewn by KS")], 74)], 2.0, 4.0, 1400),
    Caption([([("m", "02  ·  THE SET")], 32),
             ([("i", "built by our crew")], 74)], 4.0, 6.0, 1400),
    Caption([([("m", "03  ·  MAKEUP & STYLING")], 32),
             ([("i", "every strand, by KS")], 74)], 6.0, 8.0, 1400),
    Caption([([("m", "04  ·  THE SHOOT")], 32),
             ([("i", "on the floor for the angle")], 66)], 8.0, 10.0, 1400),
    Caption([([("r", "The result?")], 60),
             ([("i", "Magazine-ready.")], 74)], 10.0, 12.0, 1420),
]
CHAPTERS = []
CHAP_LAYERS = [(a, b, soft_shadow_text([("m", t)], 30)) for a, b, t in CHAPTERS]


def draw_chapters(fr, t):
    for a, b, lay in CHAP_LAYERS:
        if a <= t < b:
            al = ease((t - a) / 0.25) * ease((b - t) / 0.15)
            fr.alpha_composite(with_alpha(lay, al), (10, 120))


def still_frames(name, dur, zoom, pan):
    im = ImageOps.exif_transpose(Image.open(IMG / name)).convert("RGB")
    src = ImageOps.fit(im, (int(W * 1.2), int(H * 1.2)), Image.LANCZOS, centering=(0.5, 0.45))
    base = min(src.width / W, src.height / H)
    for i in range(int(round(dur * FPS))):
        p = i / (dur * FPS)
        z = zoom[0] + (zoom[1] - zoom[0]) * p
        cw, ch = W * base / z, H * base / z
        cx = pan[0] + (pan[2] - pan[0]) * p
        cy = pan[1] + (pan[3] - pan[1]) * p
        x0, y0 = (src.width - cw) * cx, (src.height - ch) * cy
        yield src.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch))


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
    L["htl"] = polaroid(P["htl"], 470, 330, -4)
    L["htllab"] = soft_shadow_text([("m", "ORIGINAL  ·  HOÀNG THÙY LINH")], 22,
                                   color_override=(70, 52, 84), shadow=False)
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
                    p = 1.0
                    if p > 0:
                        fr.alpha_composite(with_alpha(L[key], p), (int(x), int(y + (1 - p) * dy)))
                put("logo", W - L["logo"].width - 40, 50, 0, 0)
                put("kicker", 10, 120, 0)
                put("name1", -20, 980, 0)
                put("name2", 20, 1180, 0)
                put("mono", 0, 1640, 0)
                put("cta", 0, 1700, 0)
                put("htl", 40, 300, 0)
                put("htllab", 40, 300 + L["htl"].height - 50, 0)
                # mở màn từ trắng
                if False:
                    fr = Image.blend(fr.convert("RGB"), Image.new("RGB", (W, H), WHITE), 1 - tl / 0.25).convert("RGBA")
                ff.stdin.write(fr.convert("RGB").tobytes())
                fi_global += 1
            t0 += dur
            continue

        inset = None
        if kind == "bts" and seg[4]:
            big = seg[7] > 0
            inset = polaroid(P[seg[4]], 860 if big else 560, 1000 if big else 400, seg[5])
            lab = soft_shadow_text([("m", seg[6])], 28) if seg[6] else None
        gen = read_clip(clip, ss, dur)
        for i, fr in enumerate(gen):
            tl = i / FPS
            t = t0 + tl
            fr = fr.convert("RGBA")
            fr.alpha_composite(LOGO_SMALL, (W - LOGO_SMALL.width - 28, 70))
            if inset is not None and tl >= seg[7]:
                p = back_out((tl - seg[7]) / 0.25)
                sc = 0.85 + 0.15 * p
                cw, ch = int(inset.width * sc), int(inset.height * sc)
                c2 = inset.resize((cw, ch), Image.BILINEAR)
                if seg[7] > 0:
                    cx, cy = (W - cw) // 2, int(H * 0.36 - ch / 2)
                else:   # ảnh nhỏ góc trên, không che mặt mẫu
                    cx, cy = (20 if seg[5] < 0 else W - cw - 20), 150
                fr.alpha_composite(c2, (cx, cy))
                if lab is not None:
                    fr.alpha_composite(lab, (cx + (cw - lab.width) // 2, cy + ch - 45))
            # flash trắng rất ngắn khi ảnh final bật ra
            if inset is not None and seg[7] > 0 and seg[7] <= tl < seg[7] + 0.1:
                fr = Image.blend(fr.convert("RGB"), Image.new("RGB", (W, H), WHITE), 0.6 * (1 - (tl - seg[7]) / 0.1)).convert("RGBA")
            fr.alpha_composite(GRAD)
            for c in CAPTIONS:
                c.draw(fr, t)
            draw_chapters(fr, t)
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
