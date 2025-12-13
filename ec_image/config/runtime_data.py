from pathlib import Path

from ec_image.image_processing.image_loader import ImageRecord
from ec_image.image_processing.slot_assign import JanSlotLayout

main_window_tag: str = "main_window"
empty_tex_tag: str = "tex::empty"

jan_list: list[str] = []
jan_selected: dict[str, bool] = {}

current_slot_layouts: dict[str, JanSlotLayout] = {}
current_records: list[ImageRecord] = []
current_jan_groups: dict[str, list[ImageRecord]] = {}
current_no_key_records: list[ImageRecord] = []
current_scan_root: Path | None = None

texture_cache: dict[Path, int | str] = {}
