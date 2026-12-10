"""Count genuine first-party non-empty lines of code by module, excluding deps/generated files."""

from pathlib import Path

EXCLUDE_DIRS = {
    ".venv",
    "node_modules",
    ".git",
    "__pycache__",
    ".pytest_cache",
    ".ruff_cache",
    "dist",
    "data",
}

SOURCE_EXTS = {".py", ".ts", ".tsx", ".css", ".html", ".yml", ".yaml", ".ini", ".mako", ".md", ".json"}
EXCLUDE_FILES = {"package-lock.json"}


def count_lines(root: Path) -> dict[str, int]:
    buckets: dict[str, int] = {
        "backend": 0,
        "ml_and_analytics": 0,
        "frontend": 0,
        "tests": 0,
        "infra_and_docs": 0,
    }
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if any(part in EXCLUDE_DIRS for part in path.parts):
            continue
        if path.name in EXCLUDE_FILES or path.suffix.lower() not in SOURCE_EXTS:
            continue

        try:
            non_empty = sum(1 for line in path.read_text(encoding="utf-8").splitlines() if line.strip())
        except UnicodeDecodeError:
            continue

        rel = path.relative_to(root).parts[0]
        if rel in {"backend", "database", "automation"}:
            buckets["backend"] += non_empty
        elif rel in {"analytics", "forecasting", "ml_engine", "recommendation_engine", "reporting"}:
            buckets["ml_and_analytics"] += non_empty
        elif rel == "frontend":
            buckets["frontend"] += non_empty
        elif rel == "tests":
            buckets["tests"] += non_empty
        else:
            buckets["infra_and_docs"] += non_empty

    buckets["total_verified_loc"] = sum(buckets.values())
    return buckets


if __name__ == "__main__":
    summary = count_lines(Path("."))
    for key, val in summary.items():
        print(f"{key}: {val}")

