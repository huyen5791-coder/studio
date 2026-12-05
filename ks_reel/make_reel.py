"""KS Studio — reel thử nghiệm concept Hoàng Thùy Linh.

Dựng video dọc 1080x1920 từ ảnh BTS + ảnh final, chèn hook chữ kiểu
"tín hiệu dành cho các nàng..." nhưng KHÔNG dùng nền đặc: chữ serif
thanh lịch, đổ bóng mềm, từ khoá nhấn bằng chữ nghiêng màu.

Chạy:  python3 make_reel.py <thư_mục_ảnh> <thư_mục_font> <file_ra.mp4>
"""
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

W, H, FPS = 1080, 1920, 30
IMG_DIR, FONT_DIR, OUT = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]

# ---------- Màu & font (đổi ở đây khi có logo chính thức) ----------
WHITE = (255, 255, 255)
ACCENT = (240, 196, 230)       # hồng tím nhạt, hợp tông váy hoa tím
SERIF = FONT_DIR / "PlayfairDisplay%5Bwght%5D.ttf"
SERIF_IT = FONT_DIR / "PlayfairDisplay-Italic%5Bwght%5D.ttf"
WORDMARK = FONT_DIR / "CormorantGaramond%5Bwght%5D.ttf"
WORDMARK_IT = FONT_DIR / "CormorantGaramond-Italic%5Bwght%5D.ttf"


def font(path, size, weight="Regular"):
    f = ImageFont.truetype(str(path), size)
    try:
        f.set_variation_by_name(weight)
    except Exception:
        pass
    return f


def img(name):
    return ImageOps.exif_transpose(Image.open(IMG_DIR / name)).convert("RGB")


# ---------- Ảnh ----------
BTS_CLOSE = "mcp-Google_Drive-blob-1796463010557-hk6v11.jpg"
BTS_FLOOR = "mcp-Google_Drive-blob-1796463011905-envp9g.jpg"
F_LIE_WIDE = "mcp-Google_Drive-blob-1796463008084-j2c8qc.jpg"   # ngang
F_LIE_HAIR = "mcp-Google_Drive-blob-1796463009196-onh9um.jpg"   # ngang
F_CLOSE = "mcp-Google_Drive-blob-1796463003427-761oud.jpg"
F_STAND = "mcp-Google_Drive-blob-1796463004065-ex9g9l.jpg"
F_ARMS = "mcp-Google_Drive-blob-1796463005046-v4mstc.jpg"
F_SIT = "mcp-Google_Drive-blob-1796463006041-z24vq0.jpg"
F_RECLINE = "mcp-Google_Drive-blob-1796463006714-jgmkvc.jpg"
F_FLOOR = "mcp-Google_Drive-blob-1796463009997-pj0m24.jpg"


def prep_portrait(name, scale=1.18):
    """Cover 9:16, phóng to dư để có chỗ chạy Ken Burns."""
    im = img(name)
    tw, th = int(W * scale), int(H * scale)
    return ImageOps.fit(im, (tw, th), Image.LANCZOS, centering=(0.5, 0.4))


def prep_landscape(name, scale=1.12):
    """Ảnh ngang: nền là chính ảnh đó làm mờ, ảnh gốc nằm giữa."""
    im = img(name)
    tw, th = int(W * scale), int(H * scale)
    bg = ImageOps.fit(im, (tw, th), Image.LANCZOS).filter(ImageFilter.GaussianBlur(40))
    bg = Image.blend(bg, Image.new("RGB", bg.size, (30, 22, 34)), 0.25)
    fg_w = int(tw * 0.96)
    fg = im.resize((fg_w, int(im.height * fg_w / im.width)), Image.LANCZOS)
    bg.paste(fg, ((tw - fg_w) // 2, int(th * 0.40 - fg.height / 2)))
    return bg


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def ken_burns(src, p, zoom=(1.0, 1.08), pan=(0.5, 0.5, 0.5, 0.5)):
    """p: 0..1 tiến độ trong cảnh. zoom tương đối so với khung W×H."""
    p = ease(p) * 0.6 + p * 0.4
    z = zoom[0] + (zoom[1] - zoom[0]) * p
    # z=1.0 -> vùng cắt vừa khít ảnh nguồn
    base = min(src.width / W, src.height / H)
    cw, ch = W * base / z, H * base / z
    cx = pan[0] + (pan[2] - pan[0]) * p
    cy = pan[1] + (pan[3] - pan[1]) * p
    x0 = (src.width - cw) * cx
    y0 = (src.height - ch) * cy
    return src.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch))


