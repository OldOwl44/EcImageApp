from pathlib import Path

from ec_image.image_processing.image_loader import ImageRecord
from ec_image.image_processing.slot_assign import JanSlotLayout

empty_tex_tag: str = "tex::empty"

jan_list: list[str] = []
origin_no_key_paths: set[Path] = set()
record_by_path: dict[Path, ImageRecord] = {}

visible_jan_list: list[str] = []
checked_jan_list: list[str] = []
checked_list_dirty: bool = True

jan_selected: dict[str, bool] = {}
row_selected: str | None = None

right_dirty_overflow: bool = True
right_dirty_unassigned: bool = True
active_right_tab: str = "overflow"

current_slot_layouts: dict[str, JanSlotLayout] = {}
current_records: list[ImageRecord] = []
current_jan_groups: dict[str, list[ImageRecord]] = {}
current_no_key_records: list[ImageRecord] = []
current_scan_root: Path | None = None

texture_cache: dict[Path, int | str] = {}

# Virtual scroll state
virtual_first_index: int = 0
virtual_row_map: dict[int, str] = {}
virtual_initialized: bool = False
virtual_total_count: int = 0
ROW_HEIGHT: int = 180
POOL_SIZE: int = 20
