#!/usr/bin/env python3
"""Check that every path referenced by .vscode/launch.json exists.

launch.json is JSONC (comments and trailing commas allowed), and every
configuration here is a `node-terminal` whose `command` is a shell
pipeline. This walks each pipeline, tracking `cd`, and checks the files
and directories it points at: scripts run with bash/node/ruby/php/python/
go run, the --dir passed to set-env.sh, requirements/package manifests,
and the source file behind each Java/Kotlin run.sh class name.

It also checks that every COURIER_* variable a server launch config
prompts for is listed in server/.env.example.

Usage: python3 scripts/check-launch-config.py
Exits non-zero and lists every problem if anything is missing.
"""

import json
import os
import re
import shlex
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAUNCH = os.path.join(ROOT, ".vscode", "launch.json")
SERVER_ENV_EXAMPLE = os.path.join(ROOT, "server", ".env.example")


def load_jsonc(path):
    text = open(path, encoding="utf-8").read()
    out, i, in_str = [], 0, False
    while i < len(text):
        c = text[i]
        if in_str:
            out.append(c)
            if c == "\\":
                out.append(text[i + 1])
                i += 1
            elif c == '"':
                in_str = False
        elif c == '"':
            in_str = True
            out.append(c)
        elif text.startswith("//", i):
            while i < len(text) and text[i] != "\n":
                i += 1
            continue
        elif text.startswith("/*", i):
            i = text.index("*/", i) + 2
            continue
        else:
            out.append(c)
        i += 1
    return json.loads(re.sub(r",(\s*[}\]])", r"\1", "".join(out)))


def env_example_keys():
    keys = set()
    for line in open(SERVER_ENV_EXAMPLE, encoding="utf-8"):
        m = re.match(r"^([A-Z0-9_]+)=", line)
        if m:
            keys.add(m.group(1))
    return keys


def check_config(cfg, env_keys):
    problems = []
    name = cfg.get("name", "<unnamed>")

    def need(path, kind="file"):
        ok = os.path.isfile(path) if kind == "file" else os.path.isdir(path)
        if not ok:
            problems.append(f"{name}: missing {kind} {os.path.relpath(path, ROOT)}")
        return ok

    def resolve(value, cwd):
        value = value.replace("${workspaceFolder}", ROOT)
        return os.path.normpath(os.path.join(cwd, value))

    for key in ("program", "cwd", "script"):
        if key in cfg:
            need(resolve(cfg[key], ROOT), "dir" if key == "cwd" else "file")

    command = cfg.get("command")
    if not command:
        return problems

    cwd = ROOT
    # Drop $(...) substitutions; they are runtime probes, not paths.
    command = re.sub(r"\$\([^)]*\)", "X", command)
    for segment in re.split(r"\s*(?:&&|\|\|)\s*", command):
        segment = segment.strip().lstrip("(").rstrip(")").strip()
        if not segment:
            continue
        try:
            argv = shlex.split(segment)
        except ValueError:
            problems.append(f"{name}: cannot parse command segment: {segment}")
            continue
        if not argv or argv[0] in ("export", "source", "["):
            continue
        prog, args = argv[0], argv[1:]

        if prog == "cd":
            target = resolve(args[0], cwd)
            if need(target, "dir"):
                cwd = target
        elif prog == "bash" and args:
            script = resolve(args[0], cwd)
            if not need(script):
                continue
            rel = os.path.relpath(script, ROOT)
            if rel == os.path.join("scripts", "set-env.sh") and "--dir" in args:
                env_dir = resolve(args[args.index("--dir") + 1], ROOT)
                need(env_dir, "dir")
                if os.path.relpath(env_dir, ROOT) == "server":
                    for var in args[args.index("--dir") + 2:]:
                        env = "COURIER_" + var.upper()
                        if var != "api_key" and env not in env_keys:
                            problems.append(f"{name}: {env} is not in server/.env.example")
            elif os.path.basename(script) == "run.sh" and len(args) > 1:
                cls = args[1]
                if os.path.basename(cwd) == "kotlin":
                    need(os.path.join(cwd, re.sub(r"Kt$", "", cls) + ".kt"))
                else:
                    need(os.path.join(cwd, cls + ".java"))
        elif prog in ("node", "ruby", "php", "python", "python3"):
            files = [a for a in args if not a.startswith("-")]
            if files and prog in ("python", "python3") and args[:1] == ["-m"]:
                continue
            if files:
                need(resolve(files[0], cwd))
        elif prog == "bundle" and args[:2] == ["exec", "ruby"]:
            need(resolve(args[2], cwd))
            need(os.path.join(cwd, "Gemfile"))
        elif prog == "go" and args[:1] == ["run"]:
            need(resolve(args[1], cwd))
        elif prog == "pip" and "-r" in args:
            need(resolve(args[args.index("-r") + 1], cwd))
        elif prog == "composer":
            need(os.path.join(cwd, "composer.json"))
        elif prog == "npm":
            if need(os.path.join(cwd, "package.json")) and args[:1] == ["run"]:
                scripts = json.load(open(os.path.join(cwd, "package.json"))).get("scripts", {})
                if args[1] not in scripts:
                    problems.append(f"{name}: npm script '{args[1]}' not in {os.path.relpath(cwd, ROOT)}/package.json")
        elif prog == "dotnet":
            if not any(f.endswith(".csproj") for f in os.listdir(cwd)):
                problems.append(f"{name}: no .csproj in {os.path.relpath(cwd, ROOT)}")
    return problems


def main():
    data = load_jsonc(LAUNCH)
    env_keys = env_example_keys()
    configs = data.get("configurations", [])
    problems = []
    for cfg in configs:
        problems += check_config(cfg, env_keys)
    names = [c.get("name") for c in configs]
    for dup in sorted({n for n in names if names.count(n) > 1}):
        problems.append(f"duplicate configuration name: {dup}")
    if problems:
        print(f"{len(problems)} problem(s) in .vscode/launch.json:")
        for p in problems:
            print(f"  - {p}")
        return 1
    print(f"OK: {len(configs)} launch configurations, every referenced path exists.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
