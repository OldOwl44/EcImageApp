import logging.config
from pathlib import Path

import dearpygui.dearpygui as dpg
import ec_image.config.runtime_data as rd
from ec_image.config.config import config
from ec_image.config.register import register_empty_texture, register_fonts
from ec_image.image_processing.image_loader import pump_worker_messages
from ec_image.image_processing.render import (
    init_virtual_preview,
    update_checked_jan_list_panel,
    update_right_column,
    update_virtual_preview,
)
from ec_image.interface.window import build_main_window, hide_busy, on_slot_drop
from ec_image.logging.config import LOGGING_CONFIG
from ec_image.interface.theme import create_light_theme

logging.config.dictConfig(LOGGING_CONFIG)
logger = logging.getLogger("ec_image")


def main() -> None:
    project_root = Path(__file__).resolve().parent

    # DearPyGui コンテキスト作成
    dpg.create_context()

    try:
        # フォント登録
        font = register_fonts(project_root, config)
        # テーマを適用
        theme = create_light_theme()
        dpg.bind_theme(theme)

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
                pump_worker_messages(config)

                if dpg.does_item_exist("busy_bar"):
                    dpg.set_value("busy_bar", float(rd.busy_progress))
                if dpg.does_item_exist("busy_status"):
                    dpg.set_value("busy_status", str(rd.busy_status))

                if rd.needs_preview_rebuild:
                    rd.needs_preview_rebuild = False
                    if dpg.does_item_exist("preview_container"):
                        init_virtual_preview(
                            parent_tag="preview_container",
                            config=config,
                            drop_callback=on_slot_drop,
                        )
                if rd.needs_busy_hide:
                    rd.needs_busy_hide = False
                    hide_busy()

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
