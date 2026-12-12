import fnmatch
import glob
from pathlib import Path
import shutil
import sys

from snapshot_files import DirectorySnapshot


def confirm_delete_batch(paths: list[Path], auto_yes: bool) -> list[Path]:
    """Prompt once for all candidate files/directories when auto_yes is False.
    Returns the subset of paths approved for deletion.
    """
    if auto_yes or not paths:
        return list(paths)

    print("\nFiles/directories scheduled for cleanup:")
    for idx, p in enumerate(paths, 1):
        suffix = "/" if (p.is_dir() and not p.is_symlink()) else ""
        print(f"  {idx}. {p.name}{suffix}")

    try:
        answer = input("Delete all listed items? [y(es) / N(o) / comma-separated numbers to delete]: ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        print()
        return []

    if answer in {"y", "yes", "a", "all"}:
        return list(paths)
    if not answer or answer in {"n", "no"}:
        return []

    selected: list[Path] = []
    for part in answer.split(","):
        part = part.strip()
        if part.isdigit():
            idx = int(part) - 1
            if 0 <= idx < len(paths):
                selected.append(paths[idx])
    return list(dict.fromkeys(selected))


def _resolve_patterns(target_file: Path, patterns: list[str]) -> list[Path]:
    resolved_paths: list[Path] = []
    for pattern in patterns:
        expanded = (
            pattern
            .replace("{file}", target_file.name)
            .replace("{stem}", target_file.stem)
        )
        pattern_path = Path(expanded)
        if not pattern_path.is_absolute():
            pattern_path = target_file.parent / pattern_path

        if glob.has_magic(str(pattern_path)):
            resolved_paths.extend(Path(p).resolve() for p in glob.glob(str(pattern_path), recursive=True))
        else:
            resolved_paths.append(pattern_path.resolve())
    return resolved_paths


def _is_skipped(
    path: Path,
    target_file: Path,
    skip_patterns: list[str],
    skipped_paths: set[Path],
    snapshot: DirectorySnapshot | None,
) -> bool:
    if snapshot and snapshot.is_protected(path):
        return True

    resolved = path.resolve()
    if resolved in skipped_paths:
        return True

    for pattern in skip_patterns:
        expanded = (
            pattern
            .replace("{file}", target_file.name)
            .replace("{stem}", target_file.stem)
        )
        if fnmatch.fnmatch(path.name, expanded) or fnmatch.fnmatch(str(resolved), expanded):
            return True
    return False


def cleanup_files(
    target_file: Path,
    extra_patterns: list[str],
    skip_patterns: list[str] | None = None,
    snapshot: DirectorySnapshot | None = None,
    auto_yes: bool = False,
    dry_run: bool = False,
) -> None:
    skip_patterns = skip_patterns or []
    skipped_paths = set(_resolve_patterns(target_file, skip_patterns))

    if snapshot and snapshot.enabled and not dry_run:
        snapshot.print_diff_report()

    snapshot_new = snapshot.get_newly_created() if (snapshot and snapshot.enabled) else []
    candidates = [
        target_file,
        target_file.with_suffix(""),
        target_file.with_suffix(".exe"),
        *_resolve_patterns(target_file, extra_patterns),
        *snapshot_new,
    ]

    unique_paths = list(dict.fromkeys(candidates))

    # Avoid deleting child files individually if their parent directory is also in the delete list
    dir_targets = {p.resolve() for p in unique_paths if p.is_dir() and not p.is_symlink()}
    filtered_paths = [
        p for p in unique_paths
        if not any(parent in dir_targets for parent in p.resolve().parents)
    ]

    if dry_run:
        print("[DRY-RUN] Cleanup targets evaluated:")
        for path in filtered_paths:
            if _is_skipped(path, target_file, skip_patterns, skipped_paths, snapshot):
                reason = "--protect-existing" if (snapshot and snapshot.is_protected(path)) else "--skip-files"
                print(f"  - {path} [PROTECTED by {reason}]")
                continue
            status = "exists" if (path.exists() or path.is_symlink()) else "would be created/checked"
            kind = "directory" if path.is_dir() else "file/artifact"
            print(f"  - {path} ({kind}, {status})")
        return

    deletable: list[Path] = []
    for path in filtered_paths:
        if _is_skipped(path, target_file, skip_patterns, skipped_paths, snapshot):
            print(f"Protected (not newly generated): {path.name}")
            continue
        if path.exists() or path.is_symlink():
            deletable.append(path)

    if not deletable:
        return

    approved = confirm_delete_batch(deletable, auto_yes)
    approved_set = {p.resolve() for p in approved}

    for path in deletable:
        is_dir = path.is_dir() and not path.is_symlink()
        if path.resolve() not in approved_set:
            print(f"Skipped {'directory' if is_dir else 'file'}: {path.name}")
            continue

        try:
            if is_dir:
                shutil.rmtree(path)
                print(f"Cleaned up directory: {path.name}/")
            else:
                path.unlink()
                print(f"Cleaned up file: {path.name}")
        except OSError as e:
            print(f"Warning: Could not delete {path.name}: {e}", file=sys.stderr)
