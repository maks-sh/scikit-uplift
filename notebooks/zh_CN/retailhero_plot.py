from matplotlib import font_manager


def label_predictions(axes):
    fonts = ("Noto Sans CJK SC", "Source Han Sans SC", "Microsoft YaHei", "SimHei", "PingFang SC")
    available = {font.name for font in font_manager.fontManager.ttflist}
    family = next((name for name in fonts if name in available), None)
    labels = [
        ("发短信时的购买概率", "发短信", "预测购买概率"),
        ("不发短信时的购买概率", "不发短信", "预测购买概率"),
        ("短信带来的预测增量", "预测增量", "购买概率之差"),
    ]
    fig = axes[0].figure
    fig.set_size_inches(10, 3.8)
    axes[0].set_ylabel("顾客人数" if family else "Customers", fontfamily=family, fontsize=12)
    for i, (ax, color) in enumerate(zip(axes, ("#1466ab", "#c96618", "#087c70"))):
        title, legend, xlabel = labels[i]
        ax.patches[0].set(facecolor=color, alpha=0.9)
        ax.set_title(title if family else ax.get_title(), fontfamily=family, fontsize=13, pad=10)
        ax.set_xlabel(xlabel if family else ("Probability" if i < 2 else "Difference"),
                      fontfamily=family, fontsize=12)
        if family:
            ax.legend([legend], prop={"family": family, "size": 11}, frameon=False)
        else:
            ax.legend(fontsize=11, frameon=False)
        ax.locator_params(axis="x", nbins=4)
        ax.margins(y=0.25)
        ax.set_axisbelow(True)
        ax.grid(axis="y", alpha=0.25)
        ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
