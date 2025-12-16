from __future__ import annotations

import re
from dataclasses import dataclass
from logging import getLogger
from pathlib import Path
from typing import Dict, List

JAN_PATTERN = re.compile(r"(?<!\d)(\d{13})(?!\d)")

MIN_WIDTH = 500
MIN_HEIGHT = 500

models_logger = getLogger(__name__)


@dataclass(slots=True)
class ImageRecord:
    """
    読み込んだ1枚の画像に対応するメタ情報を保持するクラス
    """

    path: Path
    width: int
    height: int
    keys: list[str]  # ファイル名が含むJAN 順番は出現順


@dataclass(slots=True)
class JanSlotLayout:
    """
    1JANグループ分のスロット割り当て状態を保持する
    """

    jan: str
    slots: Dict[int, ImageRecord | None]
    overflow: List[ImageRecord]


def extract_jan_keys(path: Path) -> list[str]:
    """
    ファイル名からJANをキーとして抽出
    出現順に格納したリストを返す
    """
    stem = path.stem
    return JAN_PATTERN.findall(stem)
