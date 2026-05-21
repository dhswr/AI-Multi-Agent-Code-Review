import fnmatch


def should_ignore(file_path: str, patterns: list[str]) -> bool:
    """Check if a file path matches any ignore pattern."""
    for pattern in patterns:
        if fnmatch.fnmatch(file_path, pattern):
            return True
    return False


def filter_ignored_files(file_paths: list[str], patterns: list[str]) -> list[str]:
    """Filter out files matching any ignore pattern."""
    return [f for f in file_paths if not should_ignore(f, patterns)]
