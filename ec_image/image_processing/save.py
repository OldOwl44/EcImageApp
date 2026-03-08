from __future__ import annotations

import shutil
from collections import defaultdict
from dataclasses import dataclass
from logging import getLogger
from pathlib import Path
from threading import Thread
from typing import Any

import ec_image.config.runtime_data as rd
from ec_image.config.config import Settings

save_logger = getLogger(__name__)


@dataclass(slots=True)
class SaveTask:
    src: Path
    dst: Path
    jan: str
    slot: int


def _safe_mkdir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def _norm_key(p: Path) -> str:
    return str(p.resolve(strict=False)).casefold()


def _unique_path_reserved(path: Path, reserved: set[str]) -> Path:
    key = _norm_key(path)
    if key not in reserved and not path.exists():
        reserved.add(key)
        return path

    stem, suffix = path.stem, path.suffix
    i = 1
    while True:
        candidate = path.with_name(f"{stem}_{i}{suffix}")
        ckey = _norm_key(candidate)
        if ckey not in reserved and not candidate.exists():
            reserved.add(ckey)
            return candidate
        i += 1


def _format_name(config: Settings, *, jan: str, slot: int, src: Path) -> str:
    frame = config.frame_offset + slot
    format_str = config.output_rename_format

    try:
        name = format_str.format(
            key=jan,
            frame=frame,
        )
    except KeyError as e:
        raise ValueError(
            f"output_rename_format に未知のプレースフォルダが含まれています: {e}"
        ) from e

    if Path(name).suffix == "":
        name = f"{name}{src.suffix.lower()}"

    name = Path(name).name  # 安全のためファイル名のみ抽出

    return name


def save_current_layouts(
    *,
    save_root: Path,
    config: Settings,
    save_flat: bool,
    copy_when_save: bool,
) -> None:
    _safe_mkdir(save_root)
    reserved: set[str] = set()

    tasks: list[SaveTask] = []
    for jan, layout in rd.scan.current_slot_layouts.items():
        if not rd.scan.jan_selected.get(jan, True):
            continue
        for slot, rec in layout.slots.items():
            if rec is None:
                continue

            src = rec.path
            if not src.exists():
                save_logger.warning(f"保存元ファイルが存在しません: {src}")
                continue

            name = _format_name(config, jan=jan, slot=slot, src=src)
            dst = save_root / name if save_flat else save_root / jan / name

            dst = _unique_path_reserved(dst, reserved)
            tasks.append(SaveTask(src=src, dst=dst, jan=jan, slot=slot))

    if not tasks:
        save_logger.info("保存対象の画像はありません (slots が空です)")
        return

    tasks_by_src: dict[Path, list[SaveTask]] = defaultdict(list)
    for task in tasks:
        tasks_by_src[task.src].append(task)

    if copy_when_save:
        for task in tasks:
            try:
                _safe_mkdir(task.dst.parent)
                shutil.copy2(task.src, task.dst)
            except Exception:
                save_logger.exception(f"コピー失敗: {task.src} -> {task.dst}")
        save_logger.info(f"保存完了(コピー): {save_root}")
        return

    for src, src_tasks in tasks_by_src.items():
        src_tasks.sort(key=lambda x: (x.jan, x.slot))

        for task in src_tasks[:-1]:
            try:
                _safe_mkdir(task.dst.parent)
                shutil.copy2(src, task.dst)
            except Exception:
                save_logger.exception(f"リネーム[コピー]失敗: {task.src} -> {task.dst}")

        last = src_tasks[-1]
        try:
            _safe_mkdir(last.dst.parent)
            shutil.move(src, last.dst)
        except Exception:
            save_logger.exception(
                f"リネーム[移動]失敗(フォールバックでコピーします): {last.src} -> {last.dst}"
            )
            try:
                shutil.copy2(src, last.dst)
            except Exception:
                save_logger.exception(
                    f"コピー失敗(フォールバック): {last.src} -> {last.dst}"
                )

    save_logger.info(f"保存完了(リネーム): {save_root}")


def build_save_tasks_snapshot(
    *, save_root: Path, config: Settings, save_flat: bool
) -> list[SaveTask]:
    with rd.rd_lock:
        _safe_mkdir(save_root)
        reserved: set[str] = set()

        tasks: list[SaveTask] = []
        for jan, layout in rd.scan.current_slot_layouts.items():
            if not rd.scan.jan_selected.get(jan, True):
                continue
            for slot, rec in layout.slots.items():
                if rec is None:
                    continue

                src = rec.path
                if not src.exists():
                    save_logger.warning(f"保存元ファイルが存在しません: {src}")
                    continue

                name = _format_name(config, jan=jan, slot=slot, src=src)
                dst = save_root / name if save_flat else save_root / jan / name

                dst = _unique_path_reserved(dst, reserved)
                tasks.append(SaveTask(src=src, dst=dst, jan=jan, slot=slot))

    return tasks


def start_save_worker(tasks: list[SaveTask], copy_when_save: bool) -> None:
    rd.worker.cancel.clear()
    rd.worker.generation += 1
    gen = rd.worker.generation
    rd.worker.active_job_gen = gen

    def worker():
        try:
            total = max(len(tasks), 1)

            if copy_when_save:
                for i, task in enumerate(tasks, 1):
                    if rd.worker.cancel.is_set():
                        return
                    _safe_mkdir(task.dst.parent)
                    shutil.copy2(task.src, task.dst)

                    if i % 10 == 0 or i == total:
                        rd.worker.queue.put(
                            ("progress", (gen, i / total, f"保存 {i}/{total}"))
                        )
            else:
                tasks_by_src: dict[Path, list[SaveTask]] = defaultdict(list)
                for t in tasks:
                    tasks_by_src[t.src].append(t)

                done = 0
                for src, src_tasks in tasks_by_src.items():
                    if rd.worker.cancel.is_set():
                        return
                    src_tasks.sort(key=lambda x: (x.jan, x.slot))

                    for t in src_tasks[:-1]:
                        _safe_mkdir(t.dst.parent)
                        shutil.copy2(src, t.dst)
                        done += 1
                        if done % 10 == 0 or done == total:
                            rd.worker.queue.put(
                                (
                                    "progress",
                                    (gen, done / total, f"保存 {done}/{total}"),
                                )
                            )

                    last = src_tasks[-1]
                    _safe_mkdir(last.dst.parent)
                    try:
                        shutil.move(src, last.dst)
                    except Exception:
                        shutil.copy2(src, last.dst)
                    done += 1
                    if done % 10 == 0 or done == total:
                        rd.worker.queue.put(
                            ("progress", (gen, done / total, f"保存 {done}/{total}"))
                        )

            rd.worker.queue.put(("save_done", (gen, None)))

        except Exception as e:
            rd.worker.queue.put(("error", (gen, repr(e))))

    Thread(target=worker, daemon=True).start()
