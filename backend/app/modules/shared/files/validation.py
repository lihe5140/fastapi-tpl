import csv
import re
from collections.abc import Sequence
from io import BytesIO, StringIO
from pathlib import Path

from fastapi import HTTPException
from PIL import Image, ImageOps

IMAGES = {"jpg": "JPEG", "png": "PNG", "webp": "WEBP"}
MB = 1024 * 1024


def extension(name: str) -> str:
    if not 1 <= len(name) <= 255 or re.search(r"[/\\\x00-\x1f\x7f]", name):
        raise HTTPException(422, "文件名不合法")
    ext = Path(name).suffix[1:].lower()
    return "jpg" if ext == "jpeg" else ext


def image_bytes(
    data: bytes, formats: Sequence[str], *, avatar: bool = False, quality: int | None = None
) -> bytes:
    if not any(f in IMAGES for f in formats):
        raise HTTPException(403, "未启用图片上传格式")
    try:
        with Image.open(
            BytesIO(data), formats=[IMAGES[f] for f in formats if f in IMAGES]
        ) as image:
            if max(image.size) > 4096 or getattr(image, "is_animated", False):
                raise HTTPException(422, "仅支持最大边长 4096 像素的静态图片")
            image.load()
            if not avatar and quality is None:
                return data
            result = ImageOps.exif_transpose(image).convert("RGBA")
            if avatar:
                result = ImageOps.fit(result, (256, 256))
            else:
                result.thumbnail((1280, 1280))
            result.info.clear()
            output = BytesIO()
            result.save(output, "WEBP", quality=quality or 88)
            return output.getvalue()
    except (OSError, ValueError, Image.DecompressionBombError, SyntaxError) as exc:
        raise HTTPException(422, "图片无效或实际格式不匹配") from exc


def validate(data: bytes, ext: str) -> str:
    if not data:
        raise HTTPException(422, "文件不能为空")
    if ext in IMAGES:
        image_bytes(data, [ext])
        return "image/" + IMAGES[ext].lower()
    try:
        text = data.decode("utf-8-sig")
        if not text.strip() or re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", text):
            raise ValueError
        if ext == "csv":
            reader = csv.reader(StringIO(text), strict=True)
            width = len(next(reader))
            if width < 1 or any(len(row) != width for row in reader if row):
                raise ValueError
        elif ext != "txt":
            raise ValueError
    except (ValueError, csv.Error, StopIteration) as exc:
        raise HTTPException(422, "请上传有效的 UTF-8 文本或列数一致的 CSV") from exc
    return "text/plain" if ext == "txt" else "text/csv"