# ---------- Chữ ----------
def render_line(runs, size):
    """runs: [(text, italic_accent: bool)] -> ảnh RGBA của 1 dòng có bóng mềm."""
    f_reg = font(SERIF, size, "SemiBold")
    f_it = font(SERIF_IT, int(size * 1.08), "SemiBold")
    pieces, total_w, asc = [], 0, 0
    for text, hl in runs:
        f = f_it if hl else f_reg
        bbox = f.getbbox(text)
        w = f.getlength(text)
        pieces.append((text, f, ACCENT if hl else WHITE, w))
        total_w += w
        asc = max(asc, -bbox[1])
    pad = 60
    lh = int(size * 1.45)
    layer = Image.new("RGBA", (int(total_w) + pad * 2, lh + pad * 2), (0, 0, 0, 0))
    shadow = Image.new("L", layer.size, 0)
    d, ds = ImageDraw.Draw(layer), ImageDraw.Draw(shadow)
    x = pad
    base_y = pad + int(size * 1.05)
    for text, f, col, w in pieces:
        ds.text((x, base_y + 3), text, font=f, fill=255, anchor="ls")
        x += w
    wide = shadow.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(22))
    tight = shadow.filter(ImageFilter.GaussianBlur(5))
    out = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    out.paste((25, 12, 30, 150), (0, 0), wide)
    out.alpha_composite(Image.composite(Image.new("RGBA", layer.size, (15, 8, 18, 230)),
                                        Image.new("RGBA", layer.size, (0, 0, 0, 0)), tight))
    x = pad
    for text, f, col, w in pieces:
        d.text((x, base_y), text, font=f, fill=col + (255,), anchor="ls",
               stroke_width=1, stroke_fill=(30, 20, 30, 90))
        x += w
    out.alpha_composite(layer)
    return out


class Caption:
    """Nhiều dòng, mỗi dòng hiện lần lượt (fade + trượt nhẹ lên)."""

    def __init__(self, lines, start, end, y, size=68, stagger=0.22):
        self.layers = [render_line(l, size) for l in lines]
        self.start, self.end, self.y, self.stagger = start, end, y, stagger
        self.lh = int(size * 1.32)

    def draw(self, frame, t):
        if not (self.start <= t <= self.end):
            return
        out_a = ease((self.end - t) / 0.35)
        for i, lay in enumerate(self.layers):
            a = ease((t - self.start - i * self.stagger) / 0.45) * out_a
            if a <= 0:
                continue
            dy = int((1 - ease((t - self.start - i * self.stagger) / 0.45)) * 28)
            l2 = lay.copy()
            l2.putalpha(l2.getchannel("A").point(lambda v: int(v * a)))
            x = (W - lay.width) // 2
            frame.alpha_composite(l2, (x, self.y + i * self.lh + dy - 40))


def wordmark_layer():
    """Chữ ký KS Studio cho cảnh cuối (tạm thời, thay bằng logo PNG khi có)."""
    lay = Image.new("RGBA", (W, 420), (0, 0, 0, 0))
    sh = Image.new("L", lay.size, 0)
    d, ds = ImageDraw.Draw(lay), ImageDraw.Draw(sh)
    big = font(WORDMARK, 150, "Medium")
    small = font(WORDMARK, 40, "SemiBold")
    tag = font(WORDMARK_IT, 52, "Medium")
    for dd, fill in ((ds, 255), (d, WHITE + (255,))):
        dd.text((W / 2, 150), "K S", font=big, fill=fill, anchor="ms")
        dd.text((W / 2, 215), "S  T  U  D  I  O", font=small, fill=fill, anchor="ms")
    d.line((W / 2 - 150, 250, W / 2 + 150, 250), fill=ACCENT + (255,), width=2)
    ds.text((W / 2, 330), "nàng thơ của riêng bạn", font=tag, fill=255, anchor="ms")
    d.text((W / 2, 330), "nàng thơ của riêng bạn", font=tag, fill=ACCENT + (255,), anchor="ms")
    sh = sh.filter(ImageFilter.GaussianBlur(10))
    out = Image.new("RGBA", lay.size, (0, 0, 0, 0))
    out.paste((20, 10, 24, 190), (0, 0), sh)
    out.alpha_composite(lay)
    return out


