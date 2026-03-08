from __future__ import annotations

import dearpygui.dearpygui as dpg

import ec_image.config.runtime_data as rd
from ec_image.application.jan_filter import rebuild_visible_jans
from ec_image.config.config import Settings
from ec_image.interface import tags as Tags


def _finish_busy(gen: int) -> None:
    """指定ジェネレーションのワーカー処理を終了状態にする

    Args:
        gen: ジェネレーションの番号
    """

    if rd.worker.active_job_gen != gen:
        return

    rd.worker.cancel.clear()
    rd.worker.active_job_gen = None
    rd.worker.needs_hide = True
    rd.worker.busy = False

    while not rd.worker.queue.empty():
        rd.worker.queue.get_nowait()


def pump_worker_messages(config: Settings) -> None:
    """ワーカースレッドからのメッセージを処理してアプリ状態を更新する

    メインループから毎フレーム呼ばれる。
    1フレーム当たり最大50件処理する。
    DPG の UI アイテム操作はメインスレッド (ここ) でのみ行う。

    Args:
        config: 設定オブジェクト
    """

    for _ in range(50):
        if rd.worker.queue.empty():
            break

        kind, payload = rd.worker.queue.get()
        gen = payload[0]

        if rd.worker.active_job_gen is None or gen != rd.worker.active_job_gen:
            continue

        if kind == "progress":
            _, prog, status = payload
            if gen != rd.worker.active_job_gen:
                continue
            with rd.rd_lock:
                rd.worker.progress = float(prog)
                rd.worker.status = str(status)

        elif kind == "save_done":
            if gen != rd.worker.active_job_gen:
                continue
            with rd.rd_lock:
                rd.worker.progress = 1.0
                rd.worker.status = "保存完了"
            _finish_busy(gen)

        elif kind == "scan_done":
            _, result = payload
            if gen != rd.worker.active_job_gen:
                continue

            folder = result["folder"]
            records = result["records"]
            jan_groups = result["jan_groups"]
            no_key = result["no_key"]
            slot_layouts = result["slot_layouts"]

            with rd.rd_lock:
                # * ----- スキャン結果を更新 ----- *
                rd.scan.current_scan_root = folder
                rd.scan.current_records = records
                rd.scan.current_jan_groups = jan_groups
                rd.scan.current_no_key_records = no_key
                rd.scan.origin_no_key_paths = {r.path for r in no_key}
                rd.scan.record_by_path = {r.path: r for r in records}

                # * ----- JAN 行の表示状態を更新 ----- *
                rd.scan.jan_list = sorted(jan_groups.keys())
                rd.scan.jan_selected = {jan: True for jan in rd.scan.jan_list}
                rd.scan.visible_jan_list = list[str](rd.scan.jan_list)
                rd.ui.checked_list_dirty = True

                # * ----- JAN 行のレイアウトを更新 ----- *
                rd.scan.current_slot_layouts = slot_layouts
                rd.ui.row_selected = None
                rd.ui.right_dirty_overflow = True
                rd.ui.right_dirty_unassigned = True

            show_checked = bool(dpg.get_value(Tags.SHOW_CHECKED_ONLY))
            rebuild_visible_jans(show_checked)
            rd.ui.needs_preview_rebuild = True
            _finish_busy(gen)

        elif kind == "error":
            _, err = payload
            if gen != rd.worker.active_job_gen:
                continue
            with rd.rd_lock:
                rd.worker.status = f"エラー: {err}"
            _finish_busy(gen)

        elif kind == "cancelled":
            if gen != rd.worker.active_job_gen:
                continue
            with rd.rd_lock:
                rd.worker.status = "キャンセルしました"
            _finish_busy(gen)
