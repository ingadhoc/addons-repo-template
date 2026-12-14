[![ci](https://github.com/ingadhoc/addons-repo-template/actions/workflows/ci.yml/badge.svg)](https://github.com/ingadhoc/addons-repo-template/actions/workflows/ci.yml)

# Adhoc Addons Repository Template

Template to bootstrap an addons repository, or any repository with one `main` branch.

## What you get

It depends on the answers:

- `repo_type`: `odoo` (one branch per Odoo version) or `main` (one `main` branch).
- `odoo_version` (only `odoo`): the Odoo version of this branch.
- `pre_commit` (only `odoo`, from 18.0 on): run the template pre-commit hooks. By default, yes. To keep an
  existing 18.0+ branch without them, set `pre_commit: false` by hand in `.copier-answers.yml`.
- `pre_commit_ignore` (only with `pre_commit`): paths that the hooks skip, one regex each, like `^module_name/`.
- `org`: the GitHub organization of the repository, `ingadhoc` (default) or `plugberry`. An existing branch of
  another organization needs `org` in `.copier-answers.yml` before `copier update --defaults`, or it takes `ingadhoc`.
- `is_private`: the repository is developed in `adhoc-dev` and mirrored to `org`.
- `gitignore_extra`: extra `.gitignore` lines for this repository. Quote a negation (`"!path"`): in YAML, `!` starts a tag.

| File | When |
| --- | --- |
| `.gitignore`, `cleaner.yml` (runs only in `org`) | Always |
| `push_to_another_repo.yml` | `is_private` |
| `README.md` | `repo_type == 'odoo'` |
| `.pre-commit-config.yaml`, `pyproject.toml`, `pre-commit.yml` | `pre_commit` |
| `pre-commit-status.yml` | `pre_commit` and not `is_private` |

Files with other names, like your own workflows, are not touched. Files with the same name are overwritten, so move
your own `.gitignore` lines to `gitignore_extra` first. If a later answer stops generating a file, `copier update`
removes it, even if you edited it (for example, `pyproject.toml` when `pre_commit` changes to false).

## Why?

We have dozens of repos. Most of them look the same, and most of them need specific-but-similar configurations for CI,
code quality, dependency management, etc.

## How to use?

This is a template based on [Copier](https://github.com/pykong/copier), go there to read its docs to know how it works.

## Requirements

Using pipx (recommended):

```bash
# Install copier and pre-commit if missing
pipx install copier
# Only for branches with pre_commit
pipx install pre-commit
pipx ensurepath
```

## Quick start

### Initialize a new repository

```bash
# Clone this template and answer its questions
copier copy --trust https://github.com/ingadhoc/addons-repo-template.git awesome-addons
# Commit that
cd awesome-addons
git add .
git commit -am 'Initialize ✨'
```

### Convert an existing repo to use this template

```bash
# Clone the repo locally
git clone https://github.com/ingadhoc/awesome-addons.git
cd awesome-addons
# Apply the template and answer its questions
copier copy --trust https://github.com/ingadhoc/addons-repo-template.git .
# Commit that
git add .
git commit -am 'Initialize ✨'
```

### Update a repo to pull latests changes from this template

```bash
copier update --trust
```
