"""Numbers and figures for a notes page on What the Plants Know (Readings, Otherwise, No. 5).

Reads the piece's repo (plants-persian-lit, read-only) and the site's shipped data, and writes
stats.json (flat keys) and figs.json ({name: "<svg ...>"}) next to this script. The SVGs draw in
currentColor and the notes page's two ink classes (.f-soft, .f-mark), as ghazal-answers'
analysis/notes_figures.py does. Stdlib only.

  python3 -I figures.py [REPO] [SITE_PIECE_DIR]
"""
import collections, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(HERE)
SITE = sys.argv[2] if len(sys.argv) > 2 else os.path.join(REPO, 'site')
P = lambda *a: os.path.join(REPO, *a)
jl = lambda p: [json.loads(l) for l in open(p)]

BOOKS = ['kalila', 'attar', 'shahnameh', 'masnavi', 'marzban', 'parvin', 'golestan', 'bustan']
NAMES = {'kalila': 'Kalila', 'attar': 'Birds', 'shahnameh': 'Shahnameh', 'masnavi': 'Masnavi',
         'marzban': 'Marzban', 'parvin': 'Parvin', 'golestan': 'Golestan', 'bustan': 'Bustan'}
RUNGS = ['anthropectomy', 'species-typical', 'constructive', 'gratuitous', 'rational']   # low to high
RUNG_EN = {'anthropectomy': 'a thing', 'species-typical': 'plant life', 'constructive': 'a true sense',
           'gratuitous': 'animal soul', 'rational': 'human soul'}

mentions = {m['id']: m for m in jl(P('data/mentions.jsonl'))}
raw = {a['id']: a for a in jl(P('data/annotations.jsonl'))}           # the model's labels, before hand fixes
corr = {int(k): v for k, v in json.load(open(P('data/corrections.json'))).items() if not k.startswith('_')}
atlas = json.load(open(os.path.join(SITE, 'atlas/data.json')))       # shipped: 1 row per kept plant, fixes applied
rows = atlas['rows']   # [book, species, class, figure, mode, faculty bits, rung, unsure, passage, token, evidence]
FAC = atlas['faculties']
lex = [r.rstrip('\n').split('\t') for r in open(P('data/plants.tsv')) if r.strip() and not r.startswith('#')]
hand = [l.rstrip('\n').split('\t') for l in open(P('data/hand-check.tsv')) if l.strip() and not l.startswith('#')]

def rung_of(a):
    return 'rational' if a['spectrum'] == 'gratuitous' and a.get('rung') == 'human' else a['spectrum']

fixed = {i: dict(a, **{k: v for k, v in corr.get(i, {}).items() if k != 'why'}) for i, a in raw.items()}
S = {}

# ---- detection ----
S['lexicon_forms'] = len(lex)
S['lexicon_species'] = len({r[1] for r in lex})
S['lexicon_homograph_forms'] = sum(r[3] == '1' for r in lex)
S['lexicon_exact_forms'] = sum(r[4] == '1' for r in lex)
if os.path.exists(P('data/units.jsonl')):
    uc = collections.Counter(json.loads(l)['book'] for l in open(P('data/units.jsonl')))
    S['units'] = sum(uc.values())
    for b in BOOKS: S[f'units_{b}'] = uc[b]
import re
S['stop_words'] = len(re.search(r'STOP = set\("(.*?)"', open(P('tools/mentions.py')).read()).group(1).split())
S['matches'] = len(mentions)
S['labelled'] = len(raw)
S['labelled_by_sonnet'] = sum(a.get('model') == 'claude-sonnet-5-5' for a in raw.values())
S['hand_corrections'] = len(corr)
for b in BOOKS:
    S[f'matches_{b}'] = sum(m['book'] == b for m in mentions.values())
S['not_plants'] = sum(not a['is_plant'] for a in fixed.values())
S['plants'] = sum(a['is_plant'] for a in fixed.values())
S['plants_shipped_rows'] = len(rows)
homo = [i for i, m in mentions.items() if m['homograph']]
S['homograph_matches'] = len(homo)
S['homograph_kept'] = sum(fixed[i]['is_plant'] for i in homo)
S['nonhomograph_matches'] = S['matches'] - len(homo)
S['nonhomograph_dropped'] = sum(not fixed[i]['is_plant'] for i in mentions if not mentions[i]['homograph'])
form_n = collections.Counter(m['form'] for m in mentions.values())
form_k = collections.Counter(m['form'] for i, m in mentions.items() if fixed[i]['is_plant'])
top_forms = [f for f, _ in form_n.most_common(12)]
for f in top_forms:
    S[f'form_{f}_matched'] = form_n[f]; S[f'form_{f}_kept'] = form_k[f]

