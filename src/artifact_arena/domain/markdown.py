from __future__ import annotations


def extract_markdown_bullets(text: str) -> list[str]:
    bullets: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("- ") and not stripped.lower().startswith(("- original:", "- improved:")):
            value = stripped[2:].strip()
            if value:
                bullets.append(value)
    return bullets
