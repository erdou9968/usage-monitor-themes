#!/usr/bin/env python3
"""usage-monitor-themes 2.0: Auto-detect AI providers and build taskbar quota themes.

Zero third-party dependencies (Python 3.9+ standard library only).
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

# Ensure UTF-8 stdout on Windows consoles
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

VALID_PROVIDERS = ("gemini", "claude", "codex")
DEFAULT_FALLBACK_PROVIDERS = ["gemini", "codex"]
DEFAULT_THEME_FILENAME = "erdou-v2-auto.json"
STARTUP_SHORTCUT_NAME = "AI-Quota-Monitor.lnk"
WINGET_PACKAGE_ID = "CodeZeno.ClaudeCodeUsageMonitor"

# 10-cell fade-in opacity ramp (0.37 -> 1.00)
CELL_OPACITIES = [
    "0.37",
    "0.44",
    "0.51",
    "0.58",
    "0.65",
    "0.72",
    "0.79",
    "0.86",
    "0.93",
    "1.00",
]

# Brand palettes (pure brand color, NO <20% red warning)
PROVIDER_SPECS: dict[str, dict[str, str]] = {
    "gemini": {
        "label": "Gemini",
        "enable_expr": "antigravity.gemini.enabled",
        "five_pct": "antigravity.gemini.session.percentage",
        "five_h": "antigravity.gemini.session.reset.hours",
        "week_pct": "antigravity.gemini.weekly.percentage",
        "week_d": "antigravity.gemini.weekly.reset.days",
        "week_h": "antigravity.gemini.weekly.reset.hours",
        "dark_color": "#8B7CFFFF",
        "dark_pace": "#E0D9FFFF",
        "light_color": "#6C5CE7FF",
        "light_pace": "#4B3BC9FF",
    },
    "claude": {
        "label": "Claude",
        "enable_expr": "providers.claude.enabled",
        "five_pct": "claude.session.percentage",
        "five_h": "claude.session.reset.hours",
        "week_pct": "claude.weekly.percentage",
        "week_d": "claude.weekly.reset.days",
        "week_h": "claude.weekly.reset.hours",
        "dark_color": "#FF986FFF",
        "dark_pace": "#FFD4C2FF",
        "light_color": "#E87850FF",
        "light_pace": "#C4532AFF",
    },
    "codex": {
        "label": "Codex",
        "enable_expr": "providers.codex.enabled",
        "five_pct": "codex.five_hour.percentage",
        "five_h": "codex.five_hour.reset.hours",
        "week_pct": "codex.weekly.percentage",
        "week_d": "codex.weekly.reset.days",
        "week_h": "codex.weekly.reset.hours",
        "dark_color": "#6AB9FFFF",
        "dark_pace": "#B8E0FFFF",
        "light_color": "#338FF2FF",
        "light_pace": "#1D64B8FF",
    },
}


def utc_now_iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def resolve_paths(sandbox: str | None) -> dict[str, Path]:
    if sandbox:
        root = Path(sandbox).expanduser().resolve()
        home = root / "home"
        appdata = root / "AppData" / "Roaming"
        localappdata = root / "AppData" / "Local"
        startup_dir = appdata / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"
    else:
        home = Path.home()
        appdata = Path(os.environ.get("APPDATA") or (home / "AppData" / "Roaming"))
        localappdata = Path(os.environ.get("LOCALAPPDATA") or (home / "AppData" / "Local"))
        startup_dir = appdata / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"

    monitor_dir = appdata / "ClaudeCodeUsageMonitor"
    state_dir = home / ".config" / "usage-monitor-themes"
    return {
        "home": home,
        "appdata": appdata,
        "localappdata": localappdata,
        "startup_dir": startup_dir,
        "monitor_dir": monitor_dir,
        "themes_dir": monitor_dir / "themes",
        "settings_path": monitor_dir / "settings.json",
        "settings_backup_path": monitor_dir / "settings.json.bak-erdou-v2",
        "state_path": state_dir / "state.json",
    }


def _safe_mtime(path: Path) -> float:
    try:
        return path.stat().st_mtime
    except OSError:
        return 0.0


def _recent_dir_activity(base: Path, interesting_subdirs: tuple[str, ...] = ()) -> float:
    """Return latest mtime among base, its direct entries, and selected subdirs (read-only)."""
    if not base.exists():
        return 0.0
    best = _safe_mtime(base)
    try:
        for entry in base.iterdir():
            mt = _safe_mtime(entry)
            if mt > best:
                best = mt
            if entry.is_dir() and entry.name in interesting_subdirs:
                try:
                    for sub in entry.iterdir():
                        smt = _safe_mtime(sub)
                        if smt > best:
                            best = smt
                except OSError:
                    pass
    except OSError:
        pass
    return best


def _check_cmdkey_gemini() -> bool:
    if platform.system() != "Windows":
        return False
    try:
        proc = subprocess.run(
            ["cmdkey", "/list"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        out = (proc.stdout or "").lower()
        return "gemini:antigravity" in out
    except Exception:
        return False


def parse_provider_csv(raw: str | None) -> list[str]:
    if not raw:
        return []
    result: list[str] = []
    for item in raw.split(","):
        key = item.strip().lower()
        if not key:
            continue
        if key not in VALID_PROVIDERS:
            raise ValueError(
                f"Unsupported provider '{item.strip()}'. Valid values: {', '.join(VALID_PROVIDERS)}"
            )
        if key not in result:
            result.append(key)
    return result


def scan_providers(
    paths: dict[str, Path],
    sandbox: str | None,
    mock_providers: str | None,
) -> list[dict[str, Any]]:
    """Detect logged-in providers without reading or exposing secret contents."""
    home = paths["home"]
    appdata = paths["appdata"]
    localappdata = paths["localappdata"]

    if mock_providers is not None:
        raw_mock = mock_providers.strip().lower()
        if raw_mock in ("", "none", "0"):
            mock_list: list[str] = []
        else:
            mock_list = parse_provider_csv(mock_providers)
        now = time.time()
        results: list[dict[str, Any]] = []
        # Preserve mock order as activity priority (earlier = more recent)
        for idx, pid in enumerate(mock_list):
            results.append(
                {
                    "id": pid,
                    "label": PROVIDER_SPECS[pid]["label"],
                    "source": "mock",
                    "last_active_ts": round(now - idx * 60.0, 2),
                }
            )
        return results

    detected: list[dict[str, Any]] = []

    # 1. Gemini (Antigravity)
    gemini_dir = home / ".gemini"
    gemini_marker = gemini_dir / "antigravity"
    if sandbox:
        # In sandbox, check mock marker files inside sandbox home
        has_gemini = (gemini_dir / ".antigravity_logged_in").exists() or gemini_marker.exists()
        gemini_source = "sandbox:.gemini/antigravity" if has_gemini else ""
    else:
        has_gemini = _check_cmdkey_gemini()
        gemini_source = "windows-credential:gemini:antigravity" if has_gemini else ""

    if has_gemini:
        activity = _recent_dir_activity(
            gemini_dir, ("antigravity", "conversations", "brain")
        )
        detected.append(
            {
                "id": "gemini",
                "label": PROVIDER_SPECS["gemini"]["label"],
                "source": gemini_source,
                "last_active_ts": round(activity, 2),
            }
        )

    # 2. Codex
    codex_home_env = os.environ.get("CODEX_HOME") if not sandbox else None
    codex_candidates: list[Path] = [home / ".codex" / "auth.json"]
    if codex_home_env:
        codex_candidates.insert(0, Path(codex_home_env) / "auth.json")
    codex_auth = next((p for p in codex_candidates if p.is_file()), None)
    if codex_auth is not None:
        activity = max(
            _safe_mtime(codex_auth),
            _recent_dir_activity(codex_auth.parent, ("sessions",)),
        )
        detected.append(
            {
                "id": "codex",
                "label": PROVIDER_SPECS["codex"]["label"],
                "source": str(codex_auth),
                "last_active_ts": round(activity, 2),
            }
        )

    # 3. Claude
    claude_cred = home / ".claude" / ".credentials.json"
    claude_appdata_dir = appdata / "Claude"
    claude_local_configs = list((localappdata / "Claude-Data").glob("*/config.json")) if (localappdata / "Claude-Data").is_dir() else []

    claude_source = ""
    claude_activity = 0.0
    if claude_cred.is_file():
        claude_source = str(claude_cred)
        claude_activity = max(
            _safe_mtime(claude_cred),
            _recent_dir_activity(home / ".claude", ("sessions", "projects")),
        )
    elif claude_local_configs:
        claude_source = str(claude_local_configs[0])
        claude_activity = max(_safe_mtime(p) for p in claude_local_configs)
    elif claude_appdata_dir.is_dir() and any(claude_appdata_dir.iterdir()):
        claude_source = str(claude_appdata_dir)
        claude_activity = _recent_dir_activity(claude_appdata_dir)

    if claude_source:
        detected.append(
            {
                "id": "claude",
                "label": PROVIDER_SPECS["claude"]["label"],
                "source": claude_source,
                "last_active_ts": round(claude_activity, 2),
            }
        )

    # Sort by most recently active descending; deterministic tie-breaker by VALID_PROVIDERS order
    detected.sort(
        key=lambda item: (-item["last_active_ts"], VALID_PROVIDERS.index(item["id"]))
    )
    return detected


def choose_providers(
    detected: list[dict[str, Any]],
    explicit_providers: list[str],
    max_rows: int,
) -> tuple[list[str], str]:
    if explicit_providers:
        return explicit_providers[:3], "explicit"
    if not detected:
        return list(DEFAULT_FALLBACK_PROVIDERS[:max_rows]), "fallback_no_credentials"
    ids = [item["id"] for item in detected]
    if len(ids) <= max_rows:
        return ids, "auto_all_detected"
    return ids[:max_rows], f"auto_top_{max_rows}_by_activity"


def _base_node(
    node_id: str,
    name: str,
    render: str,
    parent: str | None = None,
    x: str | None = None,
    y: str | None = None,
    width: str = "290",
    height: str = "18",
    background: dict[str, Any] | None = None,
    corner_radius: str = "0",
    content: dict[str, Any] | None = None,
) -> dict[str, Any]:
    node: dict[str, Any] = {
        "id": node_id,
        "name": name,
        "render": render,
        "visibility": "100",
    }
    if parent is not None:
        node["parent"] = parent
    if x is not None:
        node["x"] = x
    if y is not None:
        node["y"] = y
    node.update(
        {
            "width": width,
            "height": height,
            "background": background if background is not None else {"type": "none"},
            "border": None,
            "corner_radius": corner_radius,
            "layout": "freeform",
            "align": "start",
            "gap": "0",
            "content": content if content is not None else {"type": "none"},
        }
    )
    return node


def _build_provider_row_nodes(
    pid: str,
    prev_enable_exprs: list[str],
    compact_3row: bool,
) -> list[dict[str, Any]]:
    spec = PROVIDER_SPECS[pid]
    enable = spec["enable_expr"]
    five_pct = spec["five_pct"]
    five_h = spec["five_h"]
    week_pct = spec["week_pct"]
    week_d = spec["week_d"]
    week_h = spec["week_h"]

    row_h = 15 if compact_3row else 18
    font_size = "11" if compact_3row else "13"
    dot_size = "8" if compact_3row else "10"
    dot_y = "3.5" if compact_3row else "4"
    dot_r = "4.0" if compact_3row else "5.0"
    bar_y = "4.5" if compact_3row else "5"
    bar_h = "6" if compact_3row else "8"
    pace_y = "1.5" if compact_3row else "2"
    pace_h = "12" if compact_3row else "14"
    pace_b_y = "12" if compact_3row else "14.5"

    row_id = f"{pid}-row"
    row_y: str | None = None
    if prev_enable_exprs:
        row_y = " + ".join(f"{expr} * {row_h}" for expr in prev_enable_exprs)

    nodes: list[dict[str, Any]] = [
        _base_node(
            node_id=row_id,
            name=row_id,
            render=enable,
            parent="stack",
            y=row_y,
            width="290",
            height=str(row_h),
        )
    ]

    rem_five = f"(100 - {five_pct})"
    themes = [
        ("dark", "system.dark", spec["dark_color"], spec["dark_pace"], "#303641FF"),
        ("light", "1 - system.dark", spec["light_color"], spec["light_pace"], "#CDD3DCFF"),
    ]

    for mode, mode_expr, brand_color, pace_color, track_color in themes:
        cond = f"({mode_expr}) && ({enable})"

        # Color dot
        nodes.append(
            _base_node(
                node_id=f"{pid}-dot-{mode}",
                name=f"{pid}-dot-{mode}",
                render=cond,
                parent=row_id,
                x="13",
                y=dot_y,
                width=dot_size,
                height=dot_size,
                background={"type": "colour", "colour": {"color": brand_color, "opacity": "1"}},
                corner_radius=dot_r,
            )
        )

        # 5h remaining text
        nodes.append(
            _base_node(
                node_id=f"{pid}-five-{mode}",
                name=f"{pid}-five-{mode}",
                render=cond,
                parent=row_id,
                x="16",
                width="72",
                height=str(row_h),
                content={
                    "type": "text",
                    "template": f"{{100 - {five_pct}:0}}% / {{{five_h}:0}}h",
                    "font_family": "Segoe UI Variable Text",
                    "font_size": font_size,
                    "weight": "medium",
                    "rendering": "clear_type",
                    "contrast": "1",
                    "align": "right",
                    "color": {"color": brand_color, "opacity": "1"},
                },
            )
        )

        # 10-segment background track
        nodes.append(
            _base_node(
                node_id=f"{pid}-track-{mode}",
                name=f"{pid}-track-{mode}",
                render=cond,
                parent=row_id,
                x="92",
                y=bar_y,
                width="118",
                height=bar_h,
                corner_radius="2.0",
                content={
                    "type": "progress",
                    "value": "0",
                    "direction": "left_to_right",
                    "fill": {"color": "#00000000", "opacity": "1"},
                    "track": {"color": track_color, "opacity": "1"},
                    "corner_radius": "2.0",
                    "segments": 10,
                    "segments_expression": "10",
                    "segment_gap": "2.0",
                },
            )
        )

        # 10 fade-in cells (pure brand color, NO <20% red warning)
        for idx, opacity in enumerate(CELL_OPACITIES):
            low = idx * 10
            high = (idx + 1) * 10
            cx = f"{92.0 + idx * 12.0:.1f}"

            # Full cell
            nodes.append(
                _base_node(
                    node_id=f"{pid}-c{idx}-{mode}-f",
                    name=f"{pid}-c{idx}-{mode}-f",
                    render=f"{cond} && {rem_five} >= {high}",
                    parent=row_id,
                    x=cx,
                    y=bar_y,
                    width="10.0",
                    height=bar_h,
                    background={
                        "type": "colour",
                        "colour": {"color": brand_color, "opacity": opacity},
                    },
                    corner_radius="2.0",
                )
            )

            # Partial cell
            nodes.append(
                _base_node(
                    node_id=f"{pid}-c{idx}-{mode}-p",
                    name=f"{pid}-c{idx}-{mode}-p",
                    render=f"{cond} && {rem_five} >= {low} && {rem_five} < {high}",
                    parent=row_id,
                    x=cx,
                    y=bar_y,
                    width="10.0",
                    height=bar_h,
                    corner_radius="2.0",
                    content={
                        "type": "progress",
                        "value": f"({rem_five} - {low}) * 10",
                        "direction": "left_to_right",
                        "fill": {"color": brand_color, "opacity": opacity},
                        "track": {"color": "#00000000", "opacity": "0"},
                        "corner_radius": "2.0",
                        "segments": 1,
                        "segments_expression": "1",
                        "segment_gap": "0",
                    },
                )
            )

        # I-beam pace marker (工字节奏线)
        pace_x_center = f"92 + 118 * {five_h} / 5"
        nodes.append(
            _base_node(
                node_id=f"{pid}-pace-{mode}",
                name=f"{pid}-pace-{mode}",
                render=cond,
                parent=row_id,
                x=f"{pace_x_center} - 0.75",
                y=pace_y,
                width="1.5",
                height=pace_h,
                background={"type": "colour", "colour": {"color": pace_color, "opacity": "0.78"}},
                corner_radius="0.75",
            )
        )
        nodes.append(
            _base_node(
                node_id=f"{pid}-pace-t-{mode}",
                name=f"{pid}-pace-t-{mode}",
                render=cond,
                parent=row_id,
                x=f"{pace_x_center} - 2.5",
                y=pace_y,
                width="5",
                height="1.5",
                background={"type": "colour", "colour": {"color": pace_color, "opacity": "0.78"}},
                corner_radius="0.75",
            )
        )
        nodes.append(
            _base_node(
                node_id=f"{pid}-pace-b-{mode}",
                name=f"{pid}-pace-b-{mode}",
                render=cond,
                parent=row_id,
                x=f"{pace_x_center} - 2.5",
                y=pace_b_y,
                width="5",
                height="1.5",
                background={"type": "colour", "colour": {"color": pace_color, "opacity": "0.78"}},
                corner_radius="0.75",
            )
        )

        # Weekly remaining text (days >= 1)
        nodes.append(
            _base_node(
                node_id=f"{pid}-week-d-{mode}",
                name=f"{pid}-week-d-{mode}",
                render=f"{cond} && {week_d} >= 1",
                parent=row_id,
                x="214",
                width="76",
                height=str(row_h),
                content={
                    "type": "text",
                    "template": f"{{100 - {week_pct}:0}}% / {{{week_d}:0}}d",
                    "font_family": "Segoe UI Variable Text",
                    "font_size": font_size,
                    "weight": "medium",
                    "rendering": "clear_type",
                    "contrast": "1",
                    "align": "left",
                    "color": {"color": brand_color, "opacity": "1"},
                },
            )
        )

        # Weekly remaining text (days < 1 -> hours)
        nodes.append(
            _base_node(
                node_id=f"{pid}-week-h-{mode}",
                name=f"{pid}-week-h-{mode}",
                render=f"{cond} && {week_d} < 1",
                parent=row_id,
                x="214",
                width="76",
                height=str(row_h),
                content={
                    "type": "text",
                    "template": f"{{100 - {week_pct}:0}}% / {{{week_h}:0}}h",
                    "font_family": "Segoe UI Variable Text",
                    "font_size": font_size,
                    "weight": "medium",
                    "rendering": "clear_type",
                    "contrast": "1",
                    "align": "left",
                    "color": {"color": brand_color, "opacity": "1"},
                },
            )
        )

    return nodes


def _build_shared_tray_surface() -> dict[str, Any]:
    return {
        "id": "shared-tray-icon",
        "name": "AI Usage Monitor",
        "render": "1",
        "visibility": "100",
        "placement": {
            "reference": {"region": "system_tray", "display": 0},
            "nest": "tray_icon",
            "horizontal": "right",
            "vertical": "bottom",
            "surface_horizontal": "right",
            "surface_vertical": "bottom",
            "offset_x": 0,
            "offset_y": 0,
        },
        "width": "64",
        "height": "64",
        "background": {"type": "colour", "colour": {"color": "#181A20FF", "opacity": "1"}},
        "border": {"color": {"color": "#FFFFFF25", "opacity": "1"}, "width": "2"},
        "mouse_events": {
            "click": 'toggle("main", render)',
            "double_click": 'toggle("main", render)',
            "right_click": 'show_context_menu("classic-v1")',
        },
        "corner_radius": "14",
        "layout": "freeform",
        "align": "start",
        "gap": "0",
        "content": {"type": "none"},
        "children": [
            _base_node(
                "shared-tray-dot-gemini",
                "Gemini Dot",
                "1",
                x="8",
                y="8",
                width="21",
                height="21",
                background={"type": "colour", "colour": {"color": "#8B7CFFFF", "opacity": "1"}},
                corner_radius="6",
            ),
            _base_node(
                "shared-tray-dot-claude",
                "Claude Dot",
                "1",
                x="35",
                y="8",
                width="21",
                height="21",
                background={"type": "colour", "colour": {"color": "#FF986FFF", "opacity": "1"}},
                corner_radius="6",
            ),
            _base_node(
                "shared-tray-dot-codex",
                "Codex Dot",
                "1",
                x="8",
                y="35",
                width="21",
                height="21",
                background={"type": "colour", "colour": {"color": "#6AB9FFFF", "opacity": "1"}},
                corner_radius="6",
            ),
            _base_node(
                "shared-tray-dot-accent",
                "Accent Dot",
                "1",
                x="35",
                y="35",
                width="21",
                height="21",
                background={"type": "colour", "colour": {"color": "#FFFFFFFF", "opacity": "0.85"}},
                corner_radius="6",
            ),
        ],
    }


def generate_theme_json(selected_providers: list[str]) -> dict[str, Any]:
    """Generate a CodeZeno schema_version 1 theme for 1-3 selected providers."""
    compact_3row = len(selected_providers) >= 3
    row_h = 15 if compact_3row else 18
    y_nudge = 1 if compact_3row else 2

    enable_terms = [f"{PROVIDER_SPECS[p]['enable_expr']} * {row_h}" for p in selected_providers]
    stack_h_expr = f"({' + '.join(enable_terms)})"
    stack_y_expr = f"(48 - {stack_h_expr}) / 2 + {y_nudge}"

    children: list[dict[str, Any]] = [
        _base_node(
            node_id="stack",
            name="Provider stack",
            render="1",
            y=stack_y_expr,
            width="canvas.width",
            height=stack_h_expr,
        )
    ]

    prev_enables: list[str] = []
    for pid in selected_providers:
        children.extend(_build_provider_row_nodes(pid, prev_enables, compact_3row))
        prev_enables.append(PROVIDER_SPECS[pid]["enable_expr"])

    labels = " + ".join(PROVIDER_SPECS[p]["label"] for p in selected_providers)
    theme_name = f"Erdou 2.0 · Fade Cells + Pace · {labels}"

    return {
        "schema_version": 1,
        "id": "erdou-v2-auto",
        "name": theme_name,
        "surfaces": [
            {
                "id": "main",
                "name": theme_name,
                "render": "1",
                "visibility": "100",
                "placement": {
                    "reference": {"region": "system_tray", "display": 0},
                    "nest": "taskbar",
                    "horizontal": "left",
                    "vertical": "bottom",
                    "surface_horizontal": "right",
                    "surface_vertical": "bottom",
                    "offset_x": 4,
                    "offset_y": 0,
                },
                "width": "290",
                "height": "48",
                "background": {"type": "none"},
                "border": None,
                "mouse_events": {
                    "right_click": 'show_context_menu("classic-v1")',
                },
                "corner_radius": "0",
                "layout": "freeform",
                "align": "start",
                "gap": "0",
                "content": {"type": "none"},
                "children": children,
            },
            _build_shared_tray_surface(),
        ],
    }


def find_monitor_exe(sandbox: str | None) -> str | None:
    if sandbox:
        return None
    found = shutil.which("claude-code-usage-monitor.exe") or shutil.which("claude-code-usage-monitor")
    if found:
        return found
    localappdata = os.environ.get("LOCALAPPDATA")
    if localappdata:
        winget_pkgs = Path(localappdata) / "Microsoft" / "WinGet" / "Packages"
        if winget_pkgs.is_dir():
            for match in winget_pkgs.glob("CodeZeno.ClaudeCodeUsageMonitor*/claude-code-usage-monitor.exe"):
                if match.is_file():
                    return str(match)
        links = Path(localappdata) / "Microsoft" / "WinGet" / "Links" / "claude-code-usage-monitor.exe"
        if links.is_file():
            return str(links)
    return None


def install_monitor_via_winget() -> dict[str, Any]:
    winget = shutil.which("winget")
    if not winget:
        return {
            "attempted": False,
            "installed": False,
            "reason": "winget not found in PATH",
            "install_hint": f"winget install {WINGET_PACKAGE_ID}",
        }
    try:
        proc = subprocess.run(
            [
                winget,
                "install",
                "--id",
                WINGET_PACKAGE_ID,
                "--exact",
                "--accept-package-agreements",
                "--accept-source-agreements",
            ],
            capture_output=True,
            text=True,
            timeout=180,
            check=False,
        )
        exe = find_monitor_exe(sandbox=None)
        return {
            "attempted": True,
            "returncode": proc.returncode,
            "installed": bool(exe),
            "executable": exe,
        }
    except Exception as exc:
        return {"attempted": True, "installed": False, "reason": str(exc)}


def create_startup_shortcut(
    exe_path: str,
    startup_dir: Path,
    sandbox: str | None,
    dry_run: bool,
) -> dict[str, Any]:
    shortcut_path = startup_dir / STARTUP_SHORTCUT_NAME
    if dry_run:
        return {"created": False, "dry_run": True, "shortcut_path": str(shortcut_path)}
    if sandbox:
        startup_dir.mkdir(parents=True, exist_ok=True)
        # In sandbox mode write a lightweight marker instead of touching real COM/Startup
        shortcut_path.write_text(f"SANDBOX_SHORTCUT={exe_path}\n", encoding="utf-8")
        return {"created": True, "sandbox_mock": True, "shortcut_path": str(shortcut_path)}
    if platform.system() != "Windows":
        return {"created": False, "reason": "Startup shortcut only applies on Windows"}
    if not startup_dir.exists():
        return {"created": False, "reason": f"Startup directory missing: {startup_dir}"}

    ps_script = (
        "$ws = New-Object -ComObject WScript.Shell; "
        f"$s = $ws.CreateShortcut('{str(shortcut_path).replace(chr(39), chr(39)*2)}'); "
        f"$s.TargetPath = '{exe_path.replace(chr(39), chr(39)*2)}'; "
        f"$s.WorkingDirectory = '{str(Path(exe_path).parent).replace(chr(39), chr(39)*2)}'; "
        "$s.Description = 'AI Quota Taskbar Monitor (usage-monitor-themes 2.0)'; "
        "$s.WindowStyle = 7; "
        "$s.Save()"
    )
    try:
        subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps_script],
            check=True,
            capture_output=True,
            text=True,
            timeout=15,
        )
        return {"created": True, "shortcut_path": str(shortcut_path)}
    except Exception as exc:
        return {"created": False, "reason": str(exc), "shortcut_path": str(shortcut_path)}


def merge_settings(
    paths: dict[str, Path],
    theme_path: Path,
    selected_providers: list[str],
    dry_run: bool,
) -> dict[str, Any]:
    settings_path = paths["settings_path"]
    backup_path = paths["settings_backup_path"]

    existed = settings_path.is_file()
    if existed:
        try:
            data = json.loads(settings_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            data = {}
    else:
        data = {}

    backup_created = False
    if existed and not backup_path.exists() and not dry_run:
        backup_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(settings_path, backup_path)
        backup_created = True

    placement = data.get("placement_override")
    if not isinstance(placement, dict):
        placement = {}
    placement["nest"] = "taskbar"
    data["placement_override"] = placement

    data["active_theme_path"] = str(theme_path)
    data["custom_theme_enabled"] = True
    data["lock_taskbar"] = False

    has_gemini = "gemini" in selected_providers
    has_codex = "codex" in selected_providers
    has_claude = "claude" in selected_providers

    data["show_antigravity"] = has_gemini
    data["show_antigravity_gemini"] = has_gemini
    data["show_codex"] = has_codex
    data["show_claude_code"] = has_claude

    if not dry_run:
        settings_path.parent.mkdir(parents=True, exist_ok=True)
        settings_path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    return {
        "settings_path": str(settings_path),
        "existed_before": existed,
        "backup_path": str(backup_path) if (backup_path.exists() or backup_created) else None,
        "backup_created_now": backup_created,
        "lock_taskbar": data["lock_taskbar"],
        "nest": data["placement_override"]["nest"],
        "switches": {
            "show_antigravity": has_gemini,
            "show_antigravity_gemini": has_gemini,
            "show_codex": has_codex,
            "show_claude_code": has_claude,
        },
    }


def load_state(state_path: Path) -> dict[str, Any]:
    if not state_path.is_file():
        return {}
    try:
        return json.loads(state_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def save_state(state_path: Path, payload: dict[str, Any]) -> None:
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def cmd_scan(args: argparse.Namespace) -> dict[str, Any]:
    t0 = time.perf_counter()
    paths = resolve_paths(args.sandbox)
    detected = scan_providers(paths, args.sandbox, args.mock_providers)
    selected, reason = choose_providers(detected, [], max_rows=2)
    exe = find_monitor_exe(args.sandbox)
    elapsed = time.perf_counter() - t0
    return {
        "command": "scan",
        "platform": platform.system(),
        "sandbox": str(Path(args.sandbox).resolve()) if args.sandbox else None,
        "elapsed_ms": round(elapsed * 1000, 2),
        "elapsed_sec": round(elapsed, 3),
        "detected_count": len(detected),
        "detected_providers": detected,
        "recommended_providers": selected,
        "selection_reason": reason,
        "monitor_installed": bool(exe),
        "monitor_executable": exe,
    }


def cmd_install(args: argparse.Namespace) -> dict[str, Any]:
    t0 = time.perf_counter()
    paths = resolve_paths(args.sandbox)
    explicit = parse_provider_csv(args.providers)
    max_rows = max(1, min(3, args.max_rows))

    detected = scan_providers(paths, args.sandbox, args.mock_providers)
    selected, selection_reason = choose_providers(detected, explicit, max_rows=max_rows)

    theme_filename = args.theme_name or DEFAULT_THEME_FILENAME
    theme_path = paths["themes_dir"] / theme_filename
    theme_doc = generate_theme_json(selected)

    if not args.dry_run:
        paths["themes_dir"].mkdir(parents=True, exist_ok=True)
        theme_path.write_text(
            json.dumps(theme_doc, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    settings_info = merge_settings(paths, theme_path, selected, args.dry_run)

    # Check/install monitor base app
    exe = find_monitor_exe(args.sandbox)
    winget_info: dict[str, Any] = {
        "installed": bool(exe),
        "executable": exe,
        "skipped": bool(args.skip_winget or args.sandbox or args.dry_run),
    }
    if not exe and not args.skip_winget and not args.sandbox and not args.dry_run:
        winget_info = install_monitor_via_winget()
        exe = winget_info.get("executable")

    # Startup shortcut
    startup_info: dict[str, Any]
    if args.no_startup:
        startup_info = {"created": False, "skipped_reason": "disabled by --no-startup"}
    elif exe:
        startup_info = create_startup_shortcut(
            exe, paths["startup_dir"], args.sandbox, args.dry_run
        )
    elif args.sandbox:
        startup_info = create_startup_shortcut(
            "claude-code-usage-monitor.exe", paths["startup_dir"], args.sandbox, args.dry_run
        )
    else:
        startup_info = {
            "created": False,
            "skipped_reason": "monitor executable not found yet",
        }

    if not args.dry_run:
        save_state(
            paths["state_path"],
            {
                "version": "2.0",
                "theme_path": str(theme_path),
                "selected_providers": selected,
                "detected_providers": [d["id"] for d in detected],
                "selection_reason": selection_reason,
                "settings_path": str(paths["settings_path"]),
                "settings_backup_path": str(paths["settings_backup_path"]),
                "startup_shortcut": startup_info.get("shortcut_path")
                if startup_info.get("created")
                else None,
                "updated_at": utc_now_iso(),
            },
        )

    elapsed = time.perf_counter() - t0
    hint = None
    if len(detected) == 0 and not explicit:
        hint = (
            "未检测到已登录的 Gemini / Claude / Codex 客户端，已先生成默认双行主题。"
            "登录任意一家客户端后即可自动出数，无需抓 Cookie。"
        )

    return {
        "command": "install",
        "dry_run": bool(args.dry_run),
        "sandbox": str(Path(args.sandbox).resolve()) if args.sandbox else None,
        "elapsed_ms": round(elapsed * 1000, 2),
        "elapsed_sec": round(elapsed, 3),
        "detected_count": len(detected),
        "detected_providers": [d["id"] for d in detected],
        "detected_details": detected,
        "selected_providers": selected,
        "selection_reason": selection_reason,
        "rows_count": len(selected),
        "theme_path": str(theme_path),
        "settings": settings_info,
        "monitor": winget_info,
        "startup_shortcut": startup_info,
        "draggable_taskbar": True,
        "hint": hint,
    }


def cmd_status(args: argparse.Namespace) -> dict[str, Any]:
    paths = resolve_paths(args.sandbox)
    state = load_state(paths["state_path"])
    settings_exists = paths["settings_path"].is_file()
    settings_data: dict[str, Any] = {}
    if settings_exists:
        try:
            settings_data = json.loads(paths["settings_path"].read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            settings_data = {}

    shortcut_path = paths["startup_dir"] / STARTUP_SHORTCUT_NAME
    exe = find_monitor_exe(args.sandbox)

    return {
        "command": "status",
        "installed": bool(state),
        "sandbox": str(Path(args.sandbox).resolve()) if args.sandbox else None,
        "selected_providers": state.get("selected_providers", []),
        "theme_path": state.get("theme_path"),
        "theme_exists": bool(state.get("theme_path") and Path(state["theme_path"]).is_file()),
        "settings_path": str(paths["settings_path"]),
        "settings_exists": settings_exists,
        "active_theme_path": settings_data.get("active_theme_path"),
        "lock_taskbar": settings_data.get("lock_taskbar"),
        "startup_shortcut_exists": shortcut_path.is_file(),
        "startup_shortcut_path": str(shortcut_path),
        "monitor_installed": bool(exe),
        "monitor_executable": exe,
        "updated_at": state.get("updated_at"),
    }


def cmd_uninstall(args: argparse.Namespace) -> dict[str, Any]:
    paths = resolve_paths(args.sandbox)
    state = load_state(paths["state_path"])
    removed_startup = False
    removed_theme = False
    settings_action = "untouched"

    # 1. Remove startup shortcut
    shortcut_path = paths["startup_dir"] / STARTUP_SHORTCUT_NAME
    if shortcut_path.is_file():
        if not args.dry_run:
            shortcut_path.unlink()
        removed_startup = True

    # 2. Remove auto-generated theme file
    theme_path = Path(state["theme_path"]) if state.get("theme_path") else (paths["themes_dir"] / DEFAULT_THEME_FILENAME)
    if theme_path.is_file():
        if not args.dry_run:
            theme_path.unlink()
        removed_theme = True

    # 3. Restore settings.json from backup (keep backup file intact)
    backup_path = paths["settings_backup_path"]
    settings_path = paths["settings_path"]
    if backup_path.is_file():
        if not args.dry_run:
            shutil.copy2(backup_path, settings_path)
        settings_action = "restored_from_backup"
    elif settings_path.is_file():
        try:
            data = json.loads(settings_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            data = {}
        if data.get("active_theme_path") == str(theme_path):
            data["custom_theme_enabled"] = False
            data["active_theme_path"] = ""
            if not args.dry_run:
                settings_path.write_text(
                    json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8",
                )
            settings_action = "cleared_active_theme"

    # 4. Remove state file
    removed_state = False
    if paths["state_path"].is_file():
        if not args.dry_run:
            paths["state_path"].unlink()
        removed_state = True

    return {
        "command": "uninstall",
        "dry_run": bool(args.dry_run),
        "sandbox": str(Path(args.sandbox).resolve()) if args.sandbox else None,
        "removed_startup_shortcut": removed_startup,
        "removed_theme": removed_theme,
        "settings_action": settings_action,
        "backup_preserved": backup_path.is_file(),
        "removed_state": removed_state,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="setup.py",
        description="usage-monitor-themes 2.0 CLI (scan / install / status / uninstall)",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_scan = sub.add_parser("scan", help="Scan logged-in AI providers and monitor status")
    p_scan.add_argument("--sandbox", default=None, help="Isolated sandbox directory for testing")
    p_scan.add_argument("--mock-providers", default=None, help="Mock provider CSV (e.g. gemini,codex or none)")

    p_inst = sub.add_parser("install", help="Generate 2.0 theme, merge settings, and configure startup")
    p_inst.add_argument("--sandbox", default=None, help="Isolated sandbox directory for testing")
    p_inst.add_argument("--mock-providers", default=None, help="Mock provider CSV (e.g. gemini,codex or none)")
    p_inst.add_argument("--providers", default=None, help="Explicit provider CSV (gemini,claude,codex)")
    p_inst.add_argument("--max-rows", type=int, default=2, help="Max rows when auto-selecting (1-3, default 2)")
    p_inst.add_argument("--theme-name", default=DEFAULT_THEME_FILENAME, help="Output theme filename")
    p_inst.add_argument("--skip-winget", action="store_true", help="Skip winget auto-install check")
    p_inst.add_argument("--no-startup", action="store_true", help="Skip Windows Startup shortcut creation")
    p_inst.add_argument("--dry-run", action="store_true", help="Preview without writing files")

    p_stat = sub.add_parser("status", help="Show current 2.0 theme & monitor configuration status")
    p_stat.add_argument("--sandbox", default=None, help="Isolated sandbox directory for testing")

    p_uninst = sub.add_parser("uninstall", help="Remove startup shortcut & auto theme and restore settings")
    p_uninst.add_argument("--sandbox", default=None, help="Isolated sandbox directory for testing")
    p_uninst.add_argument("--dry-run", action="store_true", help="Preview without modifying files")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "scan":
            result = cmd_scan(args)
        elif args.command == "install":
            result = cmd_install(args)
        elif args.command == "status":
            result = cmd_status(args)
        elif args.command == "uninstall":
            result = cmd_uninstall(args)
        else:
            parser.error(f"Unknown command: {args.command}")
            return 2
    except ValueError as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False, indent=2), file=sys.stderr)
        return 1

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
