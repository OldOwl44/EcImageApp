from pathlib import Path

from ec_image.image_processing.image_loader import ImageRecord
from ec_image.image_processing.slot_assign import JanSlotLayout

main_window_tag: str = "main_window"
empty_tex_tag: str = "tex::empty"

current_records: list[ImageRecord] = []
current_jan_groups: dict[str, list[ImageRecord]] = {}
current_no_key_records: list[ImageRecord] = []
current_scan_root: Path | None = None

texture_cache: dict[Path, int | str] = {}

jan_list: list[str] = []

current_slot_layouts: dict[str, JanSlotLayout] = {}

current_first_visible_index: int = 0
jan_scroll_x: dict[str, float] = {}
