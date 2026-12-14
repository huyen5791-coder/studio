"""KS Studio — 2 reel cho khách Xuân Mai: concept đỏ (áo dài) và trắng (len). Chọn bằng biến môi trường CONCEPT=red|white.

Theo video mẫu: nền đen, 2 khung cạnh nhau (trái: hậu trường đang chạy,
phải: ảnh thành phẩm cùng dáng), nhãn phía trên, tên concept phía dưới;
sau đó chuyển sang ảnh final full màn hình. Chữ tiếng Anh, font KS,
chữ hiện ngay (không fade), mỗi cảnh ~2s, tổng < 15s.

Chạy: python3 make_reel_xuanmai.py <bts_proxy_dir> <img_dir> <font_dir> <out.mp4>
"""
import os
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

W, H, FPS = 1080, 1920, 30
BTS, IMG, FONTS, OUT = map(Path, sys.argv[1:5])

WHITE, LILAC, VIOLET, ONYX = (255, 255, 255), (214, 186, 245), (106, 44, 158), (28, 22, 30)
BODONI = FONTS / "BodoniModa%5Bopsz,wght%5D.ttf"
BODONI_IT = FONTS / "BodoniModa-Italic%5Bopsz,wght%5D.ttf"
SCRIPT = FONTS / "GreatVibes-Regular.ttf"
MONO = FONTS / "SpaceMono-Regular.ttf"


def F(path, size, axes=None):
    f = ImageFont.truetype(str(path), size)
    if axes:
        try:
            f.set_variation_by_axes(axes)
        except Exception:
            pass
    return f


def text_layer(text, font, color, tracking=0, shadow=False):
    w = int(font.getlength(text) + tracking * len(text)) + 40
    a, d = font.getmetrics()
    lay = Image.new("RGBA", (w, a + d + 40), (0, 0, 0, 0))
    dr = ImageDraw.Draw(lay)
    x = 20
    for ch in text if tracking else [text]:
        dr.text((x, 20 + a), ch, font=font, fill=color + (255,), anchor="ls")
        x += font.getlength(ch) + tracking
    if shadow:
        m = lay.getchannel("A").filter(ImageFilter.GaussianBlur(10))
        out = Image.new("RGBA", lay.size, (0, 0, 0, 0))
        out.paste((10, 5, 14, 170), (0, 0), m)
        out.alpha_composite(lay)
        return out
    return lay


