from __future__ import (absolute_import, division, print_function)

__metaclass__ = type

import pytest
from unittest.mock import MagicMock, patch

from ansible_collections.ansible.mysql.plugins.module_utils.mysql import (
    get_server_implementation,
    get_server_version,
    mysql_connect,
    mysql_connect_raw,
)
from ..utils import dummy_cursor_class

MYSQL_MODULE_PATH = 'ansible_collections.ansible.mysql.plugins.module_utils.mysql'
MYSQL_CONNECT_RAW_PATH = MYSQL_MODULE_PATH + '.mysql_connect_raw'


@pytest.mark.parametrize(
    'cursor_return_version',
    [
        '5.7.0-mysql',
        '8.0.0-mysql',
        '10.5.0-mariadb',
        '10.5.1-mariadb',
    ]
)
def test_get_server_version(cursor_return_version):
    """
    Test that server versions are handled properly by get_server_version().
    """
    cursor = dummy_cursor_class(cursor_return_version)
    assert get_server_version(cursor) == cursor_return_version


@pytest.mark.parametrize(
    'cursor_return_version,server_implementation',
    [
        ('5.7.0-mysql', 'mysql'),
        ('8.0.0-mysql', 'mysql'),
        ('10.5.0-mariadb', 'mariadb'),
        ('10.5.1-mariadb', 'mariadb'),
    ]
)
def test_get_server_implementation(cursor_return_version, server_implementation):
    """
    Test that server implementation are handled properly by get_server_implementation().
    """
    module = MagicMock()
    cursor = dummy_cursor_class(cursor_return_version)

    assert get_server_implementation(module, cursor) == server_implementation


def test_get_server_implementation_warns_on_mariadb():
    """Test that a deprecation warning is emitted when MariaDB is detected."""
    module = MagicMock()
    cursor = dummy_cursor_class('10.5.0-mariadb')

    get_server_implementation(module, cursor)

    module.warn.assert_called_once()
    assert 'MariaDB has been detected' in module.warn.call_args[0][0]
    assert '6.0.0' in module.warn.call_args[0][0]
    assert 'ansible.mariadb' in module.warn.call_args[0][0]


def test_get_server_implementation_no_warning_on_mysql():
    """Test that no warning is emitted when MySQL is detected."""
    module = MagicMock()
    cursor = dummy_cursor_class('8.0.0-mysql')

    get_server_implementation(module, cursor)

    module.warn.assert_not_called()


def test_mysql_connect_reuses_implicit_admin_connection():
    module = MagicMock()
    module.params = {'check_implicit_admin': True}
    connection = (MagicMock(), MagicMock())

    with patch(MYSQL_CONNECT_RAW_PATH, return_value=connection) as mysql_connect_raw_mock:
        assert mysql_connect(module, 'user', 'password', check_hostname=False) == connection

    mysql_connect_raw_mock.assert_called_once()
    assert mysql_connect_raw_mock.call_args[0][1:3] == ('root', '')
    assert mysql_connect_raw_mock.call_args[1]['check_hostname'] is False
    assert module.params['check_implicit_admin'] is True


def test_mysql_connect_falls_back_without_an_extra_implicit_admin_probe():
    module = MagicMock()
    module.params = {'check_implicit_admin': True}
    connection = (MagicMock(), MagicMock())

    with patch(MYSQL_CONNECT_RAW_PATH, side_effect=[Exception('access denied'), connection]) as mysql_connect_raw_mock:
        assert mysql_connect(module, 'user', 'password', check_hostname=True) == connection

    assert mysql_connect_raw_mock.call_count == 2
    assert mysql_connect_raw_mock.call_args_list[0][0][1:3] == ('root', '')
    assert mysql_connect_raw_mock.call_args_list[0][1]['check_hostname'] is True
    assert mysql_connect_raw_mock.call_args_list[1][0][1:3] == ('user', 'password')
    assert mysql_connect_raw_mock.call_args_list[1][1]['check_hostname'] is True
    assert module.params['check_implicit_admin'] is False


def test_mysql_connect_skips_implicit_admin_when_disabled():
    module = MagicMock()
    module.params = {'check_implicit_admin': False}
    connection = (MagicMock(), MagicMock())

    with patch(MYSQL_CONNECT_RAW_PATH, return_value=connection) as mysql_connect_raw_mock:
        assert mysql_connect(module, 'user', 'password', check_hostname=False) == connection

    mysql_connect_raw_mock.assert_called_once()
    assert mysql_connect_raw_mock.call_args[0][1:3] == ('user', 'password')
    assert mysql_connect_raw_mock.call_args[1]['check_hostname'] is False
    assert module.params['check_implicit_admin'] is False


class _DummyConnection:
    def cursor(self, **kwargs):
        return MagicMock()

    def close(self):
        pass

    def autocommit(self, value):
        pass


def _make_module():
    module = MagicMock()
    module.params = {
        'login_unix_socket': None,
        'login_host': 'localhost',
        'login_port': 3306,
        'check_implicit_admin': False,
    }
    return module


def _make_pymysql_driver(version='1.1.1', version_info=(1, 1, 1, 'final', 0)):
    driver = MagicMock()
    driver.__name__ = 'pymysql'
    driver.__version__ = version
    driver.version_info = version_info
    driver.cursors.DictCursor = object()
    driver.connect.return_value = _DummyConnection()
    return driver


def _make_mysqldb_driver(version_info=(2, 2, 0, 'final', 0)):
    driver = MagicMock()
    driver.__name__ = 'MySQLdb'
    driver.version_info = version_info
    driver.cursors.DictCursor = object()
    driver.connect.return_value = _DummyConnection()
    return driver


