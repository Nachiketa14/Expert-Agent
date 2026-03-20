from __future__ import annotations

from datetime import datetime
from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parent.parent
ROLLBACK_FILE = ROOT / "rollback.md"


def _run_git(*args: str) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def _current_branch() -> str:
    return _run_git("branch", "--show-current") or "main"


def _latest_title(topic: str, initiative_name: str) -> str:
    if topic.strip():
        return f"CPR checkpoint - {topic.strip()}"
    if initiative_name.strip():
        return f"CPR checkpoint - {initiative_name.strip()}"
    return f"CPR checkpoint - {datetime.now().strftime('%Y-%m-%d %H:%M')}"


def _append_rollback_entry(title: str, commit_sha: str) -> None:
    entry = (
        f"\n## {datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n"
        f"- Title: {title}\n"
        f"- Commit: `{commit_sha}`\n"
        f"- Notes: Automatic CPR checkpoint.\n"
    )
    with ROLLBACK_FILE.open("a", encoding="utf-8") as handle:
        handle.write(entry)


def run_cpr(*, topic: str = "", initiative_name: str = "") -> dict[str, str]:
    status = _run_git("status", "--short")
    if not status.strip():
        return {"status": "noop", "message": "No git changes to commit."}

    title = _latest_title(topic, initiative_name)
    _run_git("add", ".")

    if not ROLLBACK_FILE.exists():
        ROLLBACK_FILE.write_text("# Rollback Points\n", encoding="utf-8")

    temp_commit_title = title
    _run_git("commit", "-m", temp_commit_title)
    commit_sha = _run_git("rev-parse", "--short", "HEAD")
    _append_rollback_entry(title, commit_sha)

    # Commit rollback ledger update if it changed after the first commit.
    post_status = _run_git("status", "--short", str(ROLLBACK_FILE.relative_to(ROOT)))
    if post_status.strip():
        _run_git("add", str(ROLLBACK_FILE.relative_to(ROOT)))
        _run_git("commit", "--amend", "--no-edit")
        commit_sha = _run_git("rev-parse", "--short", "HEAD")

    branch = _current_branch()
    _run_git("push", "-u", "origin", branch)
    return {
        "status": "ok",
        "message": f"CPR complete. Committed and pushed `{commit_sha}` on `{branch}` with title: {title}",
    }