# ---- the ladder (shipped rows: corrections applied) ----
fig = [r for r in rows if r[3] == 'figure']
lit = [r for r in rows if r[3] != 'figure']                 # plants that are plants (plant + character)
S['figures'] = len(fig); S['figures_pct'] = round(100 * len(fig) / len(rows), 1)
S['nonfigure'] = len(lit)
S['characters'] = sum(r[3] == 'character' for r in rows)
S['characters_not_human_rung'] = sum(r[3] == 'character' and r[6] != 'rational' for r in rows)
S['nonfigure_rung_none'] = sum(r[6] == 'none' for r in lit)
den = sum(r[6] in RUNGS for r in lit)
S['nonfigure_on_ladder'] = den
for k in RUNGS:
    S[f'rung_{k}_nonfigure'] = sum(r[6] == k for r in lit)
    S[f'rung_{k}_nonfigure_pct'] = round(100 * S[f'rung_{k}_nonfigure'] / den, 1)
    S[f'rung_{k}_all_rows'] = sum(r[6] == k for r in rows)
S['constructive_books_nonfigure'] = dict(collections.Counter(BOOKS[r[0]] for r in lit if r[6] == 'constructive'))
S['constructive_books_all'] = dict(collections.Counter(BOOKS[r[0]] for r in rows if r[6] == 'constructive'))
S['constructive_species_nonfigure'] = dict(collections.Counter(r[1] for r in lit if r[6] == 'constructive'))
S['constructive_unsure_nonfigure'] = sum(r[7] for r in lit if r[6] == 'constructive')
S['constructive_raw_model_nonfigure'] = sum(1 for i, a in raw.items() if a['is_plant'] and a['figure'] != 'figure' and rung_of(a) == 'constructive')
S['human_rung_parvin_nonfigure'] = sum(r[6] == 'rational' and BOOKS[r[0]] == 'parvin' for r in lit)
S['human_rung_parvin_all'] = sum(r[6] == 'rational' and BOOKS[r[0]] == 'parvin' for r in rows)
S['human_rung_books_nonfigure'] = dict(collections.Counter(BOOKS[r[0]] for r in lit if r[6] == 'rational'))
S['speech_or_reasoning_faculty'] = sum(1 for r in rows if r[5] & 3)
S['speech_or_reasoning_faculty_parvin'] = sum(1 for r in rows if r[5] & 3 and BOOKS[r[0]] == 'parvin')
shah_h = [r for r in rows if r[6] == 'rational' and BOOKS[r[0]] == 'shahnameh']
S['shahnameh_human_rung'] = len(shah_h)
S['shahnameh_human_rung_raw_model'] = sum(1 for i, a in raw.items() if a['is_plant'] and a['figure'] != 'figure' and rung_of(a) == 'rational' and mentions[i]['book'] == 'shahnameh')
S['human_rung_parvin_share_pct'] = round(100 * S['human_rung_parvin_nonfigure'] / S['rung_rational_nonfigure'], 1)
S['characters_parvin'] = sum(r[3] == 'character' and BOOKS[r[0]] == 'parvin' for r in rows)
S['characters_parvin_share_pct'] = round(100 * S['characters_parvin'] / S['characters'], 1)
S['speech_or_reasoning_parvin_share_pct'] = round(100 * S['speech_or_reasoning_faculty_parvin'] / S['speech_or_reasoning_faculty'], 1)
S['shahnameh_human_rung_sections'] = len({atlas['passages'][r[8]][2] for r in shah_h})
S['shahnameh_human_rung_in_alexander_tree_section'] = sum('درخت گویا' in atlas['passages'][r[8]][2] for r in shah_h)
S['unsure_all_labels'] = sum(a['unsure'] for a in raw.values())
S['unsure_shipped_rows'] = sum(r[7] for r in rows)

for bi, b in enumerate(BOOKS):
    br = [r for r in rows if r[0] == bi]; bl = [r for r in br if r[3] != 'figure']
    d = sum(r[6] in RUNGS for r in bl) or 1
    S[f'plants_{b}'] = len(br)
    S[f'figures_pct_{b}'] = round(100 * (len(br) - len(bl)) / len(br), 1)
    S[f'nonfigure_{b}'] = len(bl); S[f'on_ladder_{b}'] = sum(r[6] in RUNGS for r in bl)
    for k in RUNGS:
        S[f'{b}_{k}_n'] = sum(r[6] == k for r in bl)
        S[f'{b}_{k}_pct'] = round(100 * S[f'{b}_{k}_n'] / d, 1)

def sp_fig(s):
    rs = [r for r in rows if r[1] == s]
    return len(rs), round(100 * sum(r[3] == 'figure' for r in rs) / len(rs), 1)
