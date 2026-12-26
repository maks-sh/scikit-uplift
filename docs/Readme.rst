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

Step-by-step examples
---------------------

Use ``carousel`` with at least two indented sections. Each heading starts a
step. Sphinx keeps the heading links, text and translations. The browser
generates the controls from the headings. For example, a short walkthrough
can use ordinary reStructuredText.

.. code-block:: rst

    .. carousel::
        :local:

        Draw a sample
        =============

        Pick 2,000 customers at random.

        Assign customers to groups
        ==========================

        Randomly assign 1,000 customers to each group.

        * Send a message to the treatment group.
        * Send no message to the control group.

Use ``:local:`` for an example inside a page, as in
`Data collection for uplift modeling <user_guide/introduction/data_collection.rst>`_.
Omit it to list each step in the chapter's table of contents, as in
`the A/B test <user_guide/policies/ab_test.rst>`_. Each carousel is independent.
You can include images, tables and equations in a step. A short opening
paragraph helps keep diagrams aligned as the reader moves between steps.
Check the numbered links and **Show all steps** in the HTML preview.

Simplified Chinese
------------------

Use the same dependencies as above. From the repository root, build the two
languages in separate directories and check the rendered pages against the
English originals and the current message templates.

.. code-block:: bash

    make -C docs html SPHINXOPTS="-W"
    make -C docs gettext SPHINXOPTS="-W"
    make -C docs html BUILDDIR=_build/zh_CN SPHINXOPTS="-W -D language=zh_CN"
    python notebooks/zh_CN/retailhero.py --check
    python docs/tests/check_zh_cn.py docs/_build/html docs/_build/zh_CN/html docs/_build/gettext

Open ``docs/_build/zh_CN/html/index.html``. The Chinese edition covers installation,
Quick Start, the User Guide and the tutorials in ``docs/locale/zh_CN/tutorials.json``.
Local builds use the public English ``latest`` site for API links.

Chinese tutorials
~~~~~~~~~~~~~~~~~

The registry maps each reviewed tutorial's existing page name to its Chinese
download, section, title and description. Sphinx selects the pages before it
reads or indexes them and generates the catalog from this same list. No
training data or model packages are needed to render the saved results.
To rerun plots locally, install a Chinese font such as Noto Sans CJK SC
before starting Jupyter and check that the labels render correctly.

For each new translation, start from the corresponding English notebook.
Use its filename without the extension as the key for the JSON in
``notebooks/zh_CN/``. Bind Markdown by zero-based cell position and check
the entire ordered source fingerprint, including original IDs. Limit code
replacements to comments and presentation. List image descriptions in
display order. For example, from the repository root with Python 3.11 and
``nbformat`` installed, run

.. code-block:: bash

    script=notebooks/zh_CN/generate.py
    name=pipeline_usage_EN
    python "$script" "$name" --fingerprint
    python "$script" "$name" --prepare /tmp/pipeline.ipynb
    # Run All in a fresh Jupyter kernel, then save the executed notebook.
    python "$script" "$name" --record /tmp/pipeline.ipynb
    python "$script" "$name" --check

Compare the original and Chinese runs in separate kernels with the same
dependencies, data and random seeds. Check the splits, scores, graphs,
Chinese glyphs and numbers in the text before adding the registry entry.
Commit the translation JSON, registry entry and generated notebook together.
For a prose-only correction, omit the flag to reuse verified results.
Review any source changes before updating the fingerprint and execute a new
draft for changes to code or plot labels. Use a clean HTML build when removing
pages. Pass ``--complete`` to ``check_zh_cn.py`` above to require coverage of
every distinct lesson in the original catalog.

RetailHero tutorial
~~~~~~~~~~~~~~~~~~~

Edit the Markdown sections in ``notebooks/zh_CN/retailhero.md``. Keep their
original cell IDs. Run ``python notebooks/zh_CN/retailhero.py`` to refresh
``notebooks/RetailHero_ZH.ipynb`` with the saved results. Commit both files.

The English notebook supplies the code. The generator checks a digest of the
ordered cell types, source and Colab IDs, including cells with no ID. If it
changes, review the English diff, Markdown bindings and presentation edits
before accepting the new digest. When code or plot labels change, start again
from a clean notebook.

.. code-block:: bash

    python notebooks/zh_CN/retailhero.py --prepare /tmp/retailhero.ipynb
    # Run All in a fresh Jupyter kernel, then save the executed notebook.
    python notebooks/zh_CN/retailhero.py --record /tmp/retailhero.ipynb
    python notebooks/zh_CN/retailhero.py --check

Use Python 3.11 with a Chinese font such as Noto Sans CJK SC. Check the
rendered glyphs and all numbers quoted in the text. Run the English and
Russian notebooks in the same environment in separate directories, since
each writes ``sub1.csv``. Compare validation rankings and predictions by
``client_id``. The first row before rounding determines which model to refit.
Test data is used only for prediction.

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

Create a separate `Read the Docs translation project <https://docs.readthedocs.com/platform/latest/localization.html>`_
for this repository. Select Simplified Chinese (``zh-cn``), use the same
``docs-release`` branch as the English project and link the two under
**Translations** in the English project. Enable only versions that include
the Chinese catalogs and build settings.

After both builds are live, open the language selector above search on the
English site. Check that a shared tutorial opens its Chinese translation and
an English-only API page opens the Chinese homepage. Use the
`Read the Docs flyout <https://docs.readthedocs.com/platform/latest/flyout-menu.html>`_
to switch back from Chinese. Check canonical URLs, hosted search and a
Chinese notebook download on the live domain.
