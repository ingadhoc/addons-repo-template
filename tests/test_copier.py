import shutil
import subprocess
from unittest import TestCase
from pathlib import Path
from tempfile import TemporaryDirectory

import yaml
from copier.main import run_copy, run_update


class TemporaryDirectoryCase(TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        cls.directory = TemporaryDirectory()
        cls.path = Path(cls.directory.name)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.directory.cleanup()
        return super().tearDownClass()


class RenderedTemplateCase(TemporaryDirectoryCase):
    odoo_version = 18.0
    is_private = False
    extra_answers = {}

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.answers = dict(
            is_private=cls.is_private,
            odoo_version=cls.odoo_version,
            slug="my-project",
            name="My Project",
            description="An awesome project",
            pre_commit_ignore=[],
            **cls.extra_answers,
        )
        cls.template_path = Path(__file__).parent.parent
        # Initialize the template
        run_copy(
            src_path=str(cls.template_path),
            dst_path=str(cls.path),
            data=cls.answers,
            vcs_ref="HEAD",
            defaults=True,
            unsafe=True,
            overwrite=True,
            quiet=True,
        )


class TestCopier(RenderedTemplateCase):
    def test_pre_commit_on_by_default_from_18(self):
        answers = yaml.safe_load((self.path / ".copier-answers.yml").read_text())
        self.assertEqual(answers["repo_type"], "odoo")
        self.assertTrue(answers["pre_commit"])

    def test_workflows_are_valid_yaml(self):
        for workflow in (self.path / ".github" / "workflows").glob("*.yml"):
            with self.subTest(workflow=workflow.name):
                self.assertIsInstance(yaml.safe_load(workflow.read_text()), dict)

    def test_copied_files(self):
        self.assertTrue((self.path / "README.md").is_file())
        self.assertTrue((self.path / ".github" / "workflows" / "pre-commit.yml").is_file())
        self.assertTrue((self.path / ".pre-commit-config.yaml").is_file())
        self.assertTrue((self.path / "pyproject.toml").is_file())

    def test_cleaner_runs_in_org(self):
        cleaner = yaml.safe_load((self.path / ".github" / "workflows" / "cleaner.yml").read_text())
        self.assertEqual(cleaner["jobs"]["delete-branches"]["if"], "github.repository_owner == 'ingadhoc'")

    def test_public_pre_commit_workflows(self):
        workflows = self.path / ".github" / "workflows"
        self.assertNotIn("statuses: write", (workflows / "pre-commit.yml").read_text())
        self.assertTrue((workflows / "pre-commit-status.yml").is_file())
        self.assertFalse((workflows / "push_to_another_repo.yml").exists())


class TestCopierPrivate(RenderedTemplateCase):
    is_private = True

    test_workflows_are_valid_yaml = TestCopier.test_workflows_are_valid_yaml

    def test_private_pre_commit_workflows(self):
        workflows = self.path / ".github" / "workflows"
        self.assertIn("statuses: write", (workflows / "pre-commit.yml").read_text())
        self.assertFalse((workflows / "pre-commit-status.yml").exists())
        self.assertTrue((workflows / "push_to_another_repo.yml").is_file())

    def test_mirror_runs_on_work_branches_only(self):
        mirror = yaml.safe_load((self.path / ".github" / "workflows" / "push_to_another_repo.yml").read_text())
        self.assertEqual(mirror[True], {"push": {"branches": "*.0-*"}})

    def assert_mirror_pushes_to(self, org):
        mirror = yaml.safe_load((self.path / ".github" / "workflows" / "push_to_another_repo.yml").read_text())
        self.assertEqual(mirror["env"]["TARGET_ORG"], org)
        steps = {step.get("id", step["name"]): step for step in mirror["jobs"]["build"]["steps"]}
        self.assertEqual(steps["app-token"]["with"]["owner"], "${{ env.TARGET_ORG }}")
        self.assertIn("@github.com/${TARGET_ORG}/", steps["Push to ${{ env.TARGET_ORG }}"]["run"])
        self.assertIn("https://github.com/'${TARGET_ORG}/", steps["PR link"]["run"])

    def test_mirror_pushes_to_ingadhoc_by_default(self):
        self.assert_mirror_pushes_to("ingadhoc")


class TestCopierPlugberry(RenderedTemplateCase):
    is_private = True
    extra_answers = dict(org="plugberry")

    assert_mirror_pushes_to = TestCopierPrivate.assert_mirror_pushes_to

    def test_mirror_pushes_to_org(self):
        self.assert_mirror_pushes_to("plugberry")

    def test_cleaner_runs_in_org(self):
        cleaner = yaml.safe_load((self.path / ".github" / "workflows" / "cleaner.yml").read_text())
        self.assertEqual(cleaner["jobs"]["delete-branches"]["if"], "github.repository_owner == 'plugberry'")

    def test_readme_badges_use_org(self):
        badges = (self.path / "README.md").read_text().split("\n# ")[0]
        self.assertEqual(badges.count("/plugberry/my-project"), 4)
        self.assertNotIn("ingadhoc", badges)


class TestCopier16(RenderedTemplateCase):
    odoo_version = 16.0

    def test_no_pre_commit(self):
        answers = yaml.safe_load((self.path / ".copier-answers.yml").read_text())
        self.assertNotIn("pre_commit", answers)
        workflows = self.path / ".github" / "workflows"
        self.assertFalse((self.path / ".pre-commit-config.yaml").exists())
        self.assertFalse((self.path / "pyproject.toml").exists())
        self.assertFalse((workflows / "pre-commit.yml").exists())
        self.assertFalse((workflows / "pre-commit-status.yml").exists())

    def test_odoo_files(self):
        self.assertTrue((self.path / "README.md").is_file())
        self.assertTrue((self.path / ".github" / "workflows" / "cleaner.yml").is_file())


class TestCopierMain(RenderedTemplateCase):
    is_private = True
    extra_answers = dict(repo_type="main", gitignore_extra=["node_modules/", "!keep.sql"])

    test_workflows_are_valid_yaml = TestCopier.test_workflows_are_valid_yaml

    def test_only_shared_files(self):
        files = {str(p.relative_to(self.path)) for p in self.path.rglob("*") if p.is_file()}
        self.assertEqual(files, {
            ".copier-answers.yml",
            ".gitignore",
            ".github/workflows/cleaner.yml",
            ".github/workflows/push_to_another_repo.yml",
        })

    def test_mirror_runs_on_every_branch_but_main(self):
        mirror = yaml.safe_load((self.path / ".github" / "workflows" / "push_to_another_repo.yml").read_text())
        self.assertEqual(mirror[True]["push"]["branches-ignore"], "main")
        self.assertEqual(list(mirror[True]), ["push"])

    def test_gitignore(self):
        lines = (self.path / ".gitignore").read_text().splitlines()
        self.assertIn("node_modules/", lines)
        self.assertIn("!keep.sql", lines)
        self.assertIn(".env", lines)
        self.assertIn(".venv/", lines)
        self.assertIn("__pycache__/", lines)
        self.assertNotIn("lib/", lines)
        self.assertNotIn("*.sql", lines)


class TestCopierValidation(TemporaryDirectoryCase):
    def test_gitignore_extra_must_be_a_list(self):
        with self.assertRaises(ValueError):
            run_copy(
                src_path=str(Path(__file__).parent.parent),
                dst_path=str(self.path),
                data=dict(
                    odoo_version=18.0,
                    slug="p",
                    name="P",
                    description="D",
                    gitignore_extra="node_modules/",
                ),
                vcs_ref="HEAD",
                defaults=True,
                unsafe=True,
                quiet=True,
            )


class TestCopierUpdate(TemporaryDirectoryCase):
    def git(self, cwd, *args):
        subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
            cwd=cwd,
            check=True,
            capture_output=True,
        )

    def test_update_keeps_own_files_and_drops_pre_commit(self):
        # Update needs a clean template repo, so commit a copy of the working tree
        template = self.path / "template"
        shutil.copytree(
            Path(__file__).parent.parent,
            template,
            ignore=shutil.ignore_patterns(".git", "__pycache__"),
        )
        self.git(template, "init", "-q")
        self.git(template, "add", "-A")
        self.git(template, "commit", "-qm", "template")
        project = self.path / "project"
        run_copy(
            src_path=str(template),
            dst_path=str(project),
            data=dict(odoo_version=18.0, slug="p", name="P", description="D"),
            vcs_ref="HEAD",
            defaults=True,
            unsafe=True,
            quiet=True,
        )
        workflows = project / ".github" / "workflows"
        self.assertTrue((workflows / "pre-commit.yml").is_file())
        self.assertTrue((project / ".pre-commit-config.yaml").is_file())
        own = workflows / "validate.yml"
        own.write_text("on: push\n")
        self.git(project, "init", "-q")
        self.git(project, "add", "-A")
        self.git(project, "commit", "-qm", "init")
        run_update(
            dst_path=str(project),
            data=dict(pre_commit=False),
            defaults=True,
            unsafe=True,
            overwrite=True,
            quiet=True,
        )
        self.assertTrue(own.is_file())
        self.assertFalse((workflows / "pre-commit.yml").exists())
        self.assertFalse((project / ".pre-commit-config.yaml").exists())
