# -*- coding: utf-8 -*-

from __future__ import (absolute_import, division, print_function)
__metaclass__ = type

import pytest

from ansible_collections.ansible.mysql.plugins.module_utils.implementations.mariadb.user import (
    server_supports_mysql_native_password,
    supports_identified_by_password,
)
from ..utils import dummy_cursor_class


@pytest.mark.parametrize(
    'function_return,cursor_output',
    [
        (True, '10.5.0-mariadb'),
        (True, '10.5.1-mariadb'),
        (True, '10.6.0-mariadb'),
        (True, '11.5.1-mariadb'),
    ]
)
def test_supports_identified_by_password(function_return, cursor_output):
    """
    Tests whether 'CREATE USER %s@%s IDENTIFIED BY PASSWORD %s' is supported,
    which is currently supported by everything besides MySQL >= 8.0.
    """
    cursor = dummy_cursor_class(cursor_output)
    assert supports_identified_by_password(cursor) == function_return


@pytest.mark.parametrize(
    'cursor_output,function_return',
    [
        ('10.5.0-mariadb', True),
        ('10.6.0-mariadb', True),
        ('11.5.1-mariadb', True),
    ]
)
def test_server_supports_mysql_native_password(cursor_output, function_return):
    cursor = dummy_cursor_class(cursor_output)
    assert server_supports_mysql_native_password(cursor) == function_return
