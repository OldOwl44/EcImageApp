import dearpygui.dearpygui as dpg
from config import config

with dpg.window(label="Main Window", width=600, height=400):
    dpg.add_text("EcImageSortAppが起動しました")
    dpg.add_button(label="開始", callback=lambda: print("開始ボタンが押されました"))
    
dpg.create_context()
dpg.create_viewport(title="EcImageSortApp", width=800, height=600)
dpg.setup_dearpygui()
dpg.show_viewport()
dpg.start_dearpygui()
dpg.destroy_context()