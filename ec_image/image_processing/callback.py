from pathlib import Path

import dearpygui.dearpygui as dpg

import ec_image.config.runtime_data as rd
from ec_image.application import jan_filter
from ec_image.image_processing.thumbnail import get_preview_texture
from ec_image.interface import tags as Tags


def on_toggle_jan_checkbox(sender: int, app_data: bool, user_data: str) -> None:
    jan = dpg.get_item_user_data(sender)
    if not isinstance(jan, str) or not jan:
        return

    rd.scan.jan_selected[jan] = bool(app_data)

    jan_filter.rebuild_visible_jans(bool(dpg.get_value(Tags.SHOW_CHECKED_ONLY)))
    rd.ui.checked_list_dirty = True
    rd.scroll.total_count = -1
    rd.ui.right_dirty_overflow = True
    if rd.ui.row_selected is not None and rd.ui.row_selected not in rd.scan.visible_jan_list:
        rd.ui.row_selected = None


def on_toggle_show_checked_only(sender, app_data, user_data):
    jan_filter.rebuild_visible_jans(bool(dpg.get_value(Tags.SHOW_CHECKED_ONLY)))
    rd.ui.checked_list_dirty = True
    rd.scroll.total_count = -1
    rd.ui.right_dirty_overflow = True
    if rd.ui.row_selected is not None and rd.ui.row_selected not in rd.scan.visible_jan_list:
        rd.ui.row_selected = None


def on_click_busy_cancel(sender, app_data, user_data):
    rd.worker.cancel.set()
    dpg.set_value(Tags.BUSY_STATUS, "キャンセル要求中...")
    dpg.configure_item(Tags.BUSY_CANCEL_BTN, enabled=False)


def on_click_check_all_on(sender, app_data, user_data):
    jan_filter.set_all_jan_checked(True)
    jan_filter.rebuild_visible_jans(bool(dpg.get_value(Tags.SHOW_CHECKED_ONLY)))

    rd.ui.checked_list_dirty = True
    rd.scroll.total_count = -1
    rd.ui.right_dirty_overflow = True

    if rd.ui.row_selected is not None and rd.ui.row_selected not in rd.scan.visible_jan_list:
        rd.ui.row_selected = None


def on_click_check_all_off(sender, app_data, user_data):
    jan_filter.set_all_jan_checked(False)
    jan_filter.rebuild_visible_jans(bool(dpg.get_value(Tags.SHOW_CHECKED_ONLY)))
    rd.ui.checked_list_dirty = True
    rd.scroll.total_count = -1
    rd.ui.right_dirty_overflow = True
    if rd.ui.row_selected is not None and rd.ui.row_selected not in rd.scan.visible_jan_list:
        rd.ui.row_selected = None


def on_click_check_invert(sender, app_data, user_data):
    jan_filter.invert_jan_checked()
    jan_filter.rebuild_visible_jans(bool(dpg.get_value(Tags.SHOW_CHECKED_ONLY)))

    rd.ui.checked_list_dirty = True
    rd.scroll.total_count = -1
    rd.ui.right_dirty_overflow = True

    if rd.ui.row_selected is not None and rd.ui.row_selected not in rd.scan.visible_jan_list:
        rd.ui.row_selected = None


def on_click_thumb(sender, app_data, user_data):
    path_str: str | None = None
    if isinstance(user_data, str):
        path_str = user_data
    elif isinstance(user_data, dict):
        maybe = user_data.get("path")
        if isinstance(maybe, str):
            path_str = maybe

    if not path_str:
        return

    path = Path(path_str)
    tex = get_preview_texture(path)
    dpg.set_value(Tags.PREVIEW_TITLE, path.name)
    dpg.configure_item(Tags.PREVIEW_IMAGE, texture_tag=tex)
    dpg.configure_item(Tags.PREVIEW_MODAL, show=True)
