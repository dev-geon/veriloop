#!/usr/bin/env python3
"""Check Veriloop documents without a model, for the skills and for CI.

    check.py spec IA.md [--json]     the acceptance table is well formed and every
                                     테스트 criterion has a test named for it
    check.py guard [IA.md ...]       acceptance tests changed only together with
                                     their IA.md (all tracked IA.md by default)
    check.py docs IA.md              BUILD.md exists; a 높음 risk grade has a
                                     REVIEW.md with no unresolved Failed finding

Exit code 0: passed. 1: a check failed. 2: the check could not run (bad usage, not a
git repository, shallow clone). Standard library only; needs `git` on PATH.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

HEADER = ["ID", "결과", "종류", "검증"]
KINDS = {"테스트": "test", "명령": "command", "수동": "manual", "배포 후": "post_deploy"}
GRADES = ("높음", "보통", "낮음")
RETIRED = "(폐기)"
CRITERIA_SECTION = "수용 기준"
RISK_SECTION = "위험 등급"

FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
HEADING = re.compile(r"^##(?!#)\s*(.+?)\s*$")
SEPARATOR = re.compile(r":?-+:?")
CODE_SPAN = re.compile(r"(`+)\s?(.+?)\s?\1")
CRITERION_ID = re.compile(r"AC-([0-9]+)")
GRADE_LINE = re.compile(r"\*\*등급\*\*:\s*(\S+)")
VERDICT_LINE = re.compile(r"\*\*판정\*\*:\s*(Pass with warnings|Pass|Fail)")
UNRESOLVED_LINE = re.compile(r"\*\*미해결 Failed\*\*:\s*([0-9]+)")


class Unusable(Exception):
    """The check could not run at all (exit code 2)."""


class LegacySpec(Exception):
    """The document has no acceptance table in the current format."""


def read_text(path):
    return Path(path).read_bytes().decode("utf-8-sig")


def plain_lines(text):
    """Yield (line, fenced) so callers can ignore fenced code blocks."""
    fence = None
    for line in text.splitlines():
        match = FENCE.match(line)
        if fence is None:
            if match:
                fence = match.group(1)
                yield line, True
            else:
                yield line, False
            continue
        closes = (
            match is not None
            and match.group(1)[0] == fence[0]
            and len(match.group(1)) >= len(fence)
            and line.strip() == match.group(1)
        )
        if closes:
            fence = None
        yield line, True


def sections(text):
    """Return [(title, [unfenced body lines])] for every `## ` section."""
    found, body = [], None
    for line, fenced in plain_lines(text):
        heading = None if fenced else HEADING.match(line)
        if heading:
            body = []
            found.append((heading.group(1), body))
        elif body is not None and not fenced:
            body.append(line)
    return found


def section(text, title):
    bodies = [body for name, body in sections(text) if name == title]
    return bodies


def split_row(line):
    row = line.strip()
    if row.startswith("|"):
        row = row[1:]
    if row.endswith("|") and not row.endswith("\\|"):
        row = row[:-1]
    return [cell.replace("\\|", "|").strip() for cell in re.split(r"(?<!\\)\|", row)]


def tables(lines):
    """Group consecutive `|` lines into tables of split rows."""
    found, current = [], []
    for line in lines:
        if line.strip().startswith("|"):
            current.append(split_row(line))
        elif current:
            found.append(current)
            current = []
    if current:
        found.append(current)
    return found


def code_span(cell):
    match = CODE_SPAN.fullmatch(cell)
    if not match or match.group(1) in match.group(2):
        return None
    return match.group(2).strip()


def test_path_problem(path):
    if "\\" in path:
        return "use forward slashes"
    if path.startswith("/") or re.match(r"^[A-Za-z]:", path):
        return "must be relative to the repository root"
    if ".." in path.split("/"):
        return "must not contain '..'"
    return None


def parse_spec(text):
    """Return (spec, problems). Raises LegacySpec when there is no current-format table."""
    problems = []
    bodies = section(text, CRITERIA_SECTION)
    candidates = [table for body in bodies for table in tables(body) if table[0] == HEADER]
    if not candidates:
        raise LegacySpec()
    if len(bodies) > 1:
        problems.append(f"more than one '## {CRITERIA_SECTION}' section")
    if len(candidates) > 1:
        problems.append("more than one acceptance table; keep exactly one")

    criteria, seen = [], set()
    for row in candidates[0][1:]:
        if all(SEPARATOR.fullmatch(cell) for cell in row):
            continue
        label = row[0] if row and row[0] else "(row without ID)"
        if len(row) != len(HEADER):
            problems.append(f"{label}: expected {len(HEADER)} cells, found {len(row)} (write \\| for a pipe inside a cell)")
            continue
        identifier, result, kind, check = row
        if not CRITERION_ID.fullmatch(identifier):
            problems.append(f"{label}: ID must look like AC-<n>")
            continue
        if identifier in seen:
            problems.append(f"{identifier}: ID is used more than once")
            continue
        seen.add(identifier)
        if result.startswith(RETIRED):
            criteria.append({"id": identifier, "result": result, "kind": None, "check": None, "retired": True})
            continue
        if not result:
            problems.append(f"{identifier}: 결과 is empty")
        if kind not in KINDS:
            problems.append(f"{identifier}: 종류 must be one of {', '.join(KINDS)}")
            continue
        value = check
        if KINDS[kind] in ("test", "command"):
            value = code_span(check)
            if value is None:
                what = "one test file path" if KINDS[kind] == "test" else "one command"
                problems.append(f"{identifier}: 검증 must be exactly {what} in backticks")
                continue
            if KINDS[kind] == "test":
                reason = test_path_problem(value)
                if reason:
                    problems.append(f"{identifier}: test path {reason}")
                    continue
        elif not check:
            problems.append(f"{identifier}: 검증 is empty")
            continue
        criteria.append({"id": identifier, "result": result, "kind": KINDS[kind], "check": value, "retired": False})

    risk = None
    risk_bodies = section(text, RISK_SECTION)
    if not risk_bodies:
        problems.append(f"missing '## {RISK_SECTION}' section")
    else:
        first = next((line.strip() for line in risk_bodies[0] if line.strip()), "")
        match = GRADE_LINE.fullmatch(first)
        if match and match.group(1) in GRADES:
            risk = match.group(1)
        else:
            problems.append(f"'## {RISK_SECTION}' must start with the line **등급**: {' | '.join(GRADES)}")

    test_files = sorted({item["check"] for item in criteria if item["kind"] == "test"})
    return {"risk": risk, "criteria": criteria, "test_files": test_files}, problems


def git(root, *args):
    return subprocess.run(
        ["git", "-C", str(root), "-c", "core.quotepath=off", *args],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )


def repo_root(start):
    start = Path(start).resolve()
    directory = start if start.is_dir() else start.parent
    done = git(directory, "rev-parse", "--show-toplevel")
    if done.returncode != 0:
        raise Unusable(f"not inside a git repository: {directory}")
    return Path(done.stdout.strip()).resolve()


def relative(path, root):
    try:
        return Path(path).resolve().relative_to(root).as_posix()
    except ValueError:
        raise Unusable(f"{path} is outside the repository {root}")


def marker(identifier):
    number = CRITERION_ID.fullmatch(identifier).group(1)
    return re.compile(rf"(?<![A-Za-z0-9])AC[-_]?{number}(?![0-9])", re.IGNORECASE)


def load_spec(path):
    path = Path(path)
    if not path.is_file():
        raise Unusable(f"no such file: {path}")
    return parse_spec(read_text(path))


NO_TABLE = "no acceptance table with the header | " + " | ".join(HEADER) + " |"


def cmd_spec(args):
    root = repo_root(args.spec)
    name = relative(args.spec, root)
    try:
        spec, problems = load_spec(args.spec)
    except LegacySpec:
        print(f"FAIL {name}: {NO_TABLE}", file=sys.stderr)
        return 1
    for item in spec["criteria"]:
        if item["kind"] != "test":
            continue
        target = root / item["check"]
        if not target.is_file():
            problems.append(f"{item['id']}: test file not found: {item['check']}")
        elif not marker(item["id"]).search(target.read_bytes().decode("utf-8", errors="replace")):
            compact = item["id"].replace("-", "")
            problems.append(f"{item['id']}: no test named for it in {item['check']} (expected {compact}, AC_{compact[2:]} or {item['id']} in a test name)")
    if problems:
        for problem in problems:
            print(f"FAIL {name}: {problem}", file=sys.stderr)
        return 1
    counts = {kind: sum(1 for item in spec["criteria"] if item["kind"] == kind) for kind in KINDS.values()}
    retired = sum(1 for item in spec["criteria"] if item["retired"])
    summary = (
        f"OK   {name}: {counts['test']} test, {counts['command']} command, "
        f"{counts['manual']} manual, {counts['post_deploy']} post-deploy, {retired} retired; risk {spec['risk']}"
    )
    if args.json:
        print(json.dumps({"spec": name, **spec}, ensure_ascii=False, indent=2))
        print(summary, file=sys.stderr)
    else:
        print(summary)
    return 0


def lists_test_file(root, commit, spec_name, test_file):
    shown = git(root, "show", f"{commit}:{spec_name}")
    if shown.returncode != 0:
        return False
    try:
        spec, _ = parse_spec(shown.stdout)
    except LegacySpec:
        return False
    return test_file in spec["test_files"]


def guard_one(root, name, allow_uncommitted):
    """Return (status, problems) with status in ok / skipped / uncommitted."""
    try:
        spec, problems = load_spec(root / name)
    except LegacySpec:
        return "skipped", []
    if problems:
        return "ok", ["acceptance table is malformed; run `check.py spec` on it"]
    logged = git(root, "log", "--format=%H", "--reverse", "--", name)
    spec_commits = logged.stdout.split()
    if not spec_commits:
        if allow_uncommitted:
            return "uncommitted", []
        return "ok", ["the spec is not committed; commit IA.md together with its acceptance tests"]
    if git(root, "status", "--porcelain", "--", name).stdout.strip():
        return "ok", ["IA.md has uncommitted changes; commit it together with its acceptance tests"]

    known = set(spec_commits)
    for test_file in spec["test_files"]:
        if git(root, "status", "--porcelain", "--", test_file).stdout.strip():
            problems.append(f"{test_file} has uncommitted changes")
            continue
        base = next((commit for commit in spec_commits if lists_test_file(root, commit, name, test_file)), None)
        if base is None or git(root, "cat-file", "-e", f"{base}:{test_file}").returncode != 0:
            problems.append(f"{test_file} was not committed together with the IA.md that lists it")
            continue
        touched = git(root, "log", "--format=%H", f"{base}..HEAD", "--", test_file).stdout.split()
        for commit in touched:
            if commit not in known:
                problems.append(f"{test_file} changed in {commit[:10]} without a change to its IA.md")
    return "ok", problems


def cmd_guard(args):
    root = repo_root(args.root or ".")
    if git(root, "rev-parse", "--is-shallow-repository").stdout.strip() == "true":
        raise Unusable("shallow clone: the guard needs full history (actions/checkout with fetch-depth: 0)")
    if args.specs:
        names = [relative(path, root) for path in args.specs]
    else:
        listed = git(root, "ls-files", "-z", "--", "IA.md", "*/IA.md").stdout.split("\0")
        names = sorted(name for name in listed if name)
    checked = skipped = uncommitted = failed = 0
    for name in names:
        status, problems = guard_one(root, name, args.allow_uncommitted)
        if status == "skipped":
            skipped += 1
            continue
        if status == "uncommitted":
            uncommitted += 1
            print(f"WARN {name}: not committed, so its acceptance tests are not protected", file=sys.stderr)
            continue
        checked += 1
        if problems:
            failed += 1
            for problem in problems:
                print(f"FAIL {name}: {problem}", file=sys.stderr)
    print(
        f"{'FAIL' if failed else 'OK  '} guard: {checked} checked, {failed} failed, "
        f"{skipped} skipped (no acceptance table), {uncommitted} uncommitted"
    )
    return 1 if failed else 0


def find_line(text, pattern):
    return [match for line, fenced in plain_lines(text) if not fenced for match in [pattern.fullmatch(line.strip())] if match]


def cmd_docs(args):
    root = repo_root(args.spec)
    name = relative(args.spec, root)
    try:
        spec, _ = load_spec(args.spec)
    except LegacySpec:
        print(f"FAIL {name}: {NO_TABLE}", file=sys.stderr)
        return 1
    problems = []
    folder = Path(args.spec).resolve().parent
    if spec["risk"] is None:
        problems.append(f"'## {RISK_SECTION}' must start with the line **등급**: {' | '.join(GRADES)}")
    if not (folder / "BUILD.md").is_file():
        problems.append("BUILD.md is missing next to IA.md")
    review = folder / "REVIEW.md"
    if review.is_file():
        text = read_text(review)
        verdicts = find_line(text, VERDICT_LINE)
        unresolved = find_line(text, UNRESOLVED_LINE)
        if len(verdicts) != 1:
            problems.append("REVIEW.md must have exactly one **판정**: Pass | Pass with warnings | Fail line")
        elif verdicts[0].group(1) == "Fail" and not unresolved:
            problems.append("REVIEW.md verdict is Fail and no **미해결 Failed**: line records the outcome")
        if any(int(match.group(1)) > 0 for match in unresolved):
            problems.append("REVIEW.md records unresolved Failed findings")
    elif spec["risk"] == "높음":
        problems.append("risk grade is 높음 but REVIEW.md is missing next to IA.md")
    if problems:
        for problem in problems:
            print(f"FAIL {name}: {problem}", file=sys.stderr)
        return 1
    print(f"OK   {name}: BUILD.md present, risk {spec['risk']}, review {'present' if review.is_file() else 'not required'}")
    return 0


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)

    spec = commands.add_parser("spec", help="check the acceptance table of one IA.md")
    spec.add_argument("spec", metavar="IA.md")
    spec.add_argument("--json", action="store_true", help="print the parsed criteria as JSON")
    spec.set_defaults(run=cmd_spec)

    guard = commands.add_parser("guard", help="check that acceptance tests changed only with their IA.md")
    guard.add_argument("specs", nargs="*", metavar="IA.md", help="default: every tracked IA.md")
    guard.add_argument("--root", help="repository to check (default: the current directory's)")
    guard.add_argument("--allow-uncommitted", action="store_true", help="skip specs that were never committed")
    guard.set_defaults(run=cmd_guard)

    docs = commands.add_parser("docs", help="check BUILD.md and REVIEW.md next to one IA.md")
    docs.add_argument("spec", metavar="IA.md")
    docs.set_defaults(run=cmd_docs)

    args = parser.parse_args(argv)
    try:
        return args.run(args)
    except Unusable as error:
        print(f"ERROR {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
