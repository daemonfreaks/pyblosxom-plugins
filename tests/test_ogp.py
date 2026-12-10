import html
import re

import pytest

META = re.compile(r'<meta property="([^"]*)" content="([^"]*)" />')


def tags(result):
    """
    The Open Graph tags of the page as a dict, with the values as a
    browser reads them (entities decoded).  A property that is there
    twice fails the test.
    """
    assert result.status == "200 OK"
    found = META.findall(result.body)
    names = [name for name, _ in found]
    assert len(names) == len(set(names)), names
    return {name: html.unescape(value) for name, value in found}


def raw_tags(result):
    """The values as they are in the page, not decoded."""
    return dict(META.findall(result.body))


def entry_tags(blog, body, **config):
    blog.write_entry("first.txt", title="First post", body=body)
    return tags(blog.render("/first.html", load_plugins=["ogp"], **config))


def test_entry_page_is_an_article(blog):
    og = entry_tags(blog, "<p>Hello there</p>")

    assert og["og:type"] == "article"
    assert og["og:title"] == "First post"
    assert og["og:url"] == "http://example.com/blog/first.html"
    assert og["og:description"] == "Hello there"
    assert og["og:site_name"] == "Test blog"


def test_front_page_is_a_blog(blog):
    blog.write_entry("first.txt", title="First")
    blog.write_entry("second.txt", title="Second")

    og = tags(blog.render("/", load_plugins=["ogp"],
                          blog_description="About the blog"))

    assert og["og:type"] == "blog"
    assert og["og:title"] == "Test blog"
    assert og["og:url"] == "http://example.com/blog"
    assert og["og:description"] == "About the blog"
    assert og["og:site_name"] == "Test blog"


def test_front_page_without_a_description(blog):
    blog.write_entry("first.txt")
    blog.write_entry("second.txt")

    og = tags(blog.render("/", load_plugins=["ogp"]))

    assert "og:description" not in og


# issue 42: what the page is does not depend on how many entries it shows


@pytest.mark.parametrize("path", ["/", "/cat", "/cat/index.html", "/2020"])
def test_listing_page_with_one_entry_is_a_blog(blog, path):
    blog.write_entry("cat/only.txt", title="Only post", mtime=1600000000)

    og = tags(blog.render(path, load_plugins=["ogp"]))

    assert og["og:type"] == "blog"
    assert og["og:title"] == "Test blog"
    assert og["og:url"] == "http://example.com/blog"


def test_front_page_with_num_entries_one_is_a_blog(blog):
    blog.write_entry("first.txt", mtime=1500000000)
    blog.write_entry("second.txt", mtime=1600000000)

    og = tags(blog.render("/", load_plugins=["ogp"], num_entries=1))

    assert og["og:type"] == "blog"


def test_page_that_is_not_found_is_a_blog(blog):
    blog.write_entry("first.txt")

    result = blog.render("/no-such-entry.html", load_plugins=["ogp"])

    assert result.status == "404 Not Found"
    assert dict(META.findall(result.body))["og:type"] == "blog"


# issue 42: the image


def test_first_image_of_several_on_a_line(blog):
    og = entry_tags(blog, '<p><img src="/a.png"> <img src="/b.png"></p>')

    assert og["og:image"] == "http://example.com/a.png"


@pytest.mark.parametrize("img", ['<img src="/a.png">',
                                 "<img src='/a.png'>",
                                 "<img src=/a.png>",
                                 '<img alt="A > B" src="/a.png" />',
                                 '<IMG\nclass="x"\nSRC="/a.png"\n>',
                                 '<img data-src="/lazy.png" src="/a.png">',
                                 # the first of two counts, as in a browser
                                 '<img src="/a.png" src="/b.png">'])
def test_ways_to_write_the_image(blog, img):
    og = entry_tags(blog, "<p>Text</p>\n<p>%s</p>" % img)

    assert og["og:image"] == "http://example.com/a.png"


