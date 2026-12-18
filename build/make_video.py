#!/usr/bin/env python3
"""Dựng video 'Giai điệu quê hương' — thuyết trình học tập tiếng Việt (16:9)."""
import os, sys, subprocess, math, wave, re
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FF = subprocess.check_output(
    [sys.executable, "-c", "import imageio_ffmpeg;print(imageio_ffmpeg.get_ffmpeg_exe())"]
).decode().strip()

W, H, FPS = 1920, 1080, 25
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SR = 44100

ACCENT = (42, 157, 143, 255)      # teal
DEEP = (13, 59, 79, 255)          # dark blue
INK = (40, 50, 58, 255)
CORAL = (231, 111, 81, 255)
WHITE = (255, 255, 255, 255)

# ---------------------------------------------------------------- texts (VO)
T1 = ("Chào thầy cô và các bạn. Đây là bài thuyết trình của nhóm chúng em với chủ đề: "
      "Giai điệu quê hương. Âm nhạc có thể kể câu chuyện về quê hương như thế nào? "
      "Hãy cùng nhóm chúng em khám phá điều đó qua vùng đất Thái Nguyên và tiếng hát vang bên hồ Núi Cốc.")
T2 = ("Đầu tiên, xin giới thiệu các thành viên trong nhóm. Trần Tiến Minh, trưởng nhóm, "
      "phân phối hoạt động, tổng hợp nội dung và chương trình. Đặng Lương Bằng phụ trách tìm hiểu "
      "thông tin về nhạc sĩ Phó Đức Phương và ca khúc Huyền thoại hồ Núi Cốc. Nguyễn Việt Dũng "
      "phân tích nội dung, giai điệu và ý nghĩa bài hát, đồng thời phụ trợ hình ảnh, âm thanh và dựng video.")
T3 = ("Trước hết, xin giới thiệu sơ qua về tác giả và bài hát. Nhạc sĩ Phó Đức Phương sinh năm 1944, "
      "quê ở Hưng Yên, là gương mặt tiêu biểu của dòng nhạc trữ tình mang âm hưởng dân ca Việt Nam; "
      "ông được tặng Giải thưởng Nhà nước về Văn học Nghệ thuật năm 2001. Ca khúc Huyền thoại hồ Núi Cốc "
      "ra đời năm 1982, lấy cảm hứng từ hồ Núi Cốc ở Thái Nguyên và tích truyện dân gian về đôi trai gái "
      "hóa thành núi và sông nơi đây. Ông cũng để lại nhiều ca khúc được yêu thích như Những cô gái "
      "quan họ, Hồ trên núi và Chảy đi sông ơi.")
T4 = ("Về nội dung, ca khúc gợi lên hình ảnh, câu chuyện và cảm xúc về hồ Núi Cốc cùng quê hương Thái Nguyên. "
      "Đánh giá giai điệu của cả bài, nhóm chúng em xin nêu ba phương diện. "
      "Về tiết tấu, nhịp điệu mềm mại, uyển chuyển, gợi cảm giác ngồi trên thuyền, xuôi theo nhịp chèo trên mặt hồ. "
      "Về lời ca, ngôn từ giản dị, giàu hình tượng, mang âm hưởng dân ca quan họ. "
      "Về âm vực, giai điệu trải từ những nốt trầm ấm áp đến quãng cao phóng khoáng; "
      "có lúc sâu lắng, dịu dàng, có lúc lại trào dâng, phóng khoáng. "
      "Về ý nghĩa, bài hát làm nổi bật tình yêu quê hương, vẻ đẹp của cảnh sắc và giá trị của âm nhạc "
      "trong việc lưu giữ, lan tỏa những câu chuyện địa phương. "
      "Đây là phần cảm nhận chung của nhóm về toàn bộ bài hát.")
T5 = ("Mỗi giai điệu quê hương đều kể một câu chuyện đáng trân trọng. Một lần nữa, nhóm chúng em "
      "xin chân thành cảm ơn thầy cô và các bạn đã theo dõi bài thuyết trình.")

