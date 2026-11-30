"""Tests for scripts/check.py. Run from the repository root:

    python -m unittest discover -s tests

Each case builds a throwaway git repository, so `git` must be on PATH.
"""
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CHECK = Path(__file__).resolve().parents[1] / "scripts" / "check.py"

SPEC = """# 연료 합계

## 목적
차량별 연료 합계를 낸다.

## 수용 기준

| ID | 결과 | 종류 | 검증 |
|---|---|---|---|
| AC-1 | 로트가 1개면 항목 1개를 돌려준다 | 테스트 | `tests/test_fuel.py` |
| AC-2 | 기존 합계가 그대로다 | 테스트 | `tests/test_fuel.py` |
| AC-3 | 경고 없이 빌드된다 | 명령 | `python -m compileall -q src` |
| AC-4 | (폐기) AC-1 이 대신 검증한다 | — | — |
| AC-5 | 운영 응답이 손계산과 일치한다 | 배포 후 | 배포 뒤 응답을 대조해 BUILD.md 에 기록 |

## 위험 등급
**등급**: 보통
테스트가 모든 결과에 닿는다.
"""

TESTS = """def test_ac1_single_lot_returns_one_item():
    assert True


def test_ac2_existing_total_unchanged():
    assert True
"""


def force_remove(function, path, _info):
    os.chmod(path, stat.S_IWRITE)
    function(path)


class Repo:
    def __init__(self):
        self.root = Path(tempfile.mkdtemp(prefix="veriloop-check-"))
        self.git("init", "-q")
        self.git("config", "user.name", "tester")
        self.git("config", "user.email", "tester@example.invalid")
        self.git("config", "core.autocrlf", "false")
        self.git("config", "commit.gpgsign", "false")

    def close(self):
        shutil.rmtree(self.root, onerror=force_remove)

    def git(self, *args):
        done = subprocess.run(["git", "-C", str(self.root), *args], capture_output=True, text=True, encoding="utf-8")
        if done.returncode != 0:
            raise AssertionError(f"git {' '.join(args)} failed: {done.stderr}")
        return done.stdout

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))

    def commit(self, message, *names):
        self.git("add", "--", *names)
        self.git("commit", "-q", "-m", message)

    def check(self, *args):
        done = subprocess.run(
            [sys.executable, str(CHECK), *args],
            cwd=self.root, capture_output=True, text=True, encoding="utf-8",
        )
        return done.returncode, done.stdout, done.stderr

    def confirmed(self, spec=SPEC, tests=TESTS):
        """Commit IA.md and its acceptance tests together, as the spec skill does."""
        self.write("docs/fuel/IA.md", spec)
        self.write("tests/test_fuel.py", tests)
        self.commit("spec", "docs/fuel/IA.md", "tests/test_fuel.py")


class Case(unittest.TestCase):
    def setUp(self):
        self.repo = Repo()
        self.addCleanup(self.repo.close)

    def assert_fails(self, result, fragment):
        code, out, err = result
        self.assertEqual(code, 1, out + err)
        self.assertIn(fragment, err)


