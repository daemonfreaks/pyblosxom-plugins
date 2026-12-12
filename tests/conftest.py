"""
A small blog on disk, and a way to take a request through Pyblosxom
with the plugins of this repository loaded.
"""

import glob
import html
import io
import locale
import logging
import os
import sys
import time
from urllib.parse import urlencode

import pytest
from Pyblosxom import plugin_utils, tools
from Pyblosxom.pyblosxom import Pyblosxom

# The plugins are the .py files in the root of the repository.
PLUGIN_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLUGIN_NAMES = [os.path.splitext(os.path.basename(path))[0]
                for path in glob.glob(os.path.join(PLUGIN_DIR, "*.py"))]

# The templates print the variables that the plugins set, each in a
# place that a test can find.
TEMPLATES = {
    "html": {
        "content_type": "text/html",
        "head": "<html><head>\n"
                "<title>$(blog_title) $(entry_title)</title>\n"
                "$(ogp_tag)\n"
                "</head><body>\n"
                "<div id=\"recent\">$(recent)</div>\n",
        "story": "<div class=\"story\"><h2>$(title)</h2>\n"
                 "<span class=\"date\">$(yr)-$(mo_num)-$(da)</span>\n"
                 "$(body)</div>\n",
        "foot": "</body></html>\n",
    },
    "sp": {
        "content_type": "text/html",
        "head": "<html><body class=\"sp\">\n",
        "story": "<div class=\"story\"><h2>$(title)</h2>$(body)</div>\n",
        "foot": "</body></html>\n",
    },
}


def forget_log_handlers():
    """
    Pyblosxom adds a handler to a logger the first time something is
    logged to a log file, and keeps a note of it in tools for the life
    of the process.  Takes those handlers off again and closes their
    files.  Handlers of other classes, such as the ones pytest adds,
    are left alone.
    """
    for key in list(tools._loghandler_registry):
        logger = logging.getLogger(key.split("|", 1)[1])
        for handler in list(logger.handlers):
            if type(handler) in (logging.FileHandler, logging.StreamHandler):
                logger.removeHandler(handler)
                handler.close()
        for log_filter in list(logger.filters):
            if type(log_filter) is tools.LogFilter:
                logger.removeFilter(log_filter)
    tools._loghandler_registry.clear()


class Result:
    def __init__(self, status, headers, body):
        self.status = status
        self.headers = headers
        self.body = body


