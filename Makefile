.PHONY: help smoke-checks full-quality-checks structure-checks poetry-check python-syntax-check release-hygiene-check
.PHONY: release-hygiene-self-test
.PHONY: python-readability-check non-experiment-python-check notebook-check experiment-harness-checks
.PHONY: chapter-coverage-check chapter-coverage-self-test chapter-command-checks chapter-code-checks
.PHONY: expert-nvidia-static-check
.PHONY: sync-public-mirrors sync-experiment-sources

PYTHON ?= python3
POETRY ?= poetry
CANONICAL_REPO_ROOT ?= ..
READABILITY_REPO_ROOT := $(if $(wildcard $(CANONICAL_REPO_ROOT)/book/_maintenance/python_readability_policy.py),$(CANONICAL_REPO_ROOT),.)
export PYTHONDONTWRITEBYTECODE := 1
PYTHON_CMD := $(if $(findstring /,$(PYTHON)),$(abspath $(PYTHON)),$(PYTHON))
PYTHON_FILES := $(shell find . \
	-path './.venv' -prune -o \
	-path '*/.venv' -prune -o \
	-path '*/__pycache__' -prune -o \
	-path '*/runs' -prune -o \
	-path '*/results' -prune -o \
	-name '*.py' -print | sort)
PYTHON_NON_EXPERIMENT_FILES := $(shell find . \
	-path './experiments' -prune -o \
	-path './.venv' -prune -o \
	-path '*/.venv' -prune -o \
	-path '*/__pycache__' -prune -o \
	-path '*/runs' -prune -o \
	-path '*/results' -prune -o \
	-name '*.py' -print | sort)
NOTEBOOK_FILES := $(shell find . \
	-path './.venv' -prune -o \
	-path '*/.venv' -prune -o \
	-path '*/__pycache__' -prune -o \
	-path '*/.ipynb_checkpoints' -prune -o \
	-path '*/runs' -prune -o \
	-path '*/results' -prune -o \
	-name '*.ipynb' -print | sort)
PY_SYNTAX_CHECK = $(PYTHON_CMD) -B -c 'import pathlib,sys; [compile(pathlib.Path(path).read_text(encoding="utf-8"), path, "exec", dont_inherit=True) for path in sys.argv[1:]]'
PY_READABILITY_CHECK = $(PYTHON_CMD) scripts/check_python_readability.py --repo-root "$(READABILITY_REPO_ROOT)"
PY_RELEASE_HYGIENE_CHECK = $(PYTHON_CMD) scripts/check_release_hygiene.py
PY_RELEASE_HYGIENE_SELF_TEST = $(PYTHON_CMD) scripts/check_release_hygiene_self_test.py
PY_NOTEBOOK_CHECK = $(PYTHON_CMD) scripts/check_notebooks.py
PY_CHAPTER_COVERAGE_CHECK = $(PYTHON_CMD) scripts/check_chapter_coverage.py

help:
	@printf '%s\n' 'Available companion-code checks:'
	@printf '%s\n' '  smoke-checks                  Run dependency-light checks (no Ruff, mypy, or Vulture)'
	@printf '%s\n' '  full-quality-checks           Delegate to the canonical root Python quality gate'
	@printf '%s\n' '  structure-checks              Run checks that do not import experiment harnesses'
	@printf '%s\n' '  poetry-check                  Validate pyproject.toml when Poetry is available'
	@printf '%s\n' '  python-syntax-check           Compile every Python file without writing bytecode'
	@printf '%s\n' '  python-readability-check      Check maintained Python files for readability'
	@printf '%s\n' '  non-experiment-python-check   Check Python files outside experiments/'
	@printf '%s\n' '  release-hygiene-check         Check release files for public hygiene'
	@printf '%s\n' '  release-hygiene-self-test     Check release hygiene checker contracts'
	@printf '%s\n' '  notebook-check                Validate notebooks are output-free and release-safe'
	@printf '%s\n' '  chapter-coverage-check        Validate all printed chapter coverage entries'
	@printf '%s\n' '  chapter-coverage-self-test    Check reader-link and command-runner regressions'
	@printf '%s\n' '  chapter-command-checks       Execute every runnable coverage-manifest command'
	@printf '%s\n' '  experiment-harness-checks     Validate the public experiment harness manifest'
	@printf '%s\n' '  sync-public-mirrors           Refresh manifest-owned mirrors from canonical sources'
	@printf '%s\n' '  sync-experiment-sources       Compatibility alias for sync-public-mirrors'
	@printf '%s\n' '  chapter-code-checks           Run chapter-local test_*.py checks when present'
	@printf '%s\n' '  expert-nvidia-static-check    Validate the expert NVIDIA companion without CUDA'

