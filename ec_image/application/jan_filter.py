from __future__ import annotations

import ec_image.config.runtime_data as rd

def rebuild_visible_jans(show_checked_only: bool) -> None:
    """JAN表示フィルタを更新する

    Args:
        show_checked_only: Trueのとき、チェックONのJANだけ visible_jan_list に残す
    """

    if not show_checked_only:
        rd.scan.visible_jan_list = list[str](rd.scan.jan_list)
    else:
        rd.scan.visible_jan_list = [
            jan for jan in rd.scan.jan_list if rd.scan.jan_selected.get(jan, True)
        ]


def set_all_jan_checked(value: bool) -> None:
    """すべてのJANの選択状態を一括設定する

    Args:
        value: Trueで全選択、Falseで全解除
    """

    rd.scan.jan_selected = {jan: bool(value) for jan in rd.scan.jan_list}


def invert_jan_checked() -> None:
    """すべてのJANの選択状態を反転する"""

    rd.scan.jan_selected = {
        jan: (not rd.scan.jan_selected.get(jan, True)) for jan in rd.scan.jan_list
    }