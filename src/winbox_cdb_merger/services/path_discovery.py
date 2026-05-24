from __future__ import annotations

import getpass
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
        wine_user = self._wine_user(home)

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

        paths.append(home / ".local" / "share" / "MikroTik" / "WinBox" / "Addresses.cdb")

        if wine_user:
            paths.append(
                home
                / ".wine"
                / "drive_c"
                / "users"
                / wine_user
                / "AppData"
                / "Roaming"
                / "MikroTik"
                / "Winbox"
                / "Addresses.cdb"
            )

        paths.append(
            home
            / "Library"
            / "Application Support"
            / "MikroTik"
            / "WinBox"
            / "Addresses.cdb"
        )

        crossover = home / "Library" / "Application Support" / "CrossOver" / "Bottles"
        if crossover.exists():
            paths.extend(
                crossover.glob("*/drive_c/users/*/AppData/Roaming/MikroTik/Winbox/Addresses.cdb")
            )

        return list(dict.fromkeys(paths))

    def _wine_user(self, home: Path) -> str | None:
        for candidate in (home.name, self._getpass_user(), os.environ.get("USER")):
            if candidate:
                return candidate
        return None

    def _getpass_user(self) -> str | None:
        try:
            return getpass.getuser()
        except (OSError, KeyError):
            return None
