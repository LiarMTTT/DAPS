"""Offline character control routes. Read the HTML's data block without running any JavaScript."""
import argparse
import json
from pathlib import Path
import re
import sys
import unicodedata
from urllib.parse import urlsplit

PAGE = Path(__file__).resolve().parent.parent / 'references' / 'routes.html'
BOOKS = ('goals', 'controls', 'systems')
PROOF = {
    'static': '离线核对 Maya 2027 随附的 8 份工程。5 份能从 IK 和 FK 输入追到关节输出。另 3 份有求解器，未见同类手柄声明。未启动 Maya 或测实际响应。|Eight Maya 2027 sample files inspected offline. Five link IK and FK inputs to joint outputs. Three contain a solver without those handle declarations. No host session or response test.',
    'native': '原生示教|Native example',
    'variant': '仅同类绑定试动，插件与导出待验|Related rig only. Verify plugin and export',
    'docs': '原厂资料，未在目标端运行|Documentation only. Verify on target',
    'asset': '已有绑定试动|Existing rig test',
    'lab': '独立示教|Isolated demonstration',
    'mixed': '原架加临时输入|Original rig + temporary inputs',
    'tool': '自带工具后台测试|Bundled tool tested headlessly',
}


def read_catalog():
    page = PAGE.read_text(encoding='utf8')
    block = re.findall(r'<script type="application/json" id="catalog">(.*?)</script>', page, re.S)
    if len(block) != 1:
        raise ValueError('Missing or duplicated catalog')
    d = json.loads(block[0])
    if d['schema'] != 'daps.control-routes/1':
        raise ValueError('Unknown schema')
    return d


def local(value, index):
    if isinstance(value, str) and '|' in value:
        return value.split('|')[index]
    if isinstance(value, list):
        return [local(v, index) for v in value]
    if isinstance(value, dict):
        return {k: local(v, index) for k, v in value.items()}
    return value


def check(d):
    def need(ok, text):
        if not ok:
            raise ValueError(text)

    def translations(row, keys):
        for key in keys.split():
            need(len(row[key].split('|')) == 2 and all(k.strip() for k in row[key].split('|')), key)

    seen = {k: set() for k in ('controls', 'systems', 'sources')}
    for k, row in d['goals'].items():
        translations(row, 'name brief start flow done check')
        selected = row['controls']+row['extra']
        choices = [c['system'] for c in row['choices']]
        need(row['controls'] and len(set(selected)) == len(selected), k)
        need(len(set(choices)) == len(choices) >= 2, k)
        for c in row['choices']:
            translations(c, 'why')
            need(c.get('proof', 'docs') in PROOF, 'evidence: '+k)
        seen['systems'].update(choices)
        seen['controls'].update(selected)
    for k, row in d['controls'].items():
        translations(row, 'name use action test danger example')
        need(row['sources'] and row['proof'] in PROOF, k)
        need(any(k in s['controls'] for s in d['systems'].values()), k)
        seen['sources'].update(row['sources'])
    for k, row in d['systems'].items():
        translations(row, 'use start steps test limit')
        need(row['sources'] and row['proof'] in PROOF and row['controls'], k)
        need(set(row['controls']) <= d['controls'].keys(), k)
        seen['sources'].update(row['sources'])
    samples = d['systems']['hik']['asciiSamples']
    need(d['systems']['hik']['proof'] == 'static' and sum(r['files'] for r in samples) == 8, 'HumanIK scope')
    for row in samples:
        translations(row, 'label')
        need(all(type(row[f]) is int and row[f] >= 0 for f in
                 ('files', 'controlSets', 'ik', 'fk', 'joints', 'channels')), 'HumanIK sample')
    for k, (label, url) in d['sources'].items():
        need(label and urlsplit(url).scheme == 'https' and urlsplit(url).hostname, k)
    for kind, ids in seen.items():
        need(ids == d[kind].keys(), f'{kind}: {ids ^ d[kind].keys()}')
    for kind in BOOKS:
        need(d['terms'][kind].keys() == d[kind].keys(), 'aliases: '+kind)
        for words in d['terms'][kind].values():
            need(all(x.strip() for x in words.split('|')), 'empty alias')
    case = d['bundle']
    translations(d, 'policy limit')
    translations(case, 'name prompt')
    need(set(case['ids']) <= d['goals'].keys() and len(set(case['ids'])) == len(case['ids']) > 1, 'case')
    for label, text in case['steps']:
        translations(dict(label=label, text=text), 'label text')
    for language in (0, 1):
        _, selected = search(d, local(case['prompt'], language))
        need(set(selected) == set(case['ids']), 'example search does not match goals: '+str(selected))
    return dict(version=d['version'], **{k: len(d[k]) for k in (*BOOKS, 'sources')})


