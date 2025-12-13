from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass
from logging import getLogger
from pathlib import Path
from typing import Iterable

import dearpygui.dearpygui as dpg
from PIL import Image

import ec_image.config.runtime_data as rd
from ec_image.config.config import Settings

loader_logger = getLogger(__name__)

JAN_PATTERN = re.compile(r"(?<!\d)(\d{13})(?!\d)")

MIN_WIDTH = 500
MIN_HEIGHT = 500


@dataclass(slots=True)
class ImageRecord:
    """
    読み込んだ1枚の画像に対応するメタ情報を保持するクラス
    """

    path: Path
    width: int
    height: int
    keys: list[str]  # ファイル名が含むJAN 順番は出現順


def extract_jan_keys(path: Path) -> list[str]:
    """
    ファイル名からJANをキーとして抽出
    出現順に格納したリストを返す
    """
    stem = path.stem
    return JAN_PATTERN.findall(stem)


def scan_images(root: Path, config: Settings) -> list[ImageRecord]:
    """
    選択ディレクトリ配下を再帰的に走査し、
    - 拡張子フィルタ
    - サイズフィルタ
    を通過したものだけ ImageRecord として返す
    """
    allowed_exts = config.image_extensions
    records: list[ImageRecord] = []

    for p in root.rglob("*"):
        if not p.is_file():
            continue

        if p.suffix.lower() not in allowed_exts:
            continue

        try:
            with Image.open(p) as img:
                width, height = img.size
        except Exception as e:
            loader_logger.warning(f"画像を開けませんでした: {p} ({e})")
            continue

        if width < MIN_WIDTH or height < MIN_HEIGHT:
            continue

        keys = extract_jan_keys(p)
        records.append(ImageRecord(path=p, width=width, height=height, keys=keys))

    return records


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
            width, height = img.size

            raw = img.tobytes()
    except Exception as e:
        loader_logger.warning(f"サムネイル生成に失敗しました: {path} ({e})")
        rd.texture_cache[path] = 0
        return 0

    data = [c / 255.0 for c in raw]

    texture_tag = f"tex::{hash(path)}"

    dpg.add_static_texture(
        width, height, data, tag=texture_tag, parent="texture_registry"
    )

    rd.texture_cache[path] = texture_tag
    return texture_tag


def group_by_jan_for_preview(
    records: Iterable[ImageRecord],
    some_jan: bool,
) -> tuple[dict[str, list[ImageRecord]], list[ImageRecord]]:
    """
    プレビュー用グループ化
    - some_jan = True:
        1枚の画像が持つすべてのキーに属する
    - some_jan = False:
        最初にマッチしたキーにだけ属する

    return:
        (JANごとのグループ, キーを1つも持たない画像リスト)
    """
    groups: dict[str, list[ImageRecord]] = defaultdict(list)
    no_key: list[ImageRecord] = []

    for rec in records:
        if not rec.keys:
            no_key.append(rec)
            continue

        if some_jan:
            for key in rec.keys:
                groups[key].append(rec)
        else:
            key = rec.keys[0]
            groups[key].append(rec)

    return groups, no_key
