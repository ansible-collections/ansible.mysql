# -*- coding: utf-8 -*-

# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import (absolute_import, division, print_function)
__metaclass__ = type

from ansible_collections.ansible.mysql.plugins.module_utils.version import LooseVersion
from ansible_collections.ansible.mysql.plugins.module_utils.mysql import get_server_version


def use_old_user_mgmt(cursor):
    version = get_server_version(cursor)

    return LooseVersion(version) < LooseVersion("10.2")


def supports_identified_by_password(cursor):
    return True


def server_supports_mysql_native_password(cursor):
    # MariaDB still supports mysql_native_password and SHA1().
    return True


def server_supports_alter_user(cursor):
    version = get_server_version(cursor)

    return LooseVersion(version) >= LooseVersion("10.2")


def server_supports_password_expire(cursor):
    version = get_server_version(cursor)

    return LooseVersion(version) >= LooseVersion("10.4.3")


def get_tls_requires(cursor, user, host):
    """Get user TLS requirements.
    Reads directly from mysql.user table allowing for a more
    readable code.

    Args:
        cursor (cursor): DB driver cursor object.
        user (str): User name.
        host (str): User host name.

    Returns: Dictionary containing current TLS required
    """
    tls_requires = dict()

    query = ('SELECT ssl_type, ssl_cipher, x509_issuer, x509_subject '
             'FROM mysql.user WHERE User = %s AND Host = %s')
    cursor.execute(query, (user, host))
    res = cursor.fetchone()

    if res is None:
        return None

    # When user don't require SSL, res values are: ('', '', '', '')
    if not any(res.values()):
        return None

    if res['ssl_type'] == 'ANY':
        tls_requires['SSL'] = None

    if res['ssl_type'] == 'X509':
        tls_requires['X509'] = None

    if res['ssl_cipher']:
        tls_requires['CIPHER'] = res['ssl_cipher']

    if res['x509_issuer']:
        tls_requires['ISSUER'] = res['x509_issuer']

    if res['x509_subject']:
        tls_requires['SUBJECT'] = res['x509_subject']
    return tls_requires
