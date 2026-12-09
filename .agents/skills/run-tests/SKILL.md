---
name: run-tests
description: Runs and writes tests (sanity, unit, integration) for the ansible.mysql Ansible collection using ansible-test. Use when asked to run, check, or write tests for a module or utility. Do not use for PR reviews or questions unrelated to testing.
---

# Skill: run-tests

## Purpose

Run and write tests for the `ansible.mysql` Ansible collection. This skill distinguishes between:

- full CI-parity tests, which require working Podman/Docker;
- fast sandbox checks, which work without containers;
- integration tests, which require Podman and live MySQL or MariaDB containers.

## When to Invoke

TRIGGER when:
- A user asks to run tests, check tests, or verify changes with tests
- A user asks how to test a module or utility
- A user asks to write tests for new or modified code

DO NOT TRIGGER when:
- Reviewing a PR for overall quality (use `.agents/skills/pr-review/SKILL.md` instead)
- The question is about module logic unrelated to testing

## Test Topology

CI uses two independent ansible-core matrices:

- `.github/workflows/nox.yml` runs antsibull-nox sessions for ansible-core `2.18` to `2.22` and `devel`, configured by `antsibull-nox.toml`.
- `.github/workflows/certification.yml` runs the Red Hat partner certification workflow. It auto-detects the minimum version from `requires_ansible` in `meta/runtime.yml`. This collection declares `requires_ansible: '>=2.16.0'`, so certification also runs sanity with `stable-2.16`.
- `.github/workflows/ansible-test-plugins.yml` runs integration tests against MySQL and MariaDB.

A host `ansible-test --version` proves only that the host version runs. It does not prove compatibility with any other CI matrix entry.

See `TESTING.md` for full workstation setup. This skill focuses on what an agent should do in practice.

## Agent Execution Policy

Work from the collection root. Before choosing a test command, probe the environment:

```bash
git --no-pager status --short
ansible-test --version
command -v pipx
command -v podman
podman info
```

Then follow this decision tree:

| Environment | Action |
| --- | --- |
| `podman info` works | Use the full nox/ansible-test Docker path |
| `podman info` fails | Do not run nox sessions, `--docker`, or integration tests; use the fast sandbox path |
| `pipx` missing | Use a project-local venv or bootstrap pipx in `tests/output/`; do not install system packages |
| Network unavailable | Run local/compile checks only and report what could not be validated |

Rules:

- Never install system packages or versioned Python interpreters in an agent sandbox.
- Use pipx-managed standalone Python or a disposable venv under `tests/output/`.
- `/tmp` is cleared between agent terminal calls. Either combine setup and test in one command, or persist caches under `tests/output/`.
- `pipx` requires a writable `HOME`. If the sandbox HOME is read-only, override it as shown below.
- Do not claim a test passed if it was skipped, could not provision its environment, or could not reach its dependencies. Report the exact command and the blocker.

### Network approval hosts

When network access must be granted for pipx-based tests, request only what is needed:

- `pypi.org`
- `files.pythonhosted.org`
- `github.com`
- `api.github.com`
- `*.githubusercontent.com`

`ansible-test --venv` may additionally need `ci-files.testing.ansible.com`. If that download is blocked, the failure is a sandbox limitation, not a test failure.

## Fast Path: Restricted Sandbox Without Podman

Use this path for ordinary code changes when `podman info` fails.

### 1. Whitespace and conflict checks

```bash
git --no-pager diff --check
```

This is always safe and should be run first.

### 2. Python compile sanity

```bash
ansible-test sanity plugins/modules/mysql_user.py --local --test compile -v
```

Use the changed Python files or directories as targets. This works without Podman and without downloading a requirements venv.

Notes:

- Warnings that Python 3.11, 3.12, or 3.13 were not found are expected in a minimal sandbox. They are not passes for those versions.
- Do not run `ansible-test sanity --local` without `--test compile` as a general fallback. Many other sanity tests create a requirements venv under `~/.ansible/test/venv` and can fail in a restricted sandbox.
- Do not infer `validate-modules`, `yamllint`, `import`, `pylint`, or `pep8` results from a successful `compile` run.

### 3. Unit tests without containers

This fallback uses installed ansible-core and pytest from isolated pipx environments. It does not replace the full ansible-test matrix, but it catches real unit-test failures quickly.

Run it as one command because `/tmp` is cleared between terminal calls:

```bash
mkdir -p /tmp/agent-home && HOME=/tmp/agent-home pipx run --python 3.14 --fetch-python=missing --spec 'pytest' --with 'ansible-core==2.20.7' pytest -q -o pythonpath=../../.. tests/unit/plugins/modules/test_mysql_info.py
```

Important details:

- `HOME` must be writable for pipx logs and caches. `/tmp/agent-home` works inside a single command.
- Use a persistent absolute path such as `<absolute-collection-root>/tests/output/agent-home` instead if running multiple commands. Resolve the path with `pwd`; pipx does not reliably accept a relative HOME.
- pipx clears `PYTHONPATH`. `-o pythonpath=../../..` is required so pytest can import `ansible_collections.ansible.mysql...` from the collection root.
- Add connector or test dependencies with repeated `--with` options, for example `--with 'pymysql==1.1.1'`.
- Replace `ansible-core==2.20.7` with a version supported by the code under test when necessary.
- Run several unit files in the same pytest invocation to reuse the environment.
- A pipx warning that `pytest` is already on `PATH` is harmless; pipx runs its isolated copy.

## Full CI Parity: Host With Working Podman

Only use this path after `podman info` succeeds.

### Nox sessions

