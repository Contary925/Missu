from pathlib import Path
import os
import subprocess


class GitSyncError(RuntimeError):
    """Raised when automatic Git synchronization cannot proceed safely."""


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
REMOTE = "origin"
BRANCH = "main"
COMMAND_TIMEOUT = 120


def _git_sync_disabled() -> bool:
    """Return whether all automatic GitHub synchronization is disabled."""
    value = os.getenv("DISABLE_GIT_SYNC", os.getenv("SKIP_STARTUP_SYNC", ""))
    return value.strip().lower() in {"1", "true", "yes", "on"}

# These paths must never be included in an automatic commit, even if someone
# accidentally force-added them to Git or removed their .gitignore entries.
FORBIDDEN_EXACT_PATHS = {
    ".env",
    "shared/user_data.json",
    "PoS/saves",
    "PoS/saves/saves.json",
    "PoS/saves/saves.json.bak",
}
FORBIDDEN_DIRECTORY_NAMES = {
    ".missu",
    ".ssh",
}
FORBIDDEN_FILE_NAMES = {
    ".env",
    "identity.txt",
    "identity-pq.txt",
}
FORBIDDEN_SUFFIXES = (".pem", ".key")


def _git(*args: str, check: bool = True):
    try:
        result = subprocess.run(
            ["git", *args],
            cwd=REPOSITORY_ROOT,
            capture_output=True,
            text=True,
            timeout=COMMAND_TIMEOUT,
        )
    except subprocess.TimeoutExpired as exc:
        raise GitSyncError(
            f"Git command timed out: {' '.join(args)}"
        ) from exc
    except OSError as exc:
        raise GitSyncError(f"Could not execute Git: {exc}") from exc

    if check and result.returncode != 0:
        error = result.stderr.strip() or result.stdout.strip()
        raise GitSyncError(
            f"Git command failed: {' '.join(args)}\n{error[:1500]}"
        )
    return result


def _check_repository() -> None:
    if not REPOSITORY_ROOT.is_dir():
        raise GitSyncError(
            f"Repository directory does not exist: {REPOSITORY_ROOT}"
        )

    result = _git("rev-parse", "--show-toplevel")
    actual_root = Path(result.stdout.strip()).resolve()
    if actual_root != REPOSITORY_ROOT:
        raise GitSyncError(
            "Git repository root does not match the expected Missu directory"
        )


def _check_branch() -> None:
    current = _git("branch", "--show-current").stdout.strip()
    if current != BRANCH:
        raise GitSyncError(
            f"Expected branch '{BRANCH}', currently on '{current}'"
        )


def _fetch() -> None:
    _git("fetch", "--no-tags", REMOTE, BRANCH)


def _get_commit(revision: str) -> str:
    return _git("rev-parse", "--verify", revision).stdout.strip()


def _is_ancestor(ancestor: str, descendant: str) -> bool:
    result = _git(
        "merge-base", "--is-ancestor", ancestor, descendant, check=False
    )
    if result.returncode == 0:
        return True
    if result.returncode == 1:
        return False
    raise GitSyncError("Could not determine Git commit ancestry")


def _ensure_compatible_history() -> tuple[str, str]:
    local = _get_commit("HEAD")
    remote = _get_commit(f"{REMOTE}/{BRANCH}")

    if local == remote:
        return local, remote
    if _is_ancestor(local, remote) or _is_ancestor(remote, local):
        return local, remote

    raise GitSyncError("Local and remote branches have diverged")


def _is_forbidden_path(path: str) -> bool:
    normalized = path.replace("\\", "/").strip("/")
    parts = normalized.split("/")
    basename = parts[-1] if parts else ""

    if normalized in FORBIDDEN_EXACT_PATHS:
        return True
    if any(part in FORBIDDEN_DIRECTORY_NAMES for part in parts):
        return True
    if basename in FORBIDDEN_FILE_NAMES:
        return True
    if basename.startswith(".env."):
        return True
    if basename.endswith(FORBIDDEN_SUFFIXES):
        return True

    # Keep legacy/plaintext user data and private identity material excluded
    # regardless of which subdirectory they are accidentally placed in.
    if basename == "user_data.json" and "shared" in parts:
        return True

    return False


