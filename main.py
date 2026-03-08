import logging.config
from pathlib import Path

import dearpygui.dearpygui as dpg
import ec_image.config.runtime_data as rd
from ec_image.application.worker_bus import pump_worker_messages
from ec_image.config.config import load_config
from ec_image.config.register import register_empty_texture, register_fonts
from ec_image.image_processing.render import (
    init_virtual_preview,
    update_checked_jan_list_panel,
    update_right_column,
    update_virtual_preview,
)
from ec_image.interface import tags as Tags
from ec_image.interface.theme import create_light_theme
from ec_image.interface.window import build_main_window, hide_busy, on_slot_drop
from ec_image.logging.config import LOGGING_CONFIG

logging.config.dictConfig(LOGGING_CONFIG)
logger = logging.getLogger("ec_image")


def main() -> None:
    # * ----- 環境設定の読み込み ----- *
    try:
        config = load_config()
    except FileNotFoundError:
        logger.exception("環境ファイルの読み込みに失敗しました")
        return
    except ValueError:
        logger.exception("環境設定値に問題があります")
        return
    except Exception:
        logger.exception("予期せぬエラーが発生しました")
        return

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
        with dpg.texture_registry(tag=Tags.TEXTURE_REGISTRY):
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

                if dpg.does_item_exist(Tags.BUSY_BAR):
                    dpg.set_value(Tags.BUSY_BAR, float(rd.worker.progress))
                if dpg.does_item_exist(Tags.BUSY_STATUS):
                    dpg.set_value(Tags.BUSY_STATUS, str(rd.worker.status))

                if rd.ui.needs_preview_rebuild:
                    rd.ui.needs_preview_rebuild = False
                    if dpg.does_item_exist(Tags.PREVIEW_CONTAINER):
                        init_virtual_preview(
                            parent_tag=Tags.PREVIEW_CONTAINER,
                            config=config,
                            drop_callback=on_slot_drop,
                        )
                if rd.worker.needs_hide:
                    rd.worker.needs_hide = False
                    hide_busy()

                if dpg.does_item_exist(Tags.PREVIEW_CONTAINER):
                    update_virtual_preview(config, Tags.PREVIEW_CONTAINER)
                    update_checked_jan_list_panel()
                    update_right_column(config)
            except Exception:
                logger.exception("メインループ内で例外が発生しました")

            dpg.render_dearpygui_frame()
    finally:
        dpg.destroy_context()


if __name__ == "__main__":
    main()
