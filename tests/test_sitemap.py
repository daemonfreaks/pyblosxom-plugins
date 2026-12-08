def test_sitemap_xml_lists_the_entries(blog):
    blog.write_entry("first.txt")
    blog.write_entry("cat/second.txt")

    result = blog.render("/sitemap.xml", load_plugins=["sitemap"])

    assert result.status == "200 OK"
    assert result.headers["Content-type"] == "application/xml"
    assert result.body.startswith('<?xml version="1.0" encoding="UTF-8"?>')
    assert "<loc>http://example.com/blog/first.html</loc>" in result.body
    assert "<loc>http://example.com/blog/cat/second.html</loc>" in result.body


def test_other_paths_are_left_to_pyblosxom(blog):
    blog.write_entry("first.txt")

    result = blog.render("/", load_plugins=["sitemap"])

    assert result.status == "200 OK"
    assert "<urlset" not in result.body
    assert "<h2>First post</h2>" in result.body
