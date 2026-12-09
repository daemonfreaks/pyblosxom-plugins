# coding: utf-8
"""
Puts the path of a category or date page into the ``entry_title``
variable, for the ``<title>`` of the page.

On the page of a category or of a date, ``entry_title`` is the path of
the page: ``cat/sub`` for ``/cat/sub/``, ``2020/09`` for ``/2020/09``.
A date after a category is not part of the path: ``/cat/2020/09`` gives
``cat``.  The front page, the pages of single entries and pages without
entries are left alone, so this plugin goes well with
``Pyblosxom.plugins.entrytitle``, which sets the variable on the page
of an entry.  Load ``dirtitle`` after it.

To use, add the variable to the head template, as it is::

    <title>$(blog_title)$(entry_title)</title>

The path is escaped for HTML, so the template must not escape it again.

The value is ``:: `` followed by the path.  To change that, set
``entry_title_template`` in ``config.py``; ``entrytitle`` uses the same
setting::

    py["entry_title_template"] = ":: %(title)s"

This plugin ignores a template that cannot be filled in and uses the
default; ``entrytitle`` does not.
"""

__author__ = 'Junji NAKANISHI <jun-g@daemonfreaks.com>'
__version__ = '0.2.20261209'
__url__ = 'https://github.com/daemonfreaks/pyblosxom-plugins/'
__description__ = 'Puts the path of a category or date page in the page title.'
__license__ = 'MIT'

import html
import posixpath

_DEFAULT_TEMPLATE = ':: %(title)s'


def _fill(tmpl, path):
    """
    Returns the template ``tmpl`` with ``path`` filled in.  Raises
    TypeError, ValueError or KeyError if the template is not a string
    that can be filled in with ``%(title)s``.
    """
    if not isinstance(tmpl, str):
        raise TypeError('not a string')
    if '%(title)s' not in tmpl:
        raise ValueError('no %(title)s in it')
    return tmpl % {'title': path}


def verify_installation(request):
    config = request.get_configuration()
    tmpl = config.get('entry_title_template', _DEFAULT_TEMPLATE)
    try:
        _fill(tmpl, 'a/path')
    except (TypeError, ValueError, KeyError) as e:
        print('entry_title_template must be a string with %%(title)s in '
              'it, like %r, but it is %r (%s: %s).  The default is used '
              'instead.' % (_DEFAULT_TEMPLATE, tmpl, type(e).__name__, e))
        return False
    return True


def _path(pi_bl):
    """
    Returns the path of a listing page for the title: without the
    slashes around it and without a last part that is ``index`` or
    ``index.<flavour>``, so that ``/cat``, ``/cat/`` and
    ``/cat/index.html`` are all ``cat``.
    """
    parts = [part for part in pi_bl.split('/') if part]
    if parts and posixpath.splitext(parts[-1])[0] == 'index':
        parts.pop()
    return '/'.join(parts)


def cb_head(args):
    entry = args['entry']
    req = args['request']
    data = req.get_data()
    # a page that lists entries, however many; not the page of one
    # entry and not a page that was not found
    if data.get('bl_type') == 'dir' and data.get('entry_list'):
        config = req.get_configuration()
        tmpl = config.get('entry_title_template', _DEFAULT_TEMPLATE)
        # the path comes from the request, and the template prints the
        # variable as it is
        pi_bl = data.get('pi_bl')
        path = html.escape(_path('' if pi_bl is None else str(pi_bl)))
        if path:
            try:
                entry['entry_title'] = _fill(tmpl, path)
            except (TypeError, ValueError, KeyError):
                # one wrong setting must not break every listing page
                entry['entry_title'] = _fill(_DEFAULT_TEMPLATE, path)
        else:
            entry['entry_title'] = ''
    return args
