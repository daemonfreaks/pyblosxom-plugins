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
