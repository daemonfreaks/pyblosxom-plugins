import pytest


def title_of(result):
    return result.body.split("<title>")[1].split("</title>")[0]


def write_entries(blog):
    for name in ("cat/first.txt", "cat/second.txt", "cat/sub/third.txt",
                 "cat/sub/fourth.txt", "top.txt"):
        blog.write_entry(name, mtime=1600000000)


@pytest.mark.parametrize("path, title", [
    ("/cat", "Test blog :: cat"),
    ("/cat/sub", "Test blog :: cat/sub"),
    # date pages
    ("/2020", "Test blog :: 2020"),
    ("/2020/09", "Test blog :: 2020/09"),
    ("/2020/Sep/13", "Test blog :: 2020/Sep/13"),
    # a category with a date
    ("/cat/2020", "Test blog :: cat"),
])
def test_listing_page_gets_its_path_as_entry_title(blog, path, title):
    write_entries(blog)

    result = blog.render(path, load_plugins=["dirtitle"])

    assert result.status == "200 OK"
    assert title_of(result) == title


# issue 43 and the note in #53: the same page has the same title however
# its URL is written


@pytest.mark.parametrize("path", ["/cat/", "/cat/index.html", "/cat/index",
                                  "//cat"])
def test_other_ways_to_write_the_url_of_a_category(blog, path):
    write_entries(blog)

    result = blog.render(path, load_plugins=["dirtitle"])

    assert result.status == "200 OK"
    assert title_of(result) == "Test blog :: cat"


def test_date_page_with_index_html(blog):
    write_entries(blog)

    result = blog.render("/2020/index.html", load_plugins=["dirtitle"])

    assert title_of(result) == "Test blog :: 2020"


@pytest.mark.parametrize("path", ["/", "/index.html", ""])
def test_front_page_has_no_entry_title(blog, path):
    write_entries(blog)

    result = blog.render(path, load_plugins=["dirtitle"])

    assert result.status == "200 OK"
    assert title_of(result) == "Test blog "


def test_entry_page_has_no_entry_title(blog):
    write_entries(blog)

    result = blog.render("/cat/first.html", load_plugins=["dirtitle"])

    assert result.status == "200 OK"
    assert title_of(result) == "Test blog "


# issue 43: what the page is does not depend on how many entries it shows


def test_category_with_one_entry_gets_its_path(blog):
    blog.write_entry("solo/only.txt")

    result = blog.render("/solo", load_plugins=["dirtitle"])

    assert result.status == "200 OK"
    assert title_of(result) == "Test blog :: solo"


def test_category_with_one_entry_and_entrytitle(blog):
    # Pyblosxom.plugins.entrytitle sets the title of the entry when the
    # page shows one entry; for a category the path is the better title
    blog.write_entry("solo/only.txt", title="Only post")

    result = blog.render("/solo", load_plugins=[
        "Pyblosxom.plugins.entrytitle", "dirtitle"])

    assert title_of(result) == "Test blog :: solo"


def test_category_with_one_entry_when_entrytitle_is_loaded_last(blog):
    # the plugin that is loaded last sets the title; the docstring says
    # to load dirtitle after entrytitle
    blog.write_entry("solo/only.txt", title="Only post")

    result = blog.render("/solo", load_plugins=[
        "dirtitle", "Pyblosxom.plugins.entrytitle"])

    assert title_of(result) == "Test blog :: Only post"


def test_entry_page_keeps_the_title_from_entrytitle(blog):
    blog.write_entry("solo/only.txt", title="Only post")

    result = blog.render("/solo/only.html", load_plugins=[
        "Pyblosxom.plugins.entrytitle", "dirtitle"])

    assert title_of(result) == "Test blog :: Only post"


@pytest.mark.parametrize("path", ["/nope", "/2020/<b>x", "/cat/<b>x",
                                  "/<b>/index.html"])
