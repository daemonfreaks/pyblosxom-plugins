import pytest


def test_cookie_selects_the_sp_flavour(blog):
    blog.write_entry("first.txt")

    result = blog.render("/", cookie="mode=sp", load_plugins=["sp"])

    assert result.status == "200 OK"
    assert '<body class="sp">' in result.body


def test_flav_sp_selects_the_sp_flavour_and_sets_the_cookie(blog):
    blog.write_entry("first.txt")

    result = blog.render("/", query_string="flav=sp", load_plugins=["sp"])

    assert result.status == "200 OK"
    assert '<body class="sp">' in result.body
    assert result.headers["Set-Cookie"] == "mode=sp; path=/;"


def test_without_the_cookie_the_flavour_is_html(blog):
    blog.write_entry("first.txt")

    result = blog.render("/", load_plugins=["sp"])

    assert result.status == "200 OK"
    assert '<body class="sp">' not in result.body
    assert "Set-Cookie" not in result.headers


def test_entry_page_with_the_cookie_is_shown_in_the_sp_flavour(blog):
    # the links of the blog end in .html
    blog.write_entry("first.txt")

    result = blog.render("/first.html", cookie="mode=sp", load_plugins=["sp"])

    assert result.status == "200 OK"
    assert '<body class="sp">' in result.body


def test_cookie_among_other_cookies(blog):
    blog.write_entry("first.txt")

    result = blog.render("/", cookie="a=b; mode=sp; c=d", load_plugins=["sp"])

    assert '<body class="sp">' in result.body


def test_another_value_of_the_cookie_is_ignored(blog):
    blog.write_entry("first.txt")

    result = blog.render("/", cookie="mode=pc", load_plugins=["sp"])

    assert result.status == "200 OK"
    assert '<body class="sp">' not in result.body


def test_flav_html_selects_html_and_expires_the_cookie(blog):
    blog.write_entry("first.txt")

    result = blog.render("/", query_string="flav=html", cookie="mode=sp",
                         load_plugins=["sp"])

    assert result.status == "200 OK"
    assert '<body class="sp">' not in result.body
    assert result.headers["Set-Cookie"] == (
        "mode=sp; path=/; expires=Mon, 01-Jan-2001 00:00:00 GMT;")


# issue 36: the cookie is for pages in the default flavour only


def test_cookie_does_not_change_a_feed_asked_for_by_its_extension(blog):
    blog.write_entry("first.txt")

    result = blog.render("/index.rss", cookie="mode=sp", load_plugins=["sp"])

    assert result.status == "200 OK"
    assert "<rss" in result.body
    assert '<body class="sp">' not in result.body


def test_cookie_does_not_change_a_flavour_asked_for_with_flav(blog):
    blog.write_entry("first.txt")

    result = blog.render("/", query_string="flav=rss", cookie="mode=sp",
                         load_plugins=["sp"])

    assert result.status == "200 OK"
    assert "<rss" in result.body
    assert "Set-Cookie" not in result.headers


@pytest.mark.parametrize("path", ["/first.rss", "/cat/index.rss",
                                  "/cat/second.rss", "/2020/index.rss"])
def test_cookie_does_not_change_other_pages_asked_for_as_a_feed(blog, path):
    blog.write_entry("first.txt", mtime=1600000000)
    blog.write_entry("cat/second.txt", mtime=1600000000)

    result = blog.render(path, cookie="mode=sp", load_plugins=["sp"])

    assert result.status == "200 OK"
    assert "<rss" in result.body


# What Pyblosxom.plugins.tags does for /tag/name.rss: it takes the
# flavour from the extension while it answers filelist.
SETS_FLAVOUR_IN_FILELIST = '''
from Pyblosxom.blosxom import blosxom_file_list_handler


def cb_filelist(args):
    args["request"].get_data()["flavour"] = "rss"
    return blosxom_file_list_handler(args)
'''


def test_cookie_does_not_change_a_flavour_set_by_a_plugin_in_filelist(blog):
    blog.write_entry("first.txt")
    blog.write_plugin("sets_flavour", SETS_FLAVOUR_IN_FILELIST)

    for plugins in (["sets_flavour", "sp"], ["sp", "sets_flavour"]):
        result = blog.render("/", cookie="mode=sp", load_plugins=plugins)

        assert result.status == "200 OK"
        assert "<rss" in result.body


def test_cookie_works_with_another_default_flavour(blog):
    blog.write_entry("first.txt")
    for name, text in (("content_type", "text/html"),
                       ("head", "<html><body class=\"pc\">\n"),
                       ("story", "$(title)\n"), ("foot", "</body></html>\n")):
        blog.write_template("pc", name, text)

    without = blog.render("/", load_plugins=["sp"], default_flavour="pc")
    with_cookie = blog.render("/", cookie="mode=sp", load_plugins=["sp"],
                              default_flavour="pc")

    assert '<body class="pc">' in without.body
    assert '<body class="sp">' in with_cookie.body


