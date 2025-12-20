from __future__ import annotations

import tkinter as tk
from datetime import datetime
from logging import getLogger
from pathlib import Path
from tkinter import filedialog
from typing import Any

import dearpygui.dearpygui as dpg

import ec_image.config.runtime_data as rd
from ec_image.config.config import Settings
from ec_image.image_processing.callback import (
    on_click_busy_cancel,
    on_click_check_all_off,
    on_click_check_all_on,
    on_click_check_invert,
    on_toggle_show_checked_only,
)
from ec_image.image_processing.image_loader import start_scan_worker
from ec_image.image_processing.models import ImageRecord
from ec_image.image_processing.render import (
    refresh_virtual_row_for_jan,
)
from ec_image.image_processing.save import build_save_tasks_snapshot, start_save_worker

window_logger = getLogger(__name__)


def folder_select_dialog() -> Path | None:
    """
    Windows ネイティブのフォルダ選択ダイアログを開いて Path を返す
    """
    root = tk.Tk()
    root.withdraw()

    folder = filedialog.askdirectory(title="画像フォルダを選択してください")

    root.destroy()

    if not folder:
        return None

    return Path(folder)


def on_click_open_folder(sender: int, app_data: Any, user_data: Settings) -> None:
    """
    「フォルダを開く」ボタン押下時の処理:
    画像を読み込み、モジュール変数に保持する
    """
    if rd.busy:
        return
    folder = folder_select_dialog()
    if folder is None:
        window_logger.info("フォルダ選択がキャンセルされました")
        return

    rd.busy = True
    show_busy("読み込み中", can_cancel=True)
    some_jan = bool(dpg.get_value("some_jan"))
    start_scan_worker(folder, user_data, some_jan)


def _find_and_remove_from_slots(
    path: Path, *, scope_jan: str | None = None
) -> tuple[str, int] | None:
    targets = (
        {scope_jan: rd.current_slot_layouts.get(scope_jan)}
        if scope_jan is not None
        else rd.current_slot_layouts
    )
    for jan, layout in targets.items():
        if layout is None:
            continue
        for slot_idx, rec in layout.slots.items():
            if rec is not None and rec.path == path:
                layout.slots[slot_idx] = None
                return (jan, slot_idx)
    return None


def _return_to_unassigned_if_needed(rec: ImageRecord) -> None:
    if rec.path in rd.origin_no_key_paths:
        if all(r.path != rec.path for r in rd.current_no_key_records):
            rd.current_no_key_records.append(rec)
        rd.right_dirty_unassigned = True


