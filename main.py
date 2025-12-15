import logging.config
from pathlib import Path

import dearpygui.dearpygui as dpg
from ec_image.config.config import config
from ec_image.config.register import register_empty_texture, register_fonts
from ec_image.image_processing.render import (
    update_checked_jan_list_panel,
    update_right_column,
    update_virtual_preview,
)
from ec_image.interface.window import build_main_window
from ec_image.logging.config import LOGGING_CONFIG

logging.config.dictConfig(LOGGING_CONFIG)
logger = logging.getLogger("ec_image")


def main() -> None:
    project_root = Path(__file__).resolve().parent

    # DearPyGui コンテキスト作成
    dpg.create_context()

    try:
        # フォント登録
        font = register_fonts(project_root, config)

        # テクスチャレジストリ作成
        with dpg.texture_registry(tag="texture_registry"):
            register_empty_texture()

        # メインウィンドウ作成
        main_window = build_main_window(config)
        # フォントを全体に適用
        dpg.bind_font(font)
        # メインウィンドウをビューポートに追随させる
        dpg.set_primary_window(main_window, True)

        # ビューポート作成、実行
        dpg.create_viewport(title="Ec Image Operation", width=1250, height=850)
        dpg.setup_dearpygui()
        dpg.show_viewport()

        while dpg.is_dearpygui_running():
            try:
                if dpg.does_item_exist("preview_container"):
                    update_virtual_preview(config, "preview_container")
                    update_checked_jan_list_panel()
                    update_right_column(config)
            except Exception:
                logger.exception("メインループ内で例外が発生しました")

            dpg.render_dearpygui_frame()
    finally:
        dpg.destroy_context()


if __name__ == "__main__":
    main()
