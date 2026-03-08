from __future__ import annotations

import math
from typing import Any, Callable

import dearpygui.dearpygui as dpg

import ec_image.config.runtime_data as rd
from ec_image.application import slot_operations
from ec_image.config.config import Settings
from ec_image.image_processing.callback import on_click_thumb, on_toggle_jan_checkbox
from ec_image.image_processing.models import JanSlotLayout
from ec_image.image_processing.thumbnail import get_thumbnail_texture
from ec_image.interface import tags as Tags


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

    ensure_row_selected_theme()

    thumb_w, thumb_h = config.thumb_size

    with dpg.child_window(
        border=True,
        autosize_x=True,
        height=rd.scroll.ROW_HEIGHT,
        parent=parent,
        tag=_row_tag(row_index),
        show=False,
    ):
        handler_tag = f"vrow_handler::{row_index}"
        if not dpg.does_item_exist(handler_tag):
            with dpg.item_handler_registry(tag=handler_tag):
                dpg.add_item_clicked_handler(
                    callback=on_click_virtual_row,
                    user_data=row_index,
                )

        with dpg.group(horizontal=True):
            dpg.add_checkbox(
                tag=_row_check_tag(row_index),
                callback=on_toggle_jan_checkbox,
                user_data="",
            )

            with dpg.group():
                dpg.add_text("", tag=_row_jan_text_tag(row_index))
                dpg.bind_item_handler_registry(
                    _row_jan_text_tag(row_index), handler_tag
                )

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
                                    rd.texture.empty_tag,
                                    width=thumb_w,
                                    height=thumb_h,
                                    tag=slot_tag,
                                    callback=on_click_thumb,
                                    drop_callback=drop_callback,
                                    user_data={"config": Settings, "path": str | None},
                                    payload_type="EC_SLOT",
                                )


