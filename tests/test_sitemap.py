import xml.etree.ElementTree as ET

import pytest

NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"


def locs(result):
    """The <loc> values of the sitemap, as an XML parser reads them."""
    root = ET.fromstring(result.body)
    assert root.tag == NS + "urlset"
    return [url.find(NS + "loc").text for url in root.findall(NS + "url")]


def test_sitemap_xml_lists_the_entries(blog):
    blog.write_entry("first.txt")
    blog.write_entry("cat/second.txt")

    result = blog.render("/sitemap.xml", load_plugins=["sitemap"])

    assert result.status == "200 OK"
    assert result.body.startswith('<?xml version="1.0" encoding="utf-8"?>')
    assert "<loc>http://example.com/blog/first.html</loc>" in result.body
    assert "<loc>http://example.com/blog/cat/second.html</loc>" in result.body


def test_other_paths_are_left_to_pyblosxom(blog):
    blog.write_entry("first.txt")

    result = blog.render("/", load_plugins=["sitemap"])

    assert result.status == "200 OK"
    assert "<urlset" not in result.body
    assert "<h2>First post</h2>" in result.body


def test_entries_are_listed_in_the_order_of_their_paths(blog):
    for name in ("b.txt", "a/z.txt", "c.txt", "a/b.txt"):
        blog.write_entry(name)

    result = blog.render("/sitemap.xml", load_plugins=["sitemap"])

    assert locs(result) == ["http://example.com/blog/a/b.html",
                            "http://example.com/blog/a/z.html",
                            "http://example.com/blog/b.html",
                            "http://example.com/blog/c.html"]


def test_lastmod_is_the_time_of_the_entry_in_utc(blog):
    blog.write_entry("first.txt", mtime=1600000000)

    result = blog.render("/sitemap.xml", load_plugins=["sitemap"])

    assert "<lastmod>2020-09-13T12:26:40Z</lastmod>" in result.body


def test_path_is_percent_encoded(blog):
    blog.write_entry("my cat/a&b 100%.txt")

    result = blog.render("/sitemap.xml", load_plugins=["sitemap"])

    assert ("<loc>http://example.com/blog/my%20cat/a%26b%20100%25.html</loc>"
            in result.body)


def test_non_ascii_names_are_percent_encoded_as_utf8(blog):
    blog.write_entry("日記/今日.txt")

    result = blog.render("/sitemap.xml", load_plugins=["sitemap"])

    assert locs(result) == [("http://example.com/blog/"
                             "%E6%97%A5%E8%A8%98/%E4%BB%8A%E6%97%A5.html")]


def test_name_that_blog_encoding_cannot_encode(blog):
    # Pyblosxom encodes the body in blog_encoding, and EUC-JP has no
    # emoji; the body must not contain one
    blog.write_entry("\U0001F600.txt")

    result = blog.render("/sitemap.xml", load_plugins=["sitemap"],
                         blog_encoding="euc-jp")

    result.body.encode("euc-jp")
    assert locs(result) == ["http://example.com/blog/%F0%9F%98%80.html"]


def test_base_url_is_escaped_for_xml(blog):
    blog.write_entry("first.txt")

    result = blog.render("/sitemap.xml", load_plugins=["sitemap"],
                         base_url="http://example.com/a&b")

    assert "<loc>http://example.com/a&amp;b/first.html</loc>" in result.body
    assert locs(result) == ["http://example.com/a&b/first.html"]


def test_content_type_names_the_encoding(blog):
    blog.write_entry("first.txt")

    result = blog.render("/sitemap.xml", load_plugins=["sitemap"])

    assert result.headers["Content-type"] == "application/xml; charset=utf-8"


def test_blog_encoding_is_declared(blog):
    # Pyblosxom encodes the body in blog_encoding
    blog.write_entry("first.txt")

    result = blog.render("/sitemap.xml", load_plugins=["sitemap"],
                         blog_encoding="euc-jp")

    assert result.headers["Content-type"] == "application/xml; charset=euc-jp"
    assert result.body.startswith('<?xml version="1.0" encoding="euc-jp"?>')


def test_sitemap_url_sets_the_path(blog):
    blog.write_entry("first.txt")

    moved = blog.render("/map.xml", load_plugins=["sitemap"],
                        sitemap_url="/map.xml")
    default = blog.render("/sitemap.xml", load_plugins=["sitemap"],
                          sitemap_url="/map.xml")

    assert locs(moved) == ["http://example.com/blog/first.html"]
    assert "<urlset" not in default.body


def test_a_bad_sitemap_url_serves_no_sitemap(blog):
    blog.write_entry("first.txt")

    result = blog.render("sitemap.xml", load_plugins=["sitemap"],
                         sitemap_url="sitemap.xml")

    assert "<urlset" not in result.body


def test_blog_without_entries_gives_an_empty_sitemap(blog):
    result = blog.render("/sitemap.xml", load_plugins=["sitemap"])

    assert result.status == "200 OK"
    assert locs(result) == []


class FakeRequest:
    def __init__(self, config):
        self._config = config

    def get_configuration(self):
        return self._config


def load_sitemap(blog):
    blog.write_entry("first.txt")
    blog.render("/sitemap.xml", load_plugins=["sitemap"])
    import sitemap
    return sitemap


def test_verify_installation(blog):
    sitemap = load_sitemap(blog)

    assert sitemap.verify_installation(FakeRequest({}))
    assert sitemap.verify_installation(
        FakeRequest({"sitemap_url": "/map.xml"}))


@pytest.mark.parametrize("value", ["sitemap.xml", "", None, 1])
def test_verify_installation_reports_a_bad_sitemap_url(blog, value, capsys):
    sitemap = load_sitemap(blog)

    ok = sitemap.verify_installation(FakeRequest({"sitemap_url": value}))

    assert not ok
    assert "sitemap_url" in capsys.readouterr().out


@pytest.mark.parametrize("value", ["/blog", "", "example.com/blog"])
def test_verify_installation_reports_a_base_url_that_is_not_absolute(
        blog, value, capsys):
    # the sitemap protocol wants absolute URLs
    sitemap = load_sitemap(blog)

    ok = sitemap.verify_installation(FakeRequest({"base_url": value}))

    assert not ok
    assert "base_url" in capsys.readouterr().out


@pytest.mark.parametrize("value", ["http://example.com/blog",
                                   "https://example.com"])
def test_verify_installation_accepts_an_absolute_base_url(blog, value):
    sitemap = load_sitemap(blog)

    assert sitemap.verify_installation(FakeRequest({"base_url": value}))
