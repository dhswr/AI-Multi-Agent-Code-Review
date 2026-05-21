import re


SECURITY_PATTERNS = [
    {
        "name": "sql_injection_string_concat",
        "category": "security",
        "pattern": r'(?:cursor\.execute|\.execute|\.raw)\s*\(\s*(?:f["\']|[^)]*\s*\+\s*[\w]+)',
        "description": "Potential SQL injection via string concatenation in query",
        "severity": "blocker",
    },
    {
        "name": "hardcoded_secret",
        "category": "security",
        "pattern": r'(?:password|secret|api_key|apikey|token|auth)\s*[:=]\s*["\'][\w\-\.]{8,}["\']',
        "description": "Hardcoded secret or credential detected",
        "severity": "blocker",
    },
    {
        "name": "command_injection_os_system",
        "category": "security",
        "pattern": r'os\.system\s*\(\s*(?:f["\']|[^)]*\s*\+\s*)',
        "description": "Potential command injection via os.system with variable input",
        "severity": "blocker",
    },
    {
        "name": "unsafe_deserialization_pickle",
        "category": "security",
        "pattern": r'pickle\.(?:loads?|dump)',
        "description": "Unsafe deserialization using pickle",
        "severity": "blocker",
    },
]

PERFORMANCE_PATTERNS = [
    {
        "name": "n_plus_1_loop_db",
        "category": "performance",
        "pattern": r'for\s+\w+\s+in\s+.+:\s*[\s\S]*?(?:\.query|\.execute|\.get\()',
        "description": "Potential N+1 query: database call inside a loop",
        "severity": "warning",
    },
    {
        "name": "large_file_read_all",
        "category": "performance",
        "pattern": r'\.read\s*\(\s*\)\s*$',
        "description": "Reading entire file into memory; consider streaming",
        "severity": "suggestion",
    },
    {
        "name": "sync_in_async_context",
        "category": "performance",
        "pattern": r'time\.sleep\s*\(',
        "description": "Synchronous sleep in (likely) async context",
        "severity": "warning",
    },
]


def match_patterns(code: str, file_path: str) -> list[dict]:
    """Run all pattern checks against a code snippet."""
    findings = []

    for pattern in SECURITY_PATTERNS + PERFORMANCE_PATTERNS:
        matches = re.finditer(pattern["pattern"], code, re.IGNORECASE | re.DOTALL)
        for m in matches:
            line_start = code[: m.start()].count("\n") + 1
            context_start = max(0, m.start() - 60)
            context_end = min(len(code), m.end() + 60)
            findings.append({
                "pattern_name": pattern["name"],
                "category": pattern["category"],
                "file_path": file_path,
                "line_start": line_start,
                "severity": pattern["severity"],
                "description": pattern["description"],
                "context": code[context_start:context_end].strip(),
            })

    return findings
