import dearpygui.dearpygui as dpg

import ec_image.config.runtime_data as rd
from ec_image.config.config import Settings
from ec_image.image_processing.image_loader import get_thumbnail_texture
from ec_image.image_processing.slot_assign import JanSlotLayout


def update_slot_textures_for_jan(
    jan_code: str, slot_indices: list[int], layout: JanSlotLayout, config: Settings
) -> None:
    """指定スロットのテクスチャを更新する

    指定された JAN の指定のスロットについて、テクスチャだけ更新する

    Args:
        jan_code: 操作する JAN の指定
        slot_indices: 操作するスロットの指定
        layout: 今のスロットのレイアウトオブジェクト
        config: アプリの設定オブジェクト
    """
    for idx in slot_indices:
        slot_tag = f"{jan_code}:{idx}"
        rec = layout.slots.get(idx)

        tex_tag = rd.empty_tex_tag
        if rec is not None:
            tex_tag = get_thumbnail_texture(rec, config) or rd.empty_tex_tag

        if dpg.does_item_exist(slot_tag):
            dpg.configure_item(slot_tag, texture_tag=tex_tag)


def sync_drag_payload_for_jan(jan_code: str, layout: JanSlotLayout) -> None:
    """drag_payloadの有無を同期する

    指定のJANの各スロットについて、drag_payloadの有無を状態に合わせて同期する

    Args:
        jan_code: 操作する指定の JAN
        layout: 指定 JAN の現在のスロットレイアウトオブジェクト
    """
    for idx, rec in layout.slots.items():
        slot_tag = f"{jan_code}:{idx}"
        if not dpg.does_item_exist(slot_tag):
            continue

        dpg.delete_item(slot_tag, children_only=True, slot=3)

        if rec is not None:
            dpg.add_drag_payload(
                parent=slot_tag,
                drag_data={"jan": jan_code, "slot": idx},
                payload_type="EC_SLOT",
            )


def sync_drag_payload_for_slots(
    jan_code: str, layout: JanSlotLayout, slot_indices: list[int], config: Settings
) -> None:
    """drag_payload付与の同期

    指定 JAN の指定スロットの drag_payload の状態を画像の有無状態と同期する

    Args:
        jan_code: 操作する JAN
        layout: 操作する JAN のスロットレイアウト
        slot_indices: 操作するスロットのリスト
    """
    for idx in slot_indices:
        slot_tag = f"{jan_code}:{idx}"
        if not dpg.does_item_exist(slot_tag):
            continue

        dpg.delete_item(slot_tag, children_only=True, slot=3)

        rec = layout.slots.get(idx)
        # if rec is not None:
        #     dpg.add_drag_payload(
        #         parent=slot_tag,
        #         drag_data={"jan": jan_code, "slot": idx},
        #         payload_type="EC_SLOT",
        #     )

        if rec is None:
            continue

        tex_tag = get_thumbnail_texture(rec, config)
        w, h = config.thumb_size

        with dpg.drag_payload(
            parent=slot_tag,
            drag_data={"jan": jan_code, "slot": idx},
            payload_type="EC_SLOT",
        ):
            dpg.add_image(texture_tag=tex_tag, width=w, height=h)
