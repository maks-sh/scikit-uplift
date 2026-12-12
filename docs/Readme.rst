.. _uplift-modeling.com: https://www.uplift-modeling.com/en/latest/index.html

Documentation
===============

The full documentation is available at `uplift-modeling.com`_.

To build the documentation locally, install `Pandoc <https://pandoc.org/installing.html>`_
and run the following commands from the repository root.

.. code-block:: bash

    python -m pip install . -r docs/requirements.txt
    make -C docs html

Open ``docs/_build/html/index.html`` in your browser.

To publish a tutorial, save the notebook with its outputs in ``notebooks/``.
In ``docs/tutorials/``, add a ``.nblink`` file pointing to the notebook and list
the page in ``docs/tutorials.rst``. The filename sets the public URL, so use
descriptive lowercase words separated by hyphens, such as ``uplift-metrics.nblink``.
The build renders the saved outputs without running the cells.

For an English/Russian pair, give the Russian page the same filename with
``-ru`` before the extension. Sphinx sets each page's language and uses the
configured public base URL to link both versions with ``hreflang``.

Simplified Chinese
------------------

Use the same dependencies as above. From the repository root, build the two
languages in separate directories and check the rendered pages against the
English originals and the current message templates.

.. code-block:: bash

    make -C docs html SPHINXOPTS="-W"
    make -C docs gettext SPHINXOPTS="-W"
    make -C docs html BUILDDIR=_build/zh_CN SPHINXOPTS="-W -D language=zh_CN"
    python docs/tests/check_zh_cn.py docs/_build/html docs/_build/zh_CN/html docs/_build/gettext

Open ``docs/_build/zh_CN/html/index.html``. The Chinese edition covers installation,
Quick Start and the User Guide. Links to the API and notebooks open the original
language. Local builds use the public English ``latest`` site for these links.

Updating a translation
~~~~~~~~~~~~~~~~~~~~~~

The English source sets the page path and anchor IDs. Sphinx extracts one
gettext catalog per page. After rebuilding ``gettext``, use Babel (installed with
Sphinx) to refresh a single page. This command updates the datasets catalog.

.. code-block:: bash

    page=user_guide/datasets/index
    pybabel update -l zh_CN --no-wrap --no-fuzzy-matching --init-missing \
        -i "docs/_build/gettext/$page.pot" \
        -o "docs/locale/zh_CN/LC_MESSAGES/$page.po"

Translate prose, headings, descriptions and image alt text in ``msgstr``.
Keep role targets, links, formulas, code and bibliographic entries intact.
Copy the original into ``msgstr`` when it should stay unchanged. Review changed
messages before adding a new page to ``CHINESE_PAGES`` in ``docs/conf.py``.
Sphinx falls back to English for stale or empty entries, so rerun the checks
above. Commit the reviewed ``.po`` files. Sphinx compiles ``.mo`` files locally.

Use 增量建模 for uplift modeling, 响应率 for response rate, 干预组 and 对照组 for
treatment and control, 个体处理效应 for ITE and 条件平均处理效应 for CATE.
Shared UI strings live in ``sphinx.po``. Add compound search terms to
``docs/locale/zh_CN/search.txt`` when jieba splits a technical term too finely.

Hosting
~~~~~~~

A local build sets the HTML language to ``zh-CN``. To serve
``/zh-cn/<version>/``, a maintainer must configure a separate
`Read the Docs translation project <https://docs.readthedocs.com/platform/stable/localization.html>`_
for the same repository, select Simplified Chinese (``zh-cn``), match the
parent project's ``docs-release`` branch and active versions, and link it under
the English project's Translations settings. Enable only versions that include
these catalogs and build settings. Check both projects' canonical URLs, version
selector, search and 404 links on the intended domain. No English/Chinese
``hreflang`` links are advertised before both translations are available.
