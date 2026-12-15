#!/usr/bin/env python3
"""Check that the Claude Code and Codex manifests, the release tag and the difyctl pin agree. Run before each release.

usage: python3 scripts/check_manifests.py    (exit 1 and a list when something differs)
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
errors = []


def load(path):
    try:
        return json.loads((ROOT / path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        sys.exit(f"{path}: {e}")


claude, codex = load(".claude-plugin/plugin.json"), load(".codex-plugin/plugin.json")
claude_market, codex_market = load(".claude-plugin/marketplace.json"), load(".agents/plugins/marketplace.json")


def same(label, a, b):
    if a != b:
        errors.append(f"{label}: {a!r} != {b!r}")


for key in ("name", "version", "author", "homepage", "repository", "license", "keywords", "skills"):
    same(f"plugin.json {key}", claude.get(key), codex.get(key))
ui = codex.get("interface", {})
same("display name", claude.get("displayName"), ui.get("displayName"))
same("publisher", claude.get("author", {}).get("name"), ui.get("developerName"))
same("privacy URL", claude.get("privacyPolicyUrl"), ui.get("privacyPolicyURL"))
same("terms URL", claude.get("termsOfServiceUrl"), ui.get("termsOfServiceURL"))
same("marketplace name", claude_market.get("name"), codex_market.get("name"))
same("marketplace plugins", [p["name"] for p in claude_market["plugins"]], [p["name"] for p in codex_market["plugins"]])
for p in claude_market["plugins"]:
    same(f"marketplace version of {p['name']}", p.get("version"), claude.get("version"))
    # Released installs follow the tag, never main: the entry must point at this version's tag.
    # A "github" source makes Claude Code fetch over SSH on update, which fails without a GitHub SSH key
    # ("Host key verification failed"); an https "url" source works for everyone.
    src = p.get("source")
    if not isinstance(src, dict) or src.get("source") != "url":
        errors.append(f"marketplace source of {p['name']}: must be an https url source pinned to a release tag")
    else:
        same(f"marketplace source.url of {p['name']}", src.get("url"), claude.get("repository", "") + ".git")
        same(f"marketplace source.ref of {p['name']}", src.get("ref"), f"v{claude.get('version')}")

# The difyctl the plugin installs: one checked build for every platform it supports.
sys.path.insert(0, str(ROOT / "scripts"))
import difyctl_setup  # noqa: E402
if set(difyctl_setup.HASHES) != {"darwin-arm64", "darwin-x64", "linux-arm64", "linux-x64", "windows-x64"}:
    errors.append(f"difyctl_setup.HASHES: platforms {sorted(difyctl_setup.HASHES)}")
for target, digest in difyctl_setup.HASHES.items():
    if len(digest) != 64 or digest.strip("0123456789abcdef"):
        errors.append(f"difyctl_setup.HASHES[{target}]: not a SHA-256")
for key in ("composerIcon", "logo"):
    if not (ROOT / ui.get(key, "missing")).is_file():
        errors.append(f"codex interface.{key}: file not found")
for skill in sorted((ROOT / "skills").iterdir()):
    text = (skill / "SKILL.md").read_text(encoding="utf-8")
    if f"\nname: {skill.name}\n" not in text:
        errors.append(f"skills/{skill.name}: name in SKILL.md differs from the folder")
    if "CLAUDE_PLUGIN_ROOT" in text and "references/codex.md" not in text:
        errors.append(f"skills/{skill.name}: uses CLAUDE_PLUGIN_ROOT without pointing Codex to references/codex.md")

if errors:
    print("\n".join(errors))
    sys.exit(1)
print(f"OK: {claude['name']} {claude['version']}, manifests agree, tag v{claude['version']}, difyctl {difyctl_setup.PIN}")
