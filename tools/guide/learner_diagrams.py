from pathlib import Path
import re

blue, gold, purple, green, orange = "#386dd4", "#bd7700", "#8344b7", "#498828", "#cc600c"
for lang in ["en", "zh-cn"]:

    def L(en, zh):
        return en if lang == "en" else zh

    for kind, name in [
        ("x", "xlearn56"),
        ("r", "rlearn57"),
        ("dr", "drlearn58"),
        ("ct", "ct59"),
        ("to", "to60"),
    ]:
        g = []

        def t(x, y, v, c="#111", n=28, head=False):
            v = re.sub(
                r"_(\w+)",
                lambda m: (
                    f'<tspan dy="7" font-size="{n * 0.69:g}">{m[1]}</tspan><tspan dy="-7">&#8203;</tspan>'
                ),
                v,
            )
            g.append(
                f'<text x="{x}" y="{y}" font-size="{n}" fill="{c}" font-style="{"normal" if head else "italic"}" text-anchor="{"start" if head else "middle"}">{v}</text>'
            )

        def title(y, a, b):
            t(16, y, L(a, b), n=30, head=True)

        def dots(x, y, c, diag=0):
            for i in [-1, 0, 1]:
                g.append(f'<circle cx="{x + i * diag}" cy="{y + i * 6 + 1}" r="2" fill="{c}"/>')

        def par(x, y, k):
            g.append(f'<path fill="#111" d="M{x} {y - 43}q{24 * k} 43 0 86q{16 * k} -43 0 -86"/>')

        def X(x, y, r, label):
            for dx, j in [(-49, "1"), (49, "d")]:
                t(x + dx, y - 21, "x_1" + j, blue)
                t(x + dx, y + 36, "x_" + r + j, blue)
                dots(x + dx, y, blue)
            for dy in [-24, 30]:
                t(x, y + dy, "⋯", blue)
            dots(x, y, blue, 7)
            t(x, y + 71, label, blue, 25)

        def vec(x, y, r, v, c, label):
            t(x, y - 21, v + "_1", c)
            dots(x, y, c)
            t(x, y + 36, v + "_" + r, c)
            t(x, y + 71, label, c, 25)

        def label(group):
            return "model" + (
                f'<tspan dy="-11" font-size="18">{group}</tspan><tspan dy="11">&#8203;</tspan>'
                if group
                else ""
            )

        def fit(x, y, model, r, suffix, target="y", weights=False):
            t(x + (31 if model.startswith("model") else 53), y + 9, model + " = fit", n=30)
            par(x + 127, y, -1)
            X(x + 203, y, r, "X_" + suffix)
            t(x + 281, y + 7, ",", n=35)
            vec(
                x + 317,
                y,
                r,
                target,
                gold if target == "y" else purple,
                target.upper() + "_" + suffix,
            )
            if weights:
                t(x + 348, y + 7, ",", n=35)
                vec(x + 390, y, r, "s", orange, "s_train")
            par(x + (412 if weights else 339), y, 1)

        def pred(x, y, group=""):
            if group:
                t(x - 230, y + 9, "0.5 ×", n=29)
            t(x - 143, y - 7, label(group), n=29)
            t(x - 143, y + 25, "predict", n=29)
            par(x - 76, y, -1)
            X(x, y, "m", "X_test")
            par(x + 76, y, 1)

        def result(x, y):
            t(x, y + 9, "=", n=34)
            par(x + 37, y, -1)
            vec(x + 59, y, "m", "u", green, "uplift")
            par(x + 81, y, 1)

        if kind in ("ct", "to"):
            classifier = kind == "ct"
            title(
                32,
                "Training the classifier" if classifier else "Training the regressor",
                "训练分类器" if classifier else "训练回归模型",
            )
            if classifier:
                t(238, 78, "e_i = 0.5", orange)
                t(238, 116, "w_i = y_i  ⇒  z_i = 1", purple, 29)
                t(238, 155, "w_i ≠ y_i  ⇒  z_i = 0", purple, 29)
            else:
                t(85, 107, "z_i =", purple, 32)
                for x, top, bot, w in [
                    (158, "y_i w_i", "e_i", 39),
                    (318, "y_i (1 − w_i)", "1 − e_i", 78),
                ]:
                    t(x, 84, top, purple, 28)
                    t(x, 127, bot, purple, 28)
                    g.append(f'<path d="M{x - w} 96h{2 * w}" stroke="{purple}" stroke-width="2"/>')
                t(217, 105, "−", purple, 32)
                t(243, 167, L("Here, e_i = 0.2", "本例中 e_i = 0.2"), orange, 24)
            fit(472, 96, label(""), "n", "train", "z")
            title(217, "Predicting uplift", "预测增量")
            y = 280
            if classifier:
                t(190, y + 9, "2 ×", n=32)
                t(291, y - 22, "model", n=28)
                t(291, y + 7, "predict", n=28)
                t(291, y + 36, "proba", n=28)
                par(357, y, -1)
                X(433, y, "m", "X_test")
                par(509, y, 1)
                t(566, y + 9, "− 1", n=33)
                result(619, y)
            else:
                pred(467, y)
                result(584, y)
        else:
            if kind == "r":
                title(
                    32, "Fitting the visit model on the training folds", "在训练折上拟合访问模型"
                )
                fit(81, 96, "m", "p", "fold")
                t(650, 78, "Ỹ = Y − m(X)", n=30)
                t(650, 116, "W̃ = W − e(X)", n=30)
                t(650, 158, L("Residuals on held-out rows", "留出折上的残差"), n=23)
                title(213, "Training the effect model on all rows", "汇总各折，训练效应模型")
                fit(65, 275, label(""), "n", "train", "d", True)
                t(650, 264, "D = Ỹ / W̃", purple, 31)
                t(650, 306, "s = W̃²", orange, 31)
            else:
                title(
                    32,
                    *(
                        ("Training the visit models", "训练访问模型")
                        if kind == "x"
                        else (
                            "Fitting the visit models on the training folds",
                            "在训练折上拟合访问模型",
                        )
                    ),
                )
                for x, i, r in [(71, "1", "p"), (491, "0", "q")]:
                    fit(x, 96, ("P" if kind == "x" else "m") + "_" + i, r, i)
                if kind == "x":
                    title(212, "Training the effect models", "训练效应模型")
                    t(246, 251, "D_1 = Y_1 − P_0(X_1)", purple, 29)
                    t(666, 251, "D_0 = P_1(X_0) − Y_0", purple, 29)
                    fit(71, 310, label("T"), "p", "1", "d")
                    fit(491, 310, label("C"), "q", "0", "d")
                else:
                    title(212, "Correcting held-out predictions", "修正留出折预测")
                    for x, i, w, e, offset in [
                        (246, "1", "W", "e", 94),
                        (666, "0", "(1 − W)", "1 − e", 123),
                    ]:
                        t(x - 57, 271, f"S_{i} = m_{i} + {w} ×")
                        t(x + offset, 250, "Y − m_" + i)
                        t(x + offset, 290, e)
                        g.append(
                            f'<path d="M{x + offset - 48} 261h96" stroke="black" stroke-width="2"/>'
                        )
                    title(334, "Training the effect model on all rows", "汇总各折，训练效应模型")
                    fit(71, 396, label(""), "n", "train", "d")
                    t(666, 405, "D = S_1 − S_0", purple, 32)
            y = {"x": 487, "r": 452, "dr": 573}[kind]
            title(
                y - 62,
                "Predicting uplift" + (" with equal weights" if kind == "x" else ""),
                "等权预测增量" if kind == "x" else "预测增量",
            )
            if kind == "x":
                pred(276, y, "T")
                t(390, y + 9, "+", n=36)
                pred(682, y, "C")
                result(796, y)
            else:
                pred(467, y)
                result(584, y)
        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 910 {y + 92}" font-family="Times New Roman, Times, PingFang SC, serif"><rect width="100%" height="100%" fill="white"/>\n'
            + "\n".join(g)
            + "\n</svg>\n"
        )
        (
            Path(__file__).resolve().parents[2]
            / "docs/_static/images/user_guide/models"
            / (name + "_overview" + L("", ".zh_CN") + ".svg")
        ).write_text(svg)