# issue 32

ANSWERS_FILELIST = '''
from Pyblosxom.blosxom import blosxom_file_list_handler


def cb_filelist(args):
    return blosxom_file_list_handler(args)
'''


def test_cookie_works_when_an_earlier_plugin_answers_filelist(blog):
    blog.write_entry("first.txt")
    blog.write_plugin("answers_filelist", ANSWERS_FILELIST)

    result = blog.render("/", cookie="mode=sp",
                         load_plugins=["answers_filelist", "sp"])

    assert result.status == "200 OK"
    assert '<body class="sp">' in result.body


def test_flav_sp_sets_the_cookie_when_an_earlier_plugin_answers_filelist(
        blog):
    blog.write_entry("first.txt")
    blog.write_plugin("answers_filelist", ANSWERS_FILELIST)

    result = blog.render("/", query_string="flav=sp",
                         load_plugins=["answers_filelist", "sp"])

    assert result.headers["Set-Cookie"] == "mode=sp; path=/;"


# a Cookie header is whatever the client sends


@pytest.mark.parametrize("cookie", ["{}=1; mode=sp",
                                    "caf\u00e9=1; mode=sp",
                                    "junk; =; mode=sp;;"])
def test_other_cookies_that_are_not_well_formed_do_not_matter(blog, cookie):
    blog.write_entry("first.txt")

    result = blog.render("/", cookie=cookie, load_plugins=["sp"])

    assert result.status == "200 OK"
    assert '<body class="sp">' in result.body


@pytest.mark.parametrize("cookie", ["", "mode", "mode=", "xmode=sp",
                                    "mode=sp2", "mode =spx", 'mode="sp',
                                    'mode=sp"', 'mode=""sp""'])
def test_cookies_that_do_not_select_the_sp_flavour(blog, cookie):
    blog.write_entry("first.txt")

    result = blog.render("/", cookie=cookie, load_plugins=["sp"])

    assert result.status == "200 OK"
    assert '<body class="sp">' not in result.body


def test_cookie_value_in_quotes(blog):
    blog.write_entry("first.txt")

    result = blog.render("/", cookie='mode="sp"', load_plugins=["sp"])

    assert '<body class="sp">' in result.body


def test_flav_given_twice_uses_the_first_as_pyblosxom_does(blog):
    blog.write_entry("first.txt")

    result = blog.render("/", query_string="flav=sp&flav=html",
                         load_plugins=["sp"])

    assert result.status == "200 OK"
    assert '<body class="sp">' in result.body
    assert result.headers["Set-Cookie"] == "mode=sp; path=/;"


def test_verify_installation(blog):
    blog.write_entry("first.txt")
    blog.render("/", load_plugins=["sp"])

    import sp

    assert sp.verify_installation(None)


def test_the_first_mode_cookie_counts(blog):
    blog.write_entry("first.txt")

    sp_first = blog.render("/", cookie="mode=sp; mode=pc", load_plugins=["sp"])
    pc_first = blog.render("/", cookie="mode=pc; mode=sp", load_plugins=["sp"])

    assert '<body class="sp">' in sp_first.body
    assert '<body class="sp">' not in pc_first.body


# The same URL is shown in two flavours depending on the cookie, and a
# cache has to know.


@pytest.mark.parametrize("cookie", [None, "mode=sp", "mode=pc"])
def test_page_that_follows_the_cookie_varies_on_it(blog, cookie):
    blog.write_entry("first.txt")

    result = blog.render("/", cookie=cookie, load_plugins=["sp"])

    assert result.headers["Vary"] == "Cookie"


@pytest.mark.parametrize("path, query_string", [("/index.rss", ""),
                                                ("/", "flav=rss"),
                                                ("/", "flav=sp"),
                                                ("/", "flav=html")])
def test_page_that_does_not_follow_the_cookie_does_not_vary_on_it(
        blog, path, query_string):
    blog.write_entry("first.txt")

    result = blog.render(path, query_string=query_string, cookie="mode=sp",
                         load_plugins=["sp"])

    assert "Vary" not in result.headers


SETS_VARY = '''
def cb_prepare(args):
    args["request"].get_response().add_header("Vary", "Accept-Language")
'''


def test_vary_of_another_plugin_is_kept(blog):
    blog.write_entry("first.txt")
    blog.write_plugin("sets_vary", SETS_VARY)

    result = blog.render("/", load_plugins=["sets_vary", "sp"])

    assert result.headers["Vary"] == "Accept-Language, Cookie"
