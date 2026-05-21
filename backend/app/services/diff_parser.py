import re

from app.agents.context import FileDiff


def parse_diff(raw_diff: str) -> list[FileDiff]:
    """Parse a unified git diff into structured FileDiff objects."""
    files = []
    current_file = None
    current_patch_lines = []

    for line in raw_diff.split("\n"):
        if line.startswith("diff --git "):
            if current_file:
                current_file.patch = "\n".join(current_patch_lines)
                files.append(current_file)
            current_file = FileDiff(file_path="", change_type="modified")
            current_patch_lines = []
        elif line.startswith("--- "):
            if current_file:
                current_file.old_path = _strip_git_prefix(line[4:])
        elif line.startswith("+++ "):
            if current_file:
                current_file.file_path = _strip_git_prefix(line[4:])
                current_file.language = _guess_language(current_file.file_path)
            else:
                current_file = FileDiff(file_path=line[4:], change_type="modified")
                current_file.language = _guess_language(current_file.file_path)
        elif line.startswith("@@ "):
            if current_file:
                additions, deletions = _parse_hunk_header(line)
                current_file.additions += additions
                current_file.deletions += deletions
            current_patch_lines.append(line)
        elif current_file is not None:
            current_patch_lines.append(line)

    if current_file:
        current_file.patch = "\n".join(current_patch_lines)
        files.append(current_file)

    return files


def _parse_hunk_header(line: str) -> tuple[int, int]:
    m = re.search(r"\+(\d+)(?:,(\d+))?", line)
    additions = int(m.group(2)) if m and m.group(2) else int(m.group(1)) if m else 0
    m = re.search(r"\-(\d+)(?:,(\d+))?", line)
    deletions = int(m.group(2)) if m and m.group(2) else int(m.group(1)) if m else 0
    return additions, deletions


def _strip_git_prefix(path: str) -> str:
    """Strip the a/ or b/ prefix from git diff paths."""
    if path.startswith("a/") or path.startswith("b/"):
        return path[2:]
    return path


def _guess_language(file_path: str) -> str:
    ext_map = {
        ".py": "python",
        ".js": "javascript",
        ".ts": "typescript",
        ".tsx": "typescript",
        ".jsx": "javascript",
        ".go": "go",
        ".rs": "rust",
        ".java": "java",
        ".rb": "ruby",
        ".php": "php",
        ".c": "c",
        ".cpp": "cpp",
        ".h": "c",
        ".cs": "csharp",
        ".swift": "swift",
        ".kt": "kotlin",
        ".scala": "scala",
        ".yaml": "yaml",
        ".yml": "yaml",
        ".json": "json",
        ".toml": "toml",
    }
    for ext, lang in ext_map.items():
        if file_path.endswith(ext):
            return lang
    return "text"
