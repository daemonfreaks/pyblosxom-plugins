# coding: utf-8
"""
Lets a visitor switch to the ``sp`` flavour (for example a layout for
smartphones) and stay in it.  The blog needs an ``sp``
flavour (``sp.flav``) next to its default one.

- ``?flav=sp`` shows the page in the ``sp`` flavour, as Pyblosxom does
  for any flavour, and sets the cookie ``mode=sp``.  The cookie lasts
  until the browser is closed.
- With that cookie, pages are shown in the ``sp`` flavour.  This
  applies to requests that would get the default flavour of the blog
  (``default_flavour``, ``html`` if it is not set).  A request that
  asks for another flavour, like ``/index.rss`` or ``?flav=rss``, gets
  that flavour.
- ``?flav=html`` shows the page in the ``html`` flavour and removes the
  cookie.
- A flavour in the path counts more than ``flav``, as always in
  Pyblosxom: ``/index.rss?flav=sp`` is shown in the ``rss`` flavour,
  and ``/entry.html?flav=sp`` in the ``html`` flavour.  The cookie is
  set all the same, so the pages after it are shown in the ``sp``
  flavour.

The plugin does not look at the user agent.  Link to ``?flav=sp`` and
``?flav=html`` from the templates, or set the cookie some other way.

Pages that follow the cookie are sent with ``Vary: Cookie``, because
the same URL is shown in two flavours.
"""

__author__ = 'Junji NAKANISHI'
__email__ = 'jun-g at daemonfreaks.com'
__version__ = '0.3.20261209'
__url__ = 'https://github.com/daemonfreaks/pyblosxom-plugins'
__description__ = 'Lets a visitor switch to the sp flavour and stay in it.'
__license__ = 'MIT'

_FLAVOUR = 'sp'
_SET_COOKIE = 'mode=sp; path=/;'
# a date in the past makes the browser drop the cookie
_REMOVE_COOKIE = 'mode=sp; path=/; expires=Mon, 01-Jan-2001 00:00:00 GMT;'


def verify_installation(request):
    return True


def _has_cookie(header):
    """
    Whether the Cookie header ``header`` has ``mode=sp``.  The header is
    whatever the client sends, so the other cookies in it are not
    looked at and do not have to be well formed.  If there are several
    ``mode`` cookies, the first counts.
    """
    for pair in header.split(';'):
        name, _, value = pair.partition('=')
        if name.strip() == 'mode':
            # a cookie value may be in double quotes
            return value.strip() in ('sp', '"sp"')
    return False


def _vary_on_cookie(response):
    """Adds Cookie to the Vary header of the response."""
    vary = response.get_headers().get('Vary')
    response.add_header('Vary', '%s, Cookie' % vary if vary else 'Cookie')


def cb_prepare(args):
    # prepare and not filelist: Pyblosxom asks no plugin for the file
    # list after the first that answers, as the tags plugin does
    request = args['request']
    config = request.get_configuration()
    data = request.get_data()
    response = request.get_response()

    # the first value if the field is given more than once, and not an
    # uploaded file: the same reading as Pyblosxom's
    flav = request.get_form().getfirst('flav')
    if not isinstance(flav, str):
        flav = None

    if flav == 'html':
        response.add_header('Set-Cookie', _REMOVE_COOKIE)
    elif flav == _FLAVOUR:
        response.add_header('Set-Cookie', _SET_COOKIE)
    elif (flav is None
          and data.get('flavour') == config.get('default_flavour', 'html')):
        # this URL is shown in one of two flavours depending on the
        # cookie, which a cache has to know
        _vary_on_cookie(response)
        if _has_cookie(request.get_http().get('HTTP_COOKIE', '')):
            data['flavour'] = _FLAVOUR
