# Tests

This collection uses GitHub Actions and ansible-test to validate its content. Four kinds of checks exist: Sanity, Units, Integration and the Red Hat partner certification checks. The tests cover plugins and roles (no role available yet, but tests are ready).

## Before you open a PR

See [Install the prerequisites](#install-the-prerequisites).
Run these commands from the collection root (`ansible_collections/ansible/mysql/`):

```bash
export ANSIBLE_TEST_PREFER_PODMAN=true

# 1. Sanity: the two versions most likely to break, latest and devel
pipx run noxfile.py --session ansible-test-sanity-2.22 ansible-test-sanity-devel
# Add --reuse-existing-virtualenvs --no-install on later runs to skip re-installing

# 2. Units: same two versions
pipx run noxfile.py --session ansible-test-units-2.22 ansible-test-units-devel
# Add --reuse-existing-virtualenvs --no-install on later runs to skip re-installing

# 3. Integration: latest MySQL, latest Ansible, latest connector
make ansible="devel" db_engine_name="mysql" db_engine_version="9.7.0" connector_name="pymysql" connector_version="1.2.0"
# See [Makefile options](#makefile-options) for all options and more examples

# 4. Certification sanity, with ansible-core 2.16
pipx run --python 3.12 --fetch-python=missing --spec 'ansible-core==2.16.19' ansible-test sanity --docker default -v
```

## CI workflows

CI on GitHub runs every version combination. The workflows run on each push to your fork after you open a pull request; see the "Actions" tab. Workflow definitions live in the `.github/workflows` folder.

## Install the prerequisites

The instructions below assume Linux with rootless Podman. Docker also works; install Docker instead of Podman and omit `ANSIBLE_TEST_PREFER_PODMAN`.

Fedora:

```sh
sudo dnf install make pipx podman python3
```

Debian/Ubuntu:

```sh
sudo apt update
sudo apt install make pipx podman python3
```

macOS with Homebrew:

```sh
brew install make pipx podman
```

Then make pipx applications available:

```sh
pipx ensurepath
```

Verify that Podman works:

```sh
podman info
```

Use rootless Podman and make ansible-test prefer it over Docker:

```sh
export ANSIBLE_TEST_PREFER_PODMAN=true
```

## Integration tests

Locally, the Makefile at the root of the repository is the recommended entry point. For now, it only supports Podman.

### Requirements

- Minimum 15GB of free space on the device storing container images and volumes. You can use this command to check: `podman system info --format='{{.Store.GraphRoot}}'|xargs findmnt --noheadings --nofsroot --output SOURCE --target|xargs df -h --output=size,used,avail,pcent,target`
- Minimum 2GB of RAM

### Makefile options

The Makefile accepts the following options:

| Option | Required | Values | Description |
| --- | --- | --- | --- |
| `local_python_version` | no | `3.10`, `3.11`, `3.12` | Use this when `python3 -V` shows a version that is too recent for the Ansible version you are using, and you have another compatible version available. List them with `ls /usr/bin/python3*|grep -v config`; you may have to install one. Without it you will see an error such as: 'This version of ansible-test cannot be executed with Python version 3.13. Supported Python versions are: 3.10, 3.11, 3.12'. |
| `ansible` | yes | `stable-2.17`, `stable-2.18`, `stable-2.19`, `stable-2.20`, `stable-2.21`, `devel` | Version of Ansible to install in a venv to run ansible-test. |
| `db_engine_name` | yes | `mysql`, `mariadb` | The database engine used for the containers that host a primary database and two replicas. |
| `db_engine_version` | yes | `8.4.9`, `9.7.0` (mysql), `10.11.8`, `11.8.7` (mariadb) | Tag of the container image used for those containers. Do not use short tags like `mysql:8`: our tests expect a full version to filter tests precisely, for instance `when: db_version is version ('8.0.22', '>')`. Any tag available on [hub.docker.com/_/mysql](https://hub.docker.com/_/mysql) and [hub.docker.com/_/mariadb](https://hub.docker.com/_/mariadb) works, but the CI workflow only uses the versions listed here. |
| `connector_name` | yes | `pymysql` | The Python connector package. Besides selecting the test container, this value is used to filter tests: `when: connector_name == 'pymysql'`. |
| `connector_version` | yes | `0.10.1`, `1.1.1`, `1.2.0` (pymysql) | Version of the Python connector package. Used to filter tests meant for other connectors. |
| `target` | no | `test_mysql_binlog_info`, `test_mysql_db`, `test_mysql_resource_group`, `test_mysql_info`, `test_mysql_perf_schema`, `test_mysql_query`, `test_mysql_replication`, `test_mysql_role`, `test_mysql_slow_log`, `test_mysql_user`, `test_mysql_variables` | Limits the run to a single target to speed it up. If omitted, all targets run. |
| `keep_containers_alive` | no | any value | Keeps the three database containers and the ansible-test container alive at the end of the tests or on failure, so you can debug with `podman exec -it <container-name> bash`. Re-running the tests overwrites the three database containers, so there is no need to remove them first; the ansible-test container must be removed by hand with `podman stop` and `podman rm`. |
| `continue_on_errors` | no | any value | Tells ansible-test to continue on errors, which is what the CI workflow does. Useful to catch every error in a single run, at the cost of scrolling to find them. |

#### Makefile usage examples

```sh
# The default local run: latest MySQL, latest Ansible, latest connector
make ansible="devel" db_engine_name="mysql" db_engine_version="9.7.0" connector_name="pymysql" connector_version="1.2.0"

# A single target
make ansible="devel" db_engine_name="mysql" db_engine_version="9.7.0" connector_name="pymysql" connector_version="1.2.0" target="test_mysql_info"

# Keep the database and ansible-test containers alive, single target, continue on errors
make ansible="devel" db_engine_name="mysql" db_engine_version="9.7.0" connector_name="pymysql" connector_version="1.2.0" target="test_mysql_query" keep_containers_alive=1 continue_on_errors=1

# A MariaDB combination
make ansible="stable-2.20" db_engine_name="mariadb" db_engine_version="11.8.7" connector_name="pymysql" connector_version="1.2.0"

# If your system has an unsupported version of Python:
make local_python_version="3.10" ansible="devel" db_engine_name="mysql" db_engine_version="9.7.0" connector_name="pymysql" connector_version="1.2.0"
```

### Run the whole matrix locally

Use this only when you deliberately want to check the full matrix. The repository provides a script for it, *run_all_tests.py*.

```sh
python run_all_tests.py
```

Be aware that this is a long and resource-heavy run. Prefer the Makefile with a single combination for day-to-day work, and let CI do the matrix.

### Add a new connector or database version

New component versions should be added to this file: [.github/workflows/ansible-test-plugins.yml](https://github.com/ansible-collections/ansible.mysql/tree/main/.github/workflows)

Be careful not to add too many tests. The matrix creates an exponential number of virtual machines!
