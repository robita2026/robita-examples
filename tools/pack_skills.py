"""Check every skill in examples/skills and make a ZIP that Robita's "Import" accepts.

    python tools/pack_skills.py            writes dist/skills/<name>.zip
    python tools/pack_skills.py --check    only checks
"""

from __future__ import annotations

import argparse
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FOLDERS = {"references", "scripts", "assets"}


def problems(skill: Path) -> list[str]:
    found = []
    text = (skill / "SKILL.md").read_text(encoding="utf-8")
    match = re.match(r"---\nname: ([a-z0-9-]{1,64})\ndescription: (.{1,600})\n---\n(.+)", text, re.DOTALL)
    if not match:
        return ["SKILL.md must start with name and description between --- lines"]
    if match[1] != skill.parent.name:
        found.append(f"the name {match[1]!r} differs from the folder {skill.parent.name!r}")
    if len(match[3]) > 20_000:
        found.append("the instructions have more than 20,000 characters")
    for file in files(skill):
        relative = file.relative_to(skill)
        if len(relative.parts) == 1 and relative.name != "SKILL.md" or len(relative.parts) > 1 and relative.parts[0] not in FOLDERS:
            found.append(f"{relative} must be in references, scripts or assets")
        if file.stat().st_size > 1024 * 1024:
            found.append(f"{relative} is larger than 1 MB")
    for name in re.findall(r"`((?:references|scripts|assets)/[^`]+)`", text):
        if not (skill / name).is_file():
            found.append(f"SKILL.md names {name}, which does not exist")
    return found


def files(skill: Path) -> list[Path]:
    return sorted(p for p in skill.rglob("*") if p.is_file())


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true")
    check_only = parser.parse_args().check
    bad = False
    for skill in sorted((ROOT / "examples" / "skills").glob("*/skill")):
        name, found = skill.parent.name, problems(skill)
        for problem in found:
            print(f"FAIL {name}: {problem}", file=sys.stderr)
        bad |= bool(found)
        if found:
            continue
        if not check_only:
            target = ROOT / "dist" / "skills" / f"{name}.zip"
            target.parent.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as package:
                for file in files(skill):
                    package.write(file, file.relative_to(skill).as_posix())
        print(f"OK {name}")
    return int(bad)


if __name__ == "__main__":
    raise SystemExit(main())
