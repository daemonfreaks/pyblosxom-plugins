def test_category_page_gets_the_path_as_entry_title(blog):
    blog.write_entry("cat/first.txt", title="First")
    blog.write_entry("cat/second.txt", title="Second")

    result = blog.render("/cat", load_plugins=["dirtitle"])

    assert result.status == "200 OK"
    assert "<title>Test blog :: cat</title>" in result.body


def test_front_page_has_no_entry_title(blog):
    blog.write_entry("cat/first.txt", title="First")
    blog.write_entry("cat/second.txt", title="Second")

    result = blog.render("/", load_plugins=["dirtitle"])

    assert result.status == "200 OK"
    assert "<title>Test blog </title>" in result.body
