"""Professional chart themes: light, dark, corporate, minimal."""

from __future__ import annotations

from dataclasses import dataclass

from ..utils.validation import NeateloError


@dataclass(frozen=True)
class Theme:
    name: str
    palette: tuple[str, ...]
    background: str
    text: str
    muted: str
    grid: str


THEMES = {
    "light": Theme("light", ("#0f766e", "#f59e0b", "#2563eb", "#db2777",
                             "#65a30d", "#7c3aed", "#0891b2", "#ea580c"),
                   "white", "#111827", "#6b7280", "#e5e7eb"),
    "dark": Theme("dark", ("#2dd4bf", "#fbbf24", "#60a5fa", "#f472b6",
                           "#a3e635", "#a78bfa", "#22d3ee", "#fb923c"),
                  "#111827", "#f9fafb", "#9ca3af", "#374151"),
    "corporate": Theme("corporate", ("#1e3a5f", "#2e6da4", "#5b8db8", "#8fb3d9",
                                     "#c0392b", "#27ae60", "#7f8c8d", "#34495e"),
                       "white", "#1a1a2e", "#5d6d7e", "#d5dbdb"),
    "minimal": Theme("minimal", ("#374151", "#9ca3af", "#d1d5db", "#6b7280",
                                 "#4b5563", "#e5e7eb", "#1f2937", "#f3f4f6"),
                     "white", "#111827", "#9ca3af", "#f3f4f6"),
}


def get_theme(theme: str | Theme = "light") -> Theme:
    if isinstance(theme, Theme):
        return theme
    key = str(theme).lower()
    if key not in THEMES:
        raise NeateloError(
            f"Unknown theme '{theme}'. Use one of: {', '.join(THEMES)}.")
    return THEMES[key]
