import ec_image.config.runtime_data as rd


def on_toggle_jan_checkbox(sender: int, app_data: bool, user_data: str) -> None:
    rd.jan_selected[user_data] = bool(app_data)