def on_slot_drop(sender: int, app_data: Any) -> None:
    """ドロップ先の枠で呼ばれるコールバック

    Args:
        sender: ドロップ先スロットの tag (仮想行では "vrow_slot::{row}:{slot}")
        app_data: ドラック元が add_drag_payload で渡した drag_data
            {"jan": str, "slot": int} を想定
    """
    if not dpg.does_item_exist(sender):
        return

    cfg_ud = dpg.get_item_user_data(sender)
    cfg: Settings | None = None
    if isinstance(cfg_ud, Settings):
        cfg = cfg_ud
    elif isinstance(cfg_ud, dict):
        maybe = cfg_ud.get("config")
        if isinstance(maybe, Settings):
            cfg = maybe

    if cfg is None:
        return

    window_logger.debug(f"on_slot_drop: sender={sender}, app_data={app_data}")

    src = app_data.get("src", "slot")

    sender_tag = dpg.get_item_alias(sender) if isinstance(sender, int) else str(sender)

    # ドロップ先情報
    dst_jan: str | None = None
    dst_slot: int | None = None
    if sender_tag.startswith("vrow_slot::"):
        try:
            _, rest = sender_tag.split("vrow_slot::", 1)
            row_index_str, dst_slot_str = rest.split(":")
            row_index = int(row_index_str)
            dst_slot = int(dst_slot_str)
            dst_jan = rd.virtual_row_map.get(row_index)
        except Exception as e:
            window_logger.warning(f"sender タグの解析に失敗しました: {sender} ({e})")
            return

        if dst_jan is None:
            window_logger.warning(
                f"行マッピングから JAN を取得できませんでした: row={sender_tag}"
            )
            return
    else:
        try:
            dst_jan, dst_slot_str = sender_tag.split(":")
            dst_slot = int(dst_slot_str)
        except Exception as e:
            window_logger.warning(f"sender タグの解析に失敗しました: {sender} ({e})")
            return

    if dst_jan is None or dst_slot is None:
        return

    # =========================================================
    # 1) 中央のスロット同士のドラッグアンドドロップ
    # =========================================================

    if src == "slot":
        src_jan = app_data.get("jan")
        src_slot = app_data.get("slot")
        if src_jan is None or src_slot is None:
            return

        if src_jan != dst_jan:
            window_logger.warning(
                f"異なるJANへのドラッグはできません: {src_jan} -> {dst_jan}"
            )
            return

        if src_slot == dst_slot:
            return

        layout = rd.current_slot_layouts.get(src_jan)
        if layout is None:
            return

        slots = layout.slots
        slots[src_slot], slots[dst_slot] = slots.get(dst_slot), slots.get(src_slot)

        refresh_virtual_row_for_jan(
            jan_code=src_jan,
            slot_indices=[src_slot, dst_slot],
            config=cfg,
        )
        rd.right_dirty_overflow = True
        return

    # =========================================================
    # 2) 右側パネルから中央スロットへのドラッグアンドドロップ
    # =========================================================
    path_str = app_data.get("path")
    if not isinstance(path_str, str) or not path_str:
        return

    path = Path(path_str)

    rec = rd.record_by_path.get(path)
    if rec is None:
        return

    removed = None

    if src == "overflow":
        if dst_jan not in rec.keys:
            window_logger.warning(
                f"JAN 不一致の画像をそのJAN枠に配置することはできません: \
                    {path} -> {dst_jan}"
            )
            return
        removed = _find_and_remove_from_slots(path, scope_jan=dst_jan)
    elif src == "unassigned":
        removed = _find_and_remove_from_slots(path, scope_jan=None)
        rd.current_no_key_records = [
            r for r in rd.current_no_key_records if r.path != path
        ]
        rd.right_dirty_unassigned = True
    else:
        return

    if removed is not None:
        removed_jan, removed_slot = removed
        refresh_virtual_row_for_jan(removed_jan, [removed_slot], cfg)

    dst_layout = rd.current_slot_layouts.get(dst_jan)
    if dst_layout is None:
        return

    displaced = dst_layout.slots.get(dst_slot)
    dst_layout.slots[dst_slot] = rec

    refresh_virtual_row_for_jan(dst_jan, [dst_slot], cfg)

    if displaced is not None:
        _return_to_unassigned_if_needed(displaced)

    rd.right_dirty_overflow = True


def on_drop_to_right_column(sender: int, app_data: Any) -> None:
    active_tab = getattr(rd, "active_right_tab", "overflow")
    if active_tab != "overflow":
        return

    if app_data.get("src") != "slot":
        return

    src_jan = app_data.get("jan")
    src_slot = app_data.get("slot")
    path_str = app_data.get("path")
    if (
        not isinstance(src_jan, str)
        or not isinstance(src_slot, int)
        or not isinstance(path_str, str)
    ):
        return

    if rd.row_selected is not None and rd.row_selected != src_jan:
        return

    layout = rd.current_slot_layouts.get(src_jan)
    if layout is None:
        return

    cfg = dpg.get_item_user_data(sender)
    if not isinstance(cfg, Settings):
        return

    rec = layout.slots.get(src_slot)
    layout.slots[src_slot] = None

    rd.virtual_total_count = -1
    refresh_virtual_row_for_jan(
        jan_code=src_jan,
        slot_indices=[src_slot],
        config=cfg,
    )
    rd.right_dirty_overflow = True
    rd.right_dirty_unassigned = True

    if rec is not None:
        _return_to_unassigned_if_needed(rec)


def select_save_root_dialog() -> Path | None:
    root = tk.Tk()
    root.withdraw()
    folder = filedialog.askdirectory(title="保存先フォルダを選択してください")
    root.destroy()
    if not folder:
        return None
    return Path(folder)


