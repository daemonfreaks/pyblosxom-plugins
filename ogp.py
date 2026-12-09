# coding: utf-8
"""
Adds Open Graph protocol tags (``og:title``, ``og:image`` and so on) to
the pages of the blog.  Sites that show a preview of a shared link read
these tags.  See https://ogp.me/

To use, put ``$(ogp_tag)`` inside ``<head>`` in the head template.

The page of an entry is an ``article``: its title, its URL, the start
of its text as the description, and its first image.  Every other page
is a ``blog`` with the title, the URL and the description of the blog
(``blog_title``, ``base_url``, ``blog_description``).

Settings in ``config.py``, all of them optional:

``blog_image_url``
    The image for pages that have no image of their own.  Without it
    such pages get no ``og:image``.  A relative URL is relative to
    ``base_url``.

``ogp_description_length``
    The description of an entry is cut after this many characters,
    and an ellipsis is added.  The default is 200.  A value that is not
    a whole number above zero is ignored, and the default is used.

``ogp_fb_app_id``, ``ogp_fb_admins``
    The values of ``fb:app_id`` and ``fb:admins``.

``ogp_fb_author_url``
    The value of ``article:author`` on the pages of entries.
"""

__author__ = 'Junji NAKANISHI'
__email__ = 'jun-g at daemonfreaks.com'
__version__ = '0.1.20261209'
__url__ = 'https://github.com/daemonfreaks/pyblosxom-plugins'
__description__ = 'Adds Open Graph protocol tags to the pages.'
__license__ = 'MIT'

import html
import unicodedata
from html.parser import HTMLParser
from urllib import parse

from Pyblosxom import tools

_TAG_TEMPLATE = '<meta property="%s" content="%s" />'
# Inline elements: their tags can be inside a word.  The tags of all
# other elements are a break between words.
_INLINE = frozenset(
    'a abbr acronym b bdi bdo big cite code data del dfn em font i ins kbd '
    'mark nobr q rp rt ruby s samp small span strike strong sub sup time tt '
    'u var wbr'.split())
_DEFAULT_DESCRIPTION_LENGTH = 200


def verify_installation(request):
    return 1


class _Extract(HTMLParser):
    """
    Collects the text of a piece of HTML, without what is in script and
    style elements, and the src of its first img that has one.
    """

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.text = []
        self.image = None
        self._skipping = 0

    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style'):
            self._skipping += 1
        elif tag == 'img' and self.image is None:
            # the first src counts if there are several, as in a browser
            for name, value in attrs:
                if name == 'src':
                    self.image = value or None
                    break
        if tag not in _INLINE:
            self.text.append(' ')

    def handle_endtag(self, tag):
        if tag in ('script', 'style') and self._skipping:
            self._skipping -= 1
        if tag not in _INLINE:
            self.text.append(' ')

    def handle_data(self, data):
        if not self._skipping:
            self.text.append(data)


def _extract(markup):
    """
    Returns the text of the HTML ``markup``, with every run of white
    space as one space, and the src of its first image (or None).
    ``markup`` that is not a string (an entry from another plugin may
    have no body) is read as its string, None as nothing.
    """
    extract = _Extract()
    extract.feed('' if markup is None else str(markup))
    extract.close()
    return ' '.join(''.join(extract.text).split()), extract.image


def _description_length(config):
    value = config.get('ogp_description_length', _DEFAULT_DESCRIPTION_LENGTH)
    if isinstance(value, int) and not isinstance(value, bool) and value > 0:
        return value
    return _DEFAULT_DESCRIPTION_LENGTH


def _cut(text, length):
    # a letter keeps the combining marks that follow it
    while length < len(text) and unicodedata.combining(text[length]):
        length += 1
    if len(text) <= length:
        return text
    return text[:length].rstrip() + '\N{HORIZONTAL ELLIPSIS}'


def cb_prepare(args):
    request = args['request']
    config = request.get_configuration()
    data = request.get_data()
    entries = data.get('entry_list') or []
    blog_title = str(config.get('blog_title', ''))
    base_url = config['base_url']
    elems = {}

    if config.get('ogp_fb_app_id'):
        elems['fb:app_id'] = config.get('ogp_fb_app_id')
    if config.get('ogp_fb_admins'):
        elems['fb:admins'] = config.get('ogp_fb_admins')

    image = None

    # the page of one entry; a listing page that happens to show one
    # entry is not it
    if data.get('bl_type') == 'file' and len(entries) == 1:
        entry = entries[0]
        url = '%s/%s.html' % (base_url,
                              tools.quote_url_path(entry['file_path']))
        text, image = _extract(entry.get('body'))
        elems['og:type'] = 'article'
        # the title is markup, as the body is
        elems['og:title'] = _extract(entry.get('title'))[0]
        elems['og:url'] = url
        if config.get('ogp_fb_author_url'):
            elems['article:author'] = config.get('ogp_fb_author_url')
        if text:
            elems['og:description'] = _cut(text, _description_length(config))
        if image:
            # a relative src is relative to the page of the entry
            image = parse.urljoin(url, image)
    else:
        elems['og:type'] = 'blog'
        elems['og:title'] = blog_title
        elems['og:url'] = base_url
        description = config.get('blog_description')
        if description:
            elems['og:description'] = description

    elems['og:site_name'] = blog_title

    if not image and config.get('blog_image_url'):
        # a relative URL is relative to the front page of the blog
        image = parse.urljoin(base_url + '/', str(config['blog_image_url']))
    if image:
        elems['og:image'] = image

    data['ogp_tag'] = '\n'.join(
        _TAG_TEMPLATE % (key, html.escape(str(value), quote=True))
        for key, value in elems.items())