def ks_logo(color, s):
    lay = Image.new("RGBA", (int(320 * s), int(330 * s)), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    f = F(BODONI, int(200 * s), [96, 500])
    d.text((int(40 * s), int(190 * s)), "K", font=f, fill=color + (255,), anchor="ls")
    d.text((int(130 * s), int(235 * s)), "S", font=f, fill=color + (255,), anchor="ls")
    d.text((int(160 * s), int(305 * s)), "Studio", font=F(BODONI, int(58 * s), [28, 400]),
           fill=color + (255,), anchor="ms")
    m = lay.getchannel("A").filter(ImageFilter.GaussianBlur(10))
    out = Image.new("RGBA", lay.size, (0, 0, 0, 0))
    out.paste((10, 5, 14, 150), (0, 0), m)
    out.alpha_composite(lay)
    return out


# ---- Bố cục split-screen (tỉ lệ lấy từ video mẫu 360x640) ----
PW, PH, GAP = 536, 810, 8              # mỗi khung 2:3
PY = 560                               # mép trên khung
LX, RX = (W - 2 * PW - GAP) // 2, (W - 2 * PW - GAP) // 2 + PW + GAP

CONCEPT = os.environ.get("CONCEPT", "red")
P = {k: f"{k}.jpg" for k in ("0547", "0562", "0567", "0595", "0597", "0642",
                             "0694", "0698", "0711", "0715", "0738", "0739", "0758")}
CFG = {
    "red": dict(sub="THE AO DAI CONCEPT  ·  KS STUDIO", title="Lunar Red", hook="RED FOR GOOD LUCK"),
    "white": dict(sub="THE COZY CONCEPT  ·  KS STUDIO", title="Winter White", hook="SOFT, COZY, CAMERA-READY"),
}[CONCEPT]


def load(name):
    return ImageOps.exif_transpose(Image.open(IMG / P[name])).convert("RGB")


def crop_box(src_w, src_h, aspect, zoom, cx, cy):
    """Vùng cắt tỉ lệ `aspect` (w/h), phóng `zoom`, tâm (cx, cy) theo tỉ lệ 0..1."""
    if src_w / src_h > aspect:
        ch = src_h / zoom
        cw = ch * aspect
    else:
        cw = src_w / zoom
        ch = cw / aspect
    x0 = min(max(cx * src_w - cw / 2, 0), src_w - cw)
    y0 = min(max(cy * src_h - ch / 2, 0), src_h - ch)
    return (x0, y0, x0 + cw, y0 + ch)


def still_panel(im, size, zoom0, zoom1, cx, cy, p):
    z = zoom0 + (zoom1 - zoom0) * p
    return im.resize(size, Image.BILINEAR, box=crop_box(im.width, im.height, size[0] / size[1], z, cx, cy))


def read_clip(name, ss, dur):
    proc = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-ss", str(ss), "-i", str(BTS / f"{name}.mp4"),
         "-t", str(dur), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    last = None
    for _ in range(int(round(dur * FPS))):
        buf = proc.stdout.read(W * H * 3)
        if len(buf) == W * H * 3:
            last = Image.frombytes("RGB", (W, H), buf)
        yield last
    proc.stdout.close()
    proc.wait()


# ---- Chữ (render sẵn) ----
F_LABEL = F(BODONI, 52, [28, 500])
LBL_BTS = text_layer("Behind the scenes", F_LABEL, WHITE)
LBL_FIN = text_layer("Final shot", F_LABEL, WHITE)
LBL_BEF = text_layer("Before", F_LABEL, WHITE)
LBL_AFT = text_layer("After", F_LABEL, LILAC)
SUB = text_layer(CFG["sub"], F(MONO, 28), (200, 196, 206))
TITLE = text_layer(CFG["title"], F(SCRIPT, 150), LILAC)
SUB_HOOK = text_layer(CFG["hook"], F(MONO, 28), (200, 196, 206))
LOGO_SMALL = ks_logo(WHITE, 0.42)
TITLE_SH = text_layer(CFG["title"], F(SCRIPT, 150), WHITE, shadow=True)

# ---- Kịch bản: mỗi cặp ~2s; sau đó full màn hình ----
# ("pair", left, right, dur, left_label, right_label)
#   left/right: ("clip", name, in_point, zoom, cx, cy) | ("img", key, zoom0, zoom1, cx, cy)
TIMELINE = {
    "red": [
        ("pair", ("clip", "k0992", 6.0, 1.4, 0.45, 0.45), ("img", "0738", 1.0, 1.05, 0.5, 0.45), 2.4, "hook", "fin"),
        ("pair", ("clip", "k0985", 5.5, 1.3, 0.5, 0.45), ("img", "0711", 1.0, 1.05, 0.5, 0.5), 2.0, "bts", "fin"),
        ("pair", ("clip", "k0986", 1.0, 1.3, 0.5, 0.45), ("img", "0698", 1.0, 1.05, 0.5, 0.5), 2.0, "bts", "fin"),
        ("pair", ("clip", "k0988", 1.0, 1.0, 0.5, 0.5), ("img", "0715", 1.0, 1.05, 0.5, 0.5), 2.0, "bts", "fin"),
        ("pair", ("clip", "k1015", 1.0, 1.3, 0.5, 0.45), ("img", "0758", 1.0, 1.05, 0.5, 0.45), 2.0, "bts", "fin"),
        ("fullclip", "k1011", 1.0, 1.5),
        ("full", "0739", 0.5),
        ("full", "0694", 0.5),
    ],
    "white": [
        ("pair", ("clip", "k0286", 2.0, 1.0, 0.5, 0.45), ("img", "0567", 1.0, 1.05, 0.5, 0.45), 2.4, "hook", "fin"),
        ("pair", ("clip", "k0287", 1.0, 1.0, 0.5, 0.45), ("img", "0562", 1.0, 1.05, 0.5, 0.45), 2.0, "bts", "fin"),
        ("pair", ("clip", "k0166", 1.2, 1.0, 0.5, 0.5), ("img", "0547", 1.0, 1.05, 0.5, 0.5), 2.0, "bts", "fin"),
        ("pair", ("clip", "k0973", 0.0, 1.2, 0.5, 0.55), ("img", "0642", 1.0, 1.05, 0.5, 0.5), 2.0, "bts", "fin"),
        ("pair", ("clip", "k075127", 11.5, 1.0, 0.5, 0.5), ("img", "0595", 1.0, 1.05, 0.5, 0.5), 2.0, "bts", "fin"),
        ("full", "0597", 0.5),
        ("full", "0567", 0.5),
        ("full", "0547", 0.5),
    ],
}[CONCEPT]


def compose_pair(seg, tl):
    _, left, right, dur, ll, rl = seg
    fr = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    p = tl / dur
    for side, x in ((left, LX), (right, RX)):
        if side[0] == "img":
            panel = still_panel(IMGS[side[1]], (PW, PH), side[2], side[3], side[4], side[5], p)
        else:
            src = CLIPFRAME[x]
            panel = src.resize((PW, PH), Image.BILINEAR,
                               box=crop_box(W, H, PW / PH, side[3], side[4], side[5]))
        fr.paste(panel, (x, PY))
    lab_l, lab_r = LBL_BTS, LBL_FIN
    fr.alpha_composite(lab_l, (LX + (PW - lab_l.width) // 2, PY - lab_l.height - 6))
    fr.alpha_composite(lab_r, (RX + (PW - lab_r.width) // 2, PY - lab_r.height - 6))
    sub = SUB_HOOK if ll == "hook" else SUB
    fr.alpha_composite(sub, ((W - sub.width) // 2, PY + PH + 30))
    fr.alpha_composite(TITLE, ((W - TITLE.width) // 2, PY + PH + 70))
    return fr


def compose_full(key, tl, dur):
    im = IMGS[key]
    fr = still_panel(im, (W, H), 1.0, 1.06, 0.5, 0.4, tl / dur).convert("RGBA")
    fr.alpha_composite(LOGO_SMALL, (W - LOGO_SMALL.width - 28, 70))
    return fr


def compose_end(key, tl, dur):
    im = IMGS[key]
    z = 1.0 + 0.03 * tl / dur
    ph = int(1380 * z)
    pw = int(im.width * ph / im.height)
    photo = im.resize((pw, ph), Image.BILINEAR)
    fr = Image.new("RGB", (W, H), photo.getpixel((40, 40)))
    mask = Image.new("L", (pw, ph), 255)
    md = ImageDraw.Draw(mask)
    for i in range(260):
        md.line((i, 0, i, ph), fill=int(255 * (i / 260) ** 1.5))
    for j in range(200):
        md.line((0, j, pw, j), fill=0)
    for j in range(200, 400):
        md.line((260, j, pw, j), fill=int(255 * (j - 200) / 200))
    fr.paste(photo, (W - pw + 60 - (pw - int(im.width * 1380 / im.height)) // 2, H - ph), mask)
    fr = fr.convert("RGBA")
    for lay, xy in END_LAYERS:
        fr.alpha_composite(lay, xy)
    return fr


def main():
    global IMGS, CLIPFRAME, END_LAYERS
    IMGS = {k: load(k) for k in P}
    END_LAYERS = [
        (ks_logo(ONYX, 0.75), (W - 280, 50)),
        (text_layer("the fairy concept", F(BODONI_IT, 64, [28, 500]), VIOLET), (10, 110)),
        (text_layer("Tinker", F(SCRIPT, 230), VIOLET), (-20, 230)),
        (text_layer("Bell", F(SCRIPT, 230), VIOLET), (120, 440)),
        (text_layer("MAKEUP  ·  STYLING  ·  PHOTO", F(MONO, 34), (70, 52, 84)), (20, 1640)),
        (text_layer("BOOK YOUR CONCEPT  →  KS STUDIO", F(MONO, 30), (70, 52, 84)), (20, 1700)),
    ]
    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
         "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(OUT)], stdin=subprocess.PIPE)
    total = 0.0
    for seg in TIMELINE:
        kind = seg[0]
        dur = seg[3] if kind in ("pair", "fullclip") else seg[2]
        n = int(round(dur * FPS))
        if kind == "pair":
            gens = {x: read_clip(c[1], c[2], dur) for c, x in ((seg[1], LX), (seg[2], RX)) if c[0] == "clip"}
            for i in range(n):
                CLIPFRAME = {k: next(g) for k, g in gens.items()}
                ff.stdin.write(compose_pair(seg, i / FPS).convert("RGB").tobytes())
        elif kind == "fullclip":
            for frame in read_clip(seg[1], seg[2], dur):
                fr = frame.convert("RGBA")
                fr.alpha_composite(LOGO_SMALL, (W - LOGO_SMALL.width - 28, 70))
                fr.alpha_composite(TITLE_SH, ((W - TITLE_SH.width) // 2, H - 220))
                ff.stdin.write(fr.convert("RGB").tobytes())
        elif kind == "full":
            for i in range(n):
                ff.stdin.write(compose_full(seg[1], i / FPS, dur).convert("RGB").tobytes())
        else:
            for i in range(n):
                ff.stdin.write(compose_end(seg[1], i / FPS, dur).convert("RGB").tobytes())
        total += dur
    ff.stdin.close()
    ff.wait()
    print("done", OUT, f"{total:.1f}s")


if __name__ == "__main__":
    main()
