import time


def test_entrymtime_metadata_sets_the_date_of_the_entry(blog):
    blog.write_entry("first.txt",
                     metadata=["#entrymtime 2020-01-02 03:04:05"])

    result = blog.render("/first.html", load_plugins=["entrymtime"])

    assert result.status == "200 OK"
    assert '<span class="date">2020-01-02</span>' in result.body


def test_entry_without_the_metadata_keeps_the_date_of_the_file(blog):
    # noon on 2019-06-15 in the local time zone, which is the one that
    # Pyblosxom shows dates in
    mtime = time.mktime((2019, 6, 15, 12, 0, 0, 0, 0, -1))
    blog.write_entry("first.txt", mtime=mtime)

    result = blog.render("/first.html", load_plugins=["entrymtime"])

    assert result.status == "200 OK"
    assert '<span class="date">2019-06-15</span>' in result.body
