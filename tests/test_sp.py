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
