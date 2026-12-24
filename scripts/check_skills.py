#!/usr/bin/env python3
"""Check the portable Agent Skills metadata and this repository's package index."""

from collections import Counter
from pathlib import Path
import re
import sys

import yaml


NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
INDEX_LINK = re.compile(r"\]\(skills/([^/]+)/README\.md\)")


def check(root: Path) -> tuple[int, list[str]]:
    errors = []
    names = set()
    skills = root / "skills"
    if not skills.is_dir():
        return 0, ["skills/: missing directory"]

    for package in sorted(skills.iterdir()):
        if not package.is_dir() or package.is_symlink():
            continue

        names.add(package.name)
        entry = package / "SKILL.md"
        label = str(entry.relative_to(root))
        if not (package / "README.md").is_file():
            errors.append(f"{package.relative_to(root)}/README.md: missing")
        if not entry.is_file():
            errors.append(f"{label}: missing")
            continue

        lines = entry.read_text(encoding="utf-8").splitlines()
        try:
            if lines[0] != "---":
                raise ValueError
            end = lines.index("---", 1)
        except (IndexError, ValueError):
            errors.append(f"{label}: missing YAML frontmatter delimiters")
            continue

        try:
            metadata = yaml.safe_load("\n".join(lines[1:end]))
        except yaml.YAMLError as exc:
            errors.append(f"{label}: invalid YAML ({exc})")
            continue
        if not isinstance(metadata, dict):
            errors.append(f"{label}: frontmatter must be a mapping")
            continue

        name = metadata.get("name")
        if not isinstance(name, str) or len(name) > 64 or not NAME.fullmatch(name):
            errors.append(f"{label}: invalid name")
        elif name != package.name:
            errors.append(f"{label}: name {name!r} does not match directory")
        description = metadata.get("description")
        if not isinstance(description, str) or not description.strip() or len(description) > 1024:
            errors.append(f"{label}: description must be a non-empty string of at most 1024 characters")
        if not any(line.strip() for line in lines[end + 1:]):
            errors.append(f"{label}: missing instruction body")

    if not names:
        errors.append("skills/: no canonical skill packages")
    index = root / "README.md"
    if not index.is_file():
        errors.append("README.md: missing")
        return len(names), errors
    links = Counter(INDEX_LINK.findall(index.read_text(encoding="utf-8")))
    for name in sorted(names):
        if links[name] != 1:
            errors.append(f"README.md: expected one index link for {name}, found {links[name]}")
    for name in sorted(links.keys() - names):
        errors.append(f"README.md: index link to unknown package {name}")

    return len(names), errors


def main() -> int:
    count, errors = check(Path(__file__).resolve().parents[1])
    for error in errors:
        print(error, file=sys.stderr)
    print(f"Checked {count} skill packages; {len(errors)} error(s).")
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
