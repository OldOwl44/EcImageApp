from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import filedialog
from typing import Any

import dearpygui.dearpygui as dpg

import ec_image.config.runtime_data as rd
from ec_image.config.config import Settings
from ec_image.image_processing.image_loader import (
    ImageRecord,
    get_thumbnail_texture,
    group_by_jan_for_preview,
    scan_images,
)
from ec_image.image_processing.slot_assign import assign_slots_for_jan

current_jan_groups: dict[str, list[ImageRecord]] = {}
current_no_key_records: list[ImageRecord] = []
current_scan_root: Path | None = None

current_first_visible_index: int = 0


def render_visible_groups():
    if not rd.jan_list:
        dpg.delete_item("preview_container", children_only=True)
        return

    dpg.delete_item("preview_container", children_only=True)

    for jan in rd.jan_list:
        images = rd.current_jan_groups.get(jan, [])
        add_image_group_row(jan, images, parent="preview_container")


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


def on_click_open_folder(
    sender: int, app_data: dict[str, Any], config: Settings
) -> None:
    """
    「フォルダを開く」ボタン押下時の処理:
    画像を読み込み、モジュール変数に保持する
    """
    global current_jan_groups, current_no_key_records
    global current_scan_root, current_first_visible_index

    folder = folder_select_dialog()
    if folder is None:
        print("フォルダ選択がキャンセルされました")
        return

    print(f"[INFO] 選択されたフォルダ: {folder}")

    records = scan_images(folder, config)
    print(f"[INFO] 読み込む画像数(サイズ&拡張子条件解決): {len(records)}")

    some_jan: bool = dpg.get_value("some_jan")

    jan_groups, no_key = group_by_jan_for_preview(records, some_jan)

    rd.current_records = records
    current_jan_groups = jan_groups
    current_no_key_records = no_key
    current_scan_root = folder
    current_first_visible_index = 0
    rd.jan_list = sorted(jan_groups.keys())

    rd.current_slot_layouts = {}
    from ec_image.config.config import config as global_config

    for jan, imgs in jan_groups.items():
        rd.current_slot_layouts[jan] = assign_slots_for_jan(
            jan=jan,
            images=imgs,
            group_size=global_config.group_size,
            frame_offset=global_config.frame_offset,
        )

    render_visible_groups()


def on_slot_drop(sender: int, app_data: Any, user_data: dict[str, Any]) -> None:
    """ドロップ先の枠で呼ばれるコールバック

    description

    Args:
        app_data: ドラック元が add_drag_payload で渡した drag_data
        user_data: ドロップ先(枠)側に埋め込んだ情報
    """

    # ドラッグ元情報
    src_jan = app_data.get("jan")
    src_slot = app_data.get("slot")

    # ドロップ先情報
    dst_jan = user_data.get("jan")
    dst_slot = user_data.get("slot")

    if src_jan is None or dst_jan is None or src_slot is None:
        return

    # 同じJAN同士だけ許可
    if src_jan != dst_jan:
        print(f"[INFO] 異なるJANへのドラッグはできません: {src_jan} -> {dst_jan}")
        return

    layout = rd.current_slot_layouts.get(src_jan)
    if layout is None:
        return

    # スロットの中身入れ替え
    # if dst_slot is None:

    # src_rec = layout.slots.get(src_slot)
    # dst_rec = layout.slots.get(dst_slot)
    # layout.slots[src_slot], layout.slots[dst_slot] = dst_rec, src_rec

    # 中央カラムを再描画
    render_visible_groups()


def add_image_group_row(
    jan_code: str, images: list[ImageRecord], parent: str | int
) -> None:
    """
    1JAN 分のプレビュー行を追加する
    """
    from ec_image.config.config import config as global_config

    layout = rd.current_slot_layouts.get(jan_code)
    if layout is None:
        layout = assign_slots_for_jan(
            jan=jan_code,
            images=images,
            group_size=global_config.group_size,
            frame_offset=global_config.frame_offset,
        )
        rd.current_slot_layouts[jan_code] = layout

    thumb_w, thumb_h = global_config.thumb_size

    # グループ全体
    with dpg.child_window(border=True, autosize_x=True, height=180, parent=parent):
        # JAN 表示
        dpg.add_text(jan_code)

        # 画像プレビューコンテナ
        with dpg.child_window(
            autosize_x=True, height=130, horizontal_scrollbar=True, border=False
        ):
            # 画像アイテム
            with dpg.group(horizontal=True):
                for ec_index in range(1, global_config.group_size + 1):
                    label = f"EC{ec_index}"

                    if ec_index != 1:
                        dpg.add_spacer(width=8)

                    with dpg.group():
                        dpg.add_text(label)

                        rec = layout.slots.get(ec_index)
                        slot_tag = f"{jan_code}:{ec_index}"

                        # ボタン or イメージボタン本体
                        tex_tag = rd.empty_tex_tag
                        if rec is not None:
                            tex_tag = (
                                get_thumbnail_texture(rec, global_config)
                                or rd.empty_tex_tag
                            )

                        dpg.add_image_button(
                            tex_tag,
                            width=thumb_w,
                            height=thumb_h,
                            tag=slot_tag,
                            drop_callback=on_slot_drop,
                            user_data={"jan": jan_code, "slot": ec_index},
                        )

                        # ドラッグ元設定
                        dpg.add_drag_payload(
                            parent=slot_tag,
                            drag_data={"jan": jan_code, "slot": ec_index},
                            payload_type="EC_SLOT",
                        )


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
        with dpg.table(header_row=False, resizable=True):
            dpg.add_table_column(width_fixed=True, init_width_or_weight=300)
            dpg.add_table_column(width_stretch=True, init_width_or_weight=1)
            dpg.add_table_column(width_fixed=True, init_width_or_weight=400)

            with dpg.handler_registry():
                # dpg.add_mouse_wheel_handler(callback=on_preview_mouse_wheel)
                pass

            with dpg.table_row():
                # 左カラム: 操作パネル
                with dpg.child_window():
                    dpg.add_text("操作パネル")
                    dpg.add_separator()
                    with dpg.group(tag="operation_menu"):
                        dpg.add_spacer(height=4)
                        dpg.add_button(
                            label="フォルダを開く",
                            callback=lambda s, a: on_click_open_folder(s, a, config),
                        )
                        dpg.add_spacer(height=4)
                        dpg.add_checkbox(
                            label="複数JANファイル: 全JANに表示", tag="some_jan"
                        )
                        dpg.add_spacer(height=4)
                        dpg.add_checkbox(label="コピーを保存", tag="copy_when_save")

                with dpg.child_window():
                    dpg.add_text("画像プレビュー")
                    dpg.add_separator()
                    # TODO: ここにグループ表示、サムネイル配置をついかする
                    with dpg.child_window(
                        autosize_x=True,
                        autosize_y=True,
                        border=False,
                        tag="preview_container",
                    ):
                        pass

                with dpg.child_window(tag="right_column"):
                    dpg.add_text("余剰画像", tag="label_overflow")
                    with dpg.child_window(
                        autosize_x=True,
                        border=False,
                        tag="overflow_container",
                    ):
                        pass

                    dpg.add_separator(tag="separator_right_column")

                    dpg.add_text("未仕分け画像", tag="label_unassigned")
                    with dpg.child_window(
                        autosize_x=True,
                        height=300,
                        border=False,
                        tag="unassigned_container",
                    ):
                        pass

    return main_window  # type: ignore[return-value]
