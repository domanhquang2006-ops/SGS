"""Check SGS source, data files and registration before starting Odoo."""
import ast
import csv
import xml.etree.ElementTree as ET
from pathlib import Path

root = Path("odoo_addons/sgs")
for path in root.rglob("*.py"):
    compile(path.read_bytes(), str(path), "exec")
for path in root.rglob("*.xml"):
    ET.parse(path)
for path in root.rglob("*.csv"):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream, strict=True)
        header = next(rows)
        for index, row in enumerate(rows, 2):
            if len(row) != len(header):
                raise ValueError(f"{path}:{index} has {len(row)} columns, expected {len(header)}")

manifest = ast.literal_eval((root / "__manifest__.py").read_text(encoding="utf-8"))
for name in manifest["data"] + manifest.get("demo", []):
    if not (root / name).is_file():
        raise FileNotFoundError(name)
for bundle in manifest["assets"].values():
    for name in bundle:
        if not any(p.is_file() for p in root.parent.glob(name)):
            raise FileNotFoundError(name)

tests = root / "tests"
imports = ast.parse((tests / "__init__.py").read_text(encoding="utf-8"))
loaded = {alias.name for stmt in imports.body if isinstance(stmt, ast.ImportFrom)
          and stmt.level == 1 and not stmt.module for alias in stmt.names}
# POC-02 uses independent transactions in its own disposable database.
missing = {p.stem for p in tests.glob("test_*.py")} - loaded - {"test_transfer_concurrency"}
if missing:
    raise ValueError(f"Missing Python test imports: {sorted(missing)}")
for path in (root / "static/tests").rglob("*.test.js"):
    if path.relative_to(root.parent).as_posix() not in manifest["assets"]["web.assets_unit_tests"]:
        raise ValueError(f"Missing HOOT registration: {path}")
print("SGS source, manifest and test registrations passed")