def detail(d, kind, key):
    row = dict(id=key, **d[kind][key])
    row['page'] = 'references/routes.html#'+kind[:-1]+'/'+key
    if kind != 'goals':
        row['evidence'] = PROOF[row['proof']]
        row['goals'] = {k: g['name'] for k, g in d['goals'].items()
                        if (key in g['controls']+g['extra'] if kind == 'controls'
                            else any(c['system'] == key for c in g['choices']))}
        row['references'] = [d['sources'][s] for s in row.pop('sources')]
    if kind == 'controls':
        row['systems'] = {k: v['name'] for k, v in d['systems'].items() if key in v['controls']}
    for field in ('controls', 'extra'):
        if field in row:
            row[field] = {k: d['controls'][k]['name'] for k in row[field]}
    if kind == 'goals':
        row['policy'] = d['policy']
        row['evidence_limit'] = d['limit']
        row['choices'] = [dict(c, name=d['systems'][c['system']]['name'],
                               evidence=PROOF[c.get('proof', d['systems'][c['system']]['proof'])])
                          for c in row['choices']]
    return row


def normal(value):
    return ' '.join(unicodedata.normalize('NFKC', value).lower().split())


def has(text, term):
    if not term:
        return False
    front = r'(?<![a-z0-9])' if re.search('[a-z0-9]', term[0]) else ''
    back = r'(?![a-z0-9])' if re.search('[a-z0-9]', term[-1]) else ''
    return re.search(front + re.escape(term) + back, text) is not None


def search(d, term):
    q = normal(term)
    words, direct, result = {}, {}, {}
    for kind in BOOKS:
        words[kind] = {k: list(map(normal, aliases.split('|'))) for k, aliases in d['terms'][kind].items()}
        direct[kind] = [k for k, terms in words[kind].items() if any(has(q, x) for x in terms)]
    exact_system = any(q in words['systems'][k] for k in direct['systems'])
    for kind in BOOKS:
        hits = []
        for k, v in d[kind].items():
            if exact_system and kind == 'systems' and k not in direct[kind]:
                continue
            head = normal(' '.join([k, v['name'], v.get('alias', '')]))
            body = normal(' '.join([*[x for x in v.values() if isinstance(x, str)],
                                    *[d['systems'][c['system']]['name']+' '+c['why']
                                      for c in v.get('choices', [])]]))
            if not q or has(head, q) or q in words[kind][k]:
                score = 0
            elif k in direct[kind]:
                score = 1
            elif has(body, q):
                score = 2
            elif kind == 'goals' and any(c['system'] in direct['systems'] for c in v['choices']):
                score = 3
            elif kind == 'goals' and not direct['goals'] and not exact_system and set(v['controls']).intersection(direct['controls']):
                score = 4
            else:
                continue
            hits.append((score, k, v['name']))
        result[kind] = {k: name for _, k, name in sorted(hits, key=lambda row: row[0])}
    return result, direct['goals']


def combine(d, ids):
    rows = [d['goals'][k] for k in ids]
    core = {k: d['controls'][k]['name'] for g in rows for k in g['controls']}
    optional = {k: d['controls'][k]['name'] for g in rows for k in g['extra'] if k not in core}
    plan = dict(page='references/routes.html#mix/'+'+'.join(ids),
                controls=core, extra=optional, policy=d['policy'], evidence_limit=d['limit'])
    if set(ids) == set(d['bundle']['ids']):
        plan['example'] = d['bundle']
    plan['deliveries'] = {k: {field: v for field, v in detail(d, 'goals', k).items()
                              if field in ('name', 'start', 'choices', 'done', 'check', 'page')}
                          for k in ids}
    return plan


def main():
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    d = read_catalog()
    ap = argparse.ArgumentParser(description=__doc__)
    group = ap.add_mutually_exclusive_group()
    group.add_argument('--check', action='store_true')
    group.add_argument('--list', action='store_true')
    for kind in BOOKS:
        group.add_argument('--'+kind[:-1], choices=d[kind].keys())
    group.add_argument('--compare', nargs=2, choices=d['systems'].keys(), metavar=('A', 'B'))
    group.add_argument('--combine', nargs='+', choices=d['goals'].keys(), metavar='GOAL',
                       help='Share controls while keeping separate delivery checks')
    group.add_argument('--find', metavar='TERM', help='Search both languages and related tools')
    ap.add_argument('--lang', choices=('zh', 'en'), default='zh')
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args()
    stats = check(d)
    if a.check:
        result = stats
    elif a.combine:
        if len(set(a.combine)) != len(a.combine):
            ap.error('Please select each project once')
        result = combine(d, a.combine)
    elif a.compare:
        if a.compare[0] == a.compare[1]:
            ap.error('Select two different systems')
        result = dict(page='references/routes.html#compare/'+'/'.join(a.compare),
                      systems=[detail(d, 'systems', k) for k in a.compare])
    elif a.goal or a.control or a.system:
        kind = next(k for k in BOOKS if getattr(a, k[:-1]))
        result = detail(d, kind, getattr(a, kind[:-1]))
    else:
        result, suggested = search(d, a.find or '')
        if len(suggested) > 1:
            result['combine'] = suggested
    result = local(result, int(a.lang == 'en'))
    if a.json or a.check or a.goal or a.control or a.system or a.compare or a.combine:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        if 'combine' in result:
            print('--combine', *result['combine'])
        for kind in BOOKS:
            rows = result[kind]
            print('--'+kind[:-1])
            for key, name in rows.items():
                print(f'  {key:14s} {name}')


if __name__ == '__main__':
    main()
