"""Bilingual summaries for the public API. Keep the original module URLs."""
from pathlib import Path
from jinja2 import Environment, FileSystemLoader
from bs4 import BeautifulSoup

ROOT = Path(__file__).parent
GROUPS = [
    ('models', 'Models', '模型', """
SLearner|Fit one model with treatment as a feature.|用一个模型将干预作为特征。
TLearner|Fit a separate model for each treatment and control.|为每种干预和对照组分别拟合模型。
XLearner|Combine effect estimates from treatment and control groups.|合并干预组和对照组的效应估计。
RLearner|Estimate effects from outcome and treatment residuals.|用结果和干预的残差估计效应。
DRLearner|Learn effects from doubly robust estimates.|使用双重稳健估计学习干预效应。
ClassTransformation|Turn a binary uplift problem into classification.|将二元结果的增量建模转化为分类问题。
ClassTransformationReg|Fit a regressor to a transformed outcome.|对变换后的结果拟合回归模型。
"""),
    ('metrics','Metrics','评估指标',"""
uplift_at_k|Estimate uplift among the top-ranked customers.|估计排名靠前的顾客的增量。
gain_curve|Measure cumulative gain as the audience grows.|计算随目标人群扩大而变化的累计收益。
gain_auc_score|Compute the area under the gain curve.|计算收益曲线下面积。
rank_average_treatment_effect|Evaluate a ranking across targeting fractions.|在不同覆盖比例下评估排序。
uplift_curve|Compute the uplift curve.|计算增量曲线。
perfect_uplift_curve|Build the reference curve for a perfect ranking.|生成理想排序的增量曲线。
uplift_auc_score|Score a ranking using the area under the uplift curve.|用增量曲线下面积评估排序。
qini_curve|Compute the Qini curve for a ranking.|计算排序的 Qini 曲线。
perfect_qini_curve|Build the reference Qini curve.|生成理想 Qini 曲线。
qini_auc_score|Compute the normalized Qini coefficient.|计算归一化 Qini 系数。
uplift_by_percentile|Estimate uplift in each score band.|估计各分数段的增量。
response_rate_by_percentile|Measure response rates by score band.|计算各分数段的响应率。
treatment_balance_curve|Check treatment allocation along a ranking.|检查排序中干预组的占比。
average_squared_deviation|Compare training and validation uplift by score band.|比较训练集和验证集在各分数段的增量。
max_prof_uplift|Estimate campaign profit at each cutoff.|估计不同投放阈值下的利润。
make_uplift_scorer|Use an uplift metric in scikit-learn model selection.|在 scikit-learn 模型选择中使用增量指标。
recommend_treatment|Choose a treatment for each customer.|为每位顾客选择干预。
evaluate_policy|Estimate the value of a treatment policy.|估计干预策略的价值。
treatment_policy_at_budget|Choose treatments within a budget.|在预算内选择干预。
multi_treatment_qini_curve|Compute a Qini curve for multiple treatments.|计算多种干预下的 Qini 曲线。
policy_calibration_table|Compare predicted and observed policy gains.|比较策略的预测收益和观测收益。
make_policy_scorer|Score policies during model selection.|在模型选择时评估干预策略。
"""),
    ('viz','Plots','绘图',"""
plot_uplift_preds|Compare distributions of predicted uplift.|比较预测增量的分布。
plot_qini_curve|Plot a Qini curve.|绘制 Qini 曲线。
plot_multi_treatment_qini|Plot Qini curves for multiple treatments.|绘制多种干预下的 Qini 曲线。
plot_policy_calibration|Plot predicted and observed policy gains.|绘制策略的预测收益和观测收益。
plot_uplift_curve|Plot an uplift curve.|绘制增量曲线。
plot_treatment_balance_curve|Visualize treatment balance across the ranking.|绘制干预组占比随排序的变化。
plot_uplift_by_percentile|Compare uplift across score bands.|比较各分数段的增量。
"""),
    ('datasets','Datasets','数据集',"""
make_uplift_classification|Generate a synthetic classification experiment.|生成合成分类试验数据。
fetch_hillstrom|Hillstrom email experiment|Hillstrom 邮件试验
fetch_criteo|Criteo advertising experiment|Criteo 广告试验
fetch_criteo_uvet|Criteo UVET bid multiplier experiment|Criteo UVET 出价倍数试验
fetch_x5|X5 RetailHero SMS experiment|X5 RetailHero 短信试验
fetch_lenta|Lenta retail campaign|Lenta 零售营销活动
fetch_megafon|MegaFon synthetic competition data|MegaFon 竞赛合成数据
fetch_lazada|Lazada voucher experiment|Lazada 优惠券试验
fetch_orange|Orange Belgium customer retention campaigns|Orange 比利时客户留存活动
fetch_michigan|Michigan household experiment|密歇根家庭试验
fetch_gym|Gym attendance incentives|健身房出勤激励试验
get_data_dir|Locate the dataset cache.|查看数据集缓存目录。
clear_data_dir|Remove cached datasets.|删除缓存的数据集。
"""),
    ('migration','Migration','迁移指南',"""
SoloModel|Deprecated. Use SLearner.|已弃用，改用 SLearner。
TwoModels|Deprecated. Use TLearner.|已弃用，改用 TLearner。
weighted_average_uplift|Deprecated. See the migration guide for alternatives.|已弃用，请参阅迁移指南。
""")
]


