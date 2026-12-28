"""Fold one Ad Library capture into the tracker.
Usage: python3 scripts/update.py YYYY-MM-DD "one-line note"
Reads data/capture.txt, data/state.json and data/labels.json. Writes nothing if the capture is
incomplete or a new creative has no label. Exit code 2 means labels are needed (they are listed).
Private notes live in dashboard/demi.json, which is never committed. Everything in dashboard/ is ignored by git."""
import csv, json, os, sys
from collections import defaultdict
from datetime import date

os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
DAY, NOTE = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else '')
date.fromisoformat(DAY)
load = lambda p: json.load(open(p, encoding='utf-8'))
state, labels = load('data/state.json'), load('data/labels.json')
runs = state['runs']
private = load('dashboard/demi.json')
for c in state['creatives']: c['demi_fit'] = private['fit'].get(c['id'], 'Low')
prev = [r for r in runs if r['date'] < DAY][-1]
if runs[-1]['date'] >= DAY: sys.exit(f"{runs[-1]['date']} is already recorded; nothing to do.")

num = lambda s, f=int: f(s) if s else None
lines = [l.split('|') for l in open('data/capture.txt', encoding='utf-8').read().splitlines() if l.strip()]
T, rows = lines[0], [r for r in lines[1:]]
assert T[0] == 'TOTAL' and all(len(r) == 17 for r in rows), 'capture.txt is malformed'
assert T[3] == 'false', 'The Ad Library had more ads to load: scroll to the end first'
tot = {k: list(map(int, T[i].split('/'))) for k, i in dict(video=5, static=6, other=7, partner=8, page=9).items()}
total_ads = int(T[1])
assert total_ads > .4 * prev['active_ads'], f"Only {total_ads} ads against {prev['active_ads']} last time: looks incomplete"
for t, k in (('V', 'video'), ('I', 'static')):
    got = [sum(int(r[i] or 0) for r in rows if r[0] == t) for i in (5, 6, 9, 10)]
    assert got == tot[k], f'{k} rows add up to {got}, Meta says {tot[k]}: capture.txt has a copying error'

ham = lambda a, b: bin(int(a, 16) ^ int(b, 16)).count('1') if a and b else 99
T_ = {'V': [], 'I': []}
for c in state['creatives']: T_[c['type']].append(c)
matched, new = {}, []
cand = []
for i, r in enumerate(rows):
    for c in T_[r[0]]:
        if r[0] == 'V' and num(r[4]) != c['seconds']: continue
        d = ham(r[2], c['fp'])
        if d <= 8: cand.append((d, not c['live'], r[11] != c['first_seen'], c['id'], i, c))
used = set()
for d, _, _, cid, i, c in sorted(cand, key=lambda x: x[:5]):
    if i in matched or cid in used: continue
    matched[i] = c; used.add(cid)
key = lambda r: f"{r[0]}-{r[2]}-{r[4] or 0}-{r[11]}"
need = [r for i, r in enumerate(rows) if i not in matched and (key(r) not in labels or key(r) not in private.get('new_fit', {}))]
if need:
    print('NEW creatives needing labels in data/labels.json, and a fit under new_fit in dashboard/demi.json, same key (group number is for mc.sheet):')
    for r in need: print(f"  group {r[1]}  key {key(r)}  {r[4]}s  best rank {r[7]}  copies {r[5]}  creator {r[15]}")
    sys.exit(2)

nxt = {t: max(int(c['id'][1:]) for c in T_[t]) + 1 for t in 'VI'}
FIT = {'High', 'Medium', 'Low'}
def signal(c):
    b = c['best_rank']
    if not b: return 'Weak'
    if b <= 100: return 'Strong' if c['ads'] >= 10 and c['days_live'] >= 14 else 'Early'
    return 'Some' if b <= 200 else 'Weak'