for s in ('cypress', 'rose', 'seed', 'tree', 'thorn'):
    S[f'species_{s}_n'], S[f'species_{s}_figure_pct'] = sp_fig(s)

modes = collections.defaultdict(list)
for r in lit: modes[r[4]].append(r)
for m, rs in modes.items():
    d = sum(r[6] in RUNGS for r in rs) or 1
    S[f'mode_{m}_n'] = len(rs); S[f'mode_{m}_on_ladder'] = sum(r[6] in RUNGS for r in rs)
    S[f'mode_{m}_thing_pct'] = round(100 * sum(r[6] == 'anthropectomy' for r in rs) / d, 1)
    S[f'mode_{m}_human_pct'] = round(100 * sum(r[6] == 'rational' for r in rs) / d, 1)
    S[f'mode_{m}_ensouled_pct'] = round(100 * sum(r[6] in ('gratuitous', 'rational') for r in rs) / d, 1)

# ---- shipped page data agrees with the atlas ----
for b in BOOKS:
    bd = json.load(open(os.path.join(SITE, f'data/{b}.json')))
    S[f'site_page_mentions_{b}'] = bd['mentions']
S['site_page_mentions_total'] = sum(S[f'site_page_mentions_{b}'] for b in BOOKS)

# ---- validation ----
S['hand_check_n'] = len(hand)
for v in ('agree', 'wrong', 'arguable'):
    S[f'hand_check_{v}'] = sum(h[1] == v for h in hand)
hids = [int(h[0]) for h in hand]
S['hand_check_is_plant'] = sum(raw[i]['is_plant'] for i in hids)
S['hand_check_figure'] = dict(collections.Counter(raw[i]['figure'] for i in hids))
S['hand_check_rungs'] = dict(collections.Counter(rung_of(raw[i]) for i in hids))
S['hand_check_ids_file_matches'] = hids == json.load(open(P('data/hand-check-ids.json')))

def agree(other, field):
    ids = [i for i in other if other[i]]
    g = rung_of if field == 'rung' else (lambda a: a[field])
    return sum(g(other[i]) == g(raw[i]) for i in ids), len(ids)
for tag, path in (('sonnet_rerun', 'data/cache/dry-claude-sonnet-5-5.jsonl'), ('haiku_vs_sonnet', 'data/cache/dry-claude-haiku-5-5.jsonl')):
    if os.path.exists(P(path)):
        o = {d['id']: d['label'] for d in jl(P(path))}
        for f in ('is_plant', 'figure', 'mode', 'rung'):
            k, n = agree(o, f); S[f'dry_{tag}_{f}_agree'] = k; S[f'dry_{tag}_n'] = n

# ---- figures ----
def svg(w, h, body, label):
    return (f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{label}" xmlns="http://www.w3.org/2000/svg" '
            f'font-family="JetBrains Mono, monospace" font-size="11" fill="currentColor">{body}</svg>')

def ladder():
    """the five rungs over all eight books, plants that are plants, plus the figures beside them"""
    items = [(RUNG_EN[k], S[f'rung_{k}_nonfigure']) for k in reversed(RUNGS)] + [('said of a person', S['figures'])]
    w, rh, l = 640, 26, 150
    h = rh * len(items) + 22
    mx = max(n for _, n in items)
    out = [f'<text x="{l}" y="12" class="f-soft">plants that are plants, by rung (n={S["nonfigure_on_ladder"]})</text>']
    for i, (name, n) in enumerate(items):
        y0 = 18 + i * rh + (8 if i == len(items) - 1 else 0)
        bw = max((w - l - 70) * n / mx, 1)
        soft = ' class="f-soft"' if i == len(items) - 1 else ''
        out.append(f'<text x="{l - 8}" y="{y0 + 14}" text-anchor="end"{soft}>{name}</text>'
                   f'<rect x="{l}" y="{y0 + 4}" width="{bw:.1f}" height="13" class="f-mark"/>'
                   f'<text x="{l + bw + 6:.1f}" y="{y0 + 14}">{n:,}</text>')
    out.append(f'<line x1="{l - 140}" x2="{w - 6}" y1="{18 + (len(items) - 1) * rh + 4}" y2="{18 + (len(items) - 1) * rh + 4}" class="f-soft" stroke="currentColor" stroke-width=".5"/>')
    return svg(w, h + 8, ''.join(out), 'How many plants sit on each rung of the ladder of souls, across eight books, with the figures of speech set apart')

