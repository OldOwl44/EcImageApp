from __future__ import annotations

from pathlib import Path
from queue import SimpleQueue
from threading import Event, Lock
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from ec_image.image_processing.models import ImageRecord, JanSlotLayout

# * ---- 非同期処理用変数 ---- *
worker_queue: SimpleQueue[tuple[str, Any]] = SimpleQueue()
busy: bool = False
busy_title: str = ""
busy_progress: float = 0.0
busy_status: str = ""
busy_can_cancel: bool = False
needs_busy_hide: bool = False

worker_cancel: Event = Event()
worker_generation: int = 0
rd_lock: Lock = Lock()

active_job_gen: int | None = None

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
preview_texture_cache: dict[tuple[Path, int, int], str] = {}

# * ---- 仮想スクロール用変数 ---- *
needs_preview_rebuild: bool = False
virtual_first_index: int = 0
virtual_row_map: dict[int, str] = {}
virtual_initialized: bool = False
virtual_total_count: int = 0
ROW_HEIGHT: int = 180
POOL_SIZE: int = 20