class SpecCommand(Case):
    def test_valid_spec_passes_and_emits_json(self):
        self.repo.confirmed()
        code, out, err = self.repo.check("spec", "docs/fuel/IA.md", "--json")
        self.assertEqual(code, 0, err)
        data = json.loads(out)
        self.assertEqual(data["spec"], "docs/fuel/IA.md")
        self.assertEqual(data["risk"], "보통")
        self.assertEqual(data["test_files"], ["tests/test_fuel.py"])
        kinds = {item["id"]: item["kind"] for item in data["criteria"]}
        self.assertEqual(kinds, {"AC-1": "test", "AC-2": "test", "AC-3": "command", "AC-4": None, "AC-5": "post_deploy"})
        command = next(item for item in data["criteria"] if item["id"] == "AC-3")
        self.assertEqual(command["check"], "python -m compileall -q src")

    def test_spec_without_the_table_fails(self):
        self.repo.confirmed(spec=SPEC.replace("| ID | 결과 | 종류 | 검증 |", "| # | 기준 | 체크 |"))
        self.assert_fails(self.repo.check("spec", "docs/fuel/IA.md"), "no acceptance table")

    def test_unknown_kind_fails(self):
        self.repo.confirmed(spec=SPEC.replace("| 명령 |", "| 스크립트 |"))
        self.assert_fails(self.repo.check("spec", "docs/fuel/IA.md"), "AC-3: 종류 must be one of")

    def test_duplicate_id_fails(self):
        self.repo.confirmed(spec=SPEC.replace("| AC-2 |", "| AC-1 |"))
        self.assert_fails(self.repo.check("spec", "docs/fuel/IA.md"), "AC-1: ID is used more than once")

    def test_missing_test_file_fails(self):
        self.repo.confirmed(spec=SPEC.replace("| AC-2 | 기존 합계가 그대로다 | 테스트 | `tests/test_fuel.py` |",
                                              "| AC-2 | 기존 합계가 그대로다 | 테스트 | `tests/test_none.py` |"))
        self.assert_fails(self.repo.check("spec", "docs/fuel/IA.md"), "AC-2: test file not found")

    def test_criterion_without_a_named_test_fails(self):
        self.repo.confirmed(tests=TESTS.replace("test_ac2_", "test_"))
        self.assert_fails(self.repo.check("spec", "docs/fuel/IA.md"), "AC-2: no test named for it")

    def test_number_must_match_exactly(self):
        # A test named for AC-12 does not cover AC-1.
        self.repo.confirmed(tests=TESTS.replace("test_ac1_", "test_ac12_"))
        self.assert_fails(self.repo.check("spec", "docs/fuel/IA.md"), "AC-1: no test named for it")

    def test_other_naming_styles_are_accepted(self):
        for name in ("AC1_SingleLot", "AC_1_SingleLot", "it('AC-1 single lot')", "Ac1SingleLot"):
            with self.subTest(name=name):
                repo = Repo()
                self.addCleanup(repo.close)
                repo.confirmed(tests=TESTS.replace("test_ac1_single_lot_returns_one_item", name))
                code, _, err = repo.check("spec", "docs/fuel/IA.md")
                self.assertEqual(code, 0, err)

    def test_test_cell_must_be_one_path_in_backticks(self):
        self.repo.confirmed(spec=SPEC.replace("| AC-2 | 기존 합계가 그대로다 | 테스트 | `tests/test_fuel.py` |",
                                              "| AC-2 | 기존 합계가 그대로다 | 테스트 | tests/test_fuel.py 참고 |"))
        self.assert_fails(self.repo.check("spec", "docs/fuel/IA.md"), "AC-2: 검증 must be exactly one test file path")

    def test_escaped_pipe_stays_inside_the_command(self):
        spec = SPEC.replace("`python -m compileall -q src`", "`git ls-files \\| wc -l`")
        self.repo.confirmed(spec=spec)
        code, out, err = self.repo.check("spec", "docs/fuel/IA.md", "--json")
        self.assertEqual(code, 0, err)
        command = next(item for item in json.loads(out)["criteria"] if item["id"] == "AC-3")
        self.assertEqual(command["check"], "git ls-files | wc -l")

    def test_missing_grade_line_fails(self):
        self.repo.confirmed(spec=SPEC.replace("**등급**: 보통", "보통"))
        self.assert_fails(self.repo.check("spec", "docs/fuel/IA.md"), "must start with the line **등급**")

    def test_heading_inside_a_code_block_is_ignored(self):
        spec = SPEC.replace("## 목적\n", "## 목적\n```\n## 수용 기준\n| ID | 결과 | 종류 | 검증 |\n```\n")
        self.repo.confirmed(spec=spec)
        code, _, err = self.repo.check("spec", "docs/fuel/IA.md")
        self.assertEqual(code, 0, err)