# ---------------------------------------------------------------- scene plan
SCENES = [
    dict(name="s1", img="img_open.png",     d=19.5, kb=("zi",),  vo="vo_1.mp3", vo_start=3.0, text=T1),
    dict(name="s2", img="img_team.png",     d=25.6, kb=("pan",), vo="vo_2.mp3", vo_start=1.0, text=T2),
    dict(name="s3", img="img_composer.png", d=39.0, kb=("zi",),  vo="vo_3.mp3", vo_start=1.0, text=T3),
    dict(name="s4", img="img_melody.png",   d=50.0, kb=("pan",), vo="vo_4.mp3", vo_start=1.0, text=T4),
    dict(name="s5", img="img_end.png",      d=14.9, kb=("zo",),  vo="vo_5.mp3", vo_start=1.0, text=T5),
]
XFADE = 1.0

# absolute timeline (xfade overlaps n-1 times)
starts, acc = [], 0.0
for i, s in enumerate(SCENES):
    starts.append(acc)
    if i < len(SCENES) - 1:
        acc += s["d"] - XFADE
TOTAL = starts[-1] + SCENES[-1]["d"]
print(f"[plan] total duration = {TOTAL:.2f}s ({int(TOTAL//60)}:{TOTAL%60:05.2f})")

# ---------------------------------------------------------------- PIL helpers
def font(size, bold=True):
    return ImageFont.truetype(FONT_B if bold else FONT_R, size)

def wrap(draw, text, fnt, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = w if not cur else cur + " " + w
        if draw.textlength(t, font=fnt) <= max_w:
            cur = t
        else:
            if cur: lines.append(cur)
            cur = w
    if cur: lines.append(cur)
    return lines

def fit_font(text, bold, start, max_w, min_sz=22):
    sz = start
    while sz > min_sz and ImageDraw.Draw(Image.new("RGBA", (8, 8))).textlength(text, font=font(sz, bold)) > max_w:
        sz -= 2
    return font(sz, bold)

def new_canvas(w, h):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)

def save(im, name):
    p = os.path.join(HERE, name)
    im.save(p)
    return p

