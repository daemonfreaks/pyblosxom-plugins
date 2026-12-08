# coding: utf-8
"""
recent.py

This plugin provides a list of the most recent entries in the ``recent``
variable, as a ``<ul id="recententries">`` of links.  Put ``$(recent)``
in a template, for example ``head`` or ``foot``.

The list has ten entries.  To change that, set ``recent_num_entries``
in ``config.py``::

    py["recent_num_entries"] = 5

The titles are put into the list as they are in the entry files, as
``$(title)`` is in the ``story`` template.
"""

__author__ = 'Junji NAKANISHI <jun-g@daemonfreaks.com>'
__version__ = 'version 0.2.20261209'
__url__ = 'https://github.com/daemonfreaks/pyblosxom-plugins'
__description__ = 'This is a PyBlosxom plugin that provides recent entry list'

import time

from Pyblosxom import tools, entries


def verify_installation(request):
    return True


def cb_prepare(args):
    request = args['request']
    data = request.get_data()
    config = request.get_configuration()
    num_entries = int(config.get('recent_num_entries', 10))

    # sorted by the time and then by the name, so that entries with the
    # same time are all kept and their order is always the same
    entries_by_time = []
    for filename in tools.walk(request, config['datadir']):
        timetuple = tools.filestat(request, filename)
        entries_by_time.append((time.mktime(timetuple), filename))
    entries_by_time.sort(reverse=True)

    recent = []
    for _, filename in entries_by_time[:num_entries]:
        entry = entries.fileentry.FileEntry(request, filename,
                                            config['datadir'])
        url = '%s/%s.html' % (config['base_url'], entry.get('file_path'))
        recent.append('<li><a href="%s">%s</a></li>'
                      % (url, entry.get('title')))
    data['recent'] = '<ul id="recententries">\n%s\n</ul>' % ('\n'.join(recent))
