"""Sample agent task runner with JSONL persistence."""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional


class TaskType(str, Enum):
    ANALYSIS = "analysis"
    REPORT = "report"
    DATA_FETCH = "data_fetch"


@dataclass
class Task:
    id: str
    title: str
    task_type: TaskType
    description: str
    context: Optional[Dict[str, Any]] = None

    def __post_init__(self) -> None:
        if self.context is None:
            self.context = {}


class AgentTaskExecutor:
    def __init__(self, state_path: Path | None = None) -> None:
        self.state_path = state_path or Path("agent_tasks_state.jsonl")
        self.learned_context: Dict[str, Any] = {}
        self.pending_tasks: List[Task] = []
        self.completed_tasks: List[Task] = []
        self._load_state()

    def _learned_context_path(self) -> Path:
        p = self.state_path
        return p.parent / f"{p.stem}_learned_context.json"

    def build_system_prompt(self) -> str:
        """Prompt for an agent using accumulated task/org context."""
        base = (
            "You assist with financial operations execution: analysis, reporting, and "
            "data tasks. Use learned_context as ground truth from prior completed work."
        )
        if not self.learned_context:
            return base
        return base + "\n\nlearned_context (JSON):\n" + json.dumps(
            self.learned_context, indent=2, ensure_ascii=False
        )

    def _load_learned_context(self) -> None:
        path = self._learned_context_path()
        if not path.exists():
            self.learned_context = {}
            return
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            self.learned_context = raw if isinstance(raw, dict) else {}
        except (json.JSONDecodeError, OSError):
            self.learned_context = {}

    def _task_to_record(self, task: Task) -> Dict[str, Any]:
        return {
            "id": task.id,
            "title": task.title,
            "task_type": task.task_type.value,
            "description": task.description,
            "context": task.context or {},
        }

    def _record_to_task(self, data: Dict[str, Any]) -> Task:
        tt_raw = data.get("task_type", "")
        if isinstance(tt_raw, TaskType):
            task_type: TaskType = tt_raw
        else:
            task_type = TaskType(str(tt_raw))
        return Task(
            id=str(data["id"]),
            title=str(data["title"]),
            task_type=task_type,
            description=str(data.get("description", "")),
            context=dict(data.get("context") or {}),
        )

    def _load_state(self) -> None:
        """Load completed tasks and learned_context from disk."""
        self._load_learned_context()
        if not self.state_path.exists():
            return
        loaded: List[Task] = []
        seen_ids: set[str] = set()
        with open(self.state_path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    data = json.loads(line)
                    tid = str(data.get("id", ""))
                    if tid and tid not in seen_ids:
                        seen_ids.add(tid)
                        loaded.append(self._record_to_task(data))
                except (json.JSONDecodeError, KeyError, ValueError):
                    continue
        self.completed_tasks = loaded

    def save_state(self) -> None:
        """Rewrite JSONL so each completed task appears at most once; persist learned_context."""
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.state_path, "w", encoding="utf-8") as f:
            for task in self.completed_tasks:
                f.write(json.dumps(self._task_to_record(task), ensure_ascii=False) + "\n")
        learned_path = self._learned_context_path()
        learned_path.write_text(
            json.dumps(self.learned_context, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    def enqueue(self, task: Task) -> None:
        self.pending_tasks.append(task)

    def run_next(self) -> bool:
        if not self.pending_tasks:
            return False
        task = self.pending_tasks.pop(0)
        self._execute_one(task)
        return True

    def _execute_one(self, task: Task) -> None:
        _ = self.build_system_prompt()
        print(f"⚙️  Executing [{task.task_type.value}] {task.title} ({task.id})")
        self.learned_context[task.id] = {
            "title": task.title,
            "task_type": task.task_type.value,
            "description": task.description,
            "context": dict(task.context or {}),
        }
        self.completed_tasks.append(task)
        self.save_state()

    def run_all(self) -> None:
        while self.run_next():
            pass


def create_sample_tasks() -> List[Task]:
    return [
        Task(
            id="t-001",
            title="Monthly close checklist",
            task_type=TaskType.ANALYSIS,
            description="Review accruals vs prior month.",
            context={"period": "2026-04"},
        ),
        Task(
            id="t-002",
            title="AP aging export",
            task_type=TaskType.DATA_FETCH,
            description="Pull vendor aging > 90 days.",
        ),
        Task(
            id="t-003",
            title="Board variance narrative",
            task_type=TaskType.REPORT,
            description="Draft narrative for revenue variance.",
            context={"threshold_pct": 5},
        ),
    ]


def main() -> None:
    executor = AgentTaskExecutor()
    if executor.completed_tasks:
        print(f"Resumed with {len(executor.completed_tasks)} completed task(s) on disk.")
    for t in create_sample_tasks():
        if any(c.id == t.id for c in executor.completed_tasks):
            continue
        executor.enqueue(t)
    executor.run_all()
    print(f"Done. {len(executor.completed_tasks)} task(s) in {executor.state_path}.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(130)
