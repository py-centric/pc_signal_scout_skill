"""Audit script to check for em/en dashes in source files."""

import pathlib
import sys


def main() -> int:
    root = pathlib.Path('.')
    bad = [
        str(p) for p in root.rglob('*')
        if p.is_file()
        and '.venv' not in str(p)
        and p.suffix in ('.py', '.md', '.toml', '.yml', '.html', '.json')
        and ('\u2014' in p.read_text(errors='ignore') or '\u2013' in p.read_text(errors='ignore'))
    ]
    if bad:
        for f in bad:
            print(f"FAIL: {f} contains em/en dash", file=sys.stderr)
        return 1
    print("OK: 0 em/en-dashes")
    return 0

if __name__ == "__main__":
    sys.exit(main())