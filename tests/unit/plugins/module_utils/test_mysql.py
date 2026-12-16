from __future__ import (absolute_import, division, print_function)

__metaclass__ = type

import pytest
from unittest.mock import MagicMock, patch

from ansible_collections.ansible.mysql.plugins.module_utils.mysql import (
    get_server_implementation,
    get_server_version,
    mysql_connect,
)
from ..utils import dummy_cursor_class

MYSQL_CONNECT_RAW_PATH = 'ansible_collections.ansible.mysql.plugins.module_utils.mysql.mysql_connect_raw'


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

    with patch(MYSQL_CONNECT_RAW_PATH, return_value=connection) as mysql_connect_raw:
        assert mysql_connect(module, 'user', 'password') == connection

    mysql_connect_raw.assert_called_once()
    assert mysql_connect_raw.call_args[0][1:3] == ('root', '')
    assert module.params['check_implicit_admin'] is True


def test_mysql_connect_falls_back_without_an_extra_implicit_admin_probe():
    module = MagicMock()
    module.params = {'check_implicit_admin': True}
    connection = (MagicMock(), MagicMock())

    with patch(MYSQL_CONNECT_RAW_PATH, side_effect=[Exception('access denied'), connection]) as mysql_connect_raw:
        assert mysql_connect(module, 'user', 'password') == connection

    assert mysql_connect_raw.call_count == 2
    assert mysql_connect_raw.call_args_list[0][0][1:3] == ('root', '')
    assert mysql_connect_raw.call_args_list[1][0][1:3] == ('user', 'password')
    assert module.params['check_implicit_admin'] is False


def test_mysql_connect_skips_implicit_admin_when_disabled():
    module = MagicMock()
    module.params = {'check_implicit_admin': False}
    connection = (MagicMock(), MagicMock())

    with patch(MYSQL_CONNECT_RAW_PATH, return_value=connection) as mysql_connect_raw:
        assert mysql_connect(module, 'user', 'password') == connection

    mysql_connect_raw.assert_called_once()
    assert mysql_connect_raw.call_args[0][1:3] == ('user', 'password')
    assert module.params['check_implicit_admin'] is False
