from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import filedialog
from typing import Any

import dearpygui.dearpygui as dpg

from ec_image.config.config import Settings


def register_fonts(project_root: Path, config: Settings) -> int:
    """
    アプリ全体で使うフォントを登録して、そのフォントIDを返す
    """
    font_path = project_root / config.fonts_dir / "NOTONOTO-Regular.ttf"

    with dpg.font_registry():
        with dpg.font(str(font_path), 18) as font1:
            dpg.add_font_range_hint(dpg.mvFontRangeHint_Default)
            dpg.add_font_range_hint(dpg.mvFontRangeHint_Japanese)

    return font1  # type: ignore[return-value]


def folder_callback(sender: int, app_data: dict[str, Any]) -> None:
    """
    フォルダ選択ダイアログのコールバック
    """
    folder_path = app_data["file_path_name"]
    print(f"選択されたフォルダ: {folder_path}")
    # TODO: ここで画像スキャン、グループ化処理に渡す


def register_file_dialog(config: Settings) -> None:
    """
    フォルダ選択用の file_dialog を登録する
    """
    with dpg.file_dialog(
        directory_selector=True,
        show=False,
        callback=folder_callback,
        tag=config.dir_dialog_tag,
        width=600,
        height=400,
    ):
        dpg.add_file_extension("", color=(255, 255, 255, 255))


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

            with dpg.table_row():
                # 左カラム: 操作パネル
                with dpg.child_window():
                    dpg.add_text("操作パネル")
                    dpg.add_separator()
                    dpg.add_button(
                        label="フォルダを開く",
                        callback=lambda: dpg.show_item(config.dir_dialog_tag),
                    )

                with dpg.child_window():
                    dpg.add_text("画像プレビュー")
                    # TODO: ここにグループ表示、サムネイル配置をついかする

                with dpg.child_window():
                    dpg.add_text("未仕分け画像")
                    # TODO: ここにタブ、余剰画像グループ表示を追加する

    return main_window  # type: ignore[return-value]
