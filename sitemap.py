# coding: utf-8
"""
Serves a sitemap of the blog at ``$(base_url)/sitemap.xml``, in the
format of the sitemap protocol, which search engines read to find the
pages of a site.  See https://www.sitemaps.org/

The sitemap lists every entry with its date, in the order of the paths
of the entries.  The date is the one Pyblosxom shows for the entry: the
modification time of its file, or what a plugin like ``entrymtime``
makes of it.

To serve the sitemap at another path, set ``sitemap_url`` in
``config.py``.  It is the path after ``base_url`` and starts with a
slash::

    py["sitemap_url"] = "/map.xml"

The sitemap protocol wants absolute URLs, so ``base_url`` should be one
(``http://...`` or ``https://...``) if it is set in ``config.py``.
"""

__author__ = 'Junji NAKANISHI <jun-g@daemonfreaks.com>'
__version__ = '0.2.20261209'
__url__ = 'https://github.com/daemonfreaks/pyblosxom-plugins'
__description__ = 'Serves a sitemap.xml of the entries.'
__license__ = 'MIT'

from urllib.parse import quote
from xml.sax.saxutils import escape

from Pyblosxom import tools, entries

_DEFAULT_URL = '/sitemap.xml'

TEMPLATE_BASE = """<?xml version="1.0" encoding="%s"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
%s
</urlset>"""

TEMPLATE_URL = """<url>
<loc>%s</loc>
<lastmod>%s</lastmod>
</url>"""


def _is_good_url(url):
    return isinstance(url, str) and url.startswith('/')


def verify_installation(request):
    config = request.get_configuration()
    url = config.get('sitemap_url', _DEFAULT_URL)
    good = True
    if not _is_good_url(url):
        print('sitemap_url must be a path that starts with a slash, '
              'but it is %r.  The sitemap will not be served.' % (url,))
        good = False
    # without base_url in config.py, Pyblosxom makes it from the request
    if 'base_url' in config:
        base_url = config['base_url']
        if (not isinstance(base_url, str)
                or not base_url.startswith(('http://', 'https://'))):
            print('base_url should be an absolute URL (http://... or '
                  'https://...), but it is %r.  The URLs in the sitemap '
                  'will not be absolute, which the sitemap protocol '
                  'wants.' % (base_url,))
            good = False
    return good


def cb_handle(args):
    request = args['request']
    pyhttp = request.get_http()
    config = request.get_configuration()
    url = config.get('sitemap_url', _DEFAULT_URL)
    if not _is_good_url(url) or pyhttp.get('PATH_INFO') != url:
        return False

    # Pyblosxom encodes the body in blog_encoding
    encoding = config.get('blog_encoding', 'utf-8')
    response = request.get_response()
    response.add_header('Content-type',
                        'application/xml; charset=%s' % encoding)

    urls = []
    for filename in sorted(tools.walk(request, config['datadir'])):
        entry = entries.fileentry.FileEntry(request, filename,
                                            config['datadir'])
        # everything but unreserved ASCII is percent-encoded (as UTF-8,
        # which is how Pyblosxom reads the path of a request), so the
        # path has no character that blog_encoding cannot encode
        loc = '%s/%s.html' % (config['base_url'],
                              quote(entry.get('file_path'), safe='/'))
        urls.append(TEMPLATE_URL % (escape(loc), entry.get('w3cdate')))
    response.write(TEMPLATE_BASE % (encoding, '\n'.join(urls)))
    return True