def verdict(c):
    if c.get('style') == 'Hook cutdown': return 'Skip'
    s = signal(c)
    if c['demi_fit'] == 'High': return {'Strong': 'Run first', 'Weak': 'Later'}.get(s, 'Test')
    if c['demi_fit'] == 'Medium': return {'Strong': 'Adapt and test', 'Weak': 'Skip'}.get(s, 'Later')
    return 'Borrow format only' if s in ('Strong', 'Early') else 'Skip'

SHAPES = [(9 / 16, '9:16'), (.8, '4:5'), (1, '1:1'), (1.911, '1.91:1')]
seen = set()
for i, r in enumerate(rows):
    c = matched.get(i)
    if not c:
        c = dict(id=f"{'V' if r[0] == 'V' else 'S'}{nxt[r[0]]}", type=r[0], fp=r[2], live=True, tracked_since=DAY, first_seen=r[11], winner_since=None, peak_rank=None, creator='', link='')
        nxt[r[0]] += 1
        l = labels[key(r)]; assert 'demi_fit' not in l, 'the fit goes in dashboard/demi.json, not in labels.json'
        c.update(l, demi_fit=private['new_fit'][key(r)]); assert c['demi_fit'] in FIT, c
        if r[0] == 'V': c['seconds'] = num(r[4])
        else: c['shape'] = min(SHAPES, key=lambda s: abs(s[0] - float(r[3])))[1]
        state['creatives'].append(c); new.append(c)
    c.update(live=True, last_seen=DAY, ads=int(r[5]), ranked_ads=int(r[6]), best_rank=num(r[7]), median_rank=num(r[8], float), top100=int(r[9]), low_impression_ads=int(r[10]), first_seen=min(c['first_seen'], r[11]), launch_dates=max(c.get('launch_dates') or 0, int(r[13])), fp=r[2])
    c['days_live'] = (date.fromisoformat(DAY) - date.fromisoformat(c['first_seen'])).days
    if r[0] == 'V':
        c['run_as'] = 'Creator partnership' if int(r[14]) else 'MyCo page'
        if r[15] and not c.get('creator'): c['creator'] = r[15]
    if r[16].isdigit(): c['link'] = 'https://www.facebook.com/ads/library/?id=' + r[16]
    if c['best_rank']: c['peak_rank'] = min(c['peak_rank'] or 10**6, c['best_rank'])
    c['signal'], c['demi'] = signal(c), verdict(c)
    seen.add(c['id'])
stopped = [c for c in state['creatives'] if c['live'] and c['id'] not in seen]
for c in stopped: c['live'] = False
is_winner = lambda c: c['live'] and bool(c['best_rank']) and c['best_rank'] <= 100 and c['ads'] >= 10 and c['days_live'] >= 20
new_w = [c for c in state['creatives'] if is_winner(c) and not c['winner_since']]
for c in new_w: c['winner_since'] = DAY

runs.append(dict(date=DAY, active_ads=total_ads, videos_live=sum(r[0] == 'V' for r in rows), statics_live=sum(r[0] == 'I' for r in rows), new_creatives=len(new), new_winners=len(new_w), stopped=len(stopped), note=NOTE))

# ---- outputs
live = [c for c in state['creatives'] if c['live']]
srt = lambda l: sorted(l, key=lambda c: c['best_rank'] or 10**6)
VC = 'id hook hook_type style seconds ads ranked_ads launch_dates first_seen days_live best_rank median_rank top100 low_impression_ads run_as creator signal demi_fit demi tracked_since link'.split()
SC = 'id hook look style shape ads ranked_ads launch_dates first_seen days_live best_rank median_rank top100 low_impression_ads signal demi_fit demi tracked_since link'.split()
vids = [{k: c.get(k) for k in VC} for c in srt(c for c in live if c['type'] == 'V')]
sts = [{k: c.get(k) for k in SC} for c in srt(c for c in live if c['type'] == 'I')]
def status(c):
    if not c['live']: return 'Stopped'
    if is_winner(c): return 'Winner'
    return 'Cooling' if c['winner_since'] else 'Rising'