def heading_pill(text, accent=ACCENT, size=44):
    f = font(size)
    im, dr = new_canvas(10, 10)
    tw = dr.textlength(text, font=f)
    w, h = int(tw + 90), int(size * 1.9)
    im, dr = new_canvas(w, h)
    dr.rounded_rectangle([0, 0, w - 1, h - 1], radius=h // 2, fill=accent)
    dr.text((w / 2, h / 2 - 2), text, font=f, fill=WHITE, anchor="mm")
    return im

def watermark():
    f = font(30)
    txt = "Giai điệu quê hương"
    im, dr = new_canvas(10, 10)
    tw = dr.textlength(txt, font=f)
    w, h = int(tw + 56), 60
    im, dr = new_canvas(w, h)
    dr.rounded_rectangle([0, 0, w - 1, h - 1], radius=30, fill=(255, 255, 255, 215))
    dr.rounded_rectangle([0, 0, w - 1, h - 1], radius=30, outline=ACCENT, width=3)
    dr.text((w / 2, h / 2), txt, font=f, fill=DEEP, anchor="mm")
    return im

def big_title():
    """Scene-1 main title block (title + subtitle + creative group)."""
    w, h = 1560, 400
    im, dr = new_canvas(w, h)
    dr.rounded_rectangle([0, 0, w - 1, h - 1], radius=36, fill=(8, 28, 38, 170))
    t1, t2, t3 = "GIAI ĐIỆU QUÊ HƯƠNG", "Bài thuyết trình học tập", "Nhóm sáng tạo: Tổ 7"
    f1 = fit_font(t1, True, 112, w - 120)
    f2 = font(46, bold=False)
    f3 = font(42, bold=True)
    dr.text((w / 2 + 3, 110 + 3), t1, font=f1, fill=(0, 0, 0, 140), anchor="mm")
    dr.text((w / 2, 110), t1, font=f1, fill=WHITE, anchor="mm")
    dr.text((w / 2, 222), t2, font=f2, fill=(255, 236, 200, 255), anchor="mm")
    dr.rounded_rectangle([w / 2 - 90, 266, w / 2 + 90, 272], radius=3, fill=ACCENT)
    dr.text((w / 2, 335), t3, font=f3, fill=(160, 230, 220, 255), anchor="mm")
    return im

def question_card(text):
    w = 1420
    f = font(50)
    im0, dr0 = new_canvas(w, 10)
    lines = wrap(dr0, text, f, w - 140)
    lh = 74
    h = 70 + lh * len(lines)
    im, dr = new_canvas(w, h)
    dr.rounded_rectangle([0, 0, w - 1, h - 1], radius=32, fill=(255, 255, 255, 240),
                         outline=ACCENT, width=5)
    for i, ln in enumerate(lines):
        dr.text((w / 2, 70 / 2 + 14 + lh * i + lh / 2 - 14), ln, font=f, fill=DEEP, anchor="mm")
    return im

def member_card(name, role, bar_color):
    w, h = 1440, 170
    im, dr = new_canvas(w, h)
    dr.rounded_rectangle([0, 0, w - 1, h - 1], radius=26, fill=(255, 255, 255, 238),
                         outline=(210, 226, 230, 255), width=3)
    dr.rounded_rectangle([0, 0, 16, h - 1], radius=8, fill=bar_color)
    fn = font(46)
    fr = font(32, bold=False)
    dr.text((56, 58), name, font=fn, fill=DEEP, anchor="lm")
    for i, ln in enumerate(wrap(dr, role, fr, w - 110)):
        dr.text((56, 112 + i * 40), ln, font=fr, fill=INK, anchor="lm")
    return im

def work_card(title, sub, w=1420):
    f1, f2 = font(54), font(38, bold=False)
    im0, dr0 = new_canvas(w, 10)
    lines = wrap(dr0, sub, f2, w - 140)
    h = 108 + 52 * len(lines) + 34
    im, dr = new_canvas(w, h)
    dr.rounded_rectangle([0, 0, w - 1, h - 1], radius=30, fill=(255, 255, 255, 240),
                         outline=ACCENT, width=5)
    dr.rounded_rectangle([0, 0, w - 1, 14], radius=7, fill=ACCENT)
    dr.text((w / 2, 66), title, font=fit_font(title, True, 54, w - 120), fill=DEEP, anchor="mm")
    for i, ln in enumerate(lines):
        dr.text((w / 2, 122 + 52 * i + 24), ln, font=f2, fill=INK, anchor="mm")
    return im

def aspect_card(label, body, w=1440, label_color=ACCENT):
    fl, fb = font(34), font(33, bold=False)
    im0, dr0 = new_canvas(w, 10)
    lines = wrap(dr0, body, fb, w - 260)
    h = 190
    im, dr = new_canvas(w, h)
    dr.rounded_rectangle([0, 0, w - 1, h - 1], radius=26, fill=(255, 255, 255, 238),
                         outline=(210, 226, 230, 255), width=3)
    lw = int(dr.textlength(label, font=fl)) + 56
    dr.rounded_rectangle([44, 26, 44 + lw, 88], radius=31, fill=label_color)
    dr.text((44 + lw / 2, 57), label, font=fl, fill=WHITE, anchor="mm")
    for i, ln in enumerate(lines[:2]):
        dr.text((48, 122 + i * 40), ln, font=fb, fill=INK, anchor="lm")
    return im

def note_chip(text):
    f = font(32)
    im, dr = new_canvas(10, 10)
    tw = dr.textlength(text, font=f)
    w, h = int(tw + 70), 66
    im, dr = new_canvas(w, h)
    dr.rounded_rectangle([0, 0, w - 1, h - 1], radius=33, fill=(13, 59, 79, 225))
    dr.text((w / 2, h / 2), text, font=f, fill=(255, 236, 200, 255), anchor="mm")
    return im

def message_card(text, w=1440):
    f = font(52)
    im0, dr0 = new_canvas(w, 10)
    lines = wrap(dr0, text, f, w - 140)
    h = 66 + 74 * len(lines) + 30
    im, dr = new_canvas(w, h)
    dr.rounded_rectangle([0, 0, w - 1, h - 1], radius=34, fill=(255, 255, 255, 242),
                         outline=CORAL, width=6)
    for i, ln in enumerate(lines):
        dr.text((w / 2, 60 + 74 * i + 34), ln, font=f, fill=DEEP, anchor="mm")
    return im

def names_card():
    txt = "Nhóm: Trần Tiến Minh  ·  Đặng Lương Bằng  ·  Nguyễn Việt Dũng"
    f = font(40)
    im, dr = new_canvas(10, 10)
    tw = dr.textlength(txt, font=f)
    w, h = int(tw + 80), 104
    im, dr = new_canvas(w, h)
    dr.rounded_rectangle([0, 0, w - 1, h - 1], radius=26, fill=(8, 28, 38, 190))
    dr.text((w / 2, h / 2), txt, font=f, fill=(255, 255, 255, 255), anchor="mm")
    return im

def thanks_card():
    txt = "Xin cảm ơn thầy cô và các bạn đã theo dõi"
    f = fit_font(txt, True, 58, 1500)
    im, dr = new_canvas(10, 10)
    tw = dr.textlength(txt, font=f)
    w, h = int(tw + 110), 140
    im, dr = new_canvas(w, h)
    dr.rounded_rectangle([0, 0, w - 1, h - 1], radius=70, fill=CORAL)
    dr.text((w / 2 + 2, h / 2 + 3), txt, font=f, fill=(90, 30, 10, 200), anchor="mm")
    dr.text((w / 2, h / 2), txt, font=f, fill=WHITE, anchor="mm")
    return im

def subtitle_png(text, max_len=56, size=44):
    words, lines, cur = text.split(), [], ""
    for w_ in words:
        t = w_ if not cur else cur + " " + w_
        if len(t) <= max_len:
            cur = t
        else:
            if cur: lines.append(cur)
            cur = w_
    if cur: lines.append(cur)
    f = font(size)
    im0, dr0 = new_canvas(10, 10)
    tw = max(dr0.textlength(ln, font=f) for ln in lines)
    pad_x, pad_y, lh = 40, 24, size + 14
    w, h = int(tw + 2 * pad_x), int(2 * pad_y + lh * len(lines))
    im, dr = new_canvas(w, h)
    dr.rounded_rectangle([0, 0, w - 1, h - 1], radius=22, fill=(6, 18, 28, 196))
    for i, ln in enumerate(lines):
        dr.text((w / 2, pad_y + lh * i + lh / 2), ln, font=f, fill=WHITE, anchor="mm")
    return im

# ---------------------------------------------------------------- ffmpeg utils
def run(cmd):
    print("[ffmpeg]", " ".join(cmd[:3]), "...")
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr[-4000:])
        raise SystemExit(f"ffmpeg failed: {cmd[0]}")

