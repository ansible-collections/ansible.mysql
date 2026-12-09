from __future__ import (absolute_import, division, print_function)

__metaclass__ = type


class dummy_cursor_class():
    """Dummy class for returning an answer for SELECT VERSION().

    Rows are returned as dictionaries, like real DictCursor objects do.
    """
    def __init__(self, output):
        self.output = output

    def execute(self, query):
        pass

    def fetchone(self):
        return {'version': self.output}