@pytest.mark.parametrize("src, url", [
    ("/img/a.png", "http://example.com/img/a.png"),
    ("http://other.example/a.png", "http://other.example/a.png"),
    ("https://other.example/a.png", "https://other.example/a.png"),
    ("//cdn.example/a.png", "http://cdn.example/a.png"),
    # relative to the page of the entry, which is in /blog/cat/
    ("a.png", "http://example.com/blog/cat/a.png"),
    ("httpd.png", "http://example.com/blog/cat/httpd.png"),
    ("../img/a.png", "http://example.com/blog/img/a.png"),
])
def test_image_url_is_made_absolute(blog, src, url):
    blog.write_entry("cat/first.txt", body='<p><img src="%s"></p>' % src)

    og = tags(blog.render("/cat/first.html", load_plugins=["ogp"]))

    assert og["og:image"] == url


def test_entry_without_an_image_gets_the_image_of_the_blog(blog):
    og = entry_tags(blog, "<p>Hello</p>",
                    blog_image_url="http://example.com/blog.png")

    assert og["og:image"] == "http://example.com/blog.png"


@pytest.mark.parametrize("value, url", [
    ("/img/site.png", "http://example.com/img/site.png"),
    ("img/site.png", "http://example.com/blog/img/site.png"),
    ("//cdn.example/site.png", "http://cdn.example/site.png"),
])
def test_image_of_the_blog_is_made_absolute(blog, value, url):
    og = entry_tags(blog, "<p>Hello</p>", blog_image_url=value)

    assert og["og:image"] == url


def test_listing_page_gets_the_image_of_the_blog(blog):
    blog.write_entry("first.txt", body='<p><img src="/a.png"></p>')
    blog.write_entry("second.txt")

    og = tags(blog.render("/", load_plugins=["ogp"],
                          blog_image_url="http://example.com/blog.png"))

    assert og["og:image"] == "http://example.com/blog.png"


def test_no_image_at_all_gives_no_image_tag(blog):
    # it used to point at a file in a repository that is archived
    og = entry_tags(blog, "<p>Hello</p>")

    assert og["og:type"] == "article"
    assert "og:image" not in og


def test_an_img_without_src_is_skipped(blog):
    og = entry_tags(blog, '<p><img alt="none"> <img src="/b.png"></p>')

    assert og["og:image"] == "http://example.com/b.png"


@pytest.mark.parametrize("src", ["", "   ", " \t\n\f\r"])
def test_an_img_with_an_empty_src_is_skipped(blog, src):
    # it used to give the URL of the entry itself as the image
    og = entry_tags(blog, '<p><img src="%s"> <img src="/b.png"></p>' % src)

    assert og["og:image"] == "http://example.com/b.png"


def test_white_space_around_the_src_is_dropped(blog):
    og = entry_tags(blog, '<p><img src=" \n/a.png\t "></p>')

    assert og["og:image"] == "http://example.com/a.png"


@pytest.mark.parametrize("src", ["data:image/png;base64,iVBORw0KGgo=",
                                 "DATA:image/png;base64,iVBORw0KGgo=",
                                 "javascript:alert(1)",
                                 "file:///tmp/a.png",
                                 "blob:http://example.com/1234"])
def test_an_img_that_is_not_http_is_skipped(blog, src):
    # a site that reads the tags can only fetch http and https
    og = entry_tags(blog, '<p><img src="%s"> <img src="/b.png"></p>' % src)

    assert og["og:image"] == "http://example.com/b.png"


@pytest.mark.parametrize("src", ["//[bad", "http://[::1/a.png",
                                 "http://a]/a.png"])
def test_an_img_with_a_src_that_is_no_url_is_skipped(blog, src):
    # urllib raises ValueError for these, which used to end the page
    og = entry_tags(blog, '<p><img src="%s"> <img src="/b.png"></p>' % src)

    assert og["og:image"] == "http://example.com/b.png"


@pytest.mark.parametrize("src", ["https://cdn.example:bad/a.png",
                                 "https://cdn.example:99999/a.png",
                                 "https:///a.png",
                                 "https://:80/a.png"])
def test_an_img_with_a_bad_host_or_port_is_skipped(blog, src):
    # urllib takes these apart without an error
    og = entry_tags(blog, '<p><img src="%s"> <img src="/b.png"></p>' % src)

    assert og["og:image"] == "http://example.com/b.png"


def test_an_img_with_a_port_is_taken(blog):
    og = entry_tags(blog, '<p><img src="https://cdn.example:8443/a.png"></p>')

    assert og["og:image"] == "https://cdn.example:8443/a.png"


