"""Make web copies of project photos and videos, each marked "VivienKitchenDesign".

Originals stay in project-photos/<project>/ (not uploaded to the website).
Web copies go to src/images/project-<short>-*.jpg / .mp4.

    py -I tools/project_media.py taman-eko-botani-2
"""
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'project-photos')
OUT = os.path.join(ROOT, 'src', 'images')
MARK = 'VivienKitchenDesign'
FONT = 'C:/Windows/Fonts/arialbd.ttf'

# (source file or "video.mp4@seconds", output name, crop box as fractions (left, top, right, bottom) or None, longest side in px)
PROJECTS = {
    'taman-eko-botani-2': ('teb2', [
        ('06.jpeg', 'hero', None, 1600),
        ('07.jpeg', 'side-a', None, 1200),
        ('13.jpeg', 'side-b', None, 1200),
        ('11.jpeg', 'after', None, 1200),
        ('V02.mp4@60', 'before-1', (0, 0, 1, 0.389), 1200),
        ('16.jpeg', 'dish-rack', None, 1200),
        ('19.jpeg', 'pull-out', None, 1200),
        ('22.jpeg', 'drawers', None, 1200),
        ('15.jpeg', 'tall-unit', None, 1200),
        ('25.jpeg', 'handover', None, 1200),
    ], [('V01.mp4', 'tour', 8)]),   # (video, output name, second used as the cover picture)
    'Eko Tropika Masai': ('eko', [
        ('17.jpg', 'hero', None, 1600),
        ('21.jpg', 'stone', None, 1200),
        ('01.jpg', 'tall-unit', None, 1200),
        ('40.jpg', 'dish-rack', None, 1200),
        ('26.jpg', 'drawers', None, 1200),
        ('29.jpg', 'pull-out', None, 1200),
        ('24.jpg', 'glass', None, 1200),
        ('Photo from vivien cm kitchen design', 'before-1', None, 1200),
        ('16.jpg', 'after', None, 1200),
        ('Photo from vivien cm kitchen design (4)', 'marking', None, 1200),
        ('Photo from vivien cm kitchen design (7)', 'tiling', None, 1200),
        ('41.jpg', 'handover', None, 1280, 'tall'),   # 9:16, shown next to the vertical video
    ], [('V01.mp4', 'tour', 3)]),
}


def mark(im):
    """Watermark in the lower right corner: white text with a soft shadow, readable on light and dark photos."""
    im = im.convert('RGB')
    w, h = im.size
    size = max(18, round(max(w * 0.034, h * 0.026)))
    font = ImageFont.truetype(FONT, size)
    l, t, r, b = font.getbbox(MARK)
    pad = round(w * 0.028)
    x, y = w - (r - l) - pad - l, h - (b - t) - pad - t
    shadow = Image.new('L', im.size, 0)
    ImageDraw.Draw(shadow).text((x, y), MARK, font=font, fill=200)
    shadow = shadow.filter(ImageFilter.GaussianBlur(max(2, size // 8)))
    im.paste(Image.new('RGB', im.size, (0, 0, 0)), (0, 0), shadow)
    layer = Image.new('RGBA', im.size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).text((x, y), MARK, font=font, fill=(255, 255, 255, 230))
    return Image.alpha_composite(im.convert('RGBA'), layer).convert('RGB')


def frame(video, sec):
    tmp = os.path.join(ROOT, 'project-photos', '_frame.png')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(sec), '-i', video, '-frames:v', '1', tmp], check=True)
    im = Image.open(tmp).copy()
    os.remove(tmp)
    return im


def main(project):
    short, photos, videos = PROJECTS[project]
    src = os.path.join(RAW, project)
    for name, out, crop, longest, *shape in photos:
        if '@' in name:
            v, sec = name.split('@')
            im = frame(os.path.join(src, v), float(sec))
        else:
            im = ImageOps.exif_transpose(Image.open(os.path.join(src, name)))
        if crop:
            w, h = im.size
            im = im.crop((round(crop[0] * w), round(crop[1] * h), round(crop[2] * w), round(crop[3] * h)))
        w, h = im.size   # crop to the shape the page shows (hero 16:9, others 3:4) so the watermark is never cut off
        if out == 'hero':
            im = ImageOps.fit(im, (w, w * 9 // 16) if w * 9 <= h * 16 else (h * 16 // 9, h))
        elif shape == ['tall']:
            im = ImageOps.fit(im, (w, w * 16 // 9) if w * 16 <= h * 9 else (h * 9 // 16, h))
        else:
            im = ImageOps.fit(im, (w, w * 4 // 3) if w * 4 <= h * 3 else (h * 3 // 4, h))
        im.thumbnail((longest, longest), Image.LANCZOS)
        path = os.path.join(OUT, f'project-{short}-{out}.jpg')
        mark(im).save(path, quality=80, optimize=True, progressive=True)
        print(path, im.size, os.path.getsize(path) // 1024, 'KB')
    for name, out, cover in videos:
        path = os.path.join(OUT, f'project-{short}-{out}.mp4')
        # 720p (1280 wide if landscape, 720 wide if portrait), watermark bottom right, small file that starts quickly
        vw, vh = frame(os.path.join(src, name), 1).size
        width, short_side = (1280, 720) if vw > vh else (720, 720)
        fs, pad = round(short_side * 0.045), round(short_side * 0.04)
        draw = (f"drawtext=fontfile='C\\:/Windows/Fonts/arialbd.ttf':text='{MARK}':fontsize={fs}:"
                f"fontcolor=white@0.85:shadowcolor=black@0.5:shadowx=2:shadowy=2:x=w-tw-{pad}:y=h-th-{pad}")
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', os.path.join(src, name), '-vf', f'scale={width}:-2,{draw}',
                        '-c:v', 'libx264', '-crf', '28', '-preset', 'slow', '-c:a', 'aac', '-b:a', '96k',
                        '-movflags', '+faststart', path], check=True)
        im = frame(path, cover)   # the video already carries the watermark
        poster = os.path.join(OUT, f'project-{short}-{out}-poster.jpg')
        im.convert('RGB').save(poster, quality=78, optimize=True, progressive=True)
        print(path, os.path.getsize(path) // 1024, 'KB; poster', os.path.getsize(poster) // 1024, 'KB')


if __name__ == '__main__':
    main(sys.argv[1])
