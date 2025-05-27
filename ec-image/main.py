import os

import dearpygui.dearpygui as dpg

# from config import config

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
FONT_PATH = os.path.abspath(
    os.path.join(CURRENT_DIR, "..", ".assets", "fonts", "NOTONOTO-Regular.ttf")
)


def folder_callback(sender, app_data):
    folder_path = app_data["file_path_name"]
    print(f"選択されたフォルダ: {folder_path}")


dpg.create_context()

with dpg.font_registry():
    with dpg.font(
        FONT_PATH,
        18,
    ) as font1:
        dpg.add_font_range_hint(dpg.mvFontRangeHint_Default)
        dpg.add_font_range_hint(dpg.mvFontRangeHint_Japanese)

with dpg.texture_registry():
    width, height, channels, data = dpg.load_image(
        "E:/Users/livea/projects/EcImageSortApp/.assets/sample_images/subdir_1/top_5109133557738_top.jpg"
    )
    texture_id = dpg.add_static_texture(width, height, data, tag="main_image")

with dpg.file_dialog(
    directory_selector=True,
    show=False,
    callback=folder_callback,
    tag="dir_dialog",
    width=600,
    height=400,
):
    dpg.add_file_extension("", color=(255, 255, 255, 255))

with dpg.window(
    label="Ec Image Sort App",
    pos=(0, 0),
    no_move=True,
    no_resize=True,
    no_collapse=True,
    no_close=True,
) as main_window:
    with dpg.table(header_row=False, resizable=True):
        dpg.add_table_column(width_fixed=True, init_width_or_weight=300)
        dpg.add_table_column(width_stretch=True, init_width_or_weight=1)
        dpg.add_table_column(width_fixed=True, init_width_or_weight=200)

        with dpg.table_row():
            with dpg.child_window():
                dpg.add_text("操作パネル")
                dpg.add_separator
                dpg.add_button(
                    label="フォルダを開く", callback=lambda: dpg.show_item("dir_dialog")
                )
            with dpg.child_window():
                dpg.add_text("画像プレビュー")
            with dpg.child_window():
                dpg.add_text("未仕分け画像")

    dpg.bind_font(font1)

dpg.set_primary_window(main_window, True)

dpg.create_viewport(title="Ec Image Sort App", width=1250, height=850)
dpg.setup_dearpygui()
dpg.show_viewport()

dpg.start_dearpygui()
dpg.destroy_context()
