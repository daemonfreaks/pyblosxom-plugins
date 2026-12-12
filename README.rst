===================
 pyblosxom-plugins
===================

Plugins for Pyblosxom_, a file-based blog system.

.. _Pyblosxom: https://github.com/daemonfreaks/pyblosxom

==================  ===========================================================
Plugin              What it does
==================  ===========================================================
dirtitle_           Puts the path of a category or date page in the page title
entrymtime_         Sets the date of an entry from its metadata
ogp_                Adds Open Graph protocol tags to the pages
readonly_comments_  Shows the stored comments and accepts no new ones
recent_             Lists the most recent entries
sitemap_            Serves a ``sitemap.xml`` of the entries
sp_                 Lets a visitor switch to the ``sp`` flavour and stay in it
==================  ===========================================================


Requirements
============

* Pyblosxom 2.0, which needs Python 3.11 or later.  It is not on PyPI;
  install it from GitHub as `its README`_ describes.
* ``entrymtime`` reads more date formats with python-dateutil_
  installed.  It works without it.
* ``ogp``, ``recent`` and ``sitemap`` link to the page of an entry as
  ``<path of the entry>.html``, so the blog needs an ``html`` flavour.

Neither Pyblosxom 1.5 nor Python 2 is supported.

.. _its README: https://github.com/daemonfreaks/pyblosxom#readme
.. _python-dateutil: https://pypi.org/project/python-dateutil/


Installation
============

1. Copy the plugins you want into a directory that is listed in
   ``plugin_dirs`` in the ``config.py`` of your blog.  Each plugin is
   one file and does not depend on the others.

   .. code-block:: python

      py["plugin_dirs"] = ["/path/to/blog/plugins"]

2. Add their names to ``load_plugins``.  The order matters for
   ``dirtitle``; see below.

   .. code-block:: python

      py["load_plugins"] = ["recent", "sitemap"]

3. Check the settings.  ``dirtitle``, ``recent`` and ``sitemap`` report
   settings they cannot use, and ``entrymtime`` says so if
   python-dateutil is missing.  ``readonly_comments`` reports a
   missing directory of comments, and a blog that loads
   ``Pyblosxom.plugins.comments`` too.  ``ogp`` and ``sp`` check
   nothing.

   .. code-block:: sh

      pyblosxom-cmd test --config /path/to/the/directory/of/config.py

The docstring at the top of each file has the same description as this
page.


The plugins
===========

dirtitle
--------

Sets the ``entry_title`` variable on the page of a category or of a
date to the path of the page: ``cat/sub`` for ``/cat/sub/``,
``2020/09`` for ``/2020/09``.  A date after a category is not part of
the path: ``/cat/2020/09`` gives ``cat``.  The front page, the pages of
single entries and pages without entries are left alone.

Put the variable in the head template, as it is.  The path is escaped
for HTML, so the template must not escape it again.

.. code-block:: html

   <title>$(blog_title)$(entry_title)</title>

``Pyblosxom.plugins.entrytitle`` sets the same variable on the page of
an entry, so the two go well together.  Load ``dirtitle`` after it:

.. code-block:: python

   py["load_plugins"] = ["Pyblosxom.plugins.entrytitle", "dirtitle"]

Settings:

``entry_title_template``
    What goes into ``entry_title``; ``%(title)s`` is the path.  The
    default is ``":: %(title)s"``.  ``entrytitle`` uses the same
    setting.  ``dirtitle`` ignores a template that cannot be filled in
    and uses the default; ``entrytitle`` does not.


entrymtime
----------

Sets the date of an entry from a line in its metadata, instead of the
modification time of its file.  The date stays the same when the file
is edited, copied or checked out again.

Put an ``#entrymtime`` line in the metadata of the entry, which are
the lines that start with ``#`` right after the title::

    The title of the entry
    #entrymtime 2020-01-02 03:04:05
    <p>The body of the entry</p>

* If there are several such lines, the last one counts.
* A date without a time zone is in the local time of the server.  A
  date with one, like ``2020-01-02T03:04:05+09:00``, is that moment;
  Pyblosxom shows it in the local time of the server.
* With python-dateutil installed, the date can be in any format that
  ``dateutil.parser`` reads.  Without it, the date has to be in ISO
  8601 format, as in the examples above.
* An entry whose date cannot be read keeps the time of its file, and a
  warning goes to the log.

The plugin has no settings.


ogp
---

Adds `Open Graph protocol`_ tags (``og:title``, ``og:image`` and so on)
to the pages of the blog.  Sites that show a preview of a shared link
read these tags.

.. _Open Graph protocol: https://ogp.me/

Put the variable inside ``<head>`` in the head template:

.. code-block:: html

   <head>
     ...
     $(ogp_tag)
   </head>

The page of an entry is an ``article``: its title, its URL, the start
of its text as the description, and its first image that has an
``http`` or ``https`` URL (not, say, a ``data:`` one).  Every other page
is a ``blog`` with the title, the URL and the description of the blog
(``blog_title``, ``base_url``, ``blog_description``).

Settings, all of them optional:

``blog_image_url``
    The image for pages that have no image of their own.  Without it
    such pages get no ``og:image``.  A relative URL is relative to
    ``base_url``.  A URL that is not ``http`` or ``https`` is ignored.

