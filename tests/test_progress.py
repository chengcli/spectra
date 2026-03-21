import json

from venus_atm_1d.progress import ProgressTracker


def test_progress_tracker_writes_json(tmp_path) -> None:
    tracker = ProgressTracker(tmp_path / "run.progress.json")
    tracker.start(tmp_path / "out.nc")
    tracker.update(stage="line-opacity:sw", stage_progress=0.5, completed_layers=2, total_layers=4)
    payload = json.loads(tracker.path.read_text(encoding="utf-8"))

    assert payload["status"] == "running"
    assert payload["stage"] == "line-opacity:sw"
    assert payload["stage_progress"] == 0.5
    assert payload["completed_layers"] == 2


def test_progress_tracker_marks_complete(tmp_path) -> None:
    tracker = ProgressTracker(tmp_path / "run.progress.json")
    tracker.start(tmp_path / "out.nc")
    tracker.complete()
    payload = json.loads(tracker.path.read_text(encoding="utf-8"))

    assert payload["status"] == "completed"
    assert payload["stage"] == "done"