tr = [c for c in state['creatives'] if c['winner_since'] or (c['live'] and c['best_rank'] and c['best_rank'] <= 100)]
order = dict(Winner=0, Rising=1, Cooling=2, Stopped=3)
tracker = [dict(status=status(c), id=c['id'], hook=c['hook'], style=c['style'], ads=c['ads'], best_rank=c['best_rank'], peak_rank=c['peak_rank'], days_live=c['days_live'], winner_since=c['winner_since'], tracked_since=c['tracked_since'], demi=c['demi'], link=c['link']) for c in sorted(tr, key=lambda c: (order[status(c)], c['best_rank'] or 10**6))]
fresh = sorted((c for c in state['creatives'] if c['tracked_since'] > runs[0]['date']), key=lambda c: (c['tracked_since'], -(c['best_rank'] or 10**6)), reverse=True)
newads = [dict(id=c['id'], tracked_since=c['tracked_since'], hook=c['hook'], type='Video' if c['type'] == 'V' else 'Static', style=c['style'], ads=c['ads'], best_rank=c['best_rank'], live='Live' if c['live'] else 'Stopped', demi=c['demi'], link=c['link']) for c in fresh]
def G(kind, name, n, t): return dict(key=f'{kind}:{name}', kind=kind, group=name, creatives=n, ads=t[0], ranked_ads=t[1], top100=t[2], top100_rate=round(100 * t[2] / t[1], 1) if t[1] else 0, low_impression_ads=t[3])
S = lambda l: [sum(c[k] or 0 for c in l) for k in ('ads', 'ranked_ads', 'top100', 'low_impression_ads')]
groups = [G('format', 'Video', len(vids), tot['video']), G('format', 'Static', len(sts), tot['static']), G('format', 'Carousel', state.get('carousels', 0), tot['other'])]
for kind, f in (('style', 'style'), ('hook', 'hook_type')):
    d = defaultdict(list)
    for v in vids: d[v[f]].append(v)
    groups += [G(kind, k, len(l), S(l)) for k, l in d.items()]
for n, a, b in (('Under 10s', 0, 9), ('10-30s', 10, 30), ('31-45s', 31, 45), ('46-60s', 46, 60), ('Over 60s', 61, 9999)):
    l = [v for v in vids if a <= v['seconds'] <= b]; groups.append(G('length', n, len(l), S(l)))
np = sum(v['run_as'] == 'Creator partnership' for v in vids)
groups += [G('run_as', 'Creator partnership', np, tot['partner']), G('run_as', 'MyCo page', len(vids) - np, tot['page'])]
byid = {c['id']: c for c in state['creatives']}
plan = private['plan']
for p in plan:
    c = byid[p['id']]; p.update({k: c[k] for k in ('ads', 'days_live', 'best_rank')})
