from __future__ import annotations

import shutil
from datetime import datetime
from pathlib import Path
from typing import Callable


class BackupService:
    def __init__(self, clock: Callable[[], str] | None = None) -> None:
        self._clock = clock or (lambda: datetime.now().strftime("%Y%m%d-%H%M%S"))

    def backup_existing(self, path: Path) -> Path | None:
        if not path.exists():
            return None
        backup_path = path.with_name(f"{path.name}.{self._clock()}.bak")
        shutil.copy2(path, backup_path)
        return backup_path
