"""Tests of the blog fixture itself."""

import os

import pytest


def test_each_request_loads_only_its_own_plugins(blog):
    blog.write_entry("first.txt")

    with_ogp = blog.render("/", load_plugins=["ogp"])
    without = blog.render("/")
    with_ogp_again = blog.render("/", load_plugins=["ogp"])

    assert "og:type" in with_ogp.body
    assert "og:type" not in without.body
    assert "og:type" in with_ogp_again.body


def test_each_request_imports_the_plugin_afresh(blog):
    blog.write_entry("first.txt")

    blog.render("/", load_plugins=["ogp"])
    import ogp
    ogp._TAG_TEMPLATE = "changed by a test"
    result = blog.render("/", load_plugins=["ogp"])

    assert "changed by a test" not in result.body
    assert "og:type" in result.body


def test_a_plugin_that_fails_to_import_fails_the_test(blog):
    blog.write_entry("first.txt")
    blog.write_plugin("broken_plugin", "import no_such_module\n")

    with pytest.raises(AssertionError, match="broken_plugin"):
        blog.render("/", load_plugins=["broken_plugin"])


def test_a_plugin_written_by_the_test_is_loaded(blog):
    blog.write_entry("first.txt")
    blog.write_plugin("sets_recent", """
def cb_prepare(args):
    args["request"].get_data()["recent"] = "set by the test plugin"
""")

    result = blog.render("/", load_plugins=["sets_recent"])

    assert "set by the test plugin" in result.body


LOGS_A_WARNING = """
from Pyblosxom import tools


def cb_prepare(args):
    tools.get_logger().warning("warning from the test plugin")
"""


def test_log_file_of_a_test_gets_only_its_own_messages(blog, tmp_path):
    blog.write_entry("first.txt")
    blog.write_plugin("logs_a_warning", LOGS_A_WARNING)
    first, second = tmp_path / "first.log", tmp_path / "second.log"

    blog.render("/", load_plugins=["logs_a_warning"], log_file=str(first))
    blog.render("/", load_plugins=["logs_a_warning"], log_file=str(second))

    assert first.read_text().count("warning from the test plugin") == 1
    assert second.read_text().count("warning from the test plugin") == 1


SHOWS_THE_FORM = """
def cb_prepare(args):
    request = args["request"]
    request.get_data()["recent"] = "%s %s" % (
        request.get_http()["REQUEST_METHOD"],
        request.get_form()["name"].value)
"""


def test_a_post_reaches_the_plugins(blog):
    blog.write_entry("first.txt")
    blog.write_plugin("shows_the_form", SHOWS_THE_FORM)

    result = blog.render("/", load_plugins=["shows_the_form"],
                         post={"name": "値 1"})

    assert "POST 値 1" in result.body


def test_a_written_comment_is_one_the_comments_plugin_reads(blog):
    blog.write_entry("cat/first.txt")
    blog.write_template("html", "comment-story", "")
    blog.write_template("html", "comment",
                        "<p>$(cmt_author): $(cmt_description)</p>\n")

    path = blog.write_comment("cat/first.txt", "1500000000.0",
                              author="Alice", description="Nice post")
    result = blog.render("/cat/first.html",
                         load_plugins=["Pyblosxom.plugins.comments"])

    assert path == os.path.join(blog.datadir, "comments", "cat",
                                "first-1500000000.0.cmt")
    assert "Alice" in result.body
    assert "Nice post" in result.body
