from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass
class DiffLine:
    number: int
    content: str
    kind: str  # "add", "remove", "context"


@dataclass
class FileDiff:
    file: str
    added_lines: list[DiffLine] = field(default_factory=list)
    removed_lines: list[DiffLine] = field(default_factory=list)
    context: str = ""
    line_mapping: dict[int, str] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "file": self.file,
            "added_lines": [
                {"number": line.number, "content": line.content} for line in self.added_lines
            ],
            "removed_lines": [
                {"number": line.number, "content": line.content} for line in self.removed_lines
            ],
            "context": self.context,
            "line_mapping": self.line_mapping,
        }


_HUNK_HEADER = re.compile(r"^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@")
_DIFF_HEADER = re.compile(r"^diff --git a/(.+?) b/(.+)$")


def parse_diff(raw_diff: str) -> list[FileDiff]:
    files: list[FileDiff] = []
    current: FileDiff | None = None
    new_line = 0
    old_line = 0
    context_lines: list[str] = []

    for line in raw_diff.splitlines():
        header_match = _DIFF_HEADER.match(line)
        if header_match:
            if current is not None:
                current.context = "\n".join(context_lines[-50:])
                files.append(current)
            current = FileDiff(file=header_match.group(2))
            context_lines = []
            continue

        if current is None:
            continue

        hunk_match = _HUNK_HEADER.match(line)
        if hunk_match:
            old_line = int(hunk_match.group(1))
            new_line = int(hunk_match.group(2))
            continue

        if line.startswith(("---", "+++")):
            continue

        if line.startswith("+"):
            content = line[1:]
            current.added_lines.append(DiffLine(number=new_line, content=content, kind="add"))
            current.line_mapping[new_line] = content
            context_lines.append(f"+{content}")
            new_line += 1
        elif line.startswith("-"):
            content = line[1:]
            current.removed_lines.append(DiffLine(number=old_line, content=content, kind="remove"))
            context_lines.append(f"-{content}")
            old_line += 1
        else:
            content = line[1:] if line.startswith(" ") else line
            context_lines.append(f" {content}")
            current.line_mapping[new_line] = content
            new_line += 1
            old_line += 1

    if current is not None:
        current.context = "\n".join(context_lines[-50:])
        files.append(current)

    return files
