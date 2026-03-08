from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from queue import SimpleQueue
from threading import Event, Lock
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from ec_image.image_processing.models import ImageRecord, JanSlotLayout


@dataclass
class WorkerState:
    """非同期ワーカーに関する状態"""

    queue: SimpleQueue[tuple[str, Any]] = field(default_factory=SimpleQueue)
    busy: bool = False
    title: str = ""
    progress: float = 0.0
    status: str = ""
    can_cancel: bool = False
    needs_hide: bool = False
    cancel: Event = field(default_factory=Event)
    generation: int = 0
    active_job_gen: int | None = None


@dataclass
class ScanState:
    """スキャン結果・JAN分類に関する状態"""

    jan_list: list[str] = field(default_factory=list)
    origin_no_key_paths: set[Path] = field(default_factory=set)
    record_by_path: dict[Path, ImageRecord] = field(default_factory=dict)
    visible_jan_list: list[str] = field(default_factory=list)
    checked_jan_list: list[str] = field(default_factory=list)
    jan_selected: dict[str, bool] = field(default_factory=dict)
    current_slot_layouts: dict[str, JanSlotLayout] = field(default_factory=dict)
    current_records: list[ImageRecord] = field(default_factory=list)
    current_jan_groups: dict[str, list[ImageRecord]] = field(default_factory=dict)
    current_no_key_records: list[ImageRecord] = field(default_factory=list)
    current_scan_root: Path | None = None


@dataclass
class UIState:
    """UI表示制御に関する状態"""

    row_selected: str | None = None
    active_right_tab: str = "overflow"
    right_dirty_overflow: bool = True
    right_dirty_unassigned: bool = True
    checked_list_dirty: bool = True
    needs_preview_rebuild: bool = False


@dataclass
class ScrollState:
    """仮想スクロールに関する状態"""

    first_index: int = 0
    row_map: dict[int, str] = field(default_factory=dict)
    initialized: bool = False
    total_count: int = 0
    ROW_HEIGHT: int = 180
    POOL_SIZE: int = 20


@dataclass
class TextureState:
    """DPGテクスチャキャッシュに関する状態"""

    empty_tag: str = "tex::empty"
    cache: dict[Path, int | str] = field(default_factory=dict)
    preview_cache: dict[tuple[Path, int, int], str] = field(default_factory=dict)


# * ----- モジュールレベルのインスタンス ----- *
rd_lock: Lock = Lock()
worker: WorkerState = WorkerState()
scan: ScanState = ScanState()
ui: UIState = UIState()
scroll: ScrollState = ScrollState()
texture: TextureState = TextureState()
