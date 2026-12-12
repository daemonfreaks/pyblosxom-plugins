import os
import smtplib
from urllib.parse import urlencode

import pytest
from Pyblosxom import forms

OURS = ["readonly_comments"]
THEIRS = ["Pyblosxom.plugins.comments"]


def write_templates(blog, form=""):
    blog.write_template(
        "html", "head",
        '<html><body data-file="$(bl_type_file)" '
        'data-show="$(display_comment_default)">\n')
    blog.write_template(
        "html", "story",
        '<div class="story"><h2>$(title)</h2>'
        '<a class="count">$(num_comments) Comments</a>$(body)</div>\n')
    blog.write_template(
        "html", "comment-story",
        '<div id="comments">$(num_comments) comments</div>\n')
    blog.write_template(
        "html", "comment",
        '<div class="comment">$(file_path)|$(cmt_title)|$(cmt_author)|'
        '$(cmt_link)|'
        '$(cmt_optionally_linked_author)|$(cmt_time)|$(cmt_pubDate)|'
        '$(cmt_w3cdate)|$(cmt_date)|$(cmt_description)</div>\n')
    blog.write_template("html", "comment-form", form)
    blog.write_template(
        "html", "comment-preview",
        '<div id="preview">$(cmt_description)</div>\n')


def write_blog(blog):
    write_templates(blog)
    blog.write_entry("cat/first.txt", title="First")
    blog.write_comment("cat/first.txt", "1600000000.0", author="Bob",
                       description="Second comment",
                       link="http://example.org/bob")
    blog.write_comment("cat/first.txt", "1500000000.0", author="Alice",
                       description="First comment")
    blog.write_comment("cat/first.txt", "1550000000.0", author="Mallory",
                       description="<script>alert(1)</script><b>bold</b>",
                       link="javascript:alert(1)")
    blog.write_comment("cat/first.txt", "1560000000.0",
                       raw="this is not XML")
    blog.write_entry("cat/second.txt", title="Second")
    blog.write_entry("solo/only.txt", title="Only")
    blog.write_comment("solo/only.txt", "1500000000.0", author="Carol",
                       description="日本語のコメント")
    blog.write_entry("quiet/closed.txt", title="Closed",
                     metadata=["#nocomments 1"])
    blog.write_comment("quiet/closed.txt", "1500000000.0", author="Dave")
    blog.write_entry("top.txt", title="Top")
    blog.write_comment("top.txt", "1500000000.0", author="Erin")


def both(blog, path_info, **kwargs):
    ours = blog.render(path_info, load_plugins=OURS, **kwargs)
    theirs = blog.render(path_info, load_plugins=THEIRS, **kwargs)
    return ours, theirs


# (path, query string, what the page has, what it must not have)
PAGES = [
    # the page of an entry: its comments
    ("/cat/first.html", "",
     ["3 comments", "cat/first|A comment|Alice", "Bob", "Mallory",
      "<b>bold</b>", 'data-file="yes"'],
     ["<script", "javascript:"]),
    ("/cat/second.html", "", ["0 comments"], ['class="comment"']),
    ("/top.html", "", ["1 comments", "Erin"], []),
    ("/quiet/closed.html", "", [], ['id="comments"', "Dave"]),
    ("/cat/first.html", "showcomments=no", ["3 comments"], []),
    # a listing: the count only
    ("/", "", ["3 Comments", "0 Comments"], ['id="comments"', "Alice"]),
    ("/cat/", "", ["3 Comments"], ['id="comments"', 'data-file="yes"']),
    ("/solo/", "", ["1 Comments"], ['id="comments"', "Carol"]),
    # showcomments=yes: also on a listing that has one entry
    ("/solo/", "showcomments=yes", ["1 comments", "Carol",
                                    "日本語のコメント"], []),
    ("/solo/", "x=1&showcomments=yes", ["Carol"], []),
    ("/solo/", "showcomments=no", [], ['id="comments"']),
    ("/solo/", "showcomments=YES", [], ['id="comments"']),
    ("/solo/", "showcomments=no&showcomments=yes", [], ['id="comments"']),
    ("/solo/", "showcomments=yes&showcomments=no", ["Carol"], []),
    ("/cat/", "showcomments=yes", [], ['id="comments"']),
    ("/quiet/", "showcomments=yes", [], ['id="comments"', "Dave"]),
]


