"""
Shows the comments that ``Pyblosxom.plugins.comments`` stored, and
accepts no new ones.  It is for a blog that has closed its comments
and still wants to show the ones it has.
"""

__author__ = 'Junji NAKANISHI <jun-g@daemonfreaks.com>'
__version__ = '0.1.20261212'
__url__ = 'https://github.com/daemonfreaks/pyblosxom-plugins'
__description__ = 'Shows the stored comments and accepts no new ones.'
__license__ = 'MIT'

import os
import urllib.parse

from Pyblosxom.plugins import comments

# Nothing in this file reads the form of a request, writes a file or
# sends mail, and it must stay that way.  The callbacks do what the
# ones of Pyblosxom.plugins.comments do to show comments, and leave out
# what those do to accept them.


def _comment_dir(config):
    """
    Returns the directory of the comments: the setting, or the default
    of Pyblosxom.plugins.comments.
    """
    if 'comment_dir' in config:
        return config['comment_dir']
    return os.path.join(config['datadir'], 'comments')


def verify_installation(request):
    config = request.get_configuration()
    good = True
    comment_dir = _comment_dir(config)
    if not os.path.isdir(comment_dir):
        print('comment_dir must be the directory of the stored comments, '
              'but it is %s, which is not a directory.  No comments will '
              'be shown.' % comment_dir)
        good = False
    if 'Pyblosxom.plugins.comments' in (config.get('load_plugins') or ()):
        print('Pyblosxom.plugins.comments is in load_plugins too.  Load '
              'one of the two, not both: with both, every comment is '
              'shown twice and new comments are accepted.')
        good = False
    return good


def cb_start(args):
    # the defaults of Pyblosxom.plugins.comments; read_comments needs
    # both settings
    config = args['request'].get_configuration()
    config['comment_dir'] = _comment_dir(config)
    if 'comment_ext' not in config:
        config['comment_ext'] = 'cmt'


def cb_prepare(args):
    """
    Decides whether this page shows comments: the page of an entry
    does, and so does any page with ``showcomments=yes`` in its query
    string.  (cb_story then shows them only if the page has one entry.)
    """
    request = args['request']
    data = request.get_data()
    query = urllib.parse.parse_qs(
        request.get_http().get('QUERY_STRING') or '')
    show = query.get('showcomments', [''])[0] == 'yes'
    if data.get('bl_type') == 'file':
        data['bl_type_file'] = 'yes'
        show = True
    data['display_comment_default'] = show


# Replaces the head template with comment-head, if the flavour has one,
# on a page with one entry.  Taken as it is: it only shows.
cb_head = comments.cb_head


def _shows_comments(args):
    renderer = args['renderer']
    entry = args['entry']
    data = args['request'].get_data()
    return ('absolute_path' in entry
            and 'nocomments' not in entry
            and len(renderer.get_content()) == 1
            and 'comment-story' in renderer.flavour
            and data.get('display_comment_default', False))


def cb_story(args):
    """
    Sets ``num_comments`` on the entry and, where the comments are
    shown, appends the comment-story template to the story template.
    """
    entry = args['entry']
    config = args['request'].get_configuration()
    if 'absolute_path' in entry and 'nocomments' not in entry:
        entry['comments'] = comments.read_comments(entry, config)
        entry['num_comments'] = len(entry['comments'])
    if _shows_comments(args):
        args['template'] += args['renderer'].flavour['comment-story']


def cb_story_end(args):
    """
    Renders the comment template once for each comment, oldest first.
    That is all: there is no form, no preview and no message about a
    rejected comment.
    """
    if not _shows_comments(args):
        return
    renderer = args['renderer']
    entry_vars = dict(args['entry'])
    stored = entry_vars.pop('comments', [])
    output = []
    for comment in stored:
        comment_vars = dict(entry_vars)
        comment_vars.update(comment)
        output.append(renderer.render_template(comment_vars, 'comment'))
    args['template'] += ''.join(output)
