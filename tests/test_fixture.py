"""Tests of the blog fixture itself."""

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