def books():
    """per book: share that are figures of speech (bar), and share of the rest given the human soul (tick and number)"""
    w, rh, l = 640, 24, 96
    h = rh * len(BOOKS) + 34
    x = lambda v: l + (w - l - 150) * v / 100
    out = [f'<text x="{l}" y="12" class="f-soft">said of a person (bar) · human soul, of the rest (tick)</text>'
           f'<text x="{w - 6}" y="12" text-anchor="end" class="f-soft">plants</text>']
    for v in (0, 50, 100):
        out.append(f'<line x1="{x(v):.1f}" x2="{x(v):.1f}" y1="20" y2="{h - 14}" class="f-soft" stroke="currentColor" stroke-width=".5"/>'
                   f'<text x="{x(v):.1f}" y="{h - 2}" text-anchor="middle" class="f-soft">{v}%</text>')
    for i, b in enumerate(BOOKS):
        y0 = 22 + i * rh
        f, hu = S[f'figures_pct_{b}'], S[f'{b}_rational_pct']
        out.append(f'<text x="{l - 8}" y="{y0 + 13}" text-anchor="end">{NAMES[b]}</text>'
                   f'<rect x="{l}" y="{y0 + 4}" width="{x(f) - l:.1f}" height="12" class="f-mark"/>'
                   f'<text x="{x(f) - 4:.1f}" y="{y0 + 13}" text-anchor="end" font-size="9.5">{f:.0f}</text>'
                   f'<line x1="{x(hu):.1f}" x2="{x(hu):.1f}" y1="{y0 + 1}" y2="{y0 + 19}" stroke="currentColor" stroke-width="2"/>'
                   f'<text x="{x(100) + 8:.1f}" y="{y0 + 13}">{hu:.0f}% human</text>'
                   f'<text x="{w - 6}" y="{y0 + 13}" text-anchor="end" class="f-soft">{S["plants_" + b]:,}</text>')
    return svg(w, h, ''.join(out), 'For each book, the share of plants that are figures of speech, and the share of the rest given the human soul')

def relation():
    """by the relation to people: share given a soul above the plant's (animal or human), of plants that are plants"""
    ms = sorted(modes, key=lambda m: -S[f'mode_{m}_ensouled_pct'])
    w, rh, l = 640, 22, 96
    h = rh * len(ms) + 26
    mx = max(S[f'mode_{m}_ensouled_pct'] for m in ms)
    out = [f'<text x="{l}" y="12" class="f-soft">given the animal or human soul</text><text x="{w - 6}" y="12" text-anchor="end" class="f-soft">a thing</text>']
    for i, m in enumerate(ms):
        y0 = 18 + i * rh
        v = S[f'mode_{m}_ensouled_pct']; bw = max((w - l - 190) * v / mx, 1)
        out.append(f'<text x="{l - 8}" y="{y0 + 13}" text-anchor="end">{m}</text>'
                   f'<rect x="{l}" y="{y0 + 4}" width="{bw:.1f}" height="12" class="f-mark"/>'
                   f'<text x="{l + bw + 6:.1f}" y="{y0 + 13}">{v:.0f}%</text>'
                   f'<text x="{w - 60}" y="{y0 + 13}" text-anchor="end" class="f-soft" font-size="9.5">n={S["mode_" + m + "_on_ladder"]}</text>'
                   f'<text x="{w - 6}" y="{y0 + 13}" text-anchor="end">{S["mode_" + m + "_thing_pct"]:.0f}%</text>')
    return svg(w, h, ''.join(out), 'Share of plants given a soul above the plant, by their relation to people, with the share treated as a thing')

figs = dict(ladder=ladder(), books=books(), relation=relation())
flat = {}
for k, v in S.items():
    if isinstance(v, dict):
        for kk, vv in v.items(): flat[f'{k}_{kk}'] = vv
    else: flat[k] = v
S = flat

# derived keys used by the notes prose
def _derive(S):
    R = ('anthropectomy', 'species-typical', 'constructive', 'gratuitous', 'rational')
    S['ladder_total'] = sum(S[f'rung_{r}_nonfigure'] for r in R)
    S['parvin_human'] = S['human_rung_books_nonfigure_parvin']
    S['parvin_human_pct_of_human'] = round(S['parvin_human'] / S['rung_rational_nonfigure'] * 100)
    S['homograph_kept_pct'] = round(S['homograph_kept'] / S['homograph_matches'] * 100)
    S['sonnet_rerun_rung_changed'] = S['dry_sonnet_rerun_n'] - S['dry_sonnet_rerun_rung_agree']
    S['sources'] = 8

_derive(S)
json.dump(S, open(os.path.join(HERE, 'stats.json'), 'w'), ensure_ascii=False, indent=1)
json.dump(figs, open(os.path.join(HERE, 'figs.json'), 'w'), ensure_ascii=False, indent=1)
print(len(S), 'stats,', len(figs), 'figures')
