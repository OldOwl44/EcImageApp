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
    folder = folder_select_dialog()
    if folder is None:
        print("フォルダ選択がキャンセルされました")
        return

    print(f"選択されたフォルダ: {folder}")
    # TODO: ここで画像スキャン・グループ化処理へパスを渡す


def add_image_group_row(jan_code: str) -> None:
    """
    1JAN 分のプレビュー行を追加する
    """

    # グループ全体
    with dpg.child_window(border=True, autosize_x=True, height=180):
        # JAN 表示
        dpg.add_text(jan_code)

        # 画像プレビューコンテナ
        with dpg.child_window(
            autosize_x=True, height=130, horizontal_scrollbar=True, border=False
        ):
            # 画像アイテム
            with dpg.group(horizontal=True):
                for label in [f"EC{i}" for i in range(1, 21)]:
                    if label != "EC1":
                        dpg.add_spacer(width=8)
                    with dpg.group():
                        dpg.add_text(label)

                        dpg.add_button(label="", width=80, height=80)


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
                    with dpg.group(tag="operation_menu"):
                        dpg.add_spacer(height=4)
                        dpg.add_button(
                            label="フォルダを開く",
                            callback=lambda s, a: on_click_open_folder(s, a, config),
                        )
                        dpg.add_spacer(height=4)
                        dpg.add_checkbox(
                            label="複数JANファイル: 複製", tag="some_jan_copy"
                        )
                        dpg.add_spacer(height=4)
                        dpg.add_checkbox(label="コピーを保存", tag="copy_when_save")

                with dpg.child_window():
                    dpg.add_text("画像プレビュー")
                    dpg.add_separator()
                    # TODO: ここにグループ表示、サムネイル配置をついかする
                    with dpg.child_window(
                        autosize_x=True, autosize_y=True, border=False
                    ):
                        with dpg.group():
                            for jan in [f"12345678901{i:2}" for i in range(1, 20)]:
                                add_image_group_row(jan)

                with dpg.child_window():
                    dpg.add_text("未仕分け画像")
                    # TODO: ここにタブ、余剰画像グループ表示を追加する

    return main_window  # type: ignore[return-value]
