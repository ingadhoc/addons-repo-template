from unittest import TestCase
from pathlib import Path
from tempfile import TemporaryDirectory

import yaml
from copier.main import run_copy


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
    def test_workflows_are_valid_yaml(self):
        for workflow in (self.path / ".github" / "workflows").glob("*.yml"):
            with self.subTest(workflow=workflow.name):
                self.assertIsInstance(yaml.safe_load(workflow.read_text()), dict)

    def test_copied_files(self):
        self.assertTrue((self.path / "README.md").is_file())
        self.assertTrue((self.path / ".github" / "workflows" / "pre-commit.yml").is_file())
        self.assertTrue((self.path / ".pre-commit-config.yaml").is_file())
        self.assertTrue((self.path / "pyproject.toml").is_file())

    def test_public_pre_commit_workflows(self):
        workflows = self.path / ".github" / "workflows"
        self.assertNotIn("statuses: write", (workflows / "pre-commit.yml").read_text())
        self.assertTrue((workflows / "pre-commit-status.yml").is_file())
        self.assertFalse((workflows / "push_to_another_repo.yml").exists())

    def test_copilot_instructions(self):
        self.assertTrue((self.path / ".github" / "copilot-instructions.md").is_file())
        self.assertTrue((self.path / ".github" / "instructions").is_dir())


class TestCopierPrivate(RenderedTemplateCase):
    is_private = True

    test_workflows_are_valid_yaml = TestCopier.test_workflows_are_valid_yaml

    def test_private_pre_commit_workflows(self):
        workflows = self.path / ".github" / "workflows"
        self.assertIn("statuses: write", (workflows / "pre-commit.yml").read_text())
        self.assertFalse((workflows / "pre-commit-status.yml").exists())
        self.assertTrue((workflows / "push_to_another_repo.yml").is_file())


class TestCopier20(RenderedTemplateCase):
    odoo_version = 20.0

    def test_copilot_instructions_not_copied(self):
        self.assertFalse((self.path / ".github" / "copilot-instructions.md").exists())
        self.assertFalse((self.path / ".github" / "instructions").exists())
