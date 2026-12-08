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


def test_a_plugin_that_fails_to_import_fails_the_test(blog, tmp_path):
    blog.write_entry("first.txt")
    plugin_dir = tmp_path / "plugins"
    plugin_dir.mkdir()
    (plugin_dir / "broken_plugin.py").write_text("import no_such_module\n")

    with pytest.raises(AssertionError, match="broken_plugin"):
        blog.render("/", plugin_dirs=[str(plugin_dir)],
                    load_plugins=["broken_plugin"])