The noxfile declares `nox[pbs]`; nox downloads missing standalone Pythons under `~/.local/share/nox/pythons`. Long options after `noxfile.py` are passed to nox:

```bash
pipx run noxfile.py --list
pipx run noxfile.py --reuse-existing-virtualenvs --no-install --session ansible-test-sanity-2.20
pipx run noxfile.py --reuse-existing-virtualenvs --no-install --session ansible-test-units-2.20
pipx run noxfile.py --reuse-existing-virtualenvs --no-install --session ansible-lint
pipx run noxfile.py --reuse-existing-virtualenvs --no-install --session build-import-check
```

`--session` takes exact session names and accepts several per invocation. Session names do not support glob patterns; use `-k` for keyword filtering:

```bash
# Latest supported version plus devel: the usual local choice
pipx run noxfile.py --reuse-existing-virtualenvs --no-install --session ansible-test-sanity-2.22 ansible-test-sanity-devel
pipx run noxfile.py --reuse-existing-virtualenvs --no-install --session ansible-test-units-2.22 ansible-test-units-devel

# Every sanity or units session (slow, duplicates what CI already covers)
pipx run noxfile.py --reuse-existing-virtualenvs --no-install -k sanity
```

`--reuse-existing-virtualenvs --no-install` is the long form of nox's `-R`. Pipx options such as `--refresh` must come before `noxfile.py`. On the first run, omit those options so nox creates the environments under `.nox/`.

### Direct ansible-test with a matching environment

```bash
export ANSIBLE_TEST_PREFER_PODMAN=true
ansible-test sanity plugins/modules/mysql_user.py --docker default -v
ansible-test units tests/unit/plugins/modules/test_mysql_info.py --docker default -v
```

These commands use the ansible-core version installed in the active environment. Check `ansible-test --version` and include it in the report.

### Certification ansible-core 2.16

The certification matrix is not a nox session. Reproduce it with pipx's standalone Python support:

```bash
export ANSIBLE_TEST_PREFER_PODMAN=true
pipx run --python 3.12 --fetch-python=missing --spec 'ansible-core==2.16.19' ansible-test --version
pipx run --python 3.12 --fetch-python=missing --spec 'ansible-core==2.16.19' ansible-test sanity --docker default -v
```

This still requires Podman because the sanity command uses the `default` container. In a restricted sandbox, report this test as not run rather than substituting a host `ansible-test` run.

## Integration Tests

Integration tests require working Podman and live MySQL or MariaDB service containers. Do not attempt them when `podman info` fails.

Integration tests live under `tests/integration/targets/<module_name>/`. Each target declares `setup_controller` as a dependency in `tests/integration/targets/<name>/meta/main.yml`.

### Makefile path

The Makefile starts one primary and two replica containers:

```bash
make ansible="devel" db_engine_name="mysql" db_engine_version="9.7.0" connector_name="pymysql" connector_version="1.2.0" target="test_mysql_user"
```

Run a single recent combination locally and let CI cover the matrix. Key options: `db_engine_name`, `db_engine_version`, `connector_name`, `connector_version`, `target`, `keep_containers_alive=1`, `continue_on_errors=1`. See the Makefile options table in `TESTING.md` for all choices.

### Direct ansible-test path

```bash
ansible-test integration test_mysql_db --docker default -vvv
ansible-test integration test_mysql_user --docker default -vvv
```

If the sandbox cannot run Podman, state that integration tests were not run and why. Do not replace them with unit tests and call the change fully validated.

## When Tests Are Required

| Change type | Sanity | Unit | Integration |
|---|---|---|---|
| New module | yes | yes | yes |
| New parameter | yes | if logic changed | yes |
| Bug fix | yes | yes | yes |
| Refactoring | yes | yes | no |
| Documentation only | yes | no | no |

In a restricted sandbox, 'sanity yes' may be limited to `git diff --check` plus `--local --test compile`; report that limitation explicitly.

## Integration Test Pattern

Every integration test target must follow this sequence:

1. Call the module under test → `register: result`
2. Assert on `result` using `ansible.builtin.assert`
3. Verify the resulting database state by querying via `ansible.mysql.mysql_query` → `register: result` → `ansible.builtin.assert`
4. Repeat the relevant check in `check_mode: true`

```yaml
- name: Create database in check mode
  check_mode: true
  ansible.mysql.mysql_db:
    name: testdb
    state: present
    register: result

- name: Assert changed
  ansible.builtin.assert:
    that:
      - result is changed

- name: Verify DB does not exist yet
  ansible.mysql.mysql_query:
    query: "SHOW DATABASES LIKE 'testdb'"
  register: result

- name: Assert DB is not present
  ansible.builtin.assert:
    that:
      - result.query_result[0] | length == 0

- name: Create database in real mode
  ansible.mysql.mysql_db:
    name: testdb
    state: present
    register: result

- name: Assert changed
  ansible.builtin.assert:
    that:
      - result is changed

- name: Verify DB exists
  ansible.mysql.mysql_query:
    query: "SHOW DATABASES LIKE 'testdb'"
  register: result

- name: Assert DB is present
  ansible.builtin.assert:
    that:
      - result.query_result[0] | length == 1
```

Tests must also cover:

- **Idempotency**: run the same task a second time and assert `result is not changed`.
- **`state: absent`**: where applicable, remove the resource and assert it is gone.

## Reporting Results

End test work with three explicit sections:

```text
Passed:
- command and scope

Limited:
- checks that passed but did not cover a full CI matrix entry

Not run:
- command and the environment blocker
```

Never describe compile-only or reduced-version checks as full CI parity.
