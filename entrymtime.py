# coding: utf-8
"""
entrymtime.py

This plugin provides to overwrite entry's mtime using metadata.

Put an ``#entrymtime`` line in the metadata of an entry, which are the
lines that start with ``#`` right after the title::

    The title of the entry
    #entrymtime 2020-01-02 03:04:05
    <p>The body of the entry</p>

A date without a time zone is in the local time of the server.  A date
with one, like ``2020-01-02T03:04:05+09:00``, is that moment.

With ``python-dateutil`` installed, the date can be in any format that
``dateutil.parser`` reads.  Without it, the date has to be in ISO 8601
format, as in the examples above.

An entry whose date cannot be read keeps the time of its file, and a
warning goes to the log.
"""

__author__ = "Junji NAKANISHI <jun-g@daemonfreaks.com>"
__version__ = "0.2.20261209"
__url__ = "https://github.com/daemonfreaks/pyblosxom-plugins"

import datetime
import os
import re
import stat
import time

from Pyblosxom import tools

try:
    from dateutil import parser

    _dateutil_is_installed = True
except ImportError:
    _dateutil_is_installed = False

_regexp = re.compile(r"^#entrymtime\s+(.*)$")


def verify_installation(request):
    if not _dateutil_is_installed:
        print("python-dateutil is not installed.  The dates of #entrymtime "
              "have to be in ISO 8601 format (2020-01-02 03:04:05); "
              "entries with dates in other formats keep the time of "
              "their files.")
    return True


def _metadata_value(lines):
    """
    Returns the value of the #entrymtime line in the metadata of an
    entry, or None.  The metadata are the lines that start with # right
    after the title.
    """
    for line in lines[1:]:
        if not line.startswith("#"):
            break
        m = _regexp.match(line.rstrip("\r\n"))
        if m:
            return m.group(1).strip()
    return None


def _timestamp(value):
    """
    Returns the date ``value`` in seconds since the epoch.  Raises
    ValueError or OverflowError if it cannot be read.
    """
    if _dateutil_is_installed:
        dt = parser.parse(value)
    else:
        dt = datetime.datetime.fromisoformat(value)
    if dt.tzinfo is not None:
        return dt.timestamp()
    # no time zone: the local time of the server
    return time.mktime(dt.timetuple())


def cb_filestat(args):
    request = args["request"]
    config = request.get_configuration()
    filename = os.path.join(config["datadir"], args["filename"])

    # replaces bytes that are not valid in blog_encoding, as Pyblosxom
    # does when it reads the entry
    value = _metadata_value(tools.read_entry_lines(filename, request))
    if value is None:
        return args

    try:
        timestamp = _timestamp(value)
    except (ValueError, OverflowError):
        # one bad date must not break every page that lists the entry
        tools.get_logger().warning(
            "entrymtime: cannot read the date %r in %s; the entry keeps "
            "the time of its file", value, filename)
        return args

    mtime = list(args["mtime"])
    mtime[stat.ST_MTIME] = timestamp
    args["mtime"] = tuple(mtime)
    return args
