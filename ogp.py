# coding: utf-8
"""
This plugin is the Open Graph protocol markup to your Pyblosxom blog.
To use, add the ``$ogp_tag`` variable to your head templates in the
<head> area.

The page of an entry is an ``article``: its title, its URL, the start
of its text as the description, and its first image.  Every other page
is a ``blog`` with the title, the URL and the description of the blog
(``blog_title``, ``base_url``, ``blog_description``).

Settings in ``config.py``, all of them optional:

``blog_image_url``
    The image for pages that have no image of their own.  Without it
    such pages get no ``og:image``.

``ogp_description_length``
    The description of an entry is cut after this many characters.
    The default is 200.

``ogp_fb_app_id``, ``ogp_fb_admins``
    The values of ``fb:app_id`` and ``fb:admins``.

``ogp_fb_author_url``
    The value of ``article:author`` on the pages of entries.
"""

__author__ = 'Junji NAKANISHI'
__email__ = 'jun-g at daemonfreaks.com'
__version__ = '0.1.20261209'
__url__ = 'https://github.com/daemonfreaks/pyblosxom-plugins'
__description__ = 'The Open Graph protocol plugin for Pyblosxom'
__license__ = 'MIT'

import html
from html.parser import HTMLParser
from urllib import parse

from Pyblosxom import tools

_TAG_TEMPLATE = '<meta property="%s" content="%s" />'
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
            self.image = dict(attrs).get('src') or None
        # an element is a break between words
        self.text.append(' ')

    def handle_endtag(self, tag):
        if tag in ('script', 'style') and self._skipping:
            self._skipping -= 1
        self.text.append(' ')

    def handle_data(self, data):
        if not self._skipping:
            self.text.append(data)


def _extract(markup):
    """
    Returns the text of the HTML ``markup``, with every run of white
    space as one space, and the src of its first image (or None).
    """
    extract = _Extract()
    extract.feed(markup)
    extract.close()
    return ' '.join(''.join(extract.text).split()), extract.image


def _description_length(config):
    value = config.get('ogp_description_length', _DEFAULT_DESCRIPTION_LENGTH)
    if isinstance(value, int) and not isinstance(value, bool) and value > 0:
        return value
    return _DEFAULT_DESCRIPTION_LENGTH


def _cut(text, length):
    if len(text) <= length:
        return text
    return text[:length].rstrip() + '…'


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
        text, image = _extract(entry['body'])
        elems['og:type'] = 'article'
        # the title is markup, as the body is
        elems['og:title'] = _extract(entry['title'])[0]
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

    image = image or config.get('blog_image_url')
    if image:
        elems['og:image'] = image

    data['ogp_tag'] = '\n'.join(
        _TAG_TEMPLATE % (key, html.escape(str(value), quote=True))
        for key, value in elems.items())