def test_base_url_that_is_not_absolute_still_gives_an_image(blog):
    # the URL has no scheme then; that is the fault of base_url, and
    # the image is not dropped for it
    og = entry_tags(blog, '<p><img src="/a.png"></p>', base_url="/blog")

    assert og["og:url"] == "/blog/first.html"
    assert og["og:image"] == "/a.png"


def test_image_of_the_blog_that_is_no_url_gives_no_image_tag(blog):
    og = entry_tags(blog, "<p>Hello</p>", blog_image_url="//[bad")

    assert og["og:type"] == "article"
    assert "og:image" not in og


DATA_IMAGE = '<p><img src="data:image/png;base64,iVBORw0KGgo="></p>'


def test_entry_with_only_a_data_image_gets_the_image_of_the_blog(blog):
    og = entry_tags(blog, DATA_IMAGE, blog_image_url="/img/site.png")

    assert og["og:image"] == "http://example.com/img/site.png"


def test_entry_with_only_a_data_image_and_no_image_of_the_blog(blog):
    og = entry_tags(blog, DATA_IMAGE)

    assert "og:image" not in og


@pytest.mark.parametrize("value", ["data:image/png;base64,iVBORw0KGgo=",
                                   "   "])
def test_image_of_the_blog_that_is_not_http_gives_no_image_tag(blog, value):
    og = entry_tags(blog, "<p>Hello</p>", blog_image_url=value)

    assert "og:image" not in og


def test_white_space_around_the_image_of_the_blog_is_dropped(blog):
    og = entry_tags(blog, "<p>Hello</p>", blog_image_url=" /img/site.png ")

    assert og["og:image"] == "http://example.com/img/site.png"


def test_an_img_inside_a_script_is_not_an_image(blog):
    og = entry_tags(blog, ("<script>var x = '<img src=\"/bad.png\">';</script>"
                           '<p><img src="/good.png"></p>'))

    assert og["og:image"] == "http://example.com/good.png"


# issue 42: the description


@pytest.mark.parametrize("body, description", [
    ("<p>Hello there</p>", "Hello there"),
    # the first line is only markup
    ('<div class="document">\n<p>Hello there</p>\n</div>', "Hello there"),
    ("<p>Hello\nthere</p>\n<p>More</p>", "Hello there More"),
    ("<p>A &amp; B &lt;tag&gt; caf&eacute;</p>", "A & B <tag> café"),
    (("<p>Before</p><script>var x = 1;</script>"
      "<style>p { color: red }</style><p>After</p>"), "Before After"),
    ('<p><img src="/a.png" alt="A picture"></p><p>Text</p>', "Text"),
    ("<p>Line<br>break</p>", "Line break"),
    # markup inside a word is not a break
    ("<p>foo<em>bar</em>baz, <a href='/x'>link</a>ed, H<sub>2</sub>O</p>",
     "foobarbaz, linked, H2O"),
    (("<h2>Heading</h2><ul><li>one</li><li>two</li></ul>"
      "<table><tr><td>a</td><td>b</td></tr></table>"),
     "Heading one two a b"),
])
def test_description_is_the_text_of_the_body(blog, body, description):
    og = entry_tags(blog, body)

    assert og["og:description"] == description


def test_description_is_cut_at_200_characters(blog):
    og = entry_tags(blog, "<p>%s</p>" % ("x" * 300))

    assert og["og:description"] == "x" * 200 + "…"


def test_description_is_not_cut_between_a_letter_and_its_accent(blog):
    # "e" followed by a combining acute accent
    og = entry_tags(blog, "<p>cafe\u0301 au lait</p>",
                    ogp_description_length=4)

    assert og["og:description"] == "cafe\u0301\u2026"


def test_description_of_200_characters_is_not_cut(blog):
    og = entry_tags(blog, "<p>%s</p>" % ("x" * 200))

    assert og["og:description"] == "x" * 200


def test_ogp_description_length_sets_the_length(blog):
    og = entry_tags(blog, "<p>Hello there</p>", ogp_description_length=5)

    assert og["og:description"] == "Hello…"


@pytest.mark.parametrize("value", ["long", -1, 0, None, 2.5])
def test_bad_ogp_description_length_falls_back_to_200(blog, value):
    og = entry_tags(blog, "<p>%s</p>" % ("x" * 300),
                    ogp_description_length=value)

    assert og["og:description"] == "x" * 200 + "…"