def on_click_save(sender: int, app_data: Any, user_data: Settings) -> None:
    if rd.busy:
        return
    if rd.current_scan_root is None:
        window_logger.error("読み込み元フォルダを取得できませんでした")
        return

    base = select_save_root_dialog()
    if base is None:
        window_logger.info("保存先フォルダ選択がキャンセルされました")
        return

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    save_root = base / f"image_{stamp}"
    save_root.mkdir(parents=True, exist_ok=True)

    save_flat = bool(dpg.get_value("consolidate_save"))
    copy_when_save = bool(dpg.get_value("copy_when_save"))

    rd.busy = True
    show_busy("保存中", can_cancel=True)

    tasks = build_save_tasks_snapshot(
        save_root=save_root, config=user_data, save_flat=save_flat
    )
    if not tasks:
        rd.busy = False
        hide_busy()
        window_logger.info("保存対象の画像はありません")
        return

    start_save_worker(tasks, copy_when_save=copy_when_save)


def on_right_tab_clicked(sender, app_data, user_data):
    rd.active_right_tab = str(user_data)
    if rd.active_right_tab == "overflow":
        rd.right_dirty_overflow = True
    elif rd.active_right_tab == "unassigned":
        rd.right_dirty_unassigned = True
    elif rd.active_right_tab == "jan_list":
        rd.checked_list_dirty = True


def show_busy(title: str, can_cancel: bool) -> None:
    if not dpg.does_item_exist("busy_modal"):
        return
    dpg.set_value("busy_title", title)
    dpg.set_value("busy_status", "")
    dpg.set_value("busy_bar", 0.0)

    dpg.configure_item("busy_cancel_btn", show=can_cancel, enabled=can_cancel)
    dpg.configure_item("operation_menu", enabled=False)
    dpg.configure_item("busy_modal", show=True)


def hide_busy() -> None:
    if dpg.does_item_exist("busy_modal"):
        dpg.configure_item("busy_modal", show=False)
    dpg.configure_item("operation_menu", enabled=True)


