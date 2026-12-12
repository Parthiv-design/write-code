from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class DirectorySnapshot:
    """Tracks pre-run and post-run filesystem state for a target directory."""
    target_dir: Path
    enabled: bool = False
    before: dict[Path, tuple[int, int]] = field(default_factory=dict)  # path -> (mtime_ns, size)

    def __post_init__(self):
        self.target_dir = self.target_dir.resolve()
        if self.enabled:
            self.capture_before()

    def _scan(self) -> dict[Path, tuple[int, int]]:
        if not self.target_dir.is_dir():
            return {}
        entries: dict[Path, tuple[int, int]] = {}
        try:
            items = list(self.target_dir.rglob("*"))
        except PermissionError:
            items = list(self.target_dir.iterdir())

        for item in items:
            try:
                resolved = item.resolve()
                st = resolved.stat()
                entries[resolved] = (st.st_mtime_ns, st.st_size)
            except OSError:
                continue
        return entries

    def capture_before(self) -> None:
        """Record all existing files and folders before writing/running code."""
        self.before = self._scan()

    def is_protected(self, path: Path) -> bool:
        """Return True if path existed in the pre-run snapshot."""
        if not self.enabled or not self.before:
            return False
        return path.resolve() in self.before

    def get_newly_created(self) -> list[Path]:
        """Return all files/folders created since capture_before(), deepest paths first."""
        if not self.enabled:
            return []
        after = self._scan()
        new_paths = [p for p in after if p not in self.before]
        # Sort deepest paths first so files are deleted before their parent directories
        return sorted(new_paths, key=lambda p: len(p.parts), reverse=True)

    def get_modified_existing(self) -> list[Path]:
        """Return pre-existing files whose size or modification timestamp changed."""
        if not self.enabled or not self.before:
            return []
        after = self._scan()
        modified: list[Path] = []
        for path, old_meta in self.before.items():
            if path in after and after[path] != old_meta and path.is_file():
                modified.append(path)
        return sorted(modified)

    def print_diff_report(self) -> None:
        """Print a clear summary of newly created and modified files."""
        if not self.enabled:
            return
        new_items = self.get_newly_created()
        mod_items = self.get_modified_existing()
        if new_items:
            print(f"[Snapshot] Newly generated items ({len(new_items)}):")
            for p in new_items:
                kind = "/" if p.is_dir() else ""
                print(f"  + {p.name}{kind}")
        if mod_items:
            print(f"[Snapshot] Pre-existing files modified during run ({len(mod_items)}):")
            for p in mod_items:
                print(f"  ~ {p.name}")


def create_snapshot(target_dir: Path, enabled: bool = True) -> DirectorySnapshot:
    """Convenience factory to create and capture a pre-run DirectorySnapshot."""
    return DirectorySnapshot(target_dir=target_dir, enabled=enabled)