def chunk_subs(text, max_len=56):
    words, lines, cur = text.split(), [], ""
    for w_ in words:
        t = w_ if not cur else cur + " " + w_
        if len(t) <= max_len:
            cur = t
        else:
            if cur: lines.append(cur)
            cur = w_
    if cur: lines.append(cur)
    total = sum(len(l) for l in lines)
    return lines, total

def build_scene(sc, idx):
    """Render one scene: Ken Burns base + timed overlays (cards & subtitles)."""
    name, d, img = sc["name"], sc["d"], sc["img"]
    out_path = os.path.join(HERE, f"scene_{name}.mp4")
    if os.path.exists(out_path) and os.path.getsize(out_path) > 1_000_000:
        print(f"[skip] scene_{name}.mp4 already rendered")
        return f"scene_{name}.mp4"
    frames = int(round(d * FPS))
    ov_items = []   # (png_path, start, end, x, y)

    def add(im, start, end=None, tag="", x=None, y=None):
        if x is None:
            x = (W - im.width) // 2
        if y is None:
            y = (H - im.height) // 2
        p = save(im, f"ov_{name}_{len(ov_items):02d}{tag}.png")
        ov_items.append((p, float(start), float(end if end is not None else d), int(x), int(y)))

    TOP = 40  # heading / watermark baseline

    def top_center(im, y=TOP):
        add(im, 0.3, x=(W - im.width) // 2, y=y)

    def top_left(im, y=TOP + 8):
        add(im, 0.3, x=48, y=y)

    # --- cards per scene
    if idx == 0:
        t = big_title()
        add(t, 0.5, x=(W - t.width) // 2, y=220)
        q = question_card("Âm nhạc có thể kể câu chuyện về quê hương như thế nào?")
        add(q, 8.6, x=(W - q.width) // 2, y=650)
    elif idx == 1:
        top_center(heading_pill("GIỚI THIỆU NHÓM"))
        top_left(watermark())
        for (nm, role, col, st, yy) in [
            ("Trần Tiến Minh — Trưởng nhóm",
             "Phân phối hoạt động, tổng hợp nội dung và chương trình.", ACCENT, 4.3, 300),
            ("Đặng Lương Bằng",
             "Tìm hiểu thông tin về nhạc sĩ Phó Đức Phương và ca khúc “Huyền thoại hồ Núi Cốc”.",
             (37, 99, 235, 255), 10.2, 505),
            ("Nguyễn Việt Dũng",
             "Phân tích nội dung, giai điệu, ý nghĩa bài hát; phụ trợ hình ảnh, âm thanh, dựng video.",
             CORAL, 16.8, 710),
        ]:
            c = member_card(nm, role, col)
            add(c, st, x=(W - c.width) // 2, y=yy)
    elif idx == 2:
        top_center(heading_pill("NHẠC SĨ VÀ TÁC PHẨM"))
        top_left(watermark())
        for (tt, sub, st, yy) in [
            ("Nhạc sĩ Phó Đức Phương",
             "Sinh năm 1944, quê ở Hưng Yên · Giải thưởng Nhà nước VHNT 2001", 4.7, 180),
            ("“Huyền thoại hồ Núi Cốc”",
             "Ra đời năm 1982 · Cảm hứng từ hồ Núi Cốc và tích truyện dân gian", 18.6, 410),
            ("Tác phẩm tiêu biểu",
             "Những cô gái quan họ · Hồ trên núi · Chảy đi sông ơi", 29.8, 640),
        ]:
            c = work_card(tt, sub)
            add(c, st, x=(W - c.width) // 2, y=yy)
    elif idx == 3:
        top_center(heading_pill("ĐÁNH GIÁ BÀI HÁT"))
        top_left(watermark())
        # giai đoạn 1: nội dung (1.3 -> 11.9)
        c = aspect_card("NỘI DUNG", "Hình ảnh, câu chuyện và cảm xúc về hồ Núi Cốc, quê hương Thái Nguyên.",
                        label_color=ACCENT)
        add(c, 1.3, end=11.9, x=(W - c.width) // 2, y=420)
        # giai đoạn 2: ba phương diện của giai điệu cả bài (12.0 -> 33.0)
        for (lab, body, col, st, yy) in [
            ("TIẾT TẤU",
             "Nhịp điệu mềm mại, uyển chuyển, gợi cảm giác ngồi trên thuyền, xuôi theo nhịp chèo trên mặt hồ.",
             ACCENT, 12.0, 170),
            ("LỜI CA",
             "Ngôn từ giản dị, giàu hình tượng, mang âm hưởng dân ca quan họ.",
             (37, 99, 235, 255), 18.9, 390),
            ("ÂM VỰC",
             "Trải từ nốt trầm ấm áp đến quãng cao phóng khoáng; có lúc sâu lắng, có lúc trào dâng.",
             CORAL, 23.8, 610),
        ]:
            c = aspect_card(lab, body, label_color=col)
            add(c, st, end=33.0, x=(W - c.width) // 2, y=yy)
        # giai đoạn 3: ý nghĩa (33.1 -> hết)
        c = aspect_card("Ý NGHĨA", "Tình yêu quê hương, vẻ đẹp cảnh sắc và giá trị của âm nhạc địa phương.",
                        label_color=CORAL)
        add(c, 33.1, x=(W - c.width) // 2, y=420)
        chip = note_chip("Cảm nhận chung của nhóm về toàn bộ bài hát")
        add(chip, 42.6, x=(W - chip.width) // 2, y=852)
    else:
        top_center(heading_pill("LỜI KẾT"))
        top_left(watermark())
        m = message_card("Mỗi giai điệu quê hương đều kể một câu chuyện đáng trân trọng.")
        add(m, 1.1, x=(W - m.width) // 2, y=270)
        n = names_card()
        add(n, 4.6, x=(W - n.width) // 2, y=570)
        th = thanks_card()
        add(th, 5.2, x=(W - th.width) // 2, y=720)

    # --- subtitles (bottom) synced proportionally to VO
    lines, total = chunk_subs(sc["text"])
    t0 = sc["vo_start"]
    vo_dur = probe_dur(os.path.join(HERE, sc["vo"]))
    acc_chars = 0
    for i, ln in enumerate(lines):
        a = t0 + vo_dur * acc_chars / total
        acc_chars += len(ln)
        b = t0 + vo_dur * acc_chars / total
        im = subtitle_png(ln)
        add(im, max(a - 0.10, 0), min(b + 0.05, d), tag="_sub",
            x=(W - im.width) // 2, y=H - im.height - 36)

    # --- assemble filter graph
    kb = sc["kb"][0]
    if kb == "zi":
        z = f"min(1+0.12*on/{frames},1.12)"
        x, y = "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    elif kb == "zo":
        z = f"max(1.12-0.12*on/{frames},1.0)"
        x, y = "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    else:  # pan
        z = "1.06"
        x, y = f"(iw-iw/zoom)*on/{frames}", "ih/2-(ih/zoom/2)"

    parts = [f"[0:v]scale=2560:1440:force_original_aspect_ratio=increase,"
             f"crop=2560:1440,zoompan=z='{z}':x='{x}':y='{y}':d={frames}:s=1920x1080:fps={FPS},"
             f"format=yuv420p[base]"]
    cmd = [FF, "-y", "-i", os.path.join(HERE, img)]
    prev = "base"
    for i, (p, a, b, ox, oy) in enumerate(ov_items):
        dur = b - a
        fade = 0.4 if "_sub" not in p else 0.15
        # extend stream 0.3s past visible window so fade-out fully reaches alpha 0
        cmd += ["-framerate", str(FPS), "-loop", "1", "-t", f"{dur + 0.3:.3f}", "-i", p]
        parts.append(f"[{i+1}:v]format=rgba,"
                     f"fade=t=in:st=0:d={fade}:alpha=1,"
                     f"fade=t=out:st={max(dur - fade, 0.01):.3f}:d={fade}:alpha=1,"
                     f"setpts=PTS+{a:.3f}/TB[o{i}]")
        parts.append(f"[{prev}][o{i}]overlay=x={ox}:y={oy}:eof_action=repeat[e{i}]")
        prev = f"e{i}"
    cmd += ["-filter_complex", ";".join(parts), "-map", f"[{prev}]",
            "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-r", str(FPS),
            "-pix_fmt", "yuv420p", "-t", f"{d:.3f}", os.path.join(HERE, f"scene_{name}.mp4")]
    run(cmd)
    return f"scene_{name}.mp4"

# ---------------------------------------------------------------- audio
def probe_dur(path):
    r = subprocess.run([FF, "-i", path], capture_output=True, text=True)
    m = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", r.stderr)
    h, mnt, s = int(m.group(1)), int(m.group(2)), float(m.group(3))
    return h * 3600 + mnt * 60 + s

def decode_mono(path):
    r = subprocess.run([FF, "-v", "error", "-i", path, "-f", "f32le", "-ac", "1",
                        "-ar", str(SR), "-"], capture_output=True)
    return np.frombuffer(r.stdout, dtype=np.float32).copy()

def synth_music(dur):
    n = int(SR * dur)
    t = np.arange(n) / SR
    L = np.zeros(n, dtype=np.float64)
    chords = [(48, [0, 4, 7, 11]), (45, [0, 3, 7, 10]), (41, [0, 4, 7, 11]), (43, [0, 4, 7, 10])]
    seg = 4.0
    k = 0
    while k * seg < dur:
        root, iv = chords[k % 4]
        s0 = k * seg
        i0, i1 = int(s0 * SR), min(int((s0 + seg + 1.5) * SR), n)
        tt = t[i0:i1] - s0
        env = np.minimum(tt / 1.5, 1.0) * np.clip((seg + 1.5 - tt) / 1.5, 0, 1)
        for j in iv:
            f = 440 * 2 ** ((root + j - 69) / 12)
            L[i0:i1] += 0.16 * env * np.sin(2 * np.pi * f * tt)
        k += 1
    slot = 0.833
    j = 0
    while j * slot < dur:
        root, iv = chords[int((j * slot) // seg) % 4]
        deg = [0, 1, 2, 3, 2, 1][j % 6]
        note = root + 12 + iv[min(deg, len(iv) - 1)]
        f = 440 * 2 ** ((note - 69) / 12)
        i0 = int(j * slot * SR)
        i1 = min(int((j * slot + 1.4) * SR), n)
        tt = t[i0:i1] - j * slot
        env = np.exp(-tt * 2.2) * np.minimum(tt / 0.01, 1)
        L[i0:i1] += 0.10 * env * (np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(4 * np.pi * f * tt))
        j += 1
    L /= max(np.max(np.abs(L)), 1e-9)
    fi = int(2 * SR)
    L[:fi] *= np.linspace(0, 1, fi)
    fo = int(5 * SR)
    L[-fo:] *= np.linspace(1, 0, fo)
    return L.astype(np.float32)

def build_audio():
    n = int(round(TOTAL * SR))
    voice = np.zeros(n, dtype=np.float32)
    clip_rms = []
    for sc, st in zip(SCENES, starts):
        x = decode_mono(os.path.join(HERE, sc["vo"]))
        pk = np.max(np.abs(x)) or 1.0
        x = x * (0.9 / pk)
        clip_rms.append(float(np.sqrt(np.mean(x ** 2))))
        a = int(round((st + sc["vo_start"]) * SR))
        b = min(a + len(x), n)
        voice[a:b] += x[:b - a]
    music = synth_music(TOTAL)
    target = float(np.mean(clip_rms)) * 0.17
    music *= target / max(float(np.sqrt(np.mean(music ** 2))), 1e-9)
    mix = voice + music
    peak = np.max(np.abs(mix)) or 1.0
    if peak > 0.98:
        mix = mix * (0.98 / peak)
    stereo = np.stack([mix, mix], axis=1)
    pcm = (np.clip(stereo, -1, 1) * 32767).astype(np.int16)
    out = os.path.join(HERE, "audio_mix.wav")
    with wave.open(out, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print(f"[audio] mix written: {out} ({n/SR:.2f}s)")
    return out

# ---------------------------------------------------------------- main
def main():
    files = []
    for i, sc in enumerate(SCENES):
        files.append(build_scene(sc, i))
    # xfade chain
    offsets, acc = [], 0.0
    for i, sc in enumerate(SCENES):
        if i == 0:
            acc = sc["d"]
            continue
        offsets.append(acc - XFADE)
        acc += sc["d"] - XFADE
    cmd = [FF, "-y"]
    for f in files:
        cmd += ["-i", os.path.join(HERE, f)]
    fc = []
    cur = "[0:v]"
    for i in range(1, len(files)):
        out = "[vout]" if i == len(files) - 1 else f"[x{i}]"
        fc.append(f"{cur}[{i}:v]xfade=transition=fade:duration={XFADE}:offset={offsets[i-1]:.3f}{out}")
        cur = out
    cmd += ["-filter_complex", ";".join(fc), "-map", "[vout]",
            "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-r", str(FPS),
            "-pix_fmt", "yuv420p", os.path.join(HERE, "video_only.mp4")]
    run(cmd)

    audio = build_audio()

    final = os.path.join(HERE, "Giai_dieu_que_huong.mp4")
    run([FF, "-y", "-i", os.path.join(HERE, "video_only.mp4"), "-i", audio,
         "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
         "-movflags", "+faststart", "-shortest", final])
    print("FINAL:", final, f"({probe_dur(final):.2f}s)")

if __name__ == "__main__":
    main()