def build_main_window(config: Settings) -> int:
    """
    メインウィンドウ(3カラムレイアウト)を作成して、ウィンドウIDを返す
    """
    with dpg.window(
        label="Ec Image Sort App",
        pos=(0, 0),
        no_move=True,
        no_resize=True,
        no_collapse=True,
        no_close=True,
    ) as main_window:
        with dpg.window(
            tag="busy_modal",
            modal=True,
            show=False,
            no_title_bar=True,
            no_move=True,
            no_resize=True,
            no_close=True,
            autosize=True,
        ):
            dpg.add_text("", tag="busy_title")
            dpg.add_separator()
            dpg.add_text("", tag="busy_status")
            dpg.add_progress_bar(default_value=0.0, width=360, tag="busy_bar")
            with dpg.group(horizontal=True):
                dpg.add_button(
                    label="キャンセル",
                    tag="busy_cancel_btn",
                    callback=on_click_busy_cancel,
                )

        with dpg.window(
            tag="preview_modal",
            modal=True,
            show=False,
            no_title_bar=False,
            autosize=True,
        ):
            dpg.add_text("", tag="preview_title")
            dpg.add_separator()
            dpg.add_image(rd.empty_tex_tag, tag="preview_image")
            dpg.add_button(
                label="閉じる",
                callback=lambda: dpg.configure_item("preview_modal", show=False),
            )

        with dpg.table(header_row=False, resizable=False):
            dpg.add_table_column(width_fixed=True, init_width_or_weight=300)
            dpg.add_table_column(width_stretch=True, init_width_or_weight=1)
            dpg.add_table_column(width_fixed=True, init_width_or_weight=400)

            with dpg.table_row():
                # 左カラム: 操作パネル
                with dpg.child_window():
                    dpg.add_text("操作パネル")
                    with dpg.group(tag="operation_menu"):
                        dpg.add_spacer(height=6)
                        dpg.add_separator()
                        dpg.add_spacer(height=6)
                        with dpg.group():
                            dpg.add_text("画像読み込み", color=(95, 180, 45, 255))
                            dpg.add_spacer(height=6)
                            dpg.add_button(
                                label="フォルダを開く",
                                callback=on_click_open_folder,
                                user_data=config,
                            )
                            dpg.add_spacer(height=4)
                            dpg.add_checkbox(
                                label="複数JANファイル: 全JANに表示", tag="some_jan"
                            )

                        dpg.add_spacer(height=6)
                        dpg.add_separator()
                        dpg.add_spacer(height=6)
                        with dpg.group():
                            dpg.add_text("JAN選択", color=(95, 180, 45, 255))
                            dpg.add_spacer(height=6)
                            dpg.add_checkbox(
                                label="チェックONのみ表示",
                                tag="show_checked_only",
                                callback=on_toggle_show_checked_only,
                                user_data=config,
                            )
                            with dpg.group():
                                dpg.add_text("JAN一括選択")
                                with dpg.group(horizontal=True):
                                    dpg.add_button(
                                        label="ON", callback=on_click_check_all_on
                                    )
                                    dpg.add_button(
                                        label="OFF", callback=on_click_check_all_off
                                    )
                                    dpg.add_button(
                                        label="反転", callback=on_click_check_invert
                                    )

                        dpg.add_spacer(height=6)
                        dpg.add_separator()
                        dpg.add_spacer(height=6)
                        with dpg.group():
                            dpg.add_text("保存", color=(95, 180, 45, 255))
                            dpg.add_spacer(height=6)
                            dpg.add_checkbox(label="コピーを保存", tag="copy_when_save")
                            dpg.add_spacer(height=4)
                            dpg.add_checkbox(
                                label="まとめて保存", tag="consolidate_save"
                            )
                            dpg.add_spacer(height=4)
                            dpg.add_button(
                                label="保存",
                                callback=on_click_save,
                                user_data=config,
                                tag="save_image",
                            )

                with dpg.child_window():
                    dpg.add_text("画像プレビュー")
                    dpg.add_spacer(height=6)
                    dpg.add_separator()
                    with dpg.child_window(
                        autosize_x=True,
                        autosize_y=True,
                        border=False,
                        tag="preview_container",
                    ):
                        pass

                with dpg.child_window(
                    tag="right_column",
                    payload_type="EC_SLOT",
                    drop_callback=on_drop_to_right_column,
                    user_data=config,
                ):
                    with dpg.tab_bar(tag="right_tab_bar"):
                        with dpg.tab(label="余剰画像", tag="tab_overflow"):
                            with dpg.item_handler_registry(tag="tab_overflow_handler"):
                                dpg.add_item_clicked_handler(
                                    callback=on_right_tab_clicked,
                                    user_data="overflow",
                                )
                            dpg.bind_item_handler_registry(
                                "tab_overflow", "tab_overflow_handler"
                            )
                            with dpg.child_window(
                                tag="overflow_container",
                                autosize_x=True,
                                autosize_y=True,
                                border=False,
                            ):
                                pass
                        with dpg.tab(label="未分類画像", tag="tab_unassigned"):
                            with dpg.item_handler_registry(
                                tag="tab_unassigned_handler"
                            ):
                                dpg.add_item_clicked_handler(
                                    callback=on_right_tab_clicked,
                                    user_data="unassigned",
                                )
                            dpg.bind_item_handler_registry(
                                "tab_unassigned", "tab_unassigned_handler"
                            )
                            with dpg.child_window(
                                tag="unassigned_container",
                                autosize_x=True,
                                autosize_y=True,
                                border=False,
                            ):
                                pass
                        with dpg.tab(label="JAN一覧", tag="tab_jan_list"):
                            with dpg.item_handler_registry(tag="tab_jan_list_handler"):
                                dpg.add_item_clicked_handler(
                                    callback=on_right_tab_clicked,
                                    user_data="jan_list",
                                )
                            dpg.bind_item_handler_registry(
                                "tab_jan_list", "tab_jan_list_handler"
                            )
                            with dpg.child_window(
                                tag="checked_jan_container",
                                autosize_x=True,
                                autosize_y=True,
                                border=False,
                            ):
                                dpg.add_input_text(
                                    tag="jan_list_textbox",
                                    multiline=True,
                                    readonly=True,
                                    width=-1,
                                    height=-1,
                                    tab_input=True,
                                )

    return main_window  # type: ignore[return-value]