def dump(p, o): json.dump(o, open(p, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
for n, o in dict(videos=vids, statics=sts, groups=groups, tracker=tracker, newads=newads, runs=runs[::-1], plan=plan, learnings=private['learnings']).items(): dump(f'dashboard/{n}.json', o)
private.update(fit={c['id']: c['demi_fit'] for c in state['creatives']}, plan=plan); private.pop('new_fit', None)
dump('dashboard/demi.json', private)
HIDE = ('demi', 'demi_fit')
pub = lambda l: [{k: v for k, v in x.items() if k not in HIDE} for x in l]
dump('data/state.json', dict(state, creatives=pub(state['creatives'])))
def table(p, l):
    with open(p, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, list(l[0])); w.writeheader(); w.writerows(l)
table('data/videos.csv', pub(vids)); table('data/statics.csv', pub(sts)); table('data/winners.csv', pub(tracker))
if newads: table('data/new_ads.csv', pub(newads))
os.replace('data/capture.txt', f'data/history/{DAY}.txt')

# ---- markdown
cell = lambda s: str(s if s is not None else '').replace('|', '/')
def md(head, l, f): return '| ' + ' | '.join(head) + ' |\n|' + '---|' * len(head) + '\n' + ''.join('| ' + ' | '.join(map(cell, f(x))) + ' |\n' for x in l)
ref = lambda x: f"[{x['id']}]({x['link']})" if x['link'] else x['id']
W = lambda s: [t for t in tracker if t['status'] == s]
fm = {g['group']: g for g in groups if g['kind'] == 'format'}
open('README.md', 'w', encoding='utf-8').write(f"""# MyCo Meta ads: winners, hooks and learnings

**Last checked {DAY}.** {total_ads:,} active ads: {len(vids)} different videos and {len(sts)} statics. Videos hold {fm['Video']['top100']} of the 100 most-seen spots, statics {fm['Static']['top100']}.

Dashboard: https://claude.ai/artifact/6VRTsMQ9oWk9WFizmrPadY (needs access) · Learnings: [LEARNINGS.md](LEARNINGS.md)

Meta does not publish clicks, sales or spend. "Rank" is Meta's own order by impressions (1 = most seen), so this shows what MyCo is backing, not what converts.

## Winners
A winner has a best rank of 100 or better, 10 or more live copies, and at least 20 days live.

{md(['Ref', 'Hook', 'Format', 'Live copies', 'Best rank', 'Days live', 'Winner since'], W('Winner'), lambda t: [ref(t), t['hook'], t['style'], t['ads'], t['best_rank'], t['days_live'], t['winner_since']])}
## Rising
In the top 100, but too new or too few copies to call.

{md(['Ref', 'Hook', 'Format', 'Live copies', 'Best rank', 'Days live'], W('Rising'), lambda t: [ref(t), t['hook'], t['style'], t['ads'], t['best_rank'], t['days_live']])}
{'## Cooling or stopped' + chr(10) + 'Were winners, and no longer meet the rule.' + chr(10) * 2 + md(['Ref', 'Hook', 'Status', 'Peak rank'], W('Cooling') + W('Stopped'), lambda t: [ref(t), t['hook'], t['status'], t['peak_rank']]) if W('Cooling') + W('Stopped') else ''}
## New since tracking began
{md(['First tracked', 'Ref', 'Hook', 'Format', 'Best rank', 'Status'], newads[:40], lambda t: [t['tracked_since'], ref(t), t['hook'], t['style'], t['best_rank'], t['live']]) if newads else 'Nothing yet.'}
## Checks
{md(['Date', 'Active ads', 'Videos', 'Statics', 'New', 'New winners', 'Stopped', 'Note'], runs[::-1][:20], lambda r: [r['date'], r['active_ads'], r['videos_live'], r['statics_live'], r['new_creatives'], r['new_winners'], r['stopped'], r['note']])}
## Files
- `data/videos.csv`, `data/statics.csv`: every live creative with its hook, format and stats
- `data/winners.csv`, `data/new_ads.csv`: the winner tracker and everything found since the first check
- `data/history/`: the raw capture from each check
- `scripts/` and `REFRESH.md`: how a check is run
""")
L = [x for x in private['learnings'] if x['theme'] != 'What MyCo leaves open']; out, th = ['# Learnings from MyCo\'s ads\n', 'Ranks quoted here are from the check each point was written on (26 December 2026 unless it says otherwise).\n'], ''
for x in L:
    if x['theme'] != th: th = x['theme']; out.append(f'\n## {th}\n')
    rs = json.loads(x['refs']) if isinstance(x['refs'], str) else x['refs']
    out.append(f"### {x['n']}. {x['finding']}\n**What we saw ({x['confidence']}).** {x['evidence']}\n\n**Why it may work.** {x['why']}\n\nAds: " + ' · '.join(f"[{r['label']}]({r['url']})" for r in rs) + '\n')
open('LEARNINGS.md', 'w', encoding='utf-8').write('\n'.join(out))
print(json.dumps(dict(runs[-1], new=[c['id'] + ' ' + c['hook'] for c in new], winners=[c['id'] + ' ' + c['hook'] for c in new_w], stopped=[c['id'] for c in stopped]), ensure_ascii=False, indent=1))
