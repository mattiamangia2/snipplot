"""Write a chart to SVG, PNG, GIF or MP4."""

import io
import re
import shutil
import subprocess
from importlib.resources import files
from pathlib import Path
from xml.sax.saxutils import unescape

from .paper import _widths


def _tools():
    try:
        import resvg_py
        from PIL import Image
    except ImportError:
        raise ImportError('Images need extra packages: pip install "chartzero[image]"') from None
    return resvg_py, Image


def png(svg, scale=1.0):
    resvg_py, _ = _tools()
    font = files("chartzero").joinpath("fonts/BricolageGrotesque-ExtraBold.ttf")
    # Letters that our font does not have (Greek, Chinese, emoji) come from the fonts of the computer.
    known = all(c in _widths() or c.isspace() for t in re.findall(r"<text[^>]*>([^<]*)", svg) for c in unescape(t))
    return bytes(resvg_py.svg_to_bytes(svg_string=svg, font_files=[str(font)], skip_system_fonts=known, zoom=scale))


def save(chart, path, fps=15, hold=1.5, scale=1.0):
    path = Path(path)
    kind = path.suffix.lower()
    if kind == ".svg":
        path.write_text(chart.svg(), "utf-8")
    elif kind == ".png":
        path.write_bytes(png(chart.svg(embed_font=False), scale))
    elif kind in (".gif", ".mp4"):
        _animate(chart, path, kind, fps, hold, scale)
    else:
        raise ValueError(f"Cannot write {kind or 'a file without extension'}. Use .svg, .png, .gif or .mp4.")
    return path


def _animate(chart, path, kind, fps, hold, scale):
    _, Image = _tools()
    if kind == ".mp4" and not shutil.which("ffmpeg"):
        raise RuntimeError("MP4 needs ffmpeg on your computer. A .gif works without it.")
    count = round((chart.duration + hold) * fps)
    frames = (Image.open(io.BytesIO(png(chart.svg(i / fps, embed_font=False), scale))).convert("RGB")
              for i in range(count))
    if kind == ".gif":
        first = next(frames)
        # One palette for the whole film, taken from the finished chart, so colours do not flicker.
        final = Image.open(io.BytesIO(png(chart.svg(embed_font=False), scale))).convert("RGB")
        palette = final.quantize(128)
        images = [f.quantize(palette=palette, dither=Image.Dither.NONE) for f in (first, *frames)]
        images[0].save(path, save_all=True, append_images=images[1:], duration=round(1000 / fps), loop=0)
        return
    first = next(frames)
    width, height = (v - v % 2 for v in first.size)
    command = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{width}x{height}",
               "-r", str(fps), "-i", "-", "-vf", "scale=out_color_matrix=bt709,format=yuv420p",
               "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
               "-c:v", "libx264", "-crf", "17", "-movflags", "+faststart", str(path)]
    process = subprocess.Popen(command, stdin=subprocess.PIPE)
    for frame in (first, *frames):
        process.stdin.write(frame.crop((0, 0, width, height)).tobytes())
    process.stdin.close()
    if process.wait():
        raise RuntimeError("ffmpeg could not write the video.")
