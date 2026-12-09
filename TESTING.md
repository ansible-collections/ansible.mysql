# Tests


This collection uses GitHub Actions and ansible-test to validate its content. Three types of tests are used: Sanity, Integration and Units.

The tests cover plugins and roles (no role available yet, but tests are ready).

## CI workflows

The workflows are:

| Workflow | Checks | ansible-core versions |
| --- | --- | --- |
| `.github/workflows/nox.yml` | ansible-lint, Galaxy import, sanity, units | `2.18` to `2.22` and `devel` |
| `.github/workflows/certification.yml` | Red Hat partner certification checks | Auto-detected from `meta/runtime.yml` |
| `.github/workflows/ansible-test-plugins.yml` | Integration tests against MariaDB | `stable-2.18` to `stable-2.22` and `devel` |

`.github/workflows/ansible-test-roles.yml.off` contains role tests that are unused yet.

### Why the certification workflow tests ansible-core 2.16

The ansible-core versions in the `nox.yml` and certification workflows are configured separately:

- `antsibull-nox.toml` sets `min_version = "2.18"` for the nox sanity and unit sessions.
- The certification reusable workflow has its own list of sanity versions (`stable-2.16`, `stable-2.18`, `stable-2.20`) and filters it using `requires_ansible` from `meta/runtime.yml`.
- This collection declares `requires_ansible: '>=2.16.0'`, so the certification workflow runs sanity tests with `stable-2.16`, `stable-2.18`, and `stable-2.20`.

The reusable workflow also defaults its build/import and ansible-lint jobs to ansible-core `2.16.19`.

A job displayed as `call / Sanity (Ⓐstable-2.16) (Python 3.12)` therefore comes from `certification.yml`, not from the sanity matrix in `nox.yml`. Do not disable it unless the collection stops supporting ansible-core 2.16; it validates a version that the collection claims to support.

Every time you push to your fork or create a pull request, these workflows run. You can see the output on the "Actions" tab.

## Local workstation setup

The examples below use Linux with rootless Podman. Docker also works; install Docker instead of Podman and omit `ANSIBLE_TEST_PREFER_PODMAN`.

