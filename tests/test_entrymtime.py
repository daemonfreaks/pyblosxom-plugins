import sys
import time

import pytest

# Noon on 2019-06-15 in the local time zone, which is the one that
# Pyblosxom shows dates in.  No test that sets another time zone looks
# at the date of the file.
FILE_MTIME = time.mktime((2019, 6, 15, 12, 0, 0, 0, 0, -1))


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


# Pyblosxom reads the metadata lines this way: the hash is taken off,
# then the name ends at the first space, and the last line of a name is
# the one that counts.


def test_space_after_the_hash(blog):
    blog.write_entry("first.txt", mtime=FILE_MTIME,
                     metadata=["# entrymtime 2020-01-02 03:04:05"])

    result = blog.render("/first.html", load_plugins=["entrymtime"])

    assert date_of(result) == "2020-01-02"


def test_the_last_of_several_lines_counts(blog):
    blog.write_entry("first.txt", mtime=FILE_MTIME,
                     metadata=["#entrymtime 2020-01-02",
                               "#entrymtime 2021-03-04"])

    result = blog.render("/first.html", load_plugins=["entrymtime"])

    assert date_of(result) == "2021-03-04"


def test_another_name_that_starts_with_entrymtime_is_not_it(blog):
    blog.write_entry("first.txt", mtime=FILE_MTIME,
                     metadata=["#entrymtimes 2020-01-02"])

    result = blog.render("/first.html", load_plugins=["entrymtime"])

    assert date_of(result) == "2019-06-15"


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
    # read as UTC by mistake, it would be 19:30 of the day before here
    set_timezone("America/New_York")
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
                     metadata=[("#entrymtime " + value).strip()])

    result = blog.render("/first.html", load_plugins=["entrymtime"],
                         log_file=str(log_file))

    assert date_of(result) == "2019-06-15"
    warnings = [line for line in log_file.read_text().splitlines()
                if "cannot read the date" in line]
    assert len(warnings) == 1
    assert "[WARNING] entrymtime:" in warnings[0]
    assert repr(value) in warnings[0]
    assert "first.txt" in warnings[0]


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
    pytest.importorskip("dateutil")
    blog.write_entry("first.txt", mtime=FILE_MTIME,
                     metadata=["#entrymtime January 2, 2020"])

    result = blog.render("/first.html", load_plugins=["entrymtime"])

    assert date_of(result) == "2020-01-02"


def test_a_date_out_of_range_keeps_the_date_of_the_file(blog, monkeypatch):
    # what time.mktime does with such a date depends on the platform:
    # OverflowError, OSError, or a number
    def mktime(timetuple):
        raise OSError("out of range")

    blog.write_entry("first.txt", mtime=FILE_MTIME,
                     metadata=["#entrymtime 2020-01-02 03:04:05"])
    blog.render("/", load_plugins=["entrymtime"])
    import entrymtime
    monkeypatch.setattr(entrymtime.time, "mktime", mktime)

    args = {"request": FakeRequest({"datadir": blog.datadir}),
            "filename": "first.txt", "mtime": (0,) * 10}

    assert entrymtime.cb_filestat(dict(args)) == args


def test_a_file_that_cannot_be_read_is_left_to_pyblosxom(blog):
    blog.write_entry("first.txt")
    blog.render("/", load_plugins=["entrymtime"])
    import entrymtime

    args = {"request": FakeRequest({"datadir": blog.datadir}),
            "filename": "gone.txt", "mtime": (0,) * 10}

    assert entrymtime.cb_filestat(dict(args)) == args


class FakeRequest:
    def __init__(self, config):
        self._config = config

    def get_configuration(self):
        return self._config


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
    pytest.importorskip("dateutil")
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