@pytest.mark.parametrize("path_info, query_string, present, absent", PAGES)
def test_shows_what_the_comments_plugin_shows(
        blog, path_info, query_string, present, absent):
    write_blog(blog)

    ours, theirs = both(blog, path_info, query_string=query_string)

    assert ours.status == "200 OK"
    assert ours.body == theirs.body
    for text in present:
        assert text in ours.body
    for text in absent:
        assert text not in ours.body


def test_comments_are_listed_oldest_first(blog):
    write_blog(blog)

    body = blog.render("/cat/first.html", load_plugins=OURS).body

    assert body.index("Alice") < body.index("Mallory") < body.index("Bob")


@pytest.mark.parametrize("path_info, replaced", [
    ("/solo/only.html", True), ("/solo/", True), ("/cat/", False)])
def test_comment_head_replaces_head_on_a_page_with_one_entry(
        blog, path_info, replaced):
    write_blog(blog)
    blog.write_template("html", "comment-head",
                        "<html><body>comment-head: $(title)\n")

    ours, theirs = both(blog, path_info)

    assert ours.body == theirs.body
    assert ("comment-head: Only" in ours.body) is replaced


def test_settings_of_the_comments_plugin_are_honoured(blog, tmp_path):
    write_blog(blog)
    stored = str(tmp_path / "stored")
    blog.write_comment("cat/first.txt", "1500000000.0", author="Frank",
                       link="http://example.org/frank",
                       comment_dir=stored, ext="xml")

    ours, theirs = both(blog, "/cat/first.html", comment_dir=stored,
                        comment_ext="xml", comment_nofollow=1)

    assert ours.body == theirs.body
    assert "1 comments" in ours.body
    assert "Frank" in ours.body
    assert 'rel="nofollow"' in ours.body
    assert "Alice" not in ours.body


def test_flavour_without_comment_templates(blog):
    # the sp flavour of the fixture has head, story and foot only
    write_blog(blog)

    ours, theirs = both(blog, "/cat/first.sp")

    assert ours.status == "200 OK"
    assert ours.body == theirs.body
    assert "Alice" not in ours.body


def test_missing_comment_dir_gives_no_comments(blog):
    write_templates(blog)
    blog.write_entry("cat/first.txt")
    assert not os.path.exists(os.path.join(blog.datadir, "comments"))

    ours, theirs = both(blog, "/cat/first.html")

    assert ours.status == "200 OK"
    assert ours.body == theirs.body
    assert "0 comments" in ours.body


MAKES_AN_ENTRY = """
import time

from Pyblosxom.entries import base


def cb_filelist(args):
    return [base.generate_entry(args["request"], {"title": "Made up"},
                                "<p>Not from a file</p>", time.localtime())]
"""


@pytest.mark.parametrize("query_string", ["", "showcomments=yes"])
def test_entry_that_is_not_a_file_has_no_comments(blog, query_string):
    # an entry that another plugin makes up has no absolute_path
    write_blog(blog)
    blog.write_plugin("makes_an_entry", MAKES_AN_ENTRY)

    ours = blog.render("/", query_string=query_string,
                       load_plugins=["makes_an_entry", *OURS])
    theirs = blog.render("/", query_string=query_string,
                         load_plugins=["makes_an_entry", *THEIRS])

    assert ours.status == "200 OK"
    assert ours.body == theirs.body
    assert "<h2>Made up</h2>" in ours.body
    assert 'id="comments"' not in ours.body


