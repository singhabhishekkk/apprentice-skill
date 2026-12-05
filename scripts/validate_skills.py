#!/usr/bin/env python3
"""Validate all skills and plugin manifests against the AgentSkills.io 2026 spec and repo rules.

Checks:
1. YAML frontmatter exists on every skills/*/SKILL.md with valid name, description (<=1024 chars),
   and line budget (<500 lines).
2. Explicit-only skills (disable-model-invocation: true) carry agents/openai.yaml with
   policy.allow_implicit_invocation: false so Codex enforces the same gate.
3. Every relative `references/...` path mentioned in SKILL.md exists on disk.
4. No em dashes (U+2014) in user-facing skill copy, and no stale pre-1.0 phrases.
5. Version parity across all four plugin manifests (.claude-plugin, .codex-plugin,
   .cursor-plugin, .grok-plugin).
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = ROOT / "skills"
MANIFESTS = [
    ROOT / ".claude-plugin" / "plugin.json",
    ROOT / ".codex-plugin" / "plugin.json",
    ROOT / ".cursor-plugin" / "plugin.json",
    ROOT / ".grok-plugin" / "plugin.json",
]
STALE_PHRASES = (
    "routing live traffic to the smaller model is still in development",
    "routing live production traffic to the smaller model is still in development",
    "conversion path has no published, verified recipe",
)
NAME_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?$")
REF_RE = re.compile(r"`(references/[A-Za-z0-9_./-]+\.md)`")


def parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    match = re.match(r"\A---\n(.*?)\n---\n", text, re.S)
    if not match:
        raise ValueError("missing YAML frontmatter")
    raw = match.group(1)
    fields: dict[str, str] = {}
    current_key: str | None = None
    buf: list[str] = []
    for line in raw.splitlines():
        if not line.startswith((" ", "\t")) and ":" in line:
            if current_key is not None:
                fields[current_key] = " ".join(buf).strip()
            key, _, val = line.partition(":")
            current_key = key.strip()
            val = val.strip()
            buf = [] if val in (">", "|", "") else [val]
        elif current_key is not None:
            buf.append(line.strip())
    if current_key is not None:
        fields[current_key] = " ".join(buf).strip()
    return fields, text[match.end() :]


def main() -> int:
    errors: list[str] = []
    skill_dirs = sorted(p for p in SKILLS_DIR.iterdir() if p.is_dir())
    if not skill_dirs:
        errors.append("no skills found under skills/")

    for skill_dir in skill_dirs:
        skill_md = skill_dir / "SKILL.md"
        if not skill_md.is_file():
            errors.append(f"{skill_dir.name}: missing SKILL.md")
            continue
        text = skill_md.read_text(encoding="utf-8")
        lines = text.splitlines()
        if len(lines) > 500:
            errors.append(f"{skill_dir.name}: SKILL.md is {len(lines)} lines (limit 500)")
        try:
            fm, _ = parse_frontmatter(text)
        except ValueError as exc:
            errors.append(f"{skill_dir.name}: {exc}")
            continue
        name = fm.get("name", "")
        if name != skill_dir.name:
            errors.append(f"{skill_dir.name}: frontmatter name {name!r} != folder name")
        if not NAME_RE.match(name):
            errors.append(f"{skill_dir.name}: invalid skill name {name!r}")
        desc = fm.get("description", "")
        if not desc or len(desc) > 1024:
            errors.append(f"{skill_dir.name}: description length {len(desc)} (must be 1..1024)")
        if fm.get("disable-model-invocation") == "true":
            openai_yaml = skill_dir / "agents" / "openai.yaml"
            if not openai_yaml.is_file():
                errors.append(f"{skill_dir.name}: disable-model-invocation=true requires agents/openai.yaml")
            elif "allow_implicit_invocation: false" not in openai_yaml.read_text(encoding="utf-8"):
                errors.append(f"{skill_dir.name}: agents/openai.yaml must set allow_implicit_invocation: false")

        for ref in REF_RE.findall(text):
            if not (skill_dir / ref).is_file():
                errors.append(f"{skill_dir.name}: broken reference link {ref}")

        for md_file in [skill_md, *sorted((skill_dir / "references").glob("*.md"))] if (skill_dir / "references").is_dir() else [skill_md]:
            body = md_file.read_text(encoding="utf-8")
            rel = md_file.relative_to(ROOT)
            if "\u2014" in body:
                errors.append(f"{rel}: contains em dash (use period, comma, or colon)")
            low = body.lower()
            for phrase in STALE_PHRASES:
                if phrase in low:
                    errors.append(f"{rel}: contains stale pre-1.0 phrase {phrase!r}")

    versions: dict[str, str] = {}
    for manifest in MANIFESTS:
        if not manifest.is_file():
            errors.append(f"missing manifest: {manifest.relative_to(ROOT)}")
            continue
        data = json.loads(manifest.read_text(encoding="utf-8"))
        versions[str(manifest.relative_to(ROOT))] = str(data.get("version", ""))
    if len(set(versions.values())) != 1:
        errors.append(f"manifest version mismatch: {versions}")

    evals_file = ROOT / "evals" / "trigger-evals.json"
    if evals_file.is_file():
        evals = json.loads(evals_file.read_text(encoding="utf-8"))
        known_skills = {p.name for p in skill_dirs}
        for i, case in enumerate(evals.get("cases", [])):
            exp = case.get("expected_skill")
            if exp is not None and exp not in known_skills:
                errors.append(f"evals/trigger-evals.json case {i}: unknown skill {exp!r}")

    if errors:
        for err in errors:
            print(f"FAIL: {err}", file=sys.stderr)
        return 1
    ver = next(iter(versions.values()), "?")
    print(f"OK: {len(skill_dirs)} skills validated, manifests aligned at v{ver}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
