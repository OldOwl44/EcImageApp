import dearpygui.dearpygui as dpg

def create_light_theme(tag="theme::light"):
    with dpg.theme(tag=tag):
        with dpg.theme_component(dpg.mvAll):
            # 背景
            dpg.add_theme_color(dpg.mvThemeCol_WindowBg, (255, 253, 250, 255))
            dpg.add_theme_color(dpg.mvThemeCol_ChildBg, (255, 250, 242, 255))
            dpg.add_theme_color(dpg.mvThemeCol_PopupBg, (255, 253, 250, 255))
            # テキスト/区切り線/枠
            dpg.add_theme_color(dpg.mvThemeCol_Text, (180, 100, 30, 255))
            dpg.add_theme_color(dpg.mvThemeCol_Border, (180, 100, 30, 255))
            dpg.add_theme_color(dpg.mvThemeCol_Separator, (180, 100, 30, 255))
            # ボタン
            dpg.add_theme_color(dpg.mvThemeCol_Button, (255, 237, 214, 255))
            dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered, (255, 228, 189, 255))
            dpg.add_theme_color(dpg.mvThemeCol_ButtonActive, (230, 218, 197, 255))
            # チェック/スライダー等のアクセント
            dpg.add_theme_color(dpg.mvThemeCol_CheckMark, (166, 255, 107, 255))
            dpg.add_theme_color(dpg.mvThemeCol_FrameBg, (204, 200, 196, 255))
            dpg.add_theme_color(dpg.mvThemeCol_SliderGrab, (166, 255, 107, 255))
            dpg.add_theme_color(dpg.mvThemeCol_ScrollbarBg, (255, 237, 214, 255))
            dpg.add_theme_color(dpg.mvThemeCol_ScrollbarGrab, (204, 154, 92, 255))
            dpg.add_theme_color(dpg.mvThemeCol_ScrollbarGrabHovered, (166, 255, 107, 255))
            dpg.add_theme_color(dpg.mvThemeCol_ScrollbarGrabActive, (166, 255, 107, 255))
            # タブ
            dpg.add_theme_color(dpg.mvThemeCol_Tab, (255, 237, 214, 255))
            dpg.add_theme_color(dpg.mvThemeCol_TabActive, (199, 255, 189, 255))
            dpg.add_theme_color(dpg.mvThemeCol_TabHovered, (196, 255, 238, 255))
            # 角丸
            dpg.add_theme_style(dpg.mvStyleVar_FrameRounding, 4)
            dpg.add_theme_style(dpg.mvStyleVar_WindowRounding, 10)

    return tag
