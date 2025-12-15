from __future__ import annotations

from typing import Any, Callable

import dearpygui.dearpygui as dpg

import ec_image.config.runtime_data as rd
from ec_image.config.config import Settings
from ec_image.image_processing.callback import on_toggle_jan_checkbox
from ec_image.image_processing.image_loader import get_thumbnail_texture
from ec_image.image_processing.slot_assign import JanSlotLayout

TOP_SPACER_TAG = "virtual_preview_top_spacer"
BOTTOM_SPACER_TAG = "virtual_preview_bottom_spacer"
ROW_POOL_TAG = "virtual_preview_row_pool"


def _row_tag(row_index: int) -> str:
    return f"vrow::{row_index}"


def _row_check_tag(row_index: int) -> str:
    return f"vrow_check::{row_index}"


def _row_jan_text_tag(row_index: int) -> str:
    return f"vrow_jan_text::{row_index}"


def _row_scroll_tag(row_index: int) -> str:
    return f"vrow_scroll::{row_index}"


def _slot_tag(row_index: int, slot_index: int) -> str:
    return f"vrow_slot::{row_index}:{slot_index}"


def _build_virtual_row(
    row_index: int,
    parent: str | int,
    drop_callback: Callable[[int, Any], None],
    config: Settings,
) -> None:
    """仮想行プール内の1行分のUIを生成する"""

    thumb_w, thumb_h = config.thumb_size

    with dpg.child_window(
        border=True,
        autosize_x=True,
        height=rd.ROW_HEIGHT,
        parent=parent,
        tag=_row_tag(row_index),
        show=False,
    ):
        with dpg.group(horizontal=True):
            dpg.add_checkbox(
                tag=_row_check_tag(row_index),
                callback=on_toggle_jan_checkbox,
                user_data="",
            )

            with dpg.group():
                dpg.add_text("", tag=_row_jan_text_tag(row_index))

                with dpg.child_window(
                    autosize_x=True,
                    height=130,
                    horizontal_scrollbar=True,
                    border=False,
                    tag=_row_scroll_tag(row_index),
                ):
                    with dpg.group(horizontal=True):
                        for ec_index in range(1, config.group_size + 1):
                            if ec_index != 1:
                                dpg.add_spacer(width=8)

                            with dpg.group():
                                dpg.add_text(f"EC{ec_index}")
                                slot_tag = _slot_tag(row_index, ec_index)
                                dpg.add_image_button(
                                    rd.empty_tex_tag,
                                    width=thumb_w,
                                    height=thumb_h,
                                    tag=slot_tag,
                                    drop_callback=drop_callback,
                                    user_data=config,
                                    payload_type="EC_SLOT",
                                )


def _hide_virtual_row(row_index: int) -> None:
    """行プールの指定行を非表示にしてマッピングも破棄する"""
    rd.virtual_row_map.pop(row_index, None)
    row_tag = _row_tag(row_index)
    if dpg.does_item_exist(row_tag):
        dpg.configure_item(row_tag, show=False)


def _update_virtual_row_slots(
    row_index: int,
    jan_code: str,
    layout: JanSlotLayout,
    config: Settings,
    slot_indices: list[int] | None = None,
) -> None:
    """仮想行内のスロット部分だけを更新する"""
    thumb_w, thumb_h = config.thumb_size
    indices = (
        slot_indices if slot_indices is not None else range(1, config.group_size + 1)
    )

    for idx in indices:
        slot_tag = _slot_tag(row_index, idx)
        if not dpg.does_item_exist(slot_tag):
            continue

        rec = layout.slots.get(idx)
        tex_tag = rd.empty_tex_tag
        if rec is not None:
            tex_tag = get_thumbnail_texture(rec, config) or rd.empty_tex_tag

        dpg.configure_item(slot_tag, texture_tag=tex_tag)

        # drag_payload は子要素として扱われるので毎回作り直す
        dpg.delete_item(slot_tag, children_only=True, slot=3)
        if rec is None:
            continue

        with dpg.drag_payload(
            parent=slot_tag,
            drag_data={"jan": jan_code, "slot": idx},
            payload_type="EC_SLOT",
        ):
            dpg.add_image(tex_tag, width=thumb_w, height=thumb_h)