def _connect_with_driver(module, driver, cursor_param='cursor', **kwargs):
    with patch(MYSQL_MODULE_PATH + '.mysql_driver', driver), \
         patch(MYSQL_MODULE_PATH + '._mysql_cursor_param', cursor_param, create=True):
        return mysql_connect_raw(module, login_user='u', login_password='p', **kwargs)


def test_mysql_connect_raw_check_hostname_false_without_ssl_does_not_enable_ssl():
    module = _make_module()
    driver = _make_pymysql_driver()

    _connect_with_driver(module, driver, check_hostname=False)

    _, kwargs = driver.connect.call_args
    assert 'ssl' not in kwargs


def test_mysql_connect_raw_check_hostname_none_without_ssl_does_not_enable_ssl():
    module = _make_module()
    driver = _make_pymysql_driver()

    _connect_with_driver(module, driver, check_hostname=None)

    _, kwargs = driver.connect.call_args
    assert 'ssl' not in kwargs


def test_mysql_connect_raw_check_hostname_true_without_ssl_enables_ssl():
    module = _make_module()
    driver = _make_pymysql_driver()

    _connect_with_driver(module, driver, check_hostname=True)

    _, kwargs = driver.connect.call_args
    assert kwargs['ssl'] == {'check_hostname': True}


@pytest.mark.parametrize(
    'ssl_kwargs,expected_ssl',
    [
        ({'ssl_ca': '/ca.pem'}, {'ca': '/ca.pem', 'check_hostname': False}),
        ({'ssl_cert': '/cert.pem'}, {'cert': '/cert.pem', 'check_hostname': False}),
        ({'ssl_key': '/key.pem'}, {'key': '/key.pem', 'check_hostname': False}),
    ],
)
def test_mysql_connect_raw_check_hostname_false_with_ssl_params_disables_hostname_check(ssl_kwargs, expected_ssl):
    module = _make_module()
    driver = _make_pymysql_driver()

    _connect_with_driver(module, driver, check_hostname=False, **ssl_kwargs)

    _, kwargs = driver.connect.call_args
    assert kwargs['ssl'] == expected_ssl


def test_mysql_connect_raw_ssl_ca_with_check_hostname_none():
    module = _make_module()
    driver = _make_pymysql_driver()

    _connect_with_driver(module, driver, ssl_ca='/ca.pem', check_hostname=None)

    _, kwargs = driver.connect.call_args
    assert kwargs['ssl'] == {'ca': '/ca.pem'}


def test_mysql_connect_raw_check_hostname_true_with_ssl_ca():
    module = _make_module()
    driver = _make_pymysql_driver()

    _connect_with_driver(module, driver, ssl_ca='/ca.pem', check_hostname=True)

    _, kwargs = driver.connect.call_args
    assert kwargs['ssl'] == {'ca': '/ca.pem', 'check_hostname': True}


def test_mysql_connect_raw_check_hostname_false_with_config_file_ssl(tmp_path):
    cnf = tmp_path / 'my.cnf'
    cnf.write_text('[client]\nssl-ca = /etc/mysql/ca.pem\n')
    module = _make_module()
    driver = _make_pymysql_driver()

    _connect_with_driver(module, driver, config_file=str(cnf), check_hostname=False)

    _, kwargs = driver.connect.call_args
    assert kwargs['ssl'] == {'check_hostname': False}


def test_mysql_connect_raw_check_hostname_false_with_config_file_without_ssl(tmp_path):
    cnf = tmp_path / 'my.cnf'
    cnf.write_text('[client]\nuser = root\n')
    module = _make_module()
    driver = _make_pymysql_driver()

    _connect_with_driver(module, driver, config_file=str(cnf), check_hostname=False)

    _, kwargs = driver.connect.call_args
    assert 'ssl' not in kwargs


@pytest.mark.parametrize(
    'extra_kwargs',
    [
        {'ssl_ca': '/ca.pem', 'check_hostname': False},
        {'check_hostname': True},
    ],
)
def test_mysql_connect_raw_check_hostname_old_pymysql_fails(extra_kwargs):
    module = _make_module()
    module.fail_json.side_effect = SystemExit(1)
    driver = _make_pymysql_driver(version='0.7.10', version_info=(0, 7, 10, 'final', 0))

    with pytest.raises(SystemExit):
        _connect_with_driver(module, driver, **extra_kwargs)

    module.fail_json.assert_called_once_with(
        msg='To use check_hostname, pymysql >= 0.7.11 is required on the target host'
    )


def test_mysql_connect_raw_check_hostname_false_without_ssl_old_pymysql_succeeds():
    module = _make_module()
    driver = _make_pymysql_driver(version='0.7.10', version_info=(0, 7, 10, 'final', 0))

    _connect_with_driver(module, driver, check_hostname=False)

    module.fail_json.assert_not_called()
    _, kwargs = driver.connect.call_args
    assert 'ssl' not in kwargs


def test_mysql_connect_raw_mysqldb_check_hostname_false_without_ssl_omits_ssl():
    module = _make_module()
    driver = _make_mysqldb_driver()

    _connect_with_driver(module, driver, cursor_param='cursorclass', check_hostname=False)

    module.fail_json.assert_not_called()
    _, kwargs = driver.connect.call_args
    assert 'ssl' not in kwargs


def test_mysql_connect_raw_mysqldb_check_hostname_false_with_ssl_ca_omits_check_hostname():
    module = _make_module()
    driver = _make_mysqldb_driver()

    _connect_with_driver(module, driver, cursor_param='cursorclass', ssl_ca='/ca.pem', check_hostname=False)

    module.fail_json.assert_not_called()
    _, kwargs = driver.connect.call_args
    assert kwargs['ssl'] == {'ca': '/ca.pem'}