def test_entry_without_text_has_no_description(blog):
    og = entry_tags(blog, '<p><img src="/a.png"></p>')

    assert og["og:type"] == "article"
    assert "og:description" not in og


# issue 42: escaping


def test_title_is_text_not_markup(blog):
    blog.write_entry("first.txt", title="A &amp; <em>B</em> \"C\"")

    result = blog.render("/first.html", load_plugins=["ogp"])

    assert tags(result)["og:title"] == 'A & B "C"'
    assert raw_tags(result)["og:title"] == "A &amp; B &quot;C&quot;"


def test_blog_title_and_description_are_escaped(blog):
    blog.write_entry("first.txt")
    blog.write_entry("second.txt")

    result = blog.render("/", load_plugins=["ogp"],
                         blog_title='Tom & "Jerry" <blog>',
                         blog_description='About "us" & <them>')

    og = tags(result)
    assert og["og:title"] == 'Tom & "Jerry" <blog>'
    assert og["og:site_name"] == 'Tom & "Jerry" <blog>'
    assert og["og:description"] == 'About "us" & <them>'
    assert raw_tags(result)["og:title"] == (
        "Tom &amp; &quot;Jerry&quot; &lt;blog&gt;")


def test_urls_are_escaped(blog):
    blog.write_entry("first.txt", body='<p><img src="/a.png?x=1&amp;y=2"></p>')

    result = blog.render("/first.html", load_plugins=["ogp"],
                         base_url="http://example.com/a&b")

    og = tags(result)
    assert og["og:url"] == "http://example.com/a&b/first.html"
    assert og["og:image"] == "http://example.com/a.png?x=1&y=2"
    assert raw_tags(result)["og:url"] == (
        "http://example.com/a&amp;b/first.html")


def test_entry_url_is_percent_encoded(blog):
    blog.write_entry("my cat/a&b.txt")

    og = tags(blog.render("/my cat/a&b.html", load_plugins=["ogp"]))

    assert og["og:url"] == "http://example.com/blog/my%20cat/a%26b.html"


def test_facebook_settings(blog):
    og = entry_tags(blog, "<p>Hello</p>", ogp_fb_app_id="123",
                    ogp_fb_admins='4"5',
                    ogp_fb_author_url="https://facebook.example/me?a=1&b=2")

    assert og["fb:app_id"] == "123"
    assert og["fb:admins"] == '4"5'
    assert og["article:author"] == "https://facebook.example/me?a=1&b=2"


def test_listing_page_has_no_author(blog):
    blog.write_entry("first.txt")
    blog.write_entry("second.txt")

    og = tags(blog.render("/", load_plugins=["ogp"], ogp_fb_app_id=123,
                          ogp_fb_author_url="https://facebook.example/me"))

    assert og["fb:app_id"] == "123"
    assert "article:author" not in og


def test_blog_without_a_title(blog):
    blog.write_entry("first.txt")
    blog.write_entry("second.txt")

    og = tags(blog.render("/", load_plugins=["ogp"], blog_title=""))

    assert og["og:type"] == "blog"


def test_verify_installation(blog):
    blog.write_entry("first.txt")
    blog.render("/", load_plugins=["ogp"])

    import ogp

    assert ogp.verify_installation(None)


# Entries can come from other plugins, with fields that are missing or
# are not text.

ODD_ENTRY = '''
from Pyblosxom.entries.base import EntryBase


def cb_filelist(args):
    request = args["request"]
    request.get_data()["bl_type"] = "file"
    entry = EntryBase(request)
    entry["file_path"] = "odd"
    entry["title"] = %r
    entry.set_data(%r)
    return [entry]
'''


@pytest.mark.parametrize("title, body", [(None, None), (123, ""),
                                         ("", "<p>Text</p>")])
def test_entry_with_odd_title_and_body(blog, title, body):
    blog.write_entry("first.txt")
    blog.write_plugin("odd_entry", ODD_ENTRY % (title, body))

    result = blog.render("/", load_plugins=["odd_entry", "ogp"])

    og = dict(META.findall(result.body))
    assert og["og:type"] == "article"
    assert og["og:url"] == "http://example.com/blog/odd.html"