def test_page_that_is_not_found_is_the_same(blog):
    write_blog(blog)

    ours, theirs = both(blog, "/no/such/entry.html")

    assert ours.status == theirs.status == "404 Not Found"
    assert ours.body == theirs.body


def test_the_plugin_has_five_callbacks_and_no_others(blog):
    blog.write_entry("first.txt")
    blog.render("/", load_plugins=OURS)
    from Pyblosxom.plugins import comments

    import readonly_comments

    names = {name for name in dir(readonly_comments)
             if name.startswith("cb_")}

    assert names == {"cb_start", "cb_prepare", "cb_head", "cb_story",
                     "cb_story_end"}
    assert readonly_comments.cb_head is comments.cb_head


FIELDS = {"title": "Spam", "author": "Spammer", "body": "Buy now"}


def stored_files(blog):
    top = os.path.join(blog.datadir, "comments")
    return sorted(os.path.join(dirpath, name)
                  for dirpath, _, names in os.walk(top) for name in names)


@pytest.mark.parametrize("post, query_string", [
    (FIELDS, ""),                      # an ordinary POST
    ({**FIELDS, "ajax": "post"}, ""),  # an AJAX POST
    (None, urlencode(FIELDS)),         # the fields on a GET
])
def test_nothing_is_stored(blog, post, query_string):
    write_blog(blog)
    before = stored_files(blog)

    result = blog.render("/cat/first.html", query_string=query_string,
                         post=post, load_plugins=OURS)

    assert stored_files(blog) == before
    assert result.status == "200 OK"
    assert "3 comments" in result.body   # the whole page, for AJAX too
    assert "Buy now" not in result.body
    # the control: the comments plugin does store this request
    blog.render("/cat/first.html", query_string=query_string, post=post,
                load_plugins=THEIRS)
    assert len(stored_files(blog)) > len(before)


@pytest.fixture
def form_access(monkeypatch):
    """
    Returns a list that gets an item for every time something looks
    for a field in the form of a request: the name of the method of
    the form and its arguments.
    """
    seen = []

    def recording(name, method):
        def recorder(self, *args):
            seen.append((name, *args))
            return method(self, *args)
        return recorder

    for name in ("__getitem__", "__contains__", "__iter__", "keys",
                 "getvalue", "getfirst", "getlist"):
        monkeypatch.setattr(forms.Form, name,
                            recording(name, getattr(forms.Form, name)))
    return seen


def test_the_form_is_not_read(blog, form_access):
    # Pyblosxom itself looks into the form, for the flavour.  The plugin
    # must add nothing to that.
    write_blog(blog)

    blog.render("/cat/first.html", post=FIELDS)
    without_a_plugin = list(form_access)
    form_access.clear()
    blog.render("/cat/first.html", post=FIELDS, load_plugins=OURS)
    ours = list(form_access)
    form_access.clear()
    blog.render("/cat/first.html", post=FIELDS, load_plugins=THEIRS)
    theirs = list(form_access)

    assert ours == without_a_plugin
    assert ("__contains__", "title") in theirs   # the control


def test_no_mail_is_sent(blog, monkeypatch):
    write_blog(blog)
    sent = []

    class FakeSMTP:
        def __init__(self, host):
            pass

        def sendmail(self, from_addr, to_addrs, msg):
            sent.append(to_addrs)

        def quit(self):
            pass

    monkeypatch.setattr(smtplib, "SMTP", FakeSMTP)
    mail = {"comment_smtp_server": "localhost",
            "comment_smtp_from": "blog@example.com",
            "comment_smtp_to": "owner@example.com"}

    blog.render("/cat/first.html", post=FIELDS, load_plugins=OURS, **mail)
    assert sent == []
    # the control: the comments plugin sends a mail for this request
    blog.render("/cat/first.html", post=FIELDS, load_plugins=THEIRS, **mail)
    assert sent == ["owner@example.com"]