The recommended local workflow is [antsibull-nox](https://docs.ansible.com/projects/antsibull-nox/). It creates isolated virtual environments and installs the exact tools needed by each session. In particular, you do not need to install `ansible-lint` or a specific `ansible-test` version on your workstation: the `ansible-lint` session installs ansible-lint, and each `ansible-test-*` session installs its own ansible-core version and runs ansible-test with the `default` container.

The `noxfile.py` metadata declares the `nox[pbs]` extra. If an ansible-core session needs a Python version that is not installed, nox downloads a standalone Python build under `~/.local/share/nox/pythons`. This does not replace the system Python, does not install versioned Python packages, and works even when the Python used by `pipx` is too new for ansible-core.

### Install the prerequisites

Fedora:

```bash
sudo dnf install make pipx podman python3
```

Debian/Ubuntu:

```bash
sudo apt update
sudo apt install make pipx podman python3
```

macOS with Homebrew:

```bash
brew install make pipx podman
```

Then make pipx applications available:

```bash
pipx ensurepath
```

Verify that Podman works:

```bash
podman info
```

Use rootless Podman and make ansible-test prefer it over Docker:

```bash
export ANSIBLE_TEST_PREFER_PODMAN=true
```

### List and run the CI sessions

Run these commands from the collection root, which must be at `ansible_collections/ansible/mysql/` under a directory on `ANSIBLE_COLLECTIONS_PATHS`.

Options after `noxfile.py` are passed to nox. Pipx options such as `--refresh` must come before the script name. The earlier `-Re SESSION` form was nox's `-R` (`--reuse-existing-virtualenvs --no-install`) plus `-e` (`--session`); it was not a pipx option because it appeared after the script.

```bash
# List every session defined by noxfile.py and antsibull-nox.toml
pipx run noxfile.py --list

# Run ansible-lint in its isolated environment
pipx run noxfile.py --reuse-existing-virtualenvs --no-install --session ansible-lint

# Run Galaxy build/import checks
pipx run noxfile.py --reuse-existing-virtualenvs --no-install --session build-import-check

# Run sanity or units with a specific ansible-core version
pipx run noxfile.py --reuse-existing-virtualenvs --no-install --session ansible-test-sanity-2.18
pipx run noxfile.py --reuse-existing-virtualenvs --no-install --session ansible-test-units-2.18
```

`.nox/` is created in the collection root and contains the session environments. Add `--list` to any `pipx run noxfile.py` invocation to see the available version-specific session names.

If nox prints `uv binary not found` and then installs a Python build, that is expected: nox is using the `pbs` extra instead of uv as its interpreter downloader. If it instead says that nox was installed without the `[pbs]` extra, you are running an older cached environment. Pipx builds a fresh environment when the script dependency list changes; force it with `pipx run --refresh noxfile.py --reuse-existing-virtualenvs --no-install --session ansible-test-sanity-2.18` if necessary.

### Reproduce the certification stable-2.16 sanity run

The certification workflow is not controlled by `antsibull-nox.toml`, so it is not available as a nox session. Pipx can download a standalone Python build with `--fetch-python=missing`. This installs it in pipx's user cache, not in the system Python.

```bash
export ANSIBLE_TEST_PREFER_PODMAN=true
pipx run --python 3.12 --fetch-python=missing --spec 'ansible-core==2.16.19' ansible-test --version
pipx run --python 3.12 --fetch-python=missing --spec 'ansible-core==2.16.19' ansible-test sanity --docker default -v
```

## Integration tests

You can use GitHub to run ansible-test either on the community repo or your fork. But sometimes you want to quickly test a single version or a single target. To do that, you can use the Makefile present at the root of this repository.

For now, the makefile only supports Podman.


### Requirements

- python >= 3.8
- make
- podman
- Minimum 15GB of free space on the device storing containers images and volumes. You can use this command to check: `podman system info --format='{{.Store.GraphRoot}}'|xargs findmnt --noheadings --nofsroot --output SOURCE --target|xargs df -h --output=size,used,avail,pcent,target`
- Minimum 2GB of RAM


### ansible-test environment

Integration tests use the default container from ansible-test. Then required packages for the tests are installed from the `setup_controller` target located in the `tests/integration/targets` folder.


### Makefile options

The Makefile accept the following options

- `local_python_version`
  - Mandatory: false
  - Choices:
    - "3.10"
    - "3.11"
    - "3.12"
  - Description: If `Python -V` shows an unsupported version, use this option to select a compatible Python version available on your system. Use `ls /usr/bin/python3*|grep -v config` to list the available versions (You may have to install one). Unsupported versions are those that are too recent for the Ansible version you are using. In such cases, you will see an error message similar to: 'This version of ansible-test cannot be executed with Python version 3.13. Supported Python versions are: 3.10, 3.11, 3.12'.

- `ansible`
  - Mandatory: true
  - Choices:
    - "stable-2.17"
    - "stable-2.18"
    - "stable-2.19"
    - "stable-2.20"
    - "stable-2.21"
    - "devel"
  - Description: Version of ansible to install in a venv to run ansible-test

- `db_engine_name`
  - Mandatory: true
  - Choices:
    - "mysql"
    - "mariadb"
  - Description: The name of the database engine to use for the service containers that will host a primary database and two replicas.

- `db_engine_version`
  - Mandatory: true
  - Choices:
    - "8.4.9" <- mysql
    - "9.7.0" <- mysql
    - "10.11.8" <- mariadb
    - "11.8.7" <- mariadb
  - Description: The tag of the container to use for the service containers that will host a primary database and two replicas. Do not use short version, like `mysql:8` (don't do that) because our tests expect a full version to filter tests precisely. For instance: `when: db_version is version ('8.0.22', '>')`. You can use any tag available on [hub.docker.com/_/mysql](https://hub.docker.com/_/mysql) and [hub.docker.com/_/mariadb](https://hub.docker.com/_/mariadb) but GitHub Action will only use the versions listed above.

- `connector_name`
  - Mandatory: true
  - Choices:
    - "pymysql"
  - Description: The python package of the connector to use. In addition to selecting the test container, this value is also used for tests filtering: `when: connector_name == 'pymysql'`.

- `connector_version`
  - Mandatory: true
  - Choices:
    - "0.10.1" <- pymysql
    - "1.1.1" <- pymysql
    - "1.2.0" <- pymysql
  - Description: The version of the python package of the connector to use. This value is used to filter tests meant for other connectors.

- `target`
  - Mandatory: false
  - Choices:
    - "test_mysql_binlog_info"
    - "test_mysql_db"
    - "test_mysql_resource_group"
    - "test_mysql_info"
    - "test_mysql_perf_schema"
    - "test_mysql_query"
    - "test_mysql_replication"
    - "test_mysql_role"
    - "test_mysql_slow_log"
    - "test_mysql_user"
    - "test_mysql_variables"
  - Description: If omitted, all test targets will run. But you can limit the tests to a single target to speed up your tests.

- `keep_containers_alive`
  - Mandatory: false
  - Description: This option keeps all tree databases containers and the ansible-test container alive at the end of tests or in case of failure. This is useful to enter one of the containers with `podman exec -it <container-name> bash` for debugging. Rerunning the
tests will overwrite the 3 databases containers so no need to kill them in advance. But nothing will kill the ansible-test container. You must do that using `podman stop` and `podman rm`. Add any value to activate this option: `keep_containers_alive=1`

- `continue_on_errors`
  - Mandatory: false
  - Description: Tells ansible-test to continue on errors. This is the way the GitHub Action's workflow runs the tests. This can be used to catch all errors in a single run, but you'll need to scroll up to find them. Add any value to activate this option: `continue_on_errors=1`


#### Makefile usage examples:

```sh
# Run all targets
make ansible="stable-2.17" db_engine_name="mysql" db_engine_version="8.4.9" connector_name="pymysql" connector_version="1.1.1"

# A single target
make ansible="stable-2.17" db_engine_name="mysql" db_engine_version="8.4.9" connector_name="pymysql" connector_version="1.1.1" target="test_mysql_info"

# Keep databases and ansible tests containers alives
# A single target and continue on errors
make ansible="stable-2.17" db_engine_name="mysql" db_engine_version="8.4.9" connector_name="pymysql" connector_version="1.1.1" target="test_mysql_query" keep_containers_alive=1 continue_on_errors=1

# If your system has an usupported version of Python:
make local_python_version="3.10" ansible="stable-2.17" db_engine_name="mariadb" db_engine_version="11.8.7" connector_name="pymysql" connector_version="1.1.1"
```


### Run all tests

GitHub Action offer a test matrix that run every combination of MySQL, MariaDB and Connector against each other. To reproduce this, this repo provides a script called *run_all_tests.py*.

Examples:

```sh
python run_all_tests.py
```


### Add a new Connector or Database version

New components version should be added to this file: [.github/workflows/ansible-test-plugins.yml](https://github.com/ansible-collections/ansible.mysql/tree/main/.github/workflows)

Be careful to not add too much tests. The matrix creates an exponential number of virtual machines!

## Sanity tests

The recommended way to run the same sanity versions as the nox workflow is to use the nox sessions:

```bash
pipx run noxfile.py --reuse-existing-virtualenvs --no-install --session ansible-test-sanity-2.18
pipx run noxfile.py --reuse-existing-virtualenvs --no-install --session ansible-test-sanity-2.19
pipx run noxfile.py --reuse-existing-virtualenvs --no-install --session ansible-test-sanity-2.20
pipx run noxfile.py --reuse-existing-virtualenvs --no-install --session ansible-test-sanity-2.21
pipx run noxfile.py --reuse-existing-virtualenvs --no-install --session ansible-test-sanity-2.22
pipx run noxfile.py --reuse-existing-virtualenvs --no-install --session ansible-test-sanity-devel
```

You can still invoke ansible-test directly, but it runs the ansible-core version installed in the active environment, which may differ from every CI job:

```bash
# Shows which ansible-core and ansible-test version will run
ansible-test --version

# Check one file or the whole collection
ansible-test sanity path/to/changed_file.py --docker default -v
ansible-test sanity --docker default -v
```

## Unit tests

Unit tests live under `tests/unit/plugins/` and use the **PyTest** framework. Every new function or class method MUST have a corresponding unit test.

The recommended way to run the same unit-test versions as CI is to use the nox sessions:

```bash
pipx run noxfile.py --reuse-existing-virtualenvs --no-install --session ansible-test-units-2.18
pipx run noxfile.py --reuse-existing-virtualenvs --no-install --session ansible-test-units-2.19
pipx run noxfile.py --reuse-existing-virtualenvs --no-install --session ansible-test-units-2.20
pipx run noxfile.py --reuse-existing-virtualenvs --no-install --session ansible-test-units-2.21
pipx run noxfile.py --reuse-existing-virtualenvs --no-install --session ansible-test-units-2.22
pipx run noxfile.py --reuse-existing-virtualenvs --no-install --session ansible-test-units-devel
```

Alternatively, from a matching ansible-core environment, run all unit tests or a single test file:

```bash
ansible-test units --docker default -v
ansible-test units tests/unit/plugins/unit_test_file.py --docker default -v
```
