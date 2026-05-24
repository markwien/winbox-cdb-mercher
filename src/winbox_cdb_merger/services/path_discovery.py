from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class DiscoveredPaths:
    existing: list[Path]
    candidates: list[Path]


class PathDiscovery:
    def discover(self) -> DiscoveredPaths:
        candidates = self.candidate_paths()
        existing = [path for path in candidates if path.exists()]
        return DiscoveredPaths(existing=existing, candidates=candidates)

    def candidate_paths(self) -> list[Path]:
        home = Path.home()
        paths: list[Path] = []

        appdata = os.environ.get("APPDATA")
        if appdata:
            paths.append(Path(appdata) / "MikroTik" / "Winbox" / "Addresses.cdb")

        local_appdata = os.environ.get("LOCALAPPDATA")
        if local_appdata:
            paths.append(
                Path(local_appdata)
                / "VirtualStore"
                / "Windows"
                / "AppData"
                / "MikroTik"
                / "Winbox"
                / "Addresses.cdb"
            )

        paths.extend(
            [
                home / ".local" / "share" / "MikroTik" / "WinBox" / "Addresses.cdb",
                home
                / ".wine"
                / "drive_c"
                / "users"
                / os.environ.get("USER", "")
                / "AppData"
                / "Roaming"
                / "MikroTik"
                / "Winbox"
                / "Addresses.cdb",
                home
                / "Library"
                / "Application Support"
                / "MikroTik"
                / "WinBox"
                / "Addresses.cdb",
            ]
        )

        crossover = home / "Library" / "Application Support" / "CrossOver" / "Bottles"
        if crossover.exists():
            paths.extend(
                crossover.glob("*/drive_c/users/*/AppData/Roaming/MikroTik/Winbox/Addresses.cdb")
            )

        return list(dict.fromkeys(paths))
