# -*- coding: utf-8 -*-
# Copyright: (c) 2020, Andrew Klychkov (@Andersson007) <andrew.a.klychkov@gmail.com>

from __future__ import (absolute_import, division, print_function)
__metaclass__ = type

import pytest

from ansible_collections.ansible.mysql.plugins.module_utils.implementations.mysql.replication import uses_replica_terminology
from ..utils import dummy_cursor_class


@pytest.mark.parametrize(
    'f_output,c_output',
    [
        (False, '5.5.1-mysql'),
        (False, '5.7.0-mysql'),
        (False, '8.0.0-mysql'),
        (False, '8.0.11-mysql'),
        (False, '8.0.21-mysql'),
        (True, '8.0.22-mysql'),
        (True, '8.1.2-mysql'),
        (True, '9.0.0-mysql'),
    ]
)
def test_uses_replica_terminology(f_output, c_output):
    cursor = dummy_cursor_class(c_output)
    assert uses_replica_terminology(cursor) == f_output