class GuardCommand(Case):
    def test_implementation_commits_leave_the_guard_green(self):
        self.repo.confirmed()
        self.repo.write("src/fuel.py", "TOTAL = 1\n")
        self.repo.write("tests/test_fuel_extra.py", "def test_extra():\n    assert True\n")
        self.repo.commit("implement", "src/fuel.py", "tests/test_fuel_extra.py")
        code, out, err = self.repo.check("guard")
        self.assertEqual(code, 0, err)
        self.assertIn("1 checked, 0 failed", out)

    def test_uncommitted_edit_of_an_acceptance_test_fails(self):
        self.repo.confirmed()
        self.repo.write("tests/test_fuel.py", TESTS.replace("assert True", "assert 1"))
        self.assert_fails(self.repo.check("guard"), "tests/test_fuel.py has uncommitted changes")

    def test_committed_edit_without_the_spec_fails(self):
        self.repo.confirmed()
        self.repo.write("tests/test_fuel.py", TESTS.replace("assert True", "assert 1"))
        self.repo.commit("weaken", "tests/test_fuel.py")
        self.assert_fails(self.repo.check("guard"), "without a change to its IA.md")

    def test_touching_the_spec_afterwards_does_not_bless_the_edit(self):
        self.repo.confirmed()
        self.repo.write("tests/test_fuel.py", TESTS.replace("assert True", "assert 1"))
        self.repo.commit("weaken", "tests/test_fuel.py")
        self.repo.write("docs/fuel/IA.md", SPEC + "\n")
        self.repo.commit("touch spec", "docs/fuel/IA.md")
        self.assert_fails(self.repo.check("guard"), "without a change to its IA.md")

    def test_spec_revision_commit_passes(self):
        self.repo.confirmed()
        self.repo.write("docs/fuel/IA.md", SPEC.replace("항목 1개", "항목 한 개"))
        self.repo.write("tests/test_fuel.py", TESTS + "\n\ndef test_ac1_empty_lot():\n    assert True\n")
        self.repo.commit("revise spec", "docs/fuel/IA.md", "tests/test_fuel.py")
        code, _, err = self.repo.check("guard")
        self.assertEqual(code, 0, err)

    def test_deleted_acceptance_test_fails(self):
        self.repo.confirmed()
        self.repo.git("rm", "-q", "tests/test_fuel.py")
        self.repo.git("commit", "-q", "-m", "delete test")
        self.assert_fails(self.repo.check("guard"), "without a change to its IA.md")

    def test_tests_committed_after_the_spec_fail(self):
        self.repo.write("docs/fuel/IA.md", SPEC)
        self.repo.commit("spec only", "docs/fuel/IA.md")
        self.repo.write("tests/test_fuel.py", TESTS)
        self.repo.commit("tests later", "tests/test_fuel.py")
        self.assert_fails(self.repo.check("guard"), "was not committed together with the IA.md")

    def test_history_before_the_spec_is_not_held_against_the_file(self):
        self.repo.write("tests/test_fuel.py", "def test_old():\n    assert True\n")
        self.repo.commit("old test", "tests/test_fuel.py")
        self.repo.write("tests/test_fuel.py", "def test_old():\n    assert 1\n")
        self.repo.commit("old edit", "tests/test_fuel.py")
        self.repo.confirmed()
        code, _, err = self.repo.check("guard")
        self.assertEqual(code, 0, err)

    def test_legacy_spec_is_skipped(self):
        self.repo.confirmed()
        self.repo.write("docs/old/IA.md", "# 옛 명세\n\n## 수용 기준\n\n| # | 기준 | 체크 |\n|---|---|---|\n| 1 | 된다 | `x` |\n")
        self.repo.commit("legacy", "docs/old/IA.md")
        code, out, err = self.repo.check("guard")
        self.assertEqual(code, 0, err)
        self.assertIn("1 checked, 0 failed, 1 skipped", out)

    def test_uncommitted_spec_fails_unless_allowed(self):
        self.repo.write("README.md", "x\n")
        self.repo.commit("init", "README.md")
        self.repo.write("docs/fuel/IA.md", SPEC)
        self.repo.write("tests/test_fuel.py", TESTS)
        self.assert_fails(self.repo.check("guard", "docs/fuel/IA.md"), "the spec is not committed")
        code, out, err = self.repo.check("guard", "docs/fuel/IA.md", "--allow-uncommitted")
        self.assertEqual(code, 0, err)
        self.assertIn("1 uncommitted", out)

    def test_shallow_clone_cannot_be_checked(self):
        self.repo.confirmed()
        self.repo.write("src/fuel.py", "TOTAL = 1\n")
        self.repo.commit("implement", "src/fuel.py")
        clone = Path(tempfile.mkdtemp(prefix="veriloop-shallow-"))
        self.addCleanup(lambda: shutil.rmtree(clone, onerror=force_remove))
        subprocess.run(["git", "clone", "-q", "--depth", "1", self.repo.root.as_uri(), str(clone / "c")],
                       check=True, capture_output=True)
        done = subprocess.run([sys.executable, str(CHECK), "guard"], cwd=clone / "c",
                              capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(done.returncode, 2, done.stdout + done.stderr)
        self.assertIn("shallow clone", done.stderr)


class DocsCommand(Case):
    def with_docs(self, risk="보통", build=True, review=None):
        self.repo.confirmed(spec=SPEC.replace("**등급**: 보통", f"**등급**: {risk}"))
        if build:
            self.repo.write("docs/fuel/BUILD.md", "# 구현: 연료 합계\n")
        if review is not None:
            self.repo.write("docs/fuel/REVIEW.md", review)
        return self.repo.check("docs", "docs/fuel/IA.md")

    def test_build_without_review_passes_for_ordinary_risk(self):
        code, _, err = self.with_docs()
        self.assertEqual(code, 0, err)

    def test_missing_build_fails(self):
        self.assert_fails(self.with_docs(build=False), "BUILD.md is missing")

    def test_high_risk_needs_a_review(self):
        self.assert_fails(self.with_docs(risk="높음"), "REVIEW.md is missing")

    def test_high_risk_with_a_passing_review_passes(self):
        code, _, err = self.with_docs(risk="높음", review="## 리뷰: 합계\n\n**판정**: Pass with warnings\n")
        self.assertEqual(code, 0, err)

    def test_fail_verdict_needs_a_recorded_outcome(self):
        self.assert_fails(self.with_docs(risk="높음", review="## 리뷰: 합계\n\n**판정**: Fail\n"),
                          "verdict is Fail and no **미해결 Failed**")

    def test_fail_verdict_with_everything_resolved_passes(self):
        review = "## 리뷰: 합계\n\n**판정**: Fail\n\n### 반영 결과\n**미해결 Failed**: 0\n"
        code, _, err = self.with_docs(risk="높음", review=review)
        self.assertEqual(code, 0, err)

    def test_unresolved_findings_fail(self):
        review = "## 리뷰: 합계\n\n**판정**: Fail\n\n### 반영 결과\n**미해결 Failed**: 2\n"
        self.assert_fails(self.with_docs(risk="높음", review=review), "unresolved Failed findings")

    def test_review_without_a_verdict_fails(self):
        self.assert_fails(self.with_docs(review="## 리뷰: 합계\n"), "exactly one **판정**")


if __name__ == "__main__":
    unittest.main()