def directory(body, zh, version):
    source = BeautifulSoup(body, 'html.parser')
    entries = []
    paths = set()
    for key,en,cn,items in GROUPS:
        group = []
        for line in items.strip().splitlines():
            name, english, chinese = line.split('|')
            module = key if key != 'migration' else ('metrics' if name.startswith('weighted') else 'models')
            href = f'{module}/{name}.html'
            paths.add(href)
            group.append((name, chinese if zh else english, module, href))
        entries.append((key, cn if zh else en, group))
    if not zh:
        actual = {a['href'] for a in source.select('.toctree-l2 > a') if not a['href'].startswith('../')}
        if actual != paths:
            raise ValueError(f'Update API directory: {actual ^ paths}')
    template = Environment(loader=FileSystemLoader(ROOT.parents[1]/'_templates'),autoescape=True).get_template('api-directory.html')
    return template.render(zh=zh,groups=entries,anchor=source.h1.a,root=f'/en/{version}/api/' if zh else '')


def module_body(html, page):
    """Use the same summaries as the main catalogue on module landing pages."""
    _, module, name = page.split('/')
    body = BeautifulSoup(html, 'html.parser')
    title = body.h1
    if not title:
        return html
    if name != 'index':
        if not title.select_one('a.reference'):
            return html
        parent = title.select_one('a.reference').extract()
        parent.string = 'sklift.' + module
        permalink = title.select_one('.headerlink').extract()
        title.clear()
        title.append(name)
        title.append(permalink)
        title['class'] = ['symbol-title']
        path = body.new_tag('div', attrs={'class': 'symbol-module'})
        path.append(parent)
        title.insert_before(path)
        return str(body)

    summaries = {line.split('|')[0]: line.split('|')[1] for *_, items in GROUPS
                 for line in items.strip().splitlines()}
    buckets = {
        'models': [('Meta-learners', 5), ('Target transformations', 2)],
        'metrics': [('Ranking and gain', 4), ('Uplift and Qini curves', 6),
                    ('Diagnostics and scoring', 6), ('Treatment policies', 6)],
        'datasets': [('Experiments and competition data', 10), ('Synthetic data', 1), ('Local cache', 2)],
        'viz': [('Plots', 7)]
    }
    names = [line.split('|')[0] for key, _, _, items in GROUPS if key == module
             for line in items.strip().splitlines()]
    if module == 'datasets':
        names = names[3:] + names[:3]
    links = {a['href'].split('.')[0]: a for a in body.select('.toctree-l1 > a')}
    wrappers = body.select('.toctree-wrapper')
    groups = list(buckets[module])
    legacy = [n for n in links if n not in names]
    if legacy:
        groups.append(('Deprecated', len(legacy)))
        names.extend(legacy)
    if set(names) != set(links) or len(names) != sum(n for _, n in groups):
        raise ValueError(page)
    directory = body.new_tag('div', attrs={'class': 'module-groups toctree-wrapper'})
    for label, size in groups:
        heading = body.new_tag('h2')
        heading.string = label
        directory.append(heading)
        listing = body.new_tag('ul')
        for symbol in names[:size]:
            row = body.new_tag('li')
            link = links[symbol].extract()
            link.clear()
            code = body.new_tag('code')
            code.string = symbol
            desc = body.new_tag('span')
            desc.string = summaries[symbol]
            link.extend([code,desc])
            row.append(link)
            listing.append(row)
        directory.append(listing)
        names = names[size:]
    wrappers[0].insert_before(directory)
    for wrapper in wrappers:
        wrapper.decompose()
    return str(body)
