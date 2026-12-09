# -*- coding: utf-8 -*-
# Copyright: (c) 2020, Andrew Klychkov (@Andersson007) <andrew.a.klychkov@gmail.com>

from __future__ import (absolute_import, division, print_function)
__metaclass__ = type

import pytest

from ansible_collections.ansible.mysql.plugins.module_utils.implementations.mariadb.replication import uses_replica_terminology
from ..utils import dummy_cursor_class


@pytest.mark.parametrize(
    'f_output,c_output',
    [
        (False, '10.5.0-mariadb'),
        (True, '10.5.1-mariadb'),
        (True, '10.6.0-mariadb'),
        (True, '11.5.1-mariadb'),
    ]
)
def test_uses_replica_terminology(f_output, c_output):
    cursor = dummy_cursor_class(c_output)
    assert uses_replica_terminology(cursor) == f_output
