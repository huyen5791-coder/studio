"""KS Studio — reel ~20s giới thiệu Soft Opening: giảm $50 mọi gói chụp (Concept · Wedding · Family).

Màu & chữ theo poster soft opening: nền kem, đỏ rượu (burgundy), chữ vàng giãn cách,
"$50" serif đậm, "off" chữ viết tay viền, khung dưới màu burgundy có mép răng cưa.
Chữ hiện ngay, cắt cảnh ~1s.

Chạy: python3 make_reel_softopening.py <scratchpad_dir> <font_dir> <out.mp4>
"""
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

W, H, FPS = 1080, 1920, 30
BASE, FONTS, OUT = map(Path, sys.argv[1:4])

CREAM, BURG, GOLD, WHITE = (248, 238, 233), (122, 31, 45), (201, 164, 106), (255, 255, 255)
PLAYFAIR = FONTS / "PlayfairDisplay%5Bwght%5D.ttf"
CORM_IT = FONTS / "CormorantGaramond-Italic%5Bwght%5D.ttf"
SCRIPT = FONTS / "GreatVibes-Regular.ttf"
SANS = FONTS / "BeVietnamPro-Medium.ttf"
BODONI = FONTS / "BodoniModa%5Bopsz,wght%5D.ttf"


def F(path, size, axes=None):
    f = ImageFont.truetype(str(path), size)
    if axes:
        try:
            f.set_variation_by_axes(axes)
        except Exception:
            pass
    return f


def draw_tracked(d, xy, text, font, fill, tracking, anchor="l"):
    """Chữ giãn cách; anchor l/m/r theo chiều ngang, y là baseline."""
    widths = [font.getlength(c) for c in text]
    total = sum(widths) + tracking * (len(text) - 1)
    x, y = xy
    if anchor == "m":
        x -= total / 2
    elif anchor == "r":
        x -= total
    for c, w in zip(text, widths):
        d.text((x, y), c, font=font, fill=fill, anchor="ls")
        x += w + tracking


# ---- Media ----
V = {  # key: (file, in_point)
    "hook": ("c7/px/k0992.mp4", 6.0),
    "barbie_bts": ("c3/px/001015000.mp4", 0.3),
    "htl_bts": ("bts/px/015023.mp4", 1.0),
    "xm_bts": ("c7/px/k0985.mp4", 5.5),
    "k_makeup": ("c8/px/Bride_Kaitlyn_Bride_IMG_8597.mp4", 0.5),
    "a_hair": ("c8/px/Bride_Areez_Bride_Areez_Bride_Morning_20261105_181304000_iOS.mp4", 6.6),
    "a_smile": ("c8/px/Bride_Areez_Bride_Areez_Bride_Evening_20261106_013659000_iOS.mp4", 1.0),
    "a_twirl": ("c8/px/Bride_Areez_Bride_Areez_Bride_Evening_20261106_014836000_iOS.mp4", 11.0),
    "a_family": ("c8/px/Bride_Areez_Bride_Areez_Bride_Evening_20261106_011120000_iOS.mp4", 0.3),
}
I = {  # key: (file, cx, cy)
    "barbie_fin": ("c2/fin/0248.jpg", 0.5, 0.45),
    "htl_fin": ("img/mcp-Google_Drive-blob-1796463006041-z24vq0.jpg", 0.5, 0.5),
    "xm_fin": ("c7/fs/0711.jpg", 0.5, 0.45),
    "k_fin": ("c8/raw/Bride_Kaitlyn_Photo_Bride_20261028_052542844_iOS.jpg", 0.5, 0.4),
    "k_mom": ("c8/raw/Bride_Kaitlyn_Photo_Bride_20261114_075340793_iOS.jpg", 0.5, 0.45),
    "mom1": ("c8/fam/Moms_20261108_183523068_iOS.jpg", 0.5, 0.4),
    "mom2": ("c8/fam/Moms_20261108_183948647_iOS.jpg", 0.5, 0.4),
    "m1": ("c7/fs/0567.jpg", 0.5, 0.4),
    "m2": ("c2/fin/0312.jpg", 0.5, 0.4),
    "m3": ("c8/raw/Bride_Kaitlyn_Photo_Bride_20261028_052156624_iOS.jpg", 0.5, 0.4),
    "m4": ("img/mcp-Google_Drive-blob-1796463005046-v4mstc.jpg", 0.5, 0.35),
    "m5": ("c7/fs/0694.jpg", 0.5, 0.4),
}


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


