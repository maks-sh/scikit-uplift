"""Generate self-contained Chinese figure labels without changing model inputs."""

FONT = """from matplotlib import font_manager

fonts = ('Noto Sans CJK SC', 'Source Han Sans SC', 'Microsoft YaHei',
         'PingFang SC', 'SimHei', 'WenQuanYi Zen Hei', 'Noto Sans CJK JP')
available = {font.name for font in font_manager.fontManager.ttflist}
plt.rcParams['font.family'] = [f for f in fonts if f in available][:1] + ['DejaVu Sans']"""

LABELS = """def label_chart():
    labels = {
%s
    }
    for item in plt.gcf().findobj(plt.Text):
        if item.get_text() in labels:
            item.set_text(labels[item.get_text()])"""

TICKS = """def label_groups():
    groups = {
%s
    }
    for ax in plt.gcf().axes:
        for axis in (ax.xaxis, ax.yaxis):
            values = [tick.get_text() for tick in axis.get_ticklabels()]
            if any(value in groups for value in values):
                axis.set_ticks(axis.get_ticklocs(), labels=[groups.get(v, v) for v in values])"""


def insert_before(source, marker, code):
    if source.count(marker) != 1:
        raise ValueError(f"Expected one occurrence of {marker!r} in the plotting cell.")
    return source.replace(marker, code + '\n' + marker)


def localize_plots(cells, plots):
    """Add font setup and translate automatic plot labels just before rendering."""
    if not plots:
        return
    if "plotly" in plots:
        for i, labels in plots["plotly"].items():
            cell = cells[int(i)]
            code = (f"fig.update_layout(xaxis_title={labels['x']!r}, yaxis_title={labels['y']!r},\n"
                    "                  font_family='Noto Sans CJK SC, Microsoft YaHei, PingFang SC, sans-serif')")
            if "trace" in labels:
                code += f"\nfig.update_traces(name={labels['trace']!r})\nfig.update_layout(legend_title_text='')"
            if "date" in labels:
                code += f"\nfig.update_xaxes(tickformat={labels['date']!r})"
            cell.source = insert_before(cell.source, "fig.show('png')", code)
        return
    setup = cells[plots["setup"]]
    snippets = [FONT]
    if not any(line in setup.source for line in ("import matplotlib.pyplot as plt", "from matplotlib import pyplot as plt")):
        snippets.insert(0, "import matplotlib.pyplot as plt")
    for key, template in (("labels", LABELS), ("groups", TICKS)):
        if key in plots:
            pairs = (f"        {k!r}: {v!r}," for k, v in plots[key].items())
            snippets.append(template % "\n".join(pairs))
    setup.source = setup.source.rstrip() + "\n\n" + "\n\n".join(snippets)
    for i in plots.get("cells", []):
        cell = cells[i]
        calls = []
        if str(i) in plots.get("xlabels", {}):
            calls.append(f"plt.xlabel({plots['xlabels'][str(i)]!r})")
            calls.append(f"plt.ylabel({plots['ylabel']!r})")
        # Seaborn resets the font when applying its theme.
        cell.source = cell.source.replace(
            "sns.set(font_scale=", "sns.set(font=plt.rcParams['font.family'], font_scale="
        )
        if "groups" in plots:
            calls.append("label_groups()")
        if "labels" in plots:
            calls.append("label_chart()")
        code = "\n".join(calls)
        for marker in ("plt.tight_layout()", "fig.tight_layout()", "plt.show()", "show_plot("):
            if marker in cell.source:
                cell.source = insert_before(cell.source, marker, code)
                break
        else:
            cell.source = cell.source.rstrip() + "\n" + code
