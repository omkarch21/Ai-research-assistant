import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Set


class BenchmarkResumeManager:
    """
    Resumable batch state manager for quota-aware benchmark execution.
    Saves completed paper results immediately and pauses cleanly on DailyQuotaExhaustedError
    without assuming automatic reset times.
    """

    def __init__(self, out_dir: Path, all_paper_ids: List[int], model: str) -> None:
        self.out_dir = out_dir
        self.out_dir.mkdir(parents=True, exist_ok=True)
        self.state_path = self.out_dir / "resume_state.json"
        self.ckpt_path = self.out_dir / "checkpoint_results.json"
        self.all_paper_ids = [int(pid) for pid in all_paper_ids]
        self.model = model
        self.records: List[Dict[str, Any]] = []
        self.completed_ids: Set[int] = set()
        self.paused_due_to_quota = False
        self.pause_reason = ""
        self._load()

    def _load(self) -> None:
        if self.ckpt_path.exists():
            try:
                loaded = json.loads(self.ckpt_path.read_text(encoding="utf-8"))
                if isinstance(loaded, list):
                    self.records = loaded
            except Exception:
                self.records = []

        counts: Dict[int, int] = {}
        for r in self.records:
            pid = int(r["paper_id"])
            counts[pid] = counts.get(pid, 0) + 1
        # A paper is complete once all 5 strategies are recorded
        self.completed_ids = {pid for pid, cnt in counts.items() if cnt >= 5}

        if self.state_path.exists():
            try:
                st = json.loads(self.state_path.read_text(encoding="utf-8"))
                self.paused_due_to_quota = bool(st.get("paused_due_to_quota", False))
                self.pause_reason = str(st.get("pause_reason", ""))
            except Exception:
                pass
        self._save_state()

    def _save_state(self) -> None:
        remaining = [pid for pid in self.all_paper_ids if pid not in self.completed_ids]
        state = {
            "model": self.model,
            "total_papers": len(self.all_paper_ids),
            "completed_papers": len(self.completed_ids),
            "remaining_papers": len(remaining),
            "completed_paper_ids": sorted(self.completed_ids),
            "remaining_paper_ids": remaining,
            "paused_due_to_quota": self.paused_due_to_quota,
            "pause_reason": self.pause_reason,
            "last_updated_at": datetime.now(timezone.utc).isoformat(),
        }
        self.state_path.write_text(json.dumps(state, indent=2), encoding="utf-8")

    def is_completed(self, paper_id: int) -> bool:
        return int(paper_id) in self.completed_ids

    def remaining_paper_ids(self) -> List[int]:
        return [pid for pid in self.all_paper_ids if pid not in self.completed_ids]

    def record_paper_results(self, paper_id: int, strategy_records: List[Dict[str, Any]]) -> None:
        pid = int(paper_id)
        self.records = [r for r in self.records if int(r["paper_id"]) != pid]
        self.records.extend(strategy_records)
        self.completed_ids.add(pid)
        self.paused_due_to_quota = False
        self.pause_reason = ""
        self.ckpt_path.write_text(json.dumps(self.records, ensure_ascii=False), encoding="utf-8")
        self._save_state()

    def mark_paused(self, reason: str) -> None:
        self.paused_due_to_quota = True
        self.pause_reason = reason
        self._save_state()

    def clear_pause(self) -> None:
        self.paused_due_to_quota = False
        self.pause_reason = ""
        self._save_state()

    def status_summary(self) -> Dict[str, Any]:
        return {
            "total_papers": len(self.all_paper_ids),
            "completed_papers": len(self.completed_ids),
            "remaining_papers": len(self.remaining_paper_ids()),
            "paused_due_to_quota": self.paused_due_to_quota,
            "pause_reason": self.pause_reason,
        }
