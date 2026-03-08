from pathlib import Path

import dearpygui.dearpygui as dpg

import ec_image.config.runtime_data as rd
from ec_image.config.config import Settings
from ec_image.config.paths import app_dir
from ec_image.interface import tags as Tags


def register_fonts(project_root: Path, config: Settings) -> int:
    """フォント設定

    アプリ全体で使うフォントを登録して、そのフォントIDを返す

    Args:
        project_root: プロジェクトルートの絶対パス
        config: アプリの設定

    Returns:
        設定したフォント設定のID
        example:
        font = register_fonts(project_root, config)
    """
    font_path = app_dir() / config.fonts_dir / "NOTONOTO-Regular.ttf"

    with dpg.font_registry():
        with dpg.font(str(font_path), 18) as font1:
            dpg.add_font_range_hint(dpg.mvFontRangeHint_Default)
            dpg.add_font_range_hint(dpg.mvFontRangeHint_Japanese)

    return font1  # type: ignore[return-value]


def register_empty_texture() -> None:
    """ダミーテクスチャ登録

    配置する画像のないスロット用のダミーテクスチャを作成し、登録する
    """
    dpg.add_static_texture(
        1, 1, [0.85, 0.85, 0.85, 0.7],
        tag=rd.texture.empty_tag,
        parent=Tags.TEXTURE_REGISTRY,
    )
