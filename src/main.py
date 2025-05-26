import os

import dearpygui.dearpygui as dpg

#from config import config

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
FONT_PATH = os.path.abspath(os.path.join(
    CURRENT_DIR, "..", ".assets", "fonts", "NOTONOTO-Regular.ttf"
    ))
print(FONT_PATH)

dpg.create_context()

with dpg.font_registry():
    with dpg.font(
        FONT_PATH,
        18,) as font1:
        dpg.add_font_range_hint(dpg.mvFontRangeHint_Default)
        dpg.add_font_range_hint(dpg.mvFontRangeHint_Japanese)

with dpg.window(label="Main Window", width=600, height=400):
    dpg.add_text("EcImageSortAppが起動しました")
    dpg.add_button(label="開始", callback=lambda: print("開始ボタンが押されました"))

    dpg.bind_font(font1)

dpg.create_viewport(title="EcImageSortApp", width=800, height=600)
dpg.setup_dearpygui()
dpg.show_viewport()

dpg.start_dearpygui()
dpg.destroy_context()