from __future__ import annotations

from collections import defaultdict
from logging import getLogger
from pathlib import Path
from threading import Thread
from typing import Iterable

from PIL import Image

import ec_image.config.runtime_data as rd
from ec_image.config.config import Settings
from ec_image.image_processing.callback import rebuild_visible_jans
from ec_image.image_processing.models import (
    MIN_HEIGHT,
    MIN_WIDTH,
    ImageRecord,
    extract_jan_keys,
)
from ec_image.image_processing.slot_assign import assign_slots_for_jan

loader_logger = getLogger(__name__)


def _finish_busy(gen: int) -> None:
    if rd.active_job_gen != gen:
        return

    rd.worker_cancel.clear()
    rd.active_job_gen = None
    rd.needs_busy_hide = True
    rd.busy = False

    while not rd.worker_queue.empty():
        rd.worker_queue.get_nowait()


def scan_images(root: Path, config: Settings) -> list[ImageRecord]:
    """
    選択ディレクトリ配下を再帰的に走査し、
    - 拡張子フィルタ
    - サイズフィルタ
    を通過したものだけ ImageRecord として返す
    """
    allowed_exts = config.image_extensions
    records: list[ImageRecord] = []

    for p in root.rglob("*"):
        if not p.is_file():
            continue

        if p.suffix.lower() not in allowed_exts:
            continue

        try:
            with Image.open(p) as img:
                width, height = img.size
        except Exception as e:
            loader_logger.warning(f"画像を開けませんでした: {p} ({e})")
            continue

        if width < MIN_WIDTH or height < MIN_HEIGHT:
            continue

        keys = extract_jan_keys(p)
        records.append(ImageRecord(path=p, width=width, height=height, keys=keys))

    return records


def group_by_jan_for_preview(
    records: Iterable[ImageRecord],
    some_jan: bool,
) -> tuple[dict[str, list[ImageRecord]], list[ImageRecord]]:
    """
    プレビュー用グループ化
    - some_jan = True:
        1枚の画像が持つすべてのキーに属する
    - some_jan = False:
        最初にマッチしたキーにだけ属する

    return:
        (JANごとのグループ, キーを1つも持たない画像リスト)
    """
    groups: dict[str, list[ImageRecord]] = defaultdict(list)
    no_key: list[ImageRecord] = []

    for rec in records:
        if not rec.keys:
            no_key.append(rec)
            continue

        if some_jan:
            for key in rec.keys:
                groups[key].append(rec)
        else:
            key = rec.keys[0]
            groups[key].append(rec)

    return groups, no_key


def start_scan_worker(folder: Path, config: Settings, some_jan: bool) -> None:
    rd.worker_cancel.clear()
    rd.worker_generation += 1
    gen = rd.worker_generation
    rd.active_job_gen = gen

    def worker():
        try:
            allowed = set(config.image_extensions)
            candidates: list[Path] = []
            for p in folder.rglob("*"):
                if rd.worker_cancel.is_set():
                    rd.worker_queue.put(("cancelled", (gen, None)))
                    return
                if p.is_file() and p.suffix.lower() in allowed:
                    candidates.append(p)

            total = max(len(candidates), 1)
            rd.worker_queue.put(
                item=("progress", (gen, 0.0, f"候補 {len(candidates)} 件"))
            )

            records = []
            for i, p in enumerate(candidates, 1):
                if rd.worker_cancel.is_set():
                    rd.worker_queue.put(("cancelled", (gen, None)))
                    return

                try:
                    with Image.open(p) as img:
                        w, h = img.size
                except Exception:
                    continue

                if w < 500 or h < 500:
                    continue

                keys = extract_jan_keys(p)
                records.append(ImageRecord(path=p, width=w, height=h, keys=keys))

                if i % 25 == 0 or i == total:
                    rd.worker_queue.put(
                        ("progress", (gen, i / total, f"スキャン {i}/{total}"))
                    )

            jan_groups, no_key = group_by_jan_for_preview(records, some_jan)

            slot_layouts = {}
            items = list(jan_groups.items())
            jtotal = max(len(items), 1)
            for j, (jan, imgs) in enumerate(items, 1):
                if rd.worker_cancel.is_set():
                    rd.worker_queue.put(("cancelled", (gen, None)))
                    return
                slot_layouts[jan] = assign_slots_for_jan(
                    jan=jan,
                    images=imgs,
                    group_size=config.group_size,
                    frame_offset=config.frame_offset,
                )
                if j % 20 == 0 or j == jtotal:
                    rd.worker_queue.put(
                        ("progress", (gen, j / jtotal, f"割当 {j}/{jtotal}"))
                    )

            result = {
                "folder": folder,
                "records": records,
                "jan_groups": jan_groups,
                "no_key": no_key,
                "slot_layouts": slot_layouts,
            }
            rd.worker_queue.put(("scan_done", (gen, result)))

        except Exception as e:
            rd.worker_queue.put(("error", (gen, repr(e))))

    Thread(target=worker, daemon=True).start()


def pump_worker_messages(config: Settings) -> None:
    for _ in range(50):
        if rd.worker_queue.empty():
            break
        kind, payload = rd.worker_queue.get()

        gen = payload[0]
        if rd.active_job_gen is None or gen != rd.active_job_gen:
            continue

        if kind == "progress":
            _, prog, status = payload
            if gen != rd.active_job_gen:
                continue
            with rd.rd_lock:
                rd.busy_progress = float(prog)
                rd.busy_status = str(status)

        elif kind == "save_done":
            if gen != rd.active_job_gen:
                continue
            with rd.rd_lock:
                rd.busy_progress = 1.0
                rd.busy_status = "保存完了"
            _finish_busy(gen)

        elif kind == "scan_done":
            _, result = payload
            if gen != rd.active_job_gen:
                continue

            # * ---- まとめてrdへ反映 (ここだけメインスレッド) ---- *
            folder = result["folder"]
            records = result["records"]
            jan_groups = result["jan_groups"]
            no_key = result["no_key"]
            slot_layouts = result["slot_layouts"]

            with rd.rd_lock:
                rd.current_scan_root = folder
                rd.current_records = records
                rd.current_jan_groups = jan_groups
                rd.current_no_key_records = no_key
                rd.origin_no_key_paths = {r.path for r in no_key}
                rd.record_by_path = {r.path: r for r in records}

                rd.jan_list = sorted(jan_groups.keys())
                for jan in rd.jan_list:
                    rd.jan_selected = {jan: True for jan in rd.jan_list}

                rd.visible_jan_list = list(rd.jan_list)
                rd.checked_list_dirty = True

                rd.current_slot_layouts = slot_layouts
                rd.row_selected = None
                rd.right_dirty_overflow = True
                rd.right_dirty_unassigned = True

            rebuild_visible_jans()
            rd.needs_preview_rebuild = True
            _finish_busy(gen)

        elif kind == "error":
            _, err = payload
            if gen != rd.active_job_gen:
                continue
            with rd.rd_lock:
                rd.busy_status = f"エラー: {err}"
            _finish_busy(gen)

        elif kind == "cancelled":
            if gen != rd.active_job_gen:
                continue
            with rd.rd_lock:
                rd.busy_status = "キャンセルしました"
            _finish_busy(gen)
