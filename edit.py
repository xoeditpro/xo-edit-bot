"""Core video-edit engine: caption burn + look presets. Stdlib + ffmpeg only."""
import json, os, re, subprocess, tempfile

FONT_AR = "Noto Kufi Arabic"
FONT_EN = "DejaVu Sans"

LOOKS = {
    "clean":  "eq=saturation=1.05:contrast=1.04",
    "punch":  "eq=saturation=1.30:contrast=1.14:brightness=0.02,unsharp=5:5:0.8",
    "cinema": "eq=saturation=1.12:contrast=1.10,curves=blue='0/0.05 0.5/0.52 1/0.95':red='0/0.03 0.5/0.5 1/1',vignette=PI/4.5",
    "warm":   "eq=saturation=1.18:contrast=1.06,colorbalance=rs=0.06:gs=0.01:bs=-0.05",
}

def probe(path):
    out = subprocess.run(["ffprobe","-v","error","-print_format","json","-show_streams","-show_format",path],
                         capture_output=True, text=True, check=True).stdout
    d = json.loads(out)
    v = next(s for s in d["streams"] if s["codec_type"] == "video")
    a = next((s for s in d["streams"] if s["codec_type"] == "audio"), None)
    num, den = (v.get("avg_frame_rate") or "30/1").split("/")
    fps = float(num) / float(den or 1) if float(den or 1) else 30.0
    return {"w": int(v["width"]), "h": int(v["height"]), "dur": float(d["format"]["duration"]),
            "fps": fps, "audio": a is not None}

def _wrap(text, limit):
    words, lines, cur = text.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 <= limit:
            cur = (cur + " " + w).strip()
        else:
            if cur: lines.append(cur)
            cur = w
    if cur: lines.append(cur)
    return lines

def _is_ar(s):
    return bool(re.search(r"[\u0600-\u06FF]", s))

def build_ass(text, dur, w, h, font_scale=1.0):
    """Split caption text into <=2-line chunks spread evenly over the clip."""
    lines = []
    for para in [p for p in re.split(r"\n+", text.strip()) if p.strip()]:
        limit = 34 if _is_ar(para) else 30
        lines.extend(_wrap(para, limit))
    # pair up to 2 lines per screen
    screens = [lines[i:i+2] for i in range(0, len(lines), 2)] or [[""]]
    per = max(1.2, min(4.5, dur / max(1, len(screens))))
    fs_ar = int(min(w, h) * 0.062 * font_scale)
    fs_en = int(min(w, h) * 0.056 * font_scale)
    mv = int(h * 0.17)
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: AR,{FONT_AR},{fs_ar},&H00FFFFFF,&H000000FF,&H00101010,&H80000000,-1,0,0,0,100,100,0,0,1,6,2,2,60,60,{mv},1
Style: EN,{FONT_EN},{fs_en},&H00FFFFFF,&H000000FF,&H00101010,&H80000000,-1,0,0,0,100,100,0,0,1,6,2,2,60,60,{mv},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    def ts(t):
        h_, r = divmod(t, 3600); m_, s = divmod(r, 60)
        return f"{int(h_)}:{int(m_):02d}:{s:05.2f}"
    ev = []
    for i, chunk in enumerate(screens):
        st, en = i * per, min(dur, (i + 1) * per)
        if st >= dur: break
        txt = "\\N".join(chunk)
        style = "AR" if _is_ar(txt) else "EN"
        ev.append(f"Dialogue: 0,{ts(st)},{ts(en)},{style},,0,0,0,,{txt}")
    return head + "\n".join(ev) + "\n"

def render(src, dst, look="clean", caption="", vertical=False, tmpdir=None, max_bytes=45*1024*1024):
    info = probe(src)
    look_f = LOOKS.get(look, LOOKS["clean"])
    out_h = int(os.environ.get("OUT_H", "1920"))   # 1280 keeps a small free instance in RAM
    if vertical:
        w, h = (out_h * 9) // 16, out_h
        # cover-crop to 9:16
        vf = f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}"
    else:
        w, h = min(1920, info["w"]), min(out_h * 9 // 16, info["h"])
        vf = f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2"
    vf += "," + look_f
    tmp = tempfile.mkdtemp(dir=tmpdir)
    ass_path = os.path.join(tmp, "cap.ass")
    if caption.strip():
        open(ass_path, "w", encoding="utf-8").write(build_ass(caption, info["dur"], w, h))
        vf += f",ass={ass_path}"
    crf = 21
    for attempt in range(3):
        cmd = ["ffmpeg","-y","-i",src,"-vf",vf,"-c:v","libx264","-preset","veryfast","-crf",str(crf),
               "-pix_fmt","yuv420p","-movflags","+faststart"]
        cmd += (["-c:a","aac","-b:a","128k"] if info["audio"] else ["-an"])
        cmd += ["-t", f"{info['dur']:.2f}", dst]
        subprocess.run(cmd, capture_output=True, text=True, check=True)
        if os.path.getsize(dst) <= max_bytes:
            break
        crf += 6          # too heavy for Telegram's send limit: re-encode smaller
    return dst
