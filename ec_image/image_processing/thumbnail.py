from logging import getLogger
from pathlib import Path

import dearpygui.dearpygui as dpg
from PIL import Image
from PIL.Image import Resampling

import ec_image.config.runtime_data as rd
from ec_image.config.config import Settings
from ec_image.image_processing.models import ImageRecord

thumb_logger = getLogger(__name__)


def get_thumbnail_texture(record: ImageRecord, config: Settings) -> int | str:
    """
    ImageRecord からサムネイル用のテクスチャを取得する
    すでに作成済ならキャッシュから返し、なければ新規作成して登録する
    """

    path = record.path

    if path in rd.texture_cache:
        return rd.texture_cache[path]

    try:
        with Image.open(path) as img:
            img = img.convert("RGBA")
            thumb_w, thumb_h = config.thumb_size
            img.thumbnail((thumb_w, thumb_h))

            canvas = Image.new("RGBA", (thumb_w, thumb_h), (255, 255, 255, 255))
            x = (thumb_w - img.width) // 2
            y = (thumb_h - img.height) // 2
            canvas.paste(img, (x, y))
            width, height = canvas.size
            raw = canvas.tobytes()
    except Exception as e:
        thumb_logger.warning(f"サムネイル生成に失敗しました: {path} ({e})")
        rd.texture_cache[path] = 0
        return 0

    data = [c / 255.0 for c in raw]

    texture_tag = f"tex::{hash(path)}"

    dpg.add_static_texture(
        width, height, data, tag=texture_tag, parent="texture_registry"
    )

    rd.texture_cache[path] = texture_tag
    return texture_tag


def get_preview_texture(path: Path, *, max_w=1000, max_h=1000) -> str:
    key = (path, max_w, max_h)
    cache = getattr(rd, "preview_texture_cache", None)
    if cache is None:
        rd.preview_texture_cache = {}
        cache = rd.preview_texture_cache

    if key in cache:
        return cache[key]

    with Image.open(path) as img:
        img = img.convert("RGBA")

        img.thumbnail((max_w, max_h))

        canvas = Image.new("RGBA", (max_w, max_h), (255, 255, 255, 255))
        x = (max_w - img.width) // 2
        y = (max_h - img.height) // 2
        canvas.paste(img, (x, y))

        width, height = canvas.size
        raw = canvas.tobytes()

        data = [c / 255.0 for c in raw]
        tex_tag = f"tex::preview{hash(key)}"
        dpg.add_static_texture(canvas.width, canvas.height, data, tag=tex_tag, parent="texture_registry")

    cache[key] = tex_tag
    return tex_tag
