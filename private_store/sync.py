
import subprocess


class GitSyncError(RuntimeError):
    pass


REMOTE = "origin"
BRANCH = "main"


def _git(*args: str, check: bool = True):
    try:
        result = subprocess.run(
            ["git", *args],
            capture_output=True,
            text=True,
            timeout=120,
        )

    except (OSError, subprocess.TimeoutExpired) as e:
        raise GitSyncError(
            "Git command could not be executed"
        ) from e

    if check and result.returncode != 0:
        error = result.stderr.strip() or result.stdout.strip()

        raise GitSyncError(
            f"Git command failed: {' '.join(args)}\n{error[:1500]}"
        )

    return result


def _check_branch() -> None:
    result = _git("branch", "--show-current")

    if result.stdout.strip() != BRANCH:
        raise GitSyncError(
            f"Expected branch '{BRANCH}'"
        )


def _fetch() -> None:
    _git("fetch", REMOTE, BRANCH)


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


def sync_on_startup() -> bool:
    """
    Fetch remote changes and safely fast-forward if possible.
    Never merges divergent histories or overwrites local changes.
    """

    try:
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
    Commit all working-tree changes and push without force.
    Refuses to push if remote history has advanced or diverged.
    """

    try:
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

        _git("add", ".")

        staged = _git(
            "diff",
            "--cached",
            "--quiet",
            check=False,
        )

        if staged.returncode == 1:
            _git(
                "commit",
                "-m",
                "Auto-commit on bot shutdown",
            )

        elif staged.returncode != 0:
            raise GitSyncError(
                "Could not inspect staged changes"
            )

        _git("push", REMOTE, BRANCH)

        # Refresh the remote-tracking reference after a successful push.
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