REJECTS = """
def cb_prepare(args):
    data = args["request"].get_data()
    data["rejected"] = True
    data["comment_message"] = "Rejected by the test"
"""


def test_message_about_a_rejected_comment_is_never_rendered(blog):
    write_blog(blog)
    blog.write_plugin("rejects", REJECTS)

    ours = blog.render("/cat/first.html", load_plugins=["rejects", *OURS])
    theirs = blog.render("/cat/first.html",
                         load_plugins=["rejects", *THEIRS])

    assert "3 comments" in ours.body
    assert "Rejected by the test" not in ours.body
    assert "Rejected by the test" in theirs.body


def test_form_and_preview_are_never_rendered(blog):
    write_blog(blog)
    write_templates(blog, form='<form id="comment-form"></form>\n')
    preview = {**FIELDS, "preview": "1"}

    plain = blog.render("/cat/first.html", load_plugins=OURS)
    ours, theirs = both(blog, "/cat/first.html", post=preview)

    for body in (plain.body, ours.body):
        assert "3 comments" in body
        assert 'id="comment-form"' not in body
        assert 'id="preview"' not in body
        assert "Buy now" not in body
    assert 'id="comment-form"' in theirs.body
    assert 'id="preview"' in theirs.body


def test_comments_js_is_not_served(blog):
    write_blog(blog)
    with open(os.path.join(blog.plugindir, "comments.js"), "w",
              encoding="utf-8") as f:
        f.write("// the script of the comments plugin\n")

    ours, theirs = both(blog, "/comments.js")

    assert "the script of the comments plugin" not in ours.body
    assert "the script of the comments plugin" in theirs.body


class FakeRequest:
    def __init__(self, config):
        self._config = config

    def get_configuration(self):
        return self._config


def load_plugin(blog):
    blog.write_entry("first.txt")
    blog.render("/", load_plugins=OURS)
    import readonly_comments
    return readonly_comments


def test_verify_installation(blog):
    plugin = load_plugin(blog)
    os.makedirs(os.path.join(blog.datadir, "comments"))

    assert plugin.verify_installation(FakeRequest({"datadir": blog.datadir}))
    assert plugin.verify_installation(FakeRequest({
        "datadir": blog.datadir, "comment_dir": blog.flavourdir,
        "load_plugins": ["recent", "readonly_comments"]}))


def test_verify_installation_reports_a_missing_comment_dir(blog, capsys):
    plugin = load_plugin(blog)

    ok = plugin.verify_installation(FakeRequest({"datadir": blog.datadir}))

    out = capsys.readouterr().out
    assert not ok
    assert "comment_dir" in out
    assert os.path.join(blog.datadir, "comments") in out


def test_verify_installation_reports_a_comment_dir_that_is_a_file(
        blog, capsys):
    plugin = load_plugin(blog)
    path = blog.write_entry("first.txt")

    ok = plugin.verify_installation(FakeRequest({
        "datadir": blog.datadir, "comment_dir": path}))

    assert not ok
    assert path in capsys.readouterr().out


def test_verify_installation_reports_the_comments_plugin_loaded_too(
        blog, capsys):
    plugin = load_plugin(blog)
    os.makedirs(os.path.join(blog.datadir, "comments"))

    ok = plugin.verify_installation(FakeRequest({
        "datadir": blog.datadir,
        "load_plugins": ["Pyblosxom.plugins.comments",
                         "readonly_comments"]}))

    assert not ok
    assert "Pyblosxom.plugins.comments" in capsys.readouterr().out


@pytest.mark.parametrize("value", [None, [], 5, ""])
def test_verify_installation_reports_a_comment_dir_that_is_no_path(
        blog, value, capsys):
    plugin = load_plugin(blog)

    ok = plugin.verify_installation(FakeRequest({
        "datadir": blog.datadir, "comment_dir": value}))

    out = capsys.readouterr().out
    assert not ok
    assert "comment_dir" in out
    assert repr(value) in out