def _decode_paths(output: str) -> list[str]:
    # Git's -z output is NUL-delimited, so spaces and unusual characters in
    # filenames do not break path inspection.
    return [item for item in output.split("\0") if item]


def _remove_sqlite_sidecars_from_index() -> None:
    """
    Ensure transient SQLite WAL/SHM files are not tracked or staged.

    --cached leaves local files untouched. If these files were accidentally
    tracked earlier, their removal from the index is staged so the remote
    stops tracking them on the next successful push.
    """
    _git(
        "rm",
        "--cached",
        "--force",
        "--ignore-unmatch",
        "--",
        "data/missu.db-wal",
        "data/missu.db-shm",
    )


def _validate_staged_paths() -> None:
    staged = _git("diff", "--cached", "--name-only", "-z")
    for path in _decode_paths(staged.stdout):
        if _is_forbidden_path(path):
            raise GitSyncError(
                "Refusing automatic commit: sensitive/local path is staged: "
                f"{path}"
            )


def _has_staged_changes() -> bool:
    result = _git("diff", "--cached", "--quiet", check=False)
    if result.returncode == 0:
        return False
    if result.returncode == 1:
        return True
    raise GitSyncError("Could not inspect staged changes")


def sync_on_startup() -> bool:
    """
    Fetch remote changes and fast-forward only when the working tree is clean.
    Never merges divergent histories or overwrites local changes.
    """
    if _git_sync_disabled():
        print("Git synchronization skipped (DISABLE_GIT_SYNC is enabled).")
        return True

    try:
        _check_repository()
        _check_branch()
        _fetch()

        local, remote = _ensure_compatible_history()
        if local == remote:
            print("Git sync: already up to date.")
            return True

        if _is_ancestor(local, remote):
            status = _git(
                "status", "--porcelain", "--untracked-files=all"
            ).stdout
            if status.strip():
                raise GitSyncError(
                    "Remote is ahead, but the local working tree is not clean"
                )

            _git("merge", "--ff-only", f"{REMOTE}/{BRANCH}")
            print("Git sync: fast-forward completed.")
            return True

        print("Git sync: local branch is ahead of remote.")
        return True

    except GitSyncError as exc:
        print(f"Git startup sync failed: {exc}")
        return False


def sync_on_shutdown() -> bool:
    """
    Stage and commit all non-ignored project changes, including new files,
    then push without force.

    Git's normal ignore rules are respected. Sensitive/local paths are
    checked after staging and are never committed. Existing user-staged
    changes are included only if they pass the same safety checks.
    """
    if _git_sync_disabled():
        print("Git shutdown sync skipped (DISABLE_GIT_SYNC is enabled).")
        return True

    try:
        _check_repository()
        _check_branch()
        _fetch()

        unmerged = _git("ls-files", "--unmerged").stdout
        if unmerged.strip():
            raise GitSyncError("Unresolved merge conflicts detected")

        local, remote = _ensure_compatible_history()
        if local != remote and not _is_ancestor(remote, local):
            raise GitSyncError("Remote branch is ahead of local branch")

        # SQLite WAL/SHM are transient sidecars, not portable database
        # snapshots. Untrack them safely (working files are left untouched)
        # before staging the checkpointed main database.
        _remove_sqlite_sidecars_from_index()

        # Stage additions, modifications and deletions. Git automatically
        # excludes ignored paths; the explicit deny-list below is a second
        # safety layer against accidentally exposed local/private files.
        _git("add", "--all", "--", ".")

        _validate_staged_paths()

        if _has_staged_changes():
            _git("commit", "-m", "Auto-commit on bot shutdown")

        _git("push", REMOTE, BRANCH)

        _fetch()
        local_after = _get_commit("HEAD")
        remote_after = _get_commit(f"{REMOTE}/{BRANCH}")
        if local_after != remote_after:
            raise GitSyncError(
                "Push completed, but local and remote commits differ"
            )

        print("Git sync: uploaded successfully.")
        return True

    except GitSyncError as exc:
        print(f"Git shutdown sync failed: {exc}")
        return False
