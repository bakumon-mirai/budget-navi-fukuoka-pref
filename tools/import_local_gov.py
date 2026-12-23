"""「予算ビュー」形式（local-gov スキーマ）の当初予算 JSON から data/*.json を作る。

予算説明書の「目」ごとの本年度額・前年度額・財源内訳が入った検算済み JSON を読み、
一般会計だけを款・項・目に集計して、このサイトのデータ形式（千円）で書き出す。
金額の補正や差額の穴埋めは行わない（合計が合わなければ止まる）。

使い方:
    python3 tools/import_local_gov.py <当初予算の JSON>
    python3 tools/build_site.py
    python3 tools/check.py
"""
import json
import pathlib
import sys
from collections import OrderedDict

ROOT = pathlib.Path(__file__).resolve().parent.parent

# サンキー図の左列（歳入）のまとめ方。ここに無い款は「その他の収入」に入れる
OWN_GROUP = ('地方消費税清算金', '地方消費税交付金', '地方交付税', '国庫支出金')
KOUFU = (
    '地方譲与税', '利子割交付金', '配当割交付金', '株式等譲渡所得割交付金', '分離課税所得割交付金',
    '法人事業税交付金', 'ゴルフ場利用税交付金', '環境性能割交付金', '自動車取得税交付金', '軽油引取税交付金',
    '国有提供施設等所在市助成交付金', '地方特例交付金', '交通安全対策特別交付金',
)
# 金額が小さく、図では「その他の款」にまとめる歳出の款
SMALL_EXP = {
    'prefecture': ('議会費', '環境費', '災害復旧費', '予備費'),
    'designated': ('議会費', '災害復旧費', '諸支出金', '予備費'),
}


def sen(x):
    """円 → 千円。千円未満の端数があれば止める。"""
    v = (x or {}).get('v') or 0
    if v % 1000:
        raise SystemExit(f'千円未満の端数があります: {v}')
    return v // 1000


def nm(s):
    """廃止された款・目に付く「▲」を外す。"""
    return s.lstrip('▲').strip()


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    src = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding='utf-8'))
    cfg = json.loads((ROOT / 'site.config.json').read_text(encoding='utf-8'))
    muni = cfg['municipality']
    if src.get('unit_source') != '千円' or src.get('basis') != 'initial':
        raise SystemExit('当初予算（basis: initial・原本の単位は千円）の JSON ではありません。')
    rows = [r for r in src['rows'] if r['account'] == 'general']
    rev = [r for r in rows if r['side'] == 'revenue']
    exp = [r for r in rows if r['side'] == 'expense']
    small = SMALL_EXP[muni['category']]

    def rev_group(kan):
        if kan == muni['taxName'] or kan == muni['bondName'] or (muni.get('prefGrantName') and kan == muni['prefGrantName']):
            return kan
        if kan in OWN_GROUP:
            return kan
        if kan in KOUFU:
            return '譲与税・各種交付金'
        return '基金の取り崩しなど' if kan == '繰入金' else 'その他の収入'

    # 歳入（款・項）
    rev_kan, rev_kou = OrderedDict(), OrderedDict()
    for r in rev:
        kan, kou = r['kan']['name'], nm(r['kou']['name'])
        k = rev_kan.setdefault(kan, {'no': r['kan']['no'], 'kan': kan, 'amount': 0, 'prev': 0, 'group': rev_group(kan)})
        k['amount'] += sen(r['amount'])
        k['prev'] += sen(r['previous'])
        p = rev_kou.setdefault((kan, kou), {'kan': kan, 'kou': kou, 'amount': 0})
        p['amount'] += sen(r['amount'])
    # 前年度にだけあった款（今年度 0 円）
    for r in src.get('previous_only_kan') or []:
        if r['account'] == 'general' and r['side'] == 'revenue':
            kan = r['kan']['name']
            rev_kan[kan] = {'no': len(rev_kan) + 1, 'kan': kan, 'amount': 0, 'prev': sen(r['previous']), 'group': rev_group(kan)}

    # 繰入金の内訳。財政調整基金以外で一般財源に数えられているものは、元データで照合済みの行（refs）だけに ippan を付ける
    ippan_ids = set()
    for g in (src.get('general_fund') or {}).get('rows') or []:
        if g.get('basis') == 'matched' and '繰入金' in g['label']:
            ippan_ids.update(g.get('refs') or [])
    kikin = []
    for r in rev:
        if r['kan']['name'] != '繰入金':
            continue
        name = nm(r['moku']['name'])
        row = {'fund': name, 'amount': sen(r['amount']), 'prev': sen(r['previous'])}
        if name.startswith('財政調整基金'):
            row['type'] = 'zaicho'
        elif r['kou']['name'] == '特別会計繰入金' or '特別会計繰入金' in name:
            row['type'] = 'kaikei'
        if r['id'] in ippan_ids and row.get('type') != 'zaicho':
            row['ippan'] = row['amount']
        kikin.append(row)

    # 歳出（款・項・目）
    exp_kan, exp_kou, projects = OrderedDict(), OrderedDict(), []
    for r in exp:
        kan, kou = r['kan']['name'], r['kou']['name']
        amount, prev, f = sen(r['amount']), sen(r['previous']), r.get('funding') or {}
        k = exp_kan.setdefault(kan, {
            'no': r['kan']['no'], 'kan': kan, 'amount': 0, 'prev': 0,
            'kenkoku': 0, 'chihousai': 0, 'sonota': 0, 'ippan': 0,
            'group': 'その他の款' if kan in small else kan,
        })
        k['amount'] += amount
        k['prev'] += prev
        for dst, key in (('kenkoku', 'national'), ('chihousai', 'bond'), ('sonota', 'other'), ('ippan', 'general')):
            k[dst] += sen(f.get(key))
        p = exp_kou.setdefault((kan, kou), {'kan': kan, 'kou': kou, 'amount': 0})
        p['amount'] += amount
        projects.append({
            'id': f'P{len(projects) + 1:03d}', 'kan': kan, 'kou': kou, 'name': nm(r['moku']['name']), 'amount': amount,
            'page': r['pages'][0]['page'], 'prev_budget': prev, 'prev_kessan': None, 'prev_page': None,
        })

    total, prev_total = muni['budgetTotalThousand'], muni['prevBudgetTotalThousand']
    for label, got, want in (
        ('歳入', sum(k['amount'] for k in rev_kan.values()), total),
        ('歳出', sum(k['amount'] for k in exp_kan.values()), total),
        ('歳入（前年度）', sum(k['prev'] for k in rev_kan.values()), prev_total),
        ('歳出（前年度）', sum(k['prev'] for k in exp_kan.values()), prev_total),
    ):
        if got != want:
            raise SystemExit(f'{label}の合計 {got:,} 千円が site.config.json の総額 {want:,} 千円と一致しません。')

    out = {
        'rev_kan': list(rev_kan.values()), 'rev_kou': list(rev_kou.values()), 'rev_kikin': kikin,
        'exp_kan': list(exp_kan.values()), 'exp_kou': list(exp_kou.values()), 'projects': projects,
    }
    for name, data in out.items():
        (ROOT / 'data' / f'{name}.json').write_text(json.dumps(data, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
        print(f'data/{name}.json: {len(data)} 件')


if __name__ == '__main__':
    main()
