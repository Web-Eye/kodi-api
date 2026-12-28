# -*- coding: utf-8 -*-
# Copyright 2026 WebEye

from pythonping import ping
from io import StringIO

class Ping:

    @staticmethod
    def is_server_up(host):
        _stdOut = StringIO()
        ping(target=host, count=1, timeout=1, verbose=True, out=_stdOut)
        line = _stdOut.getvalue().strip()
        return line != 'Request timed out'