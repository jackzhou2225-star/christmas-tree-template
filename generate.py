# -*- coding: utf-8 -*-
"""
圣诞时光树模板 · 本地生成器

用法：
  python generate.py --photos "D:\\照片文件夹"
  python generate.py --photos "D:\\照片文件夹" --name "林女士" --date-text "2024.12.24 初见 · 2026 圣诞" --subtitle "把我们的日常，挂成一棵圣诞树"

产物：dist/index.html 与 dist/assets
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import re
import shutil
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

try:
    import pillow_heif  # type: ignore
    pillow_heif.register_heif_opener()
except Exception:
    pass

try:
    import cv2  # type: ignore
    import numpy as np  # type: ignore
except Exception:
    cv2 = None
    np = None

ROOT = Path(__file__).resolve().parent
TEMPLATE = ROOT / "index.html"
SOURCE_ASSETS = ROOT / "assets"
OUT_ROOT = ROOT / "dist"

IMG_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".heic", ".heif"}
MAX_PHOTOS = 24
THUMB_SIZE = 640
FULL_MAX = 1280

FONT_BOLD = "C:/Windows/Fonts/msyhbd.ttc"
FONT_REGULAR = "C:/Windows/Fonts/msyh.ttc"


def font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    path = FONT_BOLD if bold else FONT_REGULAR
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()


def fit_text(draw: ImageDraw.ImageDraw, text: str, max_width: int, start_size: int,
             bold: bool = True, min_size: int = 24) -> ImageFont.FreeTypeFont:
    size = start_size
    while size > min_size:
        f = font(size, bold)
        if draw.textlength(text, font=f) <= max_width:
            return f
        size -= 2
    return font(min_size, bold)


def read_info(folder: Path) -> Dict[str, str]:
    info: Dict[str, str] = {}
    for fname in ("客户信息.txt", "信息.txt", "config.txt"):
        p = folder / fname
        if not p.exists():
            continue
        try:
            text = p.read_text(encoding="utf-8-sig")
        except Exception:
            text = p.read_text(encoding="gbk", errors="ignore")
        for line in text.splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "：" in line and "=" not in line:
                line = line.replace("：", "=", 1)
            if "=" not in line:
                continue
            k, v = line.split("=", 1)
            k = k.strip().lower()
            v = v.strip()
            mapping = {"名字": "名称", "客户": "名称", "date": "日期", "subtitle": "副标题"}
            k = mapping.get(k, k)
            if k in ("名称", "日期", "副标题") and v:
                info[k] = v
        break
    return info


def natural_key(p: Path):
    s = p.name.lower()
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", s)]


def collect_photos(folder: Path, max_photos: int) -> List[Path]:
    files = [
        p for p in folder.rglob("*")
        if p.is_file() and p.suffix.lower() in IMG_EXTS and not p.name.startswith("._")
    ]
    files = sorted(set(files), key=natural_key)
    if len(files) > max_photos:
        idxs = sorted({round(i * (len(files) - 1) / (max_photos - 1)) for i in range(max_photos)})
        files = [files[i] for i in idxs]
    return files


_FACE_CASCADE = None


def face_cascade():
    global _FACE_CASCADE
    if _FACE_CASCADE is not None:
        return _FACE_CASCADE
    if cv2 is None:
        return None
    try:
        path = str(Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml")
        _FACE_CASCADE = cv2.CascadeClassifier(path)
        if _FACE_CASCADE.empty():
            _FACE_CASCADE = None
    except Exception:
        _FACE_CASCADE = None
    return _FACE_CASCADE


def face_focal_point(im: Image.Image) -> Tuple[float, float]:
    cx, cy = 0.5, 0.46
    cascade = face_cascade()
    if cascade is None or np is None:
        return cx, cy
    try:
        gray = np.array(im.convert("L"))
        faces = cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(48, 48))
        w, h = im.size
        good = [(x, y, fw, fh) for x, y, fw, fh in faces if fw >= min(w, h) * 0.08]
        if not good:
            return cx, cy
        sx = sy = area_sum = 0.0
        for x, y, fw, fh in good:
            area = float(fw * fh)
            sx += (x + fw / 2) * area
            sy += (y + fh * 0.42) * area
            area_sum += area
        return sx / area_sum / w, sy / area_sum / h
    except Exception:
        return cx, cy


def flatten_rgb(im: Image.Image) -> Image.Image:
    im = ImageOps.exif_transpose(im)
    if im.mode in ("RGBA", "LA", "P"):
        rgba = im.convert("RGBA")
        bg = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
        bg.alpha_composite(rgba)
        return bg.convert("RGB")
    return im.convert("RGB")


def make_square_thumb(im: Image.Image) -> Image.Image:
    w, h = im.size
    side = min(w, h)
    fx, fy = face_focal_point(im)
    left = max(0, min(fx * w - side / 2, w - side))
    top = max(0, min(fy * h - side * 0.42, h - side))
    out = im.crop((int(left), int(top), int(left + side), int(top + side)))
    out = out.resize((THUMB_SIZE, THUMB_SIZE), Image.LANCZOS)
    out = ImageEnhance.Color(out).enhance(1.05)
    out = ImageEnhance.Contrast(out).enhance(1.03)
    out = ImageEnhance.Sharpness(out).enhance(1.06)
    return out


def process_photos(files: List[Path], assets_dir: Path) -> List[Dict[str, str]]:
    assets_dir.mkdir(parents=True, exist_ok=True)
    for old in assets_dir.glob("tree_*.jpg"):
        old.unlink()
    for old in assets_dir.glob("view_*.jpg"):
        old.unlink()

    records: List[Dict[str, str]] = []
    for i, src in enumerate(files, 1):
        with Image.open(src) as raw:
            im = flatten_rgb(raw)
            full = im.copy()
            full.thumbnail((FULL_MAX, FULL_MAX), Image.LANCZOS)
            view_name = f"view_{i:02d}.jpg"
            full.save(assets_dir / view_name, quality=82, optimize=True)

            thumb = make_square_thumb(im)
            thumb_name = f"tree_{i:02d}.jpg"
            thumb.save(assets_dir / thumb_name, quality=86, optimize=True)

        records.append({
            "index": f"{i:02d}",
            "thumb": f"assets/{thumb_name}",
            "full": f"assets/{view_name}",
        })
    return records


def make_share_image(name: str, date_text: str, out_path: Path) -> None:
    size = 1000
    bg_path = SOURCE_ASSETS / "bg_gold.jpg"
    if bg_path.exists():
        bg = Image.open(bg_path).convert("RGB")
        bg = ImageOps.fit(bg, (size, size), Image.LANCZOS).filter(ImageFilter.GaussianBlur(5))
    else:
        bg = Image.new("RGB", (size, size), (35, 10, 20))
    canvas = bg.convert("RGBA")
    overlay = Image.new("RGBA", (size, size), (20, 5, 12, 118))
    canvas.alpha_composite(overlay)
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle((46, 46, size - 46, size - 46), radius=28,
                        outline=(232, 199, 132, 220), width=4)
    small = fit_text(d, date_text, 760, 34, False, 24)
    d.text(((size - d.textlength(date_text, font=small)) / 2, 178),
           date_text, font=small, fill=(238, 214, 166, 255))
    title = f"{name}的圣诞礼物" if name else "圣诞时光树"
    f1 = fit_text(d, title, 820, 104, True, 58)
    d.text(((size - d.textlength(title, font=f1)) / 2, 365),
           title, font=f1, fill=(255, 248, 238, 255))
    sub = "把我们的日常，挂成一棵圣诞树"
    f2 = fit_text(d, sub, 760, 42, False, 28)
    d.text(((size - d.textlength(sub, font=f2)) / 2, 520),
           sub, font=f2, fill=(255, 226, 235, 255))
    canvas.convert("RGB").save(out_path, quality=90, optimize=True)


def build_html(name: str, date_text: str, subtitle: str,
               records: List[Dict[str, str]], build_id: str) -> str:
    page = TEMPLATE.read_text(encoding="utf-8")
    safe_name = html.escape(name or "")
    safe_date = html.escape(date_text)
    safe_sub = html.escape(subtitle)

    title = f"{safe_name}的圣诞礼物｜我们的时光树" if safe_name else "圣诞时光树｜我们的时光树"
    page = re.sub(r"<title>.*?</title>", f"<title>{title}</title>", page, count=1, flags=re.S)
    page = re.sub(r'(<meta name="description" content=")[^"]*(")',
                  lambda m: m.group(1) + f"{safe_date}，把日常挂成一棵圣诞树。" + m.group(2), page, count=1)
    page = re.sub(r'(<meta property="og:title" content=")[^"]*(")',
                  lambda m: m.group(1) + title + m.group(2), page, count=1)
    page = re.sub(r'(<meta property="og:description" content=")[^"]*(")',
                  lambda m: m.group(1) + safe_sub + m.group(2), page, count=1)
    page = re.sub(r'(<div class="cover-date">).*?(</div>)',
                  lambda m: m.group(1) + safe_date + m.group(2), page, count=1, flags=re.S)
    cover_title = f"{safe_name}<br>圣诞礼物" if safe_name else "我们的<br>圣诞礼物"
    page = re.sub(r'(<h1 class="cover-title">).*?(</h1>)',
                  lambda m: m.group(1) + cover_title + m.group(2), page, count=1, flags=re.S)
    page = re.sub(r'(<p class="cover-sub">).*?(</p>)',
                  lambda m: m.group(1) + safe_sub + m.group(2), page, count=1, flags=re.S)

    tree_imgs = "".join(
        f'<img src="{r["thumb"]}" data-full="{r["full"]}" alt="">'
        for r in records
    )
    page = re.sub(r'(<div class="tree-src"[^>]*>).*?(</div>)',
                  lambda m: m.group(1) + tree_imgs + m.group(2), page, count=1, flags=re.S)
    preload_imgs = "".join(
        f'  <img src="{r["full"]}" alt="" loading="lazy">\n'
        for r in records
    )
    page = re.sub(r'(<!-- 预览大图打包声明.*?<div[^>]*>).*?(</div>)',
                  lambda m: m.group(1) + "\n" + preload_imgs + m.group(2), page, count=1, flags=re.S)
    page = re.sub(r"v=20\d+", f"v={build_id}", page)
    return page


def copy_runtime_assets(page: str, out_dir: Path) -> None:
    assets_out = out_dir / "assets"
    assets_out.mkdir(parents=True, exist_ok=True)
    refs = set()
    for m in re.finditer(r'(?:src|href)=["\'](assets/[^"\'?]+)|url\(\s*["\']?(assets/[^"\')?]+)', page):
        refs.add(m.group(1) or m.group(2))
    for ref in refs:
        src = SOURCE_ASSETS / Path(ref).name
        dst = out_dir / ref
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.exists():
            shutil.copy2(src, dst)


def verify_assets(page: str, out_dir: Path) -> List[str]:
    refs = set()
    for m in re.finditer(r'(?:src|href)=["\'](assets/[^"\'?#]+)|url\(\s*["\']?(assets/[^"\')?#]+)', page):
        refs.add(m.group(1) or m.group(2))
    missing = [ref for ref in sorted(refs) if not (out_dir / ref).exists()]
    return missing


def main() -> int:
    parser = argparse.ArgumentParser(description="圣诞时光树本地生成器")
    parser.add_argument("--photos", type=str, required=True, help="照片文件夹路径")
    parser.add_argument("--name", type=str, default="", help="称呼，默认用文件夹名")
    parser.add_argument("--date-text", type=str, default="", help="封面日期文案")
    parser.add_argument("--subtitle", type=str, default="", help="封面副标题")
    parser.add_argument("--max-photos", type=int, default=MAX_PHOTOS)
    args = parser.parse_args()

    photo_dir = Path(args.photos).expanduser().resolve()
    if not photo_dir.exists():
        print(f"照片文件夹不存在：{photo_dir}")
        return 2

    info = read_info(photo_dir)
    name = (args.name or info.get("名称") or photo_dir.name).strip()
    date_text = args.date_text or info.get("日期") or f"{dt.date.today().year} 圣诞季"
    subtitle = args.subtitle or info.get("副标题") or "把我们的日常，挂成一棵圣诞树"

    files = collect_photos(photo_dir, args.max_photos)
    if not files:
        print("没有找到可用照片，支持 jpg、jpeg、png、webp、bmp、heic、heif。")
        return 2
    if len(files) < 4:
        print(f"提示：仅 {len(files)} 张，树冠会偏稀疏，建议 8-24 张。")

    if OUT_ROOT.exists():
        shutil.rmtree(OUT_ROOT)
    out_dir = OUT_ROOT
    assets_dir = out_dir / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)

    records = process_photos(files, assets_dir)
    make_share_image(name, date_text, assets_dir / "share.jpg")
    build_id = dt.datetime.now().strftime("%Y%m%d%H%M")
    page = build_html(name, date_text, subtitle, records, build_id)
    (out_dir / "index.html").write_text(page, encoding="utf-8")
    copy_runtime_assets(page, out_dir)
    missing = verify_assets(page, out_dir)

    print(f"生成完成：{out_dir}")
    print(f"照片数量：{len(records)}")
    if missing:
        print("缺少资源：")
        for item in missing:
            print(f"  - {item}")
        return 1
    print("资源检查通过，可直接打开 dist/index.html 预览。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