class Blog:
    def __init__(self, root, monkeypatch):
        self._monkeypatch = monkeypatch
        self.datadir = os.path.join(root, "entries")
        self.flavourdir = os.path.join(root, "flavours")
        self.plugindir = os.path.join(root, "plugins")
        self._test_plugins = []
        os.makedirs(self.datadir)
        os.makedirs(self.plugindir)
        for taste, templates in TEMPLATES.items():
            for name, text in templates.items():
                self.write_template(taste, name, text)

    def write_template(self, taste, name, text):
        path = os.path.join(self.flavourdir, taste + ".flav", name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

    def write_entry(self, filename, title="First post",
                    body="<p>Hello there</p>", metadata=(), mtime=None):
        """
        Writes an entry file: the title, the "#name value" metadata
        lines, then the body.  ``mtime`` (seconds since the epoch) sets
        the modification time of the file.
        """
        path = os.path.join(self.datadir, filename)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        lines = [title, *metadata, body]
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        if mtime is not None:
            os.utime(path, (mtime, mtime))
        return path

    def write_entry_bytes(self, filename, data, mtime=None):
        """
        Writes an entry file from bytes, for files that are not valid
        text in the encoding of the blog.
        """
        path = os.path.join(self.datadir, filename)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(data)
        if mtime is not None:
            os.utime(path, (mtime, mtime))
        return path

    def write_comment(self, entry_filename, pub_date, author="Alice",
                      title="A comment", description="Nice post", link="",
                      comment_dir=None, ext="cmt", raw=None):
        """
        Writes a comment file for the entry, as
        Pyblosxom.plugins.comments stores one, and returns its path:
        ``<comment_dir>/<path of the entry without the
        extension>-<pub_date>.<ext>``.  ``pub_date`` is the time of the
        comment in seconds since the epoch, as a string
        (``"1500000000.0"``).  ``comment_dir`` is ``comments`` in the
        datadir unless it is given.  ``raw`` is written as the whole
        content of the file, for a file that is not a comment.
        """
        if comment_dir is None:
            comment_dir = os.path.join(self.datadir, "comments")
        name = os.path.splitext(entry_filename)[0]
        path = os.path.join(comment_dir, "%s-%s.%s" % (name, pub_date, ext))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if raw is None:
            fields = [("title", title), ("author", author), ("link", link),
                      ("description", description), ("pubDate", pub_date),
                      ("source", "")]
            items = "".join("<%s>%s</%s>\n" % (key, html.escape(value), key)
                            for key, value in fields)
            raw = ('<?xml version="1.0" encoding="utf-8"?>\n'
                   '<item>\n%s</item>\n' % items)
        with open(path, "w", encoding="utf-8") as f:
            f.write(raw)
        return path

    def write_plugin(self, name, source):
        """
        Writes a plugin for the test into a directory of its own, which
        is in plugin_dirs next to the plugins of the repository.  Name
        it in ``load_plugins`` to load it.
        """
        path = os.path.join(self.plugindir, name + ".py")
        with open(path, "w", encoding="utf-8") as f:
            f.write(source)
        self._test_plugins.append(name)
        return path

    def _start_like_a_new_process(self):
        """
        Pyblosxom loads the plugins once for the process and keeps them
        in plugin_utils, and Python keeps the imported plugin modules
        with their globals.  Forgets both, so that the next request
        imports the plugins named in its own load_plugins afresh.
        monkeypatch puts everything back after the test.  The log
        handlers are forgotten too, so that the next request logs to
        its own log_file only.
        """
        forget_log_handlers()
        self._monkeypatch.setattr(plugin_utils, "plugins", [])
        self._monkeypatch.setattr(plugin_utils, "callbacks", {})
        self._monkeypatch.setattr(plugin_utils, "bad_plugins", [])
        for name in PLUGIN_NAMES + self._test_plugins:
            self._monkeypatch.delitem(sys.modules, name, raising=False)

    def render(self, path_info="/", query_string="", cookie=None,
               load_plugins=(), post=None, **config):
        """
        Takes a request through Pyblosxom with the plugins named in
        ``load_plugins`` and returns the status, the headers and the
        body.  It is a GET request, or with ``post`` (a dict of form
        fields) a POST of that form.  Other keyword arguments are added
        to the configuration.

        Every call starts with no plugin loaded, as a new process would.
        """
        self._start_like_a_new_process()
        config.setdefault("datadir", self.datadir)
        config.setdefault("flavourdir", self.flavourdir)
        config.setdefault("blog_title", "Test blog")
        config.setdefault("base_url", "http://example.com/blog")
        config.setdefault("plugin_dirs", [PLUGIN_DIR, self.plugindir])
        config.setdefault("load_plugins", list(load_plugins))
        environ = {"REQUEST_METHOD": "GET",
                   "PATH_INFO": path_info,
                   "QUERY_STRING": query_string,
                   "HTTP_HOST": "example.com",
                   "wsgi.url_scheme": "http",
                   "wsgi.input": io.BytesIO()}
        if post is not None:
            form = urlencode(post).encode("utf-8")
            environ.update({
                "REQUEST_METHOD": "POST",
                "CONTENT_TYPE": "application/x-www-form-urlencoded",
                "CONTENT_LENGTH": str(len(form)),
                "wsgi.input": io.BytesIO(form)})
        if cookie is not None:
            environ["HTTP_COOKIE"] = cookie
        p = Pyblosxom(config, environ)
        p.run()
        # Pyblosxom goes on without a plugin that fails to import (run()
        # is what imports them); a test must not pass or fail because
        # of that.
        assert not plugin_utils.bad_plugins, plugin_utils.bad_plugins
        response = p.get_response()
        response.seek(0)
        return Result(response.status, dict(response.get_headers()),
                      response.read())


@pytest.fixture
def blog(tmp_path, monkeypatch):
    # A request replaces what the tools module holds (the configuration
    # and the month names of the locale), adds plugin_dirs to sys.path
    # and sets the locale when the configuration has one.  Blog.render
    # takes care of the plugins.
    for name in ("_config", "month2num", "num2month", "MONTHS"):
        monkeypatch.setattr(tools, name, getattr(tools, name))
    monkeypatch.setattr(sys, "path", list(sys.path))
    saved_locale = locale.setlocale(locale.LC_ALL)
    forget_log_handlers()
    yield Blog(str(tmp_path), monkeypatch)
    forget_log_handlers()
    locale.setlocale(locale.LC_ALL, saved_locale)


@pytest.fixture
def set_timezone():
    """
    Returns a function that sets the local time zone of the process,
    for example ``set_timezone("Asia/Tokyo")``.  The time zone is put
    back after the test.
    """
    saved = os.environ.get("TZ")

    def set_timezone(name):
        os.environ["TZ"] = name
        time.tzset()

    yield set_timezone
    if saved is None:
        os.environ.pop("TZ", None)
    else:
        os.environ["TZ"] = saved
    time.tzset()