``ogp_description_length``
    The description of an entry is cut after this many characters, and
    an ellipsis is added.  The default is ``200``.  A value that is not
    a whole number above zero is ignored, and the default is used.

``ogp_fb_app_id``, ``ogp_fb_admins``
    The values of ``fb:app_id`` and ``fb:admins``.

``ogp_fb_author_url``
    The value of ``article:author`` on the pages of entries.


readonly_comments
-----------------

Shows the comments that ``Pyblosxom.plugins.comments`` stored, and
accepts no new ones.  It is for a blog that has closed its comments
and still wants to show the ones it has.

Load it in place of ``Pyblosxom.plugins.comments``, not along with
it.  The flavour needs no changes: everything about showing comments
is as in ``Pyblosxom.plugins.comments``, which comes with Pyblosxom
and has the description of the templates and their variables.

* ``$(num_comments)`` is set on every entry.
* On the page of an entry, the ``comment-story`` template is added to
  the story and the ``comment`` template is rendered for each comment,
  oldest first.  The ``$(cmt_...)`` variables are the same and are
  made safe in the same way.
* ``showcomments=yes`` in the query string, the ``nocomments``
  property of an entry and the ``comment-head`` template work as they
  do there.
* Trackbacks are stored in the same files, so they are shown too.

Everything about accepting comments is gone: the ``comment-form`` and
``comment-preview`` templates are never rendered, a POST stores
nothing, no mail is sent and ``/comments.js`` is not served.  The
plugin never writes a file.

Settings, the same as in ``Pyblosxom.plugins.comments``:

``comment_dir``
    The directory of the comments.  The default is ``comments`` in the
    datadir.

``comment_ext``
    The extension of the comment files.  The default is ``cmt``.

``comment_nofollow``
    Set it to ``1`` to add ``rel="nofollow"`` to the links in the
    comments.



recent
------

Puts a list of links to the most recent entries into the ``recent``
variable, as a ``<ul id="recententries">``.  Put it in a template, for
example ``head`` or ``foot``:

.. code-block:: html

   <div class="sidebar">$(recent)</div>

The titles are put into the list as they are in the entry files, as
``$(title)`` is in the ``story`` template.

Settings:

``recent_num_entries``
    How many entries the list has.  The default is ``10``.  A value
    that is not a whole number of zero or more is ignored, and the
    default is used.


sitemap
-------

Serves a sitemap of the blog at ``$(base_url)/sitemap.xml``, in the
format of the `sitemap protocol`_, which search engines read to find
the pages of a site.  The sitemap lists every entry with its date, in
the order of the paths of the entries.  The date is the one Pyblosxom
shows for the entry: the modification time of its file, or what a
plugin like ``entrymtime`` makes of it.

.. _sitemap protocol: https://www.sitemaps.org/

The sitemap protocol wants absolute URLs, so ``base_url`` should be one
(``http://...`` or ``https://...``) if it is set in ``config.py``.

Settings:

``sitemap_url``
    The path of the sitemap after ``base_url``.  It starts with a
    slash.  The default is ``"/sitemap.xml"``.


sp
--

Lets a visitor switch to the ``sp`` flavour (for example a layout for
smartphones) and stay in it.  The blog needs an ``sp`` flavour
(``sp.flav``) next to its default one.

* ``?flav=sp`` shows the page in the ``sp`` flavour, as Pyblosxom does
  for any flavour, and sets the cookie ``mode=sp``.  The cookie lasts
  until the browser is closed.
* With that cookie, pages are shown in the ``sp`` flavour.  This
  applies to requests that would get the default flavour of the blog
  (``default_flavour``, ``html`` if it is not set).  A request that
  asks for another flavour, like ``/index.rss`` or ``?flav=rss``, gets
  that flavour.
* ``?flav=html`` shows the page in the ``html`` flavour and removes the
  cookie.
* A flavour in the path counts more than ``flav``, as always in
  Pyblosxom: ``/index.rss?flav=sp`` is shown in the ``rss`` flavour,
  and ``/entry.html?flav=sp`` in the ``html`` flavour.  The cookie is
  set all the same, so the pages after it are shown in the ``sp``
  flavour.

The plugin does not look at the user agent.  Link to ``?flav=sp`` and
``?flav=html`` from the templates, or set the cookie some other way.

Pages that follow the cookie are sent with ``Vary: Cookie``, because
the same URL is shown in two flavours.

The plugin has no settings of its own.


Development
===========

The tests take requests through Pyblosxom itself, with a blog in a
temporary directory.

.. code-block:: sh

   python -m venv .venv
   .venv/bin/python -m pip install -r requirements-test.txt
   .venv/bin/python -m pytest          # the tests
   .venv/bin/python -m pytest --cov    # with coverage

Static analysis is done with ruff_; the rules are in ``ruff.toml``.

.. code-block:: sh

   .venv/bin/python -m pip install -r requirements-lint.txt
   .venv/bin/python -m ruff check .

GitHub Actions runs the tests on Python 3.11 to 3.14 and ruff for every
pull request.

.. _ruff: https://docs.astral.sh/ruff/


License
=======

MIT.  See the file ``LICENSE``.