smoke-checks: python-syntax-check python-readability-check
smoke-checks: release-hygiene-self-test release-hygiene-check
smoke-checks: notebook-check chapter-coverage-self-test chapter-coverage-check chapter-command-checks
smoke-checks: experiment-harness-checks chapter-code-checks

full-quality-checks:
	@if [ ! -f "$(CANONICAL_REPO_ROOT)/scripts/check-maintenance-python.sh" ]; then \
		printf '%s\n' \
			'error: full-quality-checks requires the textbook source repository; use smoke-checks in a standalone companion checkout' >&2; \
		exit 1; \
	fi
	$(MAKE) --no-print-directory -C "$(CANONICAL_REPO_ROOT)" maintenance-python-check

structure-checks: python-syntax-check python-readability-check
structure-checks: release-hygiene-self-test release-hygiene-check notebook-check

poetry-check:
	$(POETRY) check

python-syntax-check:
	$(PY_SYNTAX_CHECK) $(PYTHON_FILES)

python-readability-check:
	$(PY_READABILITY_CHECK) $(PYTHON_FILES)

non-experiment-python-check:
	$(PY_SYNTAX_CHECK) $(PYTHON_NON_EXPERIMENT_FILES)
	$(PY_READABILITY_CHECK) $(PYTHON_NON_EXPERIMENT_FILES)

release-hygiene-check:
	$(PY_RELEASE_HYGIENE_CHECK)

release-hygiene-self-test:
	$(PY_RELEASE_HYGIENE_SELF_TEST)

notebook-check:
	$(PY_NOTEBOOK_CHECK) $(NOTEBOOK_FILES)

chapter-coverage-check:
	$(PY_CHAPTER_COVERAGE_CHECK)

chapter-coverage-self-test:
	$(PYTHON_CMD) scripts/test_check_chapter_coverage.py

chapter-command-checks:
	$(PY_CHAPTER_COVERAGE_CHECK) --run-commands

experiment-harness-checks:
	$(PYTHON_CMD) -m experiments.check_harnesses full

sync-public-mirrors:
	cd .. && $(PYTHON_CMD) scripts/audit-companion-code-release.py --sync-public-mirrors

sync-experiment-sources: sync-public-mirrors

expert-nvidia-static-check:
	cd chapter_expert_nvidia_developer_track && $(PYTHON_CMD) test_expert_nvidia_developer_track.py

chapter-code-checks:
	@set -e; \
	if ! "$(PYTHON_CMD)" -B -c 'import sys; sys.exit(0 if __debug__ else 1)'; then \
		printf '%s\n' 'error: chapter-code-checks requires Python assertions (__debug__ must be true)'; \
		exit 2; \
	fi; \
	tests="$$(find . \
		-path './.venv' -prune -o \
		-path '*/.venv' -prune -o \
		-path '*/__pycache__' -prune -o \
		-path '*/runs' -prune -o \
		-path '*/results' -prune -o \
		-path './chapter_*' -type f -name 'test_*.py' -print | sort)"; \
	if [ -z "$$tests" ]; then \
		printf '%s\n' 'ok: no chapter code tests found'; \
		exit 0; \
	fi; \
	printf '%s\n' "$$tests" | while IFS= read -r test_file; do \
		test_dir="$${test_file%/*}"; \
		test_name="$${test_file##*/}"; \
		printf 'check: %s\n' "$$test_file"; \
		(cd "$$test_dir" && "$(PYTHON_CMD)" "$$test_name"); \
	done