def read_clip(path, ss, n):
    proc = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-ss", str(ss), "-i", str(BASE / path), "-frames:v", str(n),
         "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    last = None
    for _ in range(n):
        buf = proc.stdout.read(1080 * 1920 * 3)
        if len(buf) == 1080 * 1920 * 3:
            last = Image.frombytes("RGB", (1080, 1920), buf)
        yield last
    proc.stdout.close()
    proc.wait()


# ---- Bố cục ----
HEADER_H = 150
PANEL_Y = 1420
MX = 40
WIN_FULL = (MX, 170, W - MX, PANEL_Y - 40)       # cửa sổ media lớn
WIN_OFFER = (MX, 700, W - MX, PANEL_Y - 40)      # cửa sổ nhỏ dưới "$50 off"


def ks_logo(color, s):
    lay = Image.new("RGBA", (int(320 * s), int(330 * s)), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    f = F(BODONI, int(200 * s), [96, 500])
    d.text((int(40 * s), int(190 * s)), "K", font=f, fill=color + (255,), anchor="ls")
    d.text((int(130 * s), int(235 * s)), "S", font=f, fill=color + (255,), anchor="ls")
    d.text((int(160 * s), int(305 * s)), "Studio", font=F(BODONI, int(58 * s), [28, 400]),
           fill=color + (255,), anchor="ms")
    return lay


def base_frame():
    fr = Image.new("RGBA", (W, H), CREAM + (255,))
    d = ImageDraw.Draw(fr)
    draw_tracked(d, (W // 2 - 40, 95), "KS STUDIO   ·   SOFT OPENING", F(SANS, 30), BURG, 9, "m")
    fr.alpha_composite(LOGO, (W - LOGO.width - 22, 28))
    # khung burgundy + mép răng cưa
    d.rectangle((0, PANEL_Y, W, H), fill=BURG)
    r, step = 10, 27
    for x in range(-step // 2, W + step, step):
        d.ellipse((x - r, PANEL_Y - r, x + r, PANEL_Y + r), fill=CREAM)
    return fr


def panel_section(kicker, head, sub):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    draw_tracked(d, (64, PANEL_Y + 120), kicker, F(SANS, 34), GOLD, 8)
    d.text((60, PANEL_Y + 230), head, font=F(PLAYFAIR, 74, [600]), fill=WHITE, anchor="ls")
    d.text((62, PANEL_Y + 310), sub, font=F(CORM_IT, 52, [500]), fill=WHITE, anchor="ls")
    draw_tracked(d, (64, PANEL_Y + 420), "$50 OFF EVERY SESSION   ·   THROUGH 1/16", F(SANS, 26), GOLD, 5)
    return lay


def panel_offer(full):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    draw_tracked(d, (60, PANEL_Y + 115), "CONCEPT · WEDDING · FAMILY", F(SANS, 30), GOLD, 7)
    d.text((56, PANEL_Y + 215), "$50 off every", font=F(PLAYFAIR, 68, [600]), fill=WHITE, anchor="ls")
    d.text((56, PANEL_Y + 295), "session", font=F(PLAYFAIR, 68, [600]), fill=WHITE, anchor="ls")
    if full:
        d.text((58, PANEL_Y + 370), "book now through January 16, 2027", font=F(CORM_IT, 44, [500]),
               fill=WHITE, anchor="ls")
        draw_tracked(d, (60, PANEL_Y + 445), "DM US   ·   LINK IN BIO", F(SANS, 26), WHITE, 6)
        # đường chấm dọc
        for y in range(PANEL_Y + 60, H - 40, 22):
            d.line((740, y, 740, y + 11), fill=GOLD, width=2)
        cx = 912
        draw_tracked(d, (cx, PANEL_Y + 115), "GRAND OPENING", F(SANS, 24), GOLD, 5, "m")
        d.text((cx, PANEL_Y + 255), "1.17", font=F(PLAYFAIR, 120, [700]), fill=WHITE, anchor="ms")
        draw_tracked(d, (cx, PANEL_Y + 315), "SUN · 11AM – 2PM", F(SANS, 26), WHITE, 3, "m")
        d.text((cx, PANEL_Y + 375), "1185 Tustin Ave", font=F(SANS, 28), fill=WHITE, anchor="ms")
        d.text((cx, PANEL_Y + 415), "Anaheim, CA", font=F(SANS, 28), fill=WHITE, anchor="ms")
    else:
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        draw_tracked(d, (60, PANEL_Y + 115), "CONCEPT · WEDDING · FAMILY", F(SANS, 30), GOLD, 7)
        d.text((56, PANEL_Y + 225), "$50 off every session", font=F(PLAYFAIR, 76, [600]), fill=WHITE, anchor="ls")
        draw_tracked(d, (60, PANEL_Y + 420), "SOFT OPENING SPECIAL   ·   LIMITED SPOTS", F(SANS, 26), GOLD, 5)
        d.text((58, PANEL_Y + 310), "our soft opening gift to you", font=F(CORM_IT, 48, [500]),
               fill=WHITE, anchor="ls")
    return lay


def big_offer():
    """'$50' serif đậm + 'off' viết tay có viền, như poster."""
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.text((W // 2 - 60, 640), "$50", font=F(PLAYFAIR, 430, [900]), fill=BURG, anchor="ms")
    d.text((W - 210, 520), "off", font=F(SCRIPT, 230), fill=CREAM, anchor="ms",
           stroke_width=5, stroke_fill=BURG)
    return lay


def fit(img, box, zoom, cx, cy):
    bw, bh = box[2] - box[0], box[3] - box[1]
    return img.resize((bw, bh), Image.BILINEAR, box=crop_box(img.width, img.height, bw / bh, zoom, cx, cy))


def rounded_mask(size, r=26):
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), r, fill=255)
    return m


# ---- Kịch bản ----
# (layout, [(kind, key, dur), ...], panel)
SECTIONS = [
    ("offer", [("v", "hook", 2.5)], "hook"),
    ("full", [("v", "barbie_bts", 0.9), ("i", "barbie_fin", 0.9), ("v", "htl_bts", 0.9),
              ("i", "htl_fin", 0.9), ("v", "xm_bts", 0.9), ("i", "xm_fin", 0.9)],
     ("01 · CONCEPT", "Any look, brought to life", "makeup, styling & photo, all in-house")),
    ("full", [("v", "k_makeup", 1.0), ("v", "a_hair", 1.0), ("i", "k_fin", 1.0),
              ("v", "a_smile", 1.0), ("v", "a_twirl", 1.0)],
     ("02 · WEDDING", "Bridal glam, big-day ready", "for the bride and her whole party")),
    ("full", [("v", "a_family", 1.0), ("i", "k_mom", 0.8), ("i", "mom1", 0.8), ("i", "mom2", 0.8)],
     ("03 · FAMILY", "The whole family, glowing", "moms, sisters, grooms & more")),
    ("offer", [("i", "m1", 0.9), ("i", "m2", 0.9), ("i", "m3", 0.9), ("i", "m4", 0.9), ("i", "m5", 1.2)],
     "full"),
]


def main():
    global LOGO
    LOGO = ks_logo(BURG, 0.36)
    imgs = {k: ImageOps.exif_transpose(Image.open(BASE / v[0])).convert("RGB") for k, v in I.items()}
    for im in imgs.values():
        im.thumbnail((2200, 2200))
    BIG = big_offer()
    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
         "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(OUT)], stdin=subprocess.PIPE)
    total = 0.0
    for layout, shots, panel in SECTIONS:
        bg = base_frame()
        if layout == "offer":
            bg.alpha_composite(BIG)
            bg.alpha_composite(panel_offer(panel == "full"))
            win = WIN_OFFER
        else:
            bg.alpha_composite(panel_section(*panel))
            win = WIN_FULL
        size = (win[2] - win[0], win[3] - win[1])
        mask = rounded_mask(size)
        for kind, key, dur in shots:
            n = int(round(dur * FPS))
            src = read_clip(V[key][0], V[key][1], n) if kind == "v" else None
            for i in range(n):
                p = i / n
                if kind == "v":
                    media = fit(next(src), win, 1.0, 0.5, 0.45)
                else:
                    _, cx, cy = I[key]
                    media = fit(imgs[key], win, 1.0 + 0.05 * p, cx, cy)
                fr = bg.copy()
                fr.paste(media, win[:2], mask)
                ff.stdin.write(fr.convert("RGB").tobytes())
            total += dur
    ff.stdin.close()
    ff.wait()
    print("done", OUT, f"{total:.1f}s")


if __name__ == "__main__":
    main()
