import sys
import time

import pytest

FILE_MTIME = time.mktime((2019, 6, 15, 12, 0, 0, 0, 0, -1))
FILE_DATE = '<span class="date">2019-06-15</span>'


def date_of(result):
    assert result.status == "200 OK"
    return result.body.split('<span class="date">')[1].split("</span>")[0]


def test_entrymtime_metadata_sets_the_date_of_the_entry(blog):
    blog.write_entry("first.txt", mtime=FILE_MTIME,
                     metadata=["#entrymtime 2020-01-02 03:04:05"])

    result = blog.render("/first.html", load_plugins=["entrymtime"])

    assert date_of(result) == "2020-01-02"


def test_entry_without_the_metadata_keeps_the_date_of_the_file(blog):
    blog.write_entry("first.txt", mtime=FILE_MTIME)

    result = blog.render("/first.html", load_plugins=["entrymtime"])

    assert date_of(result) == "2019-06-15"


def test_the_metadata_can_follow_other_metadata(blog):
    blog.write_entry("first.txt", mtime=FILE_MTIME,
                     metadata=["#tags a,b", "#entrymtime 2020-01-02"])

    result = blog.render("/first.html", load_plugins=["entrymtime"])

    assert date_of(result) == "2020-01-02"


def test_entry_that_ends_with_the_metadata(blog):
    blog.write_entry_bytes("first.txt",
                           b"First post\n#entrymtime 2020-01-02 03:04:05",
                           mtime=FILE_MTIME)

    result = blog.render("/first.html", load_plugins=["entrymtime"])

    assert date_of(result) == "2020-01-02"


def test_entry_with_other_metadata_and_no_body(blog):
    blog.write_entry_bytes("first.txt", b"First post\n#tags a,b\n",
                           mtime=FILE_MTIME)

    result = blog.render("/first.html", load_plugins=["entrymtime"])

    assert date_of(result) == "2019-06-15"


def test_a_line_in_the_body_is_not_metadata(blog):
    blog.write_entry("first.txt", mtime=FILE_MTIME,
                     body="<p>Hello</p>\n#entrymtime 2020-01-02\n<p>Bye</p>")

    result = blog.render("/first.html", load_plugins=["entrymtime"])

    assert date_of(result) == "2019-06-15"


# issue 35


def test_date_without_a_time_zone_is_local_time(blog, set_timezone):
    set_timezone("Asia/Tokyo")
    blog.write_entry("first.txt", mtime=FILE_MTIME,
                     metadata=["#entrymtime 2022-01-03 00:30:00"])

    result = blog.render("/first.html", load_plugins=["entrymtime"])

    assert date_of(result) == "2022-01-03"


def test_time_zone_of_the_date_is_used(blog, set_timezone):
    # 08:00 in Tokyo is 23:00 of the day before in UTC
    set_timezone("UTC")
    blog.write_entry("first.txt", mtime=FILE_MTIME,
                     metadata=["#entrymtime 2022-01-03T08:00:00+09:00"])

    result = blog.render("/first.html", load_plugins=["entrymtime"])

    assert date_of(result) == "2022-01-02"


# issue 34


@pytest.mark.parametrize("value", ["TBD", "2020-13-45", ""])
def test_a_date_that_cannot_be_read_keeps_the_date_of_the_file(
        blog, value, tmp_path):
    log_file = tmp_path / "blog.log"
    blog.write_entry("first.txt", mtime=FILE_MTIME,
                     metadata=["#entrymtime " + value])

    result = blog.render("/first.html", load_plugins=["entrymtime"],
                         log_file=str(log_file))

    assert date_of(result) == "2019-06-15"
    log = log_file.read_text()
    assert "first.txt" in log
    assert "entrymtime" in log


@pytest.fixture
def no_dateutil(monkeypatch):
    # None in sys.modules makes "import dateutil" fail as it does when
    # the package is not installed
    monkeypatch.setitem(sys.modules, "dateutil", None)


def test_without_dateutil_an_iso_date_still_works(blog, no_dateutil):
    blog.write_entry("first.txt", mtime=FILE_MTIME,
                     metadata=["#entrymtime 2020-01-02 03:04:05"])

    result = blog.render("/first.html", load_plugins=["entrymtime"])

    assert date_of(result) == "2020-01-02"


def test_without_dateutil_the_time_zone_is_used(blog, no_dateutil,
                                                set_timezone):
    set_timezone("UTC")
    blog.write_entry("first.txt", mtime=FILE_MTIME,
                     metadata=["#entrymtime 2022-01-03T08:00:00+09:00"])

    result = blog.render("/first.html", load_plugins=["entrymtime"])

    assert date_of(result) == "2022-01-02"


def test_without_dateutil_another_format_keeps_the_date_of_the_file(
        blog, no_dateutil):
    blog.write_entry("first.txt", mtime=FILE_MTIME,
                     metadata=["#entrymtime January 2, 2020"])

    result = blog.render("/first.html", load_plugins=["entrymtime"])

    assert date_of(result) == "2019-06-15"


def test_with_dateutil_other_formats_work(blog):
    blog.write_entry("first.txt", mtime=FILE_MTIME,
                     metadata=["#entrymtime January 2, 2020"])

    result = blog.render("/first.html", load_plugins=["entrymtime"])

    assert date_of(result) == "2020-01-02"


# issue 39


def test_bytes_that_are_not_valid_in_the_blog_encoding(blog):
    blog.write_entry_bytes(
        "first.txt",
        b"First post\n#entrymtime 2020-01-02 03:04:05\n<p>caf\xe9</p>\n",
        mtime=FILE_MTIME)

    result = blog.render("/first.html", load_plugins=["entrymtime"])

    assert date_of(result) == "2020-01-02"


def test_entry_in_blog_encoding(blog):
    text = "最初の投稿\n#entrymtime 2020-01-02 03:04:05\n<p>こんにちは</p>\n"
    blog.write_entry_bytes("first.txt", text.encode("euc-jp"),
                           mtime=FILE_MTIME)

    result = blog.render("/first.html", load_plugins=["entrymtime"],
                         blog_encoding="euc-jp")

    assert date_of(result) == "2020-01-02"


# verify_installation


def load_entrymtime(blog):
    blog.write_entry("first.txt")
    blog.render("/", load_plugins=["entrymtime"])
    import entrymtime
    return entrymtime


def test_verify_installation_with_dateutil(blog, capsys):
    entrymtime = load_entrymtime(blog)

    assert entrymtime.verify_installation(None)
    assert capsys.readouterr().out == ""


def test_verify_installation_without_dateutil_says_what_still_works(
        blog, no_dateutil, capsys):
    entrymtime = load_entrymtime(blog)

    assert entrymtime.verify_installation(None)
    out = capsys.readouterr().out
    assert "dateutil" in out
    assert "ISO 8601" in out
