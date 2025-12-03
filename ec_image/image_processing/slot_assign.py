from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

from ec_image.image_processing.image_loader import ImageRecord


@dataclass(slots=True)
class JanSlotLayout:
    """
    1JANグループ分のスロット割り当て状態を保持する
    """

    jan: str
    slots: Dict[int, ImageRecord | None]
    overflow: List[ImageRecord]


def _parse_slot_index(
    record: ImageRecord,
    jan: str,
    frame_offset: int,
) -> int | None:
    """
    ファイル名が {JAN}_{frame}.{ext} 形式か判定し、
    該当する場合は frame_offset を考慮した枠番号(1~)を返す。
    それ以外は None を返す。
    """
    stem = record.path.stem
    prefix = f"{jan}_"

    if not stem.startswith(prefix):
        return None

    num_str = stem[len(prefix) :]
    if not num_str.isdecimal():
        return None

    frame = int(num_str)
    slot_index = frame - frame_offset
    if slot_index < 1:
        return None

    return slot_index


def assign_slots_for_jan(
    jan: str,
    images: list[ImageRecord],
    group_size: int,
    frame_offset: int,
) -> JanSlotLayout:
    """
    1JANグループの画像を枠に割り当てる。

    ルール:
    1. ファイル名が {JAN}_{50 + 枠番号}.{ext} 形式なら、その枠に配置
    2. それ以外のファイルは、空いている枠にファイル名昇順で割り当て
        - 自動割当対象は EC1~16
        - EC17~20 はフォーマット一致時のみ自動配置
    3. 枠に入り切らなかった画像は overflow に入れる
    """

    # 枠初期化
    slots: dict[int, ImageRecord | None] = {i: None for i in range(1, group_size + 1)}
    remaining: list[ImageRecord] = []

    # * ----- 保存フォーマット通りのファイル名の画像を配置 ----- *
    for rec in images:
        slot_idx = _parse_slot_index(rec, jan, frame_offset)
        if slot_idx is None:
            remaining.append(rec)
            continue

        # * ----- フレーム番号外の番号は remaining で保留 ----- *
        if not (1 <= slot_idx <= group_size):
            remaining.append(rec)
            continue

        # * ----- すでに適用枠に画像がある場合は先着順優先で保留 ----- *
        if slots[slot_idx] is None:
            slots[slot_idx] = rec
        else:
            remaining.append(rec)

    # * ----- 残りと保留画像を空枠へ配置 ----- *
    remaining.sort(key=lambda r: r.path.name)
    overflow: list[ImageRecord] = []

    for rec in remaining:
        assigned = False

        for slot_idx in range(1, min(16, group_size) + 1):
            if slots[slot_idx] is None:
                slots[slot_idx] = rec
                assigned = True
                break

        if not assigned:
            overflow.append(rec)

    return JanSlotLayout(jan=jan, slots=slots, overflow=overflow)