def test_page_that_is_not_found_has_no_entry_title(blog, path):
    write_entries(blog)

    result = blog.render(path, load_plugins=["dirtitle"])

    assert result.status == "404 Not Found"
    assert title_of(result) == "Test blog "


# issue 43: the path comes from the request, and templates print
# $(entry_title) as it is


def test_path_is_escaped(blog):
    blog.write_entry("a&b <i>/first.txt")
    blog.write_entry("a&b <i>/second.txt")

    result = blog.render("/a&b <i>", load_plugins=["dirtitle"])

    assert result.status == "200 OK"
    assert title_of(result) == "Test blog :: a&amp;b &lt;i&gt;"


def test_non_ascii_path(blog):
    blog.write_entry("日記/first.txt")
    blog.write_entry("日記/second.txt")

    result = blog.render("/日記", load_plugins=["dirtitle"])

    assert title_of(result) == "Test blog :: 日記"


def test_entry_title_template(blog):
    write_entries(blog)

    result = blog.render("/cat", load_plugins=["dirtitle"],
                         entry_title_template=" - %(title)s -")

    assert title_of(result) == "Test blog  - cat -"


@pytest.mark.parametrize("value", ["%(tilte)s", "%(title)", "%d", 5, None,
                                   "100% %(title)s"])
def test_bad_template_falls_back_to_the_default(blog, value):
    # one wrong setting must not break every listing page
    write_entries(blog)

    result = blog.render("/cat", load_plugins=["dirtitle"],
                         entry_title_template=value)

    assert result.status == "200 OK"
    assert title_of(result) == "Test blog :: cat"


def test_percent_in_the_path_is_not_a_format(blog):
    blog.write_entry("100%s/first.txt")
    blog.write_entry("100%s/second.txt")

    result = blog.render("/100%s", load_plugins=["dirtitle"])

    assert title_of(result) == "Test blog :: 100%s"


class FakeRequest:
    def __init__(self, config):
        self._config = config

    def get_configuration(self):
        return self._config


def load_dirtitle(blog):
    blog.write_entry("first.txt")
    blog.render("/", load_plugins=["dirtitle"])
    import dirtitle
    return dirtitle


def test_verify_installation(blog):
    dirtitle = load_dirtitle(blog)

    assert dirtitle.verify_installation(FakeRequest({}))
    assert dirtitle.verify_installation(
        FakeRequest({"entry_title_template": "%(title)s - "}))


@pytest.mark.parametrize("value", ["%(tilte)s", "%(title)", 5,
                                   "100% %(title)s",
                                   # nothing of the path would be shown
                                   "fixed", "100%%", "",
                                   # %s shows the whole mapping
                                   "%s", "a/path"])
def test_verify_installation_reports_a_bad_template(blog, value, capsys):
    dirtitle = load_dirtitle(blog)

    ok = dirtitle.verify_installation(
        FakeRequest({"entry_title_template": value}))

    assert not ok
    assert "entry_title_template" in capsys.readouterr().out


def test_author_address(blog):
    dirtitle = load_dirtitle(blog)

    assert "daemonfreaks.com" in dirtitle.__author__


# Another plugin can answer pathinfo and leave something else in pi_bl.

SETS_PI_BL = """
from Pyblosxom.blosxom import blosxom_process_path_info


def cb_pathinfo(args):
    blosxom_process_path_info(args)
    args["request"].get_data()["pi_bl"] = %r
    return args
"""


@pytest.mark.parametrize("pi_bl, title", [(2020, "Test blog :: 2020"),
                                          (None, "Test blog "),
                                          ("x<y", "Test blog :: x&lt;y")])
def test_pi_bl_set_by_another_plugin(blog, pi_bl, title):
    write_entries(blog)
    blog.write_plugin("sets_pi_bl", SETS_PI_BL % (pi_bl,))

    result = blog.render("/cat", load_plugins=["sets_pi_bl", "dirtitle"])

    assert result.status == "200 OK"
    assert title_of(result) == title
