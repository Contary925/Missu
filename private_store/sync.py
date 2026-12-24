
from pathlib import Path
import subprocess


class GitSyncError(RuntimeError):
    pass


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
REMOTE = "origin"
BRANCH = "main"
COMMAND_TIMEOUT = 120

# These paths must never be included in an automatic shutdown commit.
FORBIDDEN_PATHS = {
    ".env",
    "shared/user_data.json",
}


def _git(*args: str, check: bool = True):
    try:
        result = subprocess.run(
            ["git", *args],
            cwd=REPOSITORY_ROOT,
            capture_output=True,
            text=True,
            timeout=COMMAND_TIMEOUT,
        )

    except subprocess.TimeoutExpired as e:
        raise GitSyncError(
            f"Git command timed out: {' '.join(args)}"
        ) from e

    except OSError as e:
        raise GitSyncError(
            f"Could not execute Git: {e}"
        ) from e

    if check and result.returncode != 0:
        error = result.stderr.strip() or result.stdout.strip()

        raise GitSyncError(
            f"Git command failed: {' '.join(args)}\n"
            f"{error[:1500]}"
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
    result = _git("branch", "--show-current")

    if result.stdout.strip() != BRANCH:
        raise GitSyncError(
            f"Expected branch '{BRANCH}', "
            f"currently on '{result.stdout.strip()}'"
        )


def _fetch() -> None:
    _git("fetch", "--no-tags", REMOTE, BRANCH)


def _get_commit(revision: str) -> str:
    return _git(
        "rev-parse",
        "--verify",
        revision,
    ).stdout.strip()


def _is_ancestor(ancestor: str, descendant: str) -> bool:
    result = _git(
        "merge-base",
        "--is-ancestor",
        ancestor,
        descendant,
        check=False,
    )

    if result.returncode == 0:
        return True

    if result.returncode == 1:
        return False

    raise GitSyncError(
        "Could not determine Git commit ancestry"
    )


def _ensure_compatible_history() -> tuple[str, str]:
    local = _get_commit("HEAD")
    remote = _get_commit(f"{REMOTE}/{BRANCH}")

    if local == remote:
        return local, remote

    if _is_ancestor(local, remote):
        return local, remote

    if _is_ancestor(remote, local):
        return local, remote

    raise GitSyncError(
        "Local and remote branches have diverged"
    )


def _validate_commit_candidates() -> None:
    """
    Inspect tracked changes before staging them.
    Untracked files are deliberately excluded from automatic commits.
    """

    result = _git(
        "diff",
        "--name-only",
        "HEAD",
    )

    changed_paths = set(result.stdout.splitlines())

    staged = _git(
        "diff",
        "--cached",
        "--name-only",
    )

    changed_paths.update(staged.stdout.splitlines())

    for path in changed_paths:
        normalized = path.replace("\\", "/")
        filename = normalized.rsplit("/", 1)[-1]

        forbidden = (
            normalized in FORBIDDEN_PATHS
            or filename == ".env"
            or filename.startswith(".env.")
            or normalized.startswith(".missu/")
            or normalized.startswith(".ssh/")
            or normalized.endswith((".pem", ".key"))
            or normalized.endswith("/identity.txt")
            or normalized.endswith("/identity-pq.txt")
        )

        if forbidden:
            raise GitSyncError(
                f"Refusing automatic commit: sensitive path detected: {path}"
            )


def _has_staged_changes() -> bool:
    result = _git(
        "diff",
        "--cached",
        "--quiet",
        check=False,
    )

    if result.returncode == 0:
        return False

    if result.returncode == 1:
        return True

    raise GitSyncError(
        "Could not inspect staged changes"
    )


def sync_on_startup() -> bool:
    """
    Fetch remote changes and safely fast-forward if possible.
    Never merges divergent histories or overwrites local changes.
    """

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
                "status",
                "--porcelain",
                "--untracked-files=all",
            ).stdout

            if status.strip():
                raise GitSyncError(
                    "Remote is ahead, but local working tree is not clean"
                )

            _git("merge", "--ff-only", f"{REMOTE}/{BRANCH}")

            print("Git sync: fast-forward completed.")
            return True

        print("Git sync: local branch is ahead of remote.")
        return True

    except GitSyncError as e:
        print(f"Git startup sync failed: {e}")
        return False


def sync_on_shutdown() -> bool:
    """
    Commit tracked changes and push without force.
    Refuses to push if remote history has advanced or diverged.
    Untracked files are never automatically added.
    """

    try:
        _check_repository()
        _check_branch()
        _fetch()

        unmerged = _git(
            "ls-files",
            "--unmerged",
        ).stdout

        if unmerged.strip():
            raise GitSyncError(
                "Unresolved merge conflicts detected"
            )

        local, remote = _ensure_compatible_history()

        if local != remote and not _is_ancestor(remote, local):
            raise GitSyncError(
                "Remote branch is ahead of local branch"
            )

        _validate_commit_candidates()

        # Stage modifications and deletions of tracked files only.
        # New files require explicit git add by the user.
        _git("add", "-u", "--")

        if _has_staged_changes():
            _git(
                "commit",
                "-m",
                "Auto-commit on bot shutdown",
            )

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

    except GitSyncError as e:
        print(f"Git shutdown sync failed: {e}")
        return False
