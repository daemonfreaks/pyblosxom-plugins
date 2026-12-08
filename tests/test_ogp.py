def test_entry_page_is_an_article(blog):
    blog.write_entry("first.txt", title="First post",
                     body="<p>Hello there</p>")

    result = blog.render("/first.html", load_plugins=["ogp"])

    assert result.status == "200 OK"
    assert '<meta property="og:type" content="article" />' in result.body
    assert '<meta property="og:title" content="First post" />' in result.body
    assert ('<meta property="og:url" '
            'content="http://example.com/blog/first.html" />') in result.body
    assert ('<meta property="og:description" content="Hello there" />'
            in result.body)


def test_front_page_is_a_blog(blog):
    blog.write_entry("first.txt", title="First")
    blog.write_entry("second.txt", title="Second")

    result = blog.render("/", load_plugins=["ogp"])

    assert result.status == "200 OK"
    assert '<meta property="og:type" content="blog" />' in result.body
    assert '<meta property="og:title" content="Test blog" />' in result.body
    assert ('<meta property="og:url" content="http://example.com/blog" />'
            in result.body)
