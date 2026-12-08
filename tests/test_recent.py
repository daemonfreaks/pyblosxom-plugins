import pytest


def test_recent_lists_the_entries_newest_first(blog):
    blog.write_entry("old.txt", title="Old post", mtime=1500000000)
    blog.write_entry("new.txt", title="New post", mtime=1600000000)

    result = blog.render("/", load_plugins=["recent"])

    assert result.status == "200 OK"
    assert '<ul id="recententries">' in result.body
    new = '<li><a href="http://example.com/blog/new.html">New post</a></li>'
    old = '<li><a href="http://example.com/blog/old.html">Old post</a></li>'
    assert new in result.body
    assert old in result.body
    assert result.body.index(new) < result.body.index(old)


def test_entry_in_a_category_gets_a_slash_before_the_path(blog):
    # issue 30
    blog.write_entry("cat/two.txt", title="Two")

    result = blog.render("/", load_plugins=["recent"],
                         base_url="http://example.com")

    assert ('<li><a href="http://example.com/cat/two.html">Two</a></li>'
            in result.body)


def test_entries_with_the_same_mtime_are_all_listed(blog):
    # issue 31
    for name in ("one", "two", "three"):
        blog.write_entry(name + ".txt", title="Post " + name,
                         mtime=1600000000)

    result = blog.render("/", load_plugins=["recent"])

    assert result.body.count("<li>") == 3
    for name in ("one", "two", "three"):
        assert ">Post %s</a></li>" % name in result.body


# What Pyblosxom.plugins.tags does on a tag page: it answers the
# filelist callback, and Pyblosxom asks no plugin after it.
ANSWERS_FILELIST = '''
from Pyblosxom.blosxom import blosxom_file_list_handler


def cb_filelist(args):
    return blosxom_file_list_handler(args)
'''


def test_recent_is_set_when_an_earlier_plugin_answers_filelist(blog):
    # issue 32
    blog.write_entry("first.txt", title="First post")
    blog.write_plugin("answers_filelist", ANSWERS_FILELIST)

    result = blog.render("/",
                         load_plugins=["answers_filelist", "recent"])

    assert result.status == "200 OK"
    assert ('<li><a href="http://example.com/blog/first.html">'
            'First post</a></li>') in result.body


def write_numbered_entries(blog, count):
    for i in range(count):
        blog.write_entry("post%02d.txt" % i, title="Post %02d" % i,
                         mtime=1600000000 + i)


# In the tests below num_entries=1 is the setting of Pyblosxom itself:
# the page shows one entry, and the list must not follow it.


def test_ten_entries_are_listed_by_default(blog):
    write_numbered_entries(blog, 12)

    result = blog.render("/", load_plugins=["recent"], num_entries=1)

    recent = result.body.split('<ul id="recententries">')[1].split("</ul>")[0]
    assert recent.count("<li>") == 10
    assert ">Post 11</a>" in recent
    assert ">Post 02</a>" in recent
    assert ">Post 01</a>" not in recent


def test_recent_num_entries_sets_the_number_of_entries(blog):
    write_numbered_entries(blog, 12)

    result = blog.render("/", load_plugins=["recent"], num_entries=1,
                         recent_num_entries=3)

    recent = result.body.split('<ul id="recententries">')[1].split("</ul>")[0]
    assert recent.count("<li>") == 3
    assert ">Post 09</a>" in recent
    assert ">Post 08</a>" not in recent


def test_recent_num_entries_can_be_a_string_of_digits(blog):
    write_numbered_entries(blog, 12)

    result = blog.render("/", load_plugins=["recent"], num_entries=1,
                         recent_num_entries="3")

    recent = result.body.split('<ul id="recententries">')[1].split("</ul>")[0]
    assert recent.count("<li>") == 3


def test_recent_num_entries_zero_gives_an_empty_list(blog):
    write_numbered_entries(blog, 12)

    result = blog.render("/", load_plugins=["recent"], num_entries=1,
                         recent_num_entries=0)

    assert result.status == "200 OK"
    recent = result.body.split('<ul id="recententries">')[1].split("</ul>")[0]
    assert recent.count("<li>") == 0


@pytest.mark.parametrize("value", ["many", -1, None, 2.5])
def test_bad_recent_num_entries_falls_back_to_ten(blog, value):
    write_numbered_entries(blog, 12)

    result = blog.render("/", load_plugins=["recent"], num_entries=1,
                         recent_num_entries=value)

    assert result.status == "200 OK"
    recent = result.body.split('<ul id="recententries">')[1].split("</ul>")[0]
    assert recent.count("<li>") == 10


def test_link_is_percent_encoded(blog):
    blog.write_entry("my cat/a&b 100%.txt", title="Odd name")

    result = blog.render("/", load_plugins=["recent"])

    assert ('<li><a href="http://example.com/blog/'
            'my%20cat/a%26b%20100%25.html">Odd name</a></li>') in result.body


def test_non_ascii_names_are_kept_in_the_link(blog):
    blog.write_entry("日記/今日.txt", title="Today")

    result = blog.render("/", load_plugins=["recent"])

    assert ('<li><a href="http://example.com/blog/日記/今日.html">'
            'Today</a></li>') in result.body


def load_recent(blog, **config):
    blog.write_entry("first.txt")
    blog.render("/", load_plugins=["recent"], **config)
    import recent
    return recent


class FakeRequest:
    def __init__(self, config):
        self._config = config

    def get_configuration(self):
        return self._config


def test_verify_installation(blog):
    recent = load_recent(blog)

    assert recent.verify_installation(FakeRequest({}))
    assert recent.verify_installation(FakeRequest({"recent_num_entries": 5}))


@pytest.mark.parametrize("value", ["many", -1, None, 2.5])
def test_verify_installation_reports_a_bad_recent_num_entries(
        blog, value, capsys):
    recent = load_recent(blog)

    ok = recent.verify_installation(
        FakeRequest({"recent_num_entries": value}))

    assert not ok
    assert "recent_num_entries" in capsys.readouterr().out
