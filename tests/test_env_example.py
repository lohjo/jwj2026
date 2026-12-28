"""Every environment variable the code reads must be documented in .env.example."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Injected by the Cloud Run runtime, never set by an operator.
PLATFORM_INJECTED = {"K_SERVICE", "K_REVISION"}

SOURCE_GLOBS = ("*.py", "pipeline/*.py", "media/*.py", "research_agent/*.py", "db/*.py")

READER = re.compile(
    r"""(?:_require|_optional|_optional_bool|os\.getenv|os\.environ\.get)\(\s*["']([A-Z0-9_]+)["']"""
)


def _env_vars_read_by_code() -> dict[str, str]:
    """Map each environment variable name to the file that reads it."""
    found: dict[str, str] = {}
    for pattern in SOURCE_GLOBS:
        for path in sorted(ROOT.glob(pattern)):
            for name in READER.findall(path.read_text(encoding="utf-8")):
                found.setdefault(name, path.relative_to(ROOT).as_posix())
    return {k: v for k, v in found.items() if k not in PLATFORM_INJECTED}


def _env_vars_documented() -> set[str]:
    text = (ROOT / ".env.example").read_text(encoding="utf-8")
    return set(re.findall(r"^\s*([A-Z0-9_]+)=", text, re.MULTILINE))


def test_env_example_documents_every_variable():
    documented = _env_vars_documented()
    missing = {k: v for k, v in _env_vars_read_by_code().items() if k not in documented}
    assert not missing, (
        "These environment variables are read by the code but missing from "
        ".env.example. Add one line per name, with a placeholder or an empty "
        "value: " + ", ".join(f"{k} (read in {v})" for k, v in sorted(missing.items()))
    )


def test_env_example_has_no_real_values():
    """Placeholders only. A value that looks like a live credential must not ship."""
    offenders = []
    for line in (ROOT / ".env.example").read_text(encoding="utf-8").splitlines():
        if line.startswith("#") or "=" not in line:
            continue
        name, _, value = line.partition("=")
        name, value = name.strip(), value.strip()
        if not name.endswith(("_KEY", "_TOKEN", "_SECRET", "_PASSWORD", "_ID")):
            continue
        if value and not value.startswith("your_"):
            offenders.append(name)
    assert not offenders, (
        "These .env.example entries hold a value instead of a placeholder. Replace "
        "each with an empty value or your_<name>: " + ", ".join(offenders)
    )