def _bind_virtual_row(
    row_index: int,
    jan_code: str,
    config: Settings,
) -> None:
    """プール行に指定JANの内容を紐付ける"""
    row_tag = _row_tag(row_index)
    layout = rd.current_slot_layouts.get(jan_code)
    if layout is None or not dpg.does_item_exist(row_tag):
        return

    previous = rd.virtual_row_map.get(row_index)
    rd.virtual_row_map[row_index] = jan_code

    dpg.configure_item(row_tag, show=True)
    dpg.configure_item(_row_check_tag(row_index), user_data=jan_code)
    dpg.set_value(_row_check_tag(row_index), rd.jan_selected.get(jan_code, True))
    dpg.set_value(_row_jan_text_tag(row_index), jan_code)

    # 行の再利用時だけ横スクロール位置をリセット
    if previous != jan_code:
        dpg.set_x_scroll(_row_scroll_tag(row_index), 0)

    _update_virtual_row_slots(row_index, jan_code, layout, config)


def init_virtual_preview(
    parent_tag: str,
    config: Settings,
    drop_callback: Callable[[int, Any], None],
    pool_size: int | None = None,
) -> None:
    """プレビューコンテナ内に仮想スクロール用の行プールを構築する"""

    rd.POOL_SIZE = pool_size or rd.POOL_SIZE
    rd.virtual_first_index = 0
    rd.virtual_total_count = 0
    rd.virtual_row_map.clear()

    if not dpg.does_item_exist(parent_tag):
        return

    dpg.delete_item(parent_tag, children_only=True)

    dpg.add_spacer(height=0, tag=TOP_SPACER_TAG, parent=parent_tag)
    with dpg.group(parent=parent_tag, tag=ROW_POOL_TAG):
        for i in range(rd.POOL_SIZE):
            _build_virtual_row(i, ROW_POOL_TAG, drop_callback, config)
    dpg.add_spacer(height=0, tag=BOTTOM_SPACER_TAG, parent=parent_tag)

    dpg.set_y_scroll(parent_tag, 0)
    rd.virtual_initialized = True


def update_virtual_preview(
    config: Settings, parent_tag: str, force: bool = False
) -> None:
    """スクロール位置とJAN一覧から表示する行の中身を更新する"""
    if not rd.virtual_initialized or not dpg.does_item_exist(parent_tag):
        return

    total = len(rd.jan_list)
    previous_total = rd.virtual_total_count
    rd.virtual_total_count = total

    if total == 0:
        rd.virtual_first_index = 0
        for i in range(rd.POOL_SIZE):
            _hide_virtual_row(i)

        dpg.configure_item(TOP_SPACER_TAG, height=0)
        dpg.configure_item(BOTTOM_SPACER_TAG, height=0)
        return

    scroll_y = dpg.get_y_scroll(parent_tag)
    first_index = int(scroll_y // rd.ROW_HEIGHT)
    first_index = max(first_index, 0)
    max_first = max(total - rd.POOL_SIZE, 0)
    first_index = min(first_index, max_first)

    if not force and first_index == rd.virtual_first_index and total == previous_total:
        return

    rd.virtual_first_index = first_index

    top_height = first_index * rd.ROW_HEIGHT
    bottom_height = max(total - (first_index + rd.POOL_SIZE), 0) * rd.ROW_HEIGHT

    dpg.configure_item(TOP_SPACER_TAG, height=top_height)
    dpg.configure_item(BOTTOM_SPACER_TAG, height=bottom_height)

    for pool_idx in range(rd.POOL_SIZE):
        jan_index = first_index + pool_idx
        if jan_index >= total:
            _hide_virtual_row(pool_idx)
            continue

        jan_code = rd.jan_list[jan_index]
        _bind_virtual_row(pool_idx, jan_code, config)


def refresh_virtual_row_for_jan(
    jan_code: str, slot_indices: list[int], config: Settings
) -> None:
    """指定JANが表示されている仮想行だけを部分更新する"""
    if not rd.virtual_initialized:
        return

    layout = rd.current_slot_layouts.get(jan_code)
    if layout is None:
        return

    for row_index, mapped in rd.virtual_row_map.items():
        if mapped != jan_code:
            continue
        _update_virtual_row_slots(row_index, jan_code, layout, config, slot_indices)
        break