# ---------- Kịch bản ----------
# (ảnh, kiểu, thời lượng, zoom, pan)
SCENES = [
    (BTS_CLOSE, "p", 3.2, (1.0, 1.10), (0.5, 0.35, 0.5, 0.45)),
    (BTS_FLOOR, "p", 1.8, (1.05, 1.18), (0.5, 0.5, 0.6, 0.55)),
    (F_LIE_HAIR, "l", 2.0, (1.0, 1.06), (0.5, 0.5, 0.5, 0.5)),
    (F_CLOSE, "p", 1.7, (1.12, 1.0), (0.5, 0.3, 0.5, 0.4)),
    (F_STAND, "p", 1.5, (1.0, 1.08), (0.4, 0.3, 0.5, 0.35)),
    (F_ARMS, "p", 1.5, (1.08, 1.0), (0.5, 0.25, 0.5, 0.3)),
    (F_SIT, "p", 1.5, (1.0, 1.08), (0.5, 0.3, 0.6, 0.35)),
    (F_FLOOR, "p", 1.5, (1.08, 1.0), (0.5, 0.35, 0.5, 0.3)),
    (F_RECLINE, "p", 1.5, (1.0, 1.1), (0.5, 0.45, 0.45, 0.4)),
    (F_LIE_WIDE, "l", 3.3, (1.0, 1.05), (0.5, 0.5, 0.5, 0.5)),
]
FLASH_AT = 3.2 + 1.8          # chớp trắng: BTS -> ảnh final

CAPTIONS = [
    Caption([[("Tín hiệu dành cho các nàng", False)],
             [("muốn chụp ", False), ("concept", True)],
             [("Hoàng Thùy Linh", True), (" tại KS", False)]],
            0.3, 3.1, 1180, size=64),
    Caption([[("Phông giấy, vài cây đèn…", False)]], 3.35, 5.0, 1300),
    Caption([[("…lên ảnh thành ", False), ("bìa tạp chí", True)]], 5.05, 6.9, 1400),
    Caption([[("Không phải studio nào", False)],
             [("cũng tặng bạn ", False), ("hướng dẫn", True)],
             [("sử dụng nhan sắc", True), (" như KS", False)]],
            7.3, 11.6, 1250, size=60),
    Caption([[("Bạn tìm được ", False), ("phiên bản sang nhất", True)],
             [("của chính mình", False)]],
            11.9, 15.0, 1300, size=62),
]


def main():
    srcs = []
    for name, kind, dur, z, pan in SCENES:
        src = prep_portrait(name) if kind == "p" else prep_landscape(name)
        srcs.append((src, dur, z, pan, kind))
    total = sum(s[1] for s in srcs)
    wm = wordmark_layer()
    wm_start = total - 2.4

    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
         "-shortest", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart", OUT],
        stdin=subprocess.PIPE)

    n = int(round(total * FPS))
    starts, acc = [], 0.0
    for s in srcs:
        starts.append(acc)
        acc += s[1]
    xfade = 0.18
    for fi in range(n):
        t = fi / FPS
        k = max(i for i, s in enumerate(starts) if s <= t)
        src, dur, z, pan, kind = srcs[k]
        p = (t - starts[k]) / dur
        frame = ken_burns(src, p, z, pan)
        # crossfade ngắn sang cảnh sau (trừ chỗ chớp trắng)
        if k + 1 < len(srcs) and t > starts[k] + dur - xfade and abs(starts[k + 1] - FLASH_AT) > 1e-6:
            nsrc, ndur, nz, npan, _ = srcs[k + 1]
            nxt = ken_burns(nsrc, 0.0, nz, npan)
            frame = Image.blend(frame, nxt, ease((t - (starts[k] + dur - xfade)) / xfade))
        # chớp trắng
        dfl = abs(t - FLASH_AT)
        if dfl < 0.2:
            frame = Image.blend(frame, Image.new("RGB", (W, H), WHITE), (1 - dfl / 0.2) * 0.85)
        # lớp gradient tối nhẹ phía dưới để chữ nổi (không phải nền đặc)
        frame = frame.convert("RGBA")
        frame.alpha_composite(GRAD)
        for c in CAPTIONS:
            c.draw(frame, t)
        if t >= wm_start:
            a = ease((t - wm_start) / 0.6)
            l2 = wm.copy()
            l2.putalpha(l2.getchannel("A").point(lambda v: int(v * a)))
            frame.alpha_composite(l2, (0, 1180))
        ff.stdin.write(frame.convert("RGB").tobytes())
    ff.stdin.close()
    ff.wait()
    print("done", OUT, f"{total:.1f}s")


def _grad():
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = g.load()
    for y in range(H):
        a = 0
        if y > H * 0.55:
            a = int(150 * ((y - H * 0.55) / (H * 0.45)) ** 1.4)
        for x in range(W):
            px[x, y] = (18, 10, 22, a)
    return g


GRAD = _grad()

if __name__ == "__main__":
    main()