def _hide_virtual_row(row_index: int) -> None:
    """行プールの指定行を非表示にしてマッピングも破棄する"""
    rd.scroll.row_map.pop(row_index, None)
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
        tex_tag = rd.texture.empty_tag
        if rec is not None:
            tex_tag = get_thumbnail_texture(rec, config) or rd.texture.empty_tag

        old_ud = dpg.get_item_user_data(slot_tag)
        cfg = None
        if isinstance(old_ud, dict):
            cfg = old_ud.get("config")
        if not isinstance(cfg, Settings):
            cfg = config

        new_ud = {"config": cfg, "path": str(rec.path) if rec is not None else None}
        dpg.configure_item(slot_tag, texture_tag=tex_tag, user_data=new_ud)

        # drag_payload は子要素として扱われるので毎回作り直す
        dpg.delete_item(slot_tag, children_only=True, slot=3)
        if rec is None:
            continue

        with dpg.drag_payload(
            parent=slot_tag,
            drag_data={
                "src": "slot",
                "jan": jan_code,
                "slot": idx,
                "path": str(rec.path),
            },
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
    layout = rd.scan.current_slot_layouts.get(jan_code)
    if layout is None or not dpg.does_item_exist(row_tag):
        return

    previous = rd.scroll.row_map.get(row_index)
    rd.scroll.row_map[row_index] = jan_code

    dpg.configure_item(row_tag, show=True)
    dpg.configure_item(_row_check_tag(row_index), user_data=jan_code)
    dpg.set_value(_row_check_tag(row_index), rd.scan.jan_selected.get(jan_code, True))
    dpg.set_value(_row_jan_text_tag(row_index), jan_code)

    # 行の再利用時だけ横スクロール位置をリセット
    if previous != jan_code:
        dpg.set_x_scroll(_row_scroll_tag(row_index), 0)
    if rd.ui.row_selected == jan_code:
        dpg.bind_item_theme(row_tag, Tags.THEME_ROW_SELECTED)
    else:
        dpg.bind_item_theme(row_tag, 0)

    _update_virtual_row_slots(row_index, jan_code, layout, config)


def init_virtual_preview(
    parent_tag: str,
    config: Settings,
    drop_callback: Callable[[int, Any], None],
    pool_size: int | None = None,
) -> None:
    """プレビューコンテナ内に仮想スクロール用の行プールを構築する"""

    rd.scroll.POOL_SIZE = pool_size or rd.scroll.POOL_SIZE
    rd.scroll.first_index = 0
    rd.scroll.total_count = 0
    rd.scroll.row_map.clear()

    if not dpg.does_item_exist(parent_tag):
        return

    dpg.delete_item(parent_tag, children_only=True)

    dpg.add_spacer(height=0, tag=Tags.VIRTUAL_TOP_SPACER, parent=parent_tag)
    with dpg.group(parent=parent_tag, tag=Tags.VIRTUAL_ROW_POOL):
        for i in range(rd.scroll.POOL_SIZE):
            _build_virtual_row(i, Tags.VIRTUAL_ROW_POOL, drop_callback, config)
    dpg.add_spacer(height=0, tag=Tags.VIRTUAL_BOTTOM_SPACER, parent=parent_tag)

    dpg.set_y_scroll(parent_tag, 0)
    rd.scroll.initialized = True


def update_virtual_preview(
    config: Settings, parent_tag: str, force: bool = False
) -> None:
    """スクロール位置とJAN一覧から表示する行の中身を更新する"""
    if not rd.scroll.initialized or not dpg.does_item_exist(parent_tag):
        return

    total = len(rd.scan.visible_jan_list)
    previous_total = rd.scroll.total_count
    rd.scroll.total_count = total

    if total == 0:
        rd.scroll.first_index = 0
        for i in range(rd.scroll.POOL_SIZE):
            _hide_virtual_row(i)

        dpg.configure_item(Tags.VIRTUAL_TOP_SPACER, height=0)
        dpg.configure_item(Tags.VIRTUAL_BOTTOM_SPACER, height=0)
        return

    scroll_y = dpg.get_y_scroll(parent_tag)
    first_index = int(scroll_y // rd.scroll.ROW_HEIGHT)
    first_index = max(first_index, 0)
    max_first = max(total - rd.scroll.POOL_SIZE, 0)
    first_index = min(first_index, max_first)

    if not force and first_index == rd.scroll.first_index and total == previous_total:
        return

    rd.scroll.first_index = first_index

    top_height = first_index * rd.scroll.ROW_HEIGHT
    bottom_height = max(total - (first_index + rd.scroll.POOL_SIZE), 0) * rd.scroll.ROW_HEIGHT

    dpg.configure_item(Tags.VIRTUAL_TOP_SPACER, height=top_height)
    dpg.configure_item(Tags.VIRTUAL_BOTTOM_SPACER, height=bottom_height)

    for pool_idx in range(rd.scroll.POOL_SIZE):
        jan_index = first_index + pool_idx
        if jan_index >= total:
            _hide_virtual_row(pool_idx)
            continue

        jan_code = rd.scan.visible_jan_list[jan_index]
        _bind_virtual_row(pool_idx, jan_code, config)


def update_checked_jan_list_panel() -> None:
    if rd.ui.active_right_tab != "jan_list":
        return
    if not dpg.does_item_exist(Tags.JAN_LIST_TEXTBOX):
        return
    if not rd.ui.checked_list_dirty:
        return
    rd.ui.checked_list_dirty = False

    show_checked_only = bool(dpg.get_value(Tags.SHOW_CHECKED_ONLY))
    if show_checked_only:
        rd.scan.checked_jan_list = [
            jan for jan in rd.scan.jan_list if rd.scan.jan_selected.get(jan, True)
        ]
    else:
        rd.scan.checked_jan_list = list(rd.scan.jan_list)

    text = "\n".join(rd.scan.checked_jan_list)
    dpg.set_value(Tags.JAN_LIST_TEXTBOX, text)


def refresh_virtual_row_for_jan(
    jan_code: str, slot_indices: list[int], config: Settings
) -> None:
    """指定JANが表示されている仮想行だけを部分更新する"""
    if not rd.scroll.initialized:
        return

    layout = rd.scan.current_slot_layouts.get(jan_code)
    if layout is None:
        return

    for row_index, mapped in rd.scroll.row_map.items():
        if mapped != jan_code:
            continue
        _update_virtual_row_slots(row_index, jan_code, layout, config, slot_indices)
        break


def ensure_row_selected_theme() -> None:
    if dpg.does_item_exist(Tags.THEME_ROW_SELECTED):
        return

    with dpg.theme(tag=Tags.THEME_ROW_SELECTED):
        with dpg.theme_component(dpg.mvChildWindow):
            dpg.add_theme_color(dpg.mvThemeCol_ChildBg, (231, 255, 217, 200))
            dpg.add_theme_color(dpg.mvThemeCol_Border, (187, 255, 0, 200))
            dpg.add_theme_style(dpg.mvStyleVar_ChildBorderSize, 2)


def on_click_virtual_row(sender: int, app_data: Any, user_data: Any) -> None:
    try:
        row_index = int(user_data)
    except Exception:
        return

    jan = rd.scroll.row_map.get(row_index)
    if jan is None:
        return

    rd.ui.row_selected = None if rd.ui.row_selected == jan else jan
    rd.ui.right_dirty_overflow = True

    for i in range(rd.scroll.POOL_SIZE):
        row_tag = _row_tag(i)
        mapped = rd.scroll.row_map.get(i)
        if not dpg.does_item_exist(row_tag):
            continue
        if mapped is not None and mapped == rd.ui.row_selected:
            dpg.bind_item_theme(row_tag, Tags.THEME_ROW_SELECTED)
        else:
            dpg.bind_item_theme(row_tag, 0)


def update_right_column(config: Settings) -> None:
    active = rd.ui.active_right_tab
    if active == "jan_list":
        return
    if active == "overflow":
        if not rd.ui.right_dirty_overflow:
            return
        rd.ui.right_dirty_overflow = False

        if not dpg.does_item_exist(Tags.OVERFLOW_CONTAINER):
            return
        dpg.delete_item(Tags.OVERFLOW_CONTAINER, children_only=True)

        selected = rd.ui.row_selected
        if selected is not None and not rd.scan.jan_selected.get(selected, True):
            selected = None

        overflow_items: list[tuple[str, Any]] = []
        if selected is None:
            for jan in rd.scan.visible_jan_list:
                for rec in slot_operations.iter_overflow_records_for_jan(jan):
                    overflow_items.append((jan, rec))
        else:
            for rec in slot_operations.iter_overflow_records_for_jan(selected):
                overflow_items.append((selected, rec))

        thumb_w, thumb_h = config.thumb_size
        gap = 6
        per_row = _calc_items_per_row(Tags.RIGHT_COLUMN, thumb_w, gap=gap)

        row_idx = -1
        row_tag = ""
        for i, (jan, rec) in enumerate(overflow_items):
            if i % per_row == 0:
                row_idx += 1
                row_tag = f"overflow_container::row::{row_idx}"
                dpg.add_group(parent=Tags.OVERFLOW_CONTAINER, horizontal=True, tag=row_tag)

            tex = get_thumbnail_texture(rec, config) or rd.texture.empty_tag

            with dpg.group(parent=row_tag):
                btn = dpg.add_image_button(
                    tex,
                    width=thumb_w,
                    height=thumb_h,
                    callback=on_click_thumb,
                    user_data=str(rec.path),
                )
                dpg.add_text(rec.path.name, wrap=thumb_w)
                with dpg.drag_payload(
                    parent=btn,
                    payload_type="EC_SLOT",
                    drag_data={
                        "src": "overflow",
                        "jan": jan,
                        "path": str(rec.path),
                    },
                ):
                    dpg.add_image(tex, width=thumb_w, height=thumb_h)
                dpg.add_spacer(width=gap)
        return

    if not rd.ui.right_dirty_unassigned:
        return
    rd.ui.right_dirty_unassigned = False

    if not dpg.does_item_exist(Tags.UNASSIGNED_CONTAINER):
        return
    dpg.delete_item(Tags.UNASSIGNED_CONTAINER, children_only=True)

    thumb_w, thumb_h = config.thumb_size
    gap = 6
    per_row = _calc_items_per_row(Tags.RIGHT_COLUMN, thumb_w, gap=gap)

    row_idx = -1
    row_tag = ""
    for i, rec in enumerate(rd.scan.current_no_key_records):
        if i % per_row == 0:
            row_idx += 1
            row_tag = f"unassigned_container::row::{row_idx}"
            dpg.add_group(parent=Tags.UNASSIGNED_CONTAINER, horizontal=True, tag=row_tag)

        tex = get_thumbnail_texture(rec, config) or rd.texture.empty_tag

        with dpg.group(parent=row_tag):
            btn = dpg.add_image_button(
                tex,
                width=thumb_w,
                height=thumb_h,
                callback=on_click_thumb,
                user_data=str(rec.path),
            )
            dpg.add_text(rec.path.name, wrap=thumb_w)
            with dpg.drag_payload(
                parent=btn,
                payload_type="EC_SLOT",
                drag_data={"src": "unassigned", "jan": None, "path": str(rec.path)},
            ):
                dpg.add_image(tex, width=thumb_w, height=thumb_h)
            dpg.add_spacer(width=6)


def _calc_items_per_row(container_tag: str, thumb_w: int, gap: int = 6) -> int:
    try:
        w = dpg.get_item_rect_size(container_tag)[0]
    except Exception:
        w = 0

    if not w or w < thumb_w:
        w = 400

    per = int((w + gap) // (thumb_w + gap))
    return max(per, 1)


def _grid_begin(parent: str, idx: int) -> int | str:
    return dpg.add_group(parent=parent, horizontal=True, tag=f"{parent}::row::{idx}")


def _grid_add(parent_row: str, item_builder) -> None:
    item_builder(parent_row)
