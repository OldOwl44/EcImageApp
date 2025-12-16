import dearpygui.dearpygui as dpg

import ec_image.config.runtime_data as rd


def on_toggle_jan_checkbox(sender: int, app_data: bool, user_data: str) -> None:
    jan = dpg.get_item_user_data(sender)
    if not isinstance(jan, str) or not jan:
        return

    rd.jan_selected[jan] = bool(app_data)

    rebuild_visible_jans()
    rd.checked_list_dirty = True
    rd.virtual_total_count = -1
    rd.right_dirty_overflow = True
    if rd.row_selected is not None and rd.row_selected not in rd.visible_jan_list:
        rd.row_selected = None


def rebuild_visible_jans() -> None:
    show_checked_only = bool(dpg.get_value("show_checked_only"))

    if not show_checked_only:
        rd.visible_jan_list = list(rd.jan_list)
    else:
        rd.visible_jan_list = [
            jan for jan in rd.jan_list if rd.jan_selected.get(jan, True)
        ]


def on_toggle_show_checked_only(sender, app_data, user_data):
    rebuild_visible_jans()
    rd.checked_list_dirty = True
    rd.virtual_total_count = -1
    rd.right_dirty_overflow = True
    if rd.row_selected is not None and rd.row_selected not in rd.visible_jan_list:
        rd.row_selected = None


def on_click_busy_cancel(sender, app_data, user_data):
    rd.worker_cancel.set()
    dpg.set_value("busy_status", "キャンセル要求中...")
    dpg.configure_item("busy_cancel_btn", enabled=False)


def set_all_jan_checked(value: bool) -> None:
    rd.jan_selected = {jan: bool(value) for jan in rd.jan_list}

    rebuild_visible_jans()
    rd.checked_list_dirty = True
    rd.virtual_total_count = -1
    rd.right_dirty_overflow = True

    if rd.row_selected is not None and rd.row_selected not in rd.visible_jan_list:
        rd.row_selected = None


def on_click_check_all_on(sender, app_data, user_data):
    set_all_jan_checked(True)


def on_click_check_all_off(sender, app_data, user_data):
    set_all_jan_checked(False)


def on_click_check_invert(sender, app_data, user_data):
    rd.jan_selected = {jan: (not rd.jan_selected.get(jan, True)) for jan in rd.jan_list}

    rebuild_visible_jans()
    rd.checked_list_dirty = True
    rd.virtual_total_count = -1
    rd.right_dirty_overflow = True

    if rd.row_selected is not None and rd.row_selected not in rd.visible_jan_list:
        rd.row_selected = None
