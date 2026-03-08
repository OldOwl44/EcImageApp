from __future__ import annotations

from pathlib import Path
from typing import Any

import ec_image.config.runtime_data as rd
from ec_image.image_processing.models import ImageRecord


def find_and_remove_from_slots(
    path: Path, *, scope_jan: str | None = None
) -> tuple[str, int] | None:
    """スロットから指定パスの画像を探して取り除き、(jan, slot_index) を返す

    Args:
        path: 取り除く画像のパス
        scope_jan: 検索対象JANを限定する場合に指定。Noneなら全JANを検索

    Returns:
        取り除いた (jan, slot_index)。見つからなかった場合は None
    """

    # scope_jan が指定されている場合はその JAN だけの辞書に絞る
    targets = (
        {scope_jan: rd.scan.current_slot_layouts.get(scope_jan)}
        if scope_jan is not None
        else rd.scan.current_slot_layouts
    )

    for jan, layout in targets.items():
        if layout is None:
            continue

        for slot_idx, rec in layout.slots.items():
            if rec is not None and rec.path == path:
                layout.slots[slot_idx] = None
                return (jan, slot_idx)
    return None


def return_to_unassigned_if_needed(rec: ImageRecord) -> None:
    """元々キーなし画像だったものをキーなし一覧へ戻す

    スロットから取り除かれた画像が元々 origin_no_key_paths に属していた場合、
    current_no_key_records に追加して未分類タブを再描画フラグを立てる。

    Args:
        rec: 未分類タブに戻す画像レコード
    """

    if rec.path in rd.scan.origin_no_key_paths:
        if all(r.path != rec.path for r in rd.scan.current_no_key_records):
            rd.scan.current_no_key_records.append(rec)
        rd.ui.right_dirty_unassigned = True


def iter_overflow_records_for_jan(jan: str) -> list[Any]:
    """指定 JAN の overflow (スロット未割り当て) レコードを返す

    JAN 全体の画像リストからスロット割当済のものを除外して返す。

    Args:
        jan: 対象 JAN コード

    Returns:
        list[Any]: overflow のレコードリスト
    """

    imgs = rd.scan.current_jan_groups.get(jan, [])
    layout = rd.scan.current_slot_layouts.get(jan)

    if layout is None:
        return imgs  # type: ignore[return-value]
    
    assigned_paths = {rec.path for rec in layout.slots.values() if rec is not None}
    return [rec for rec in imgs if rec.path not in assigned_paths]