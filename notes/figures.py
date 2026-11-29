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
S['labelled_by_opus'] = sum(a.get('model') == 'claude-opus-5-5' for a in raw.values())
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
# the earlier Claude Sonnet 5.5 reading of every match (data/annotations-sonnet.jsonl) against the Opus labels, before hand fixes
son = {a['id']: a for a in jl(P('data/annotations-sonnet.jsonl'))}
S['sonnet_n'] = len(son)
for f in ('is_plant', 'figure', 'mode', 'rung'):
    k, n = agree(son, f); S[f'sonnet_vs_opus_{f}_same'] = k; S[f'sonnet_vs_opus_{f}_agree_pct'] = round(100 * k / n, 1)
S['hand_check_reread'] = sum(len(h) > 3 and h[3] == 're-read' for h in hand)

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

def band(x0, a0, a1, x1, b0, b1, op=".14"):
    """A flow band from the span a0..a1 at x0 to b0..b1 at x1, as a filled bezier."""
    m = (x0 + x1) / 2
    return (f'<path d="M{x0:.1f},{a0:.1f} C{m:.1f},{a0:.1f} {m:.1f},{b0:.1f} {x1:.1f},{b0:.1f} L{x1:.1f},{b1:.1f} '
            f'C{m:.1f},{b1:.1f} {m:.1f},{a1:.1f} {x0:.1f},{a1:.1f} Z" fill="currentColor" opacity="{op}"/>')

def match_flow():
    """flow graph: matches on homographs and on other forms, what the model kept as plants, and how many of those are figures"""
    hk, hn = S['homograph_kept'], S['homograph_matches'] - S['homograph_kept']
    ok, on = S['nonhomograph_matches'] - S['nonhomograph_dropped'], S['nonhomograph_dropped']
    w, h, top, nw, gap = 640, 300, 24, 9, 22
    k = (h - top - 10 - gap) / S['matches']
    x1, x2, x3 = 150, 330, 480
    out = [f'<text x="{x1 + nw}" y="12" text-anchor="end" class="f-soft">matches, by form</text>'
           f'<text x="{x2 + nw / 2}" y="12" text-anchor="middle" class="f-soft">the model</text>'
           f'<text x="{x3}" y="12" class="f-soft">plants</text>']
    # column 1
    yh, yo = top, top + S['homograph_matches'] * k + gap
    for y, n, lab in ((yh, S['homograph_matches'], 'homographs'), (yo, S['nonhomograph_matches'], 'other forms')):
        out.append(f'<rect x="{x1}" y="{y:.1f}" width="{nw}" height="{n * k:.1f}" class="f-mark"/>'
                   f'<text x="{x1 - 6}" y="{y + n * k / 2:.1f}" text-anchor="end">{lab}</text>'
                   f'<text x="{x1 - 6}" y="{y + n * k / 2 + 13:.1f}" text-anchor="end" class="f-soft">{n:,}</text>')
    # column 2: plant on top, not a plant below
    yp, yn = top, top + S['plants'] * k + gap
    out.append(band(x1 + nw, yh, yh + hk * k, x2, yp, yp + hk * k))
    out.append(band(x1 + nw, yo, yo + ok * k, x2, yp + hk * k, yp + (hk + ok) * k))
    out.append(band(x1 + nw, yh + hk * k, yh + (hk + hn) * k, x2, yn, yn + hn * k, ".24"))
    out.append(band(x1 + nw, yo + ok * k, yo + (ok + on) * k, x2, yn + hn * k, yn + (hn + on) * k, ".24"))
    out.append(f'<rect x="{x2}" y="{yp:.1f}" width="{nw}" height="{S["plants"] * k:.1f}" class="f-mark"/>'
               f'<rect x="{x2}" y="{yn:.1f}" width="{nw}" height="{S["not_plants"] * k:.1f}" class="f-mark"/>'
               f'<text x="{x2 + nw + 6}" y="{yn + S["not_plants"] * k / 2:.1f}">not a plant</text>'
               f'<text x="{x2 + nw + 6}" y="{yn + S["not_plants"] * k / 2 + 13:.1f}" class="f-soft">{S["not_plants"]:,}</text>'
               f'<text x="{x2 + nw + 6}" y="{yp + 12:.1f}">a plant <tspan class="f-soft">{S["plants"]:,}</tspan></text>')
    # column 3: figure of speech, then not a figure
    yf, yr = top, top + S['figures'] * k + 12
    out.append(band(x2 + nw, yp, yp + S['figures'] * k, x3, yf, yf + S['figures'] * k))
    out.append(band(x2 + nw, yp + S['figures'] * k, yp + S['plants'] * k, x3, yr, yr + S['nonfigure'] * k))
    for y, n, lab in ((yf, S['figures'], 'a figure of speech'), (yr, S['nonfigure'], 'not a figure')):
        out.append(f'<rect x="{x3}" y="{y:.1f}" width="{nw}" height="{n * k:.1f}" class="f-mark"/>'
                   f'<text x="{x3 + nw + 6}" y="{y + n * k / 2:.1f}">{lab}</text>'
                   f'<text x="{x3 + nw + 6}" y="{y + n * k / 2 + 13:.1f}" class="f-soft">{n:,}</text>')
    out.append(f'<text x="{x2 + nw + 6}" y="{yn + S["not_plants"] * k / 2 + 27:.1f}" class="f-soft" font-size="10">{hn:,} homographs · {on} other</text>')
    return svg(w, h, ''.join(out), 'Flow of every match: homographs and other forms, what the model kept as plants, and how many of those are figures of speech')

def check_bars():
    """100% bars: the hand check of sixty, the earlier Sonnet reading against Opus, and the model's own doubt"""
    rows = [('check of sixty', S['hand_check_n'], [('agree', S['hand_check_agree']), ('arguable', S['hand_check_arguable']), ('wrong', S['hand_check_wrong'])]),
            *[(lab, S['sonnet_n'], [('same', S[f'sonnet_vs_opus_{f}_same']), ('differs', S['sonnet_n'] - S[f'sonnet_vs_opus_{f}_same'])])
              for lab, f in (('Sonnet: a plant?', 'is_plant'), ('Sonnet: figure?', 'figure'), ('Sonnet: the rung', 'rung'))],
            ('flagged unsure', S['plants'], [('not flagged', S['plants'] - S['unsure_shipped_rows']), ('unsure', S['unsure_shipped_rows'])]),
            ('sense true to plants', S['rung_constructive_nonfigure'], [('not flagged', S['rung_constructive_nonfigure'] - S['constructive_unsure_nonfigure']), ('unsure', S['constructive_unsure_nonfigure'])])]
    w, l, r, rh = 640, 150, 10, 44
    h = 8 + rh * len(rows)
    out = []
    for i, (lab, tot, parts) in enumerate(rows):
        y0 = 6 + i * rh
        out.append(f'<text x="{l - 10}" y="{y0 + 12}" text-anchor="end">{lab}</text>'
                   f'<text x="{l - 10}" y="{y0 + 25}" text-anchor="end" class="f-soft">of {tot:,}</text>')
        x0 = l
        for j, (pl, n) in enumerate(parts):
            pw = (w - l - r) * n / tot
            out.append(f'<rect x="{x0:.1f}" y="{y0}" width="{max(pw - 1, .8):.1f}" height="17" ' + ('class="f-mark"/>' if j else 'fill="currentColor" opacity=".12"/>'))
            last = j == len(parts) - 1
            if j == 0:
                out.append(f'<text x="{x0 + 4:.1f}" y="{y0 + 30}" font-size="10">{pl} {n:,}</text>')
            elif last:
                out.append(f'<text x="{w - r:.1f}" y="{y0 + 30}" font-size="10" text-anchor="end">{pl} {n:,}</text>')
            else:
                out.append(f'<text x="{w - r - 70:.1f}" y="{y0 + 30}" font-size="10" text-anchor="end">{pl} {n:,}</text>')
            x0 += pw
    return svg(w, h, ''.join(out), 'The checks: sixty readings checked by hand, the model against itself and a smaller model on fifty, and the share it flagged as unsure')

figs = dict(match_flow=match_flow(), check_bars=check_bars(), ladder=ladder(), books=books(), relation=relation())
flat = {}
for k, v in S.items():
    if isinstance(v, dict):
        for kk, vv in v.items(): flat[f'{k}_{kk}'] = vv
    else: flat[k] = v
S = flat
json.dump(S, open(os.path.join(HERE, 'stats.json'), 'w'), ensure_ascii=False, indent=1)
json.dump(figs, open(os.path.join(HERE, 'figs.json'), 'w'), ensure_ascii=False, indent=1)
print(len(S), 'stats,', len(figs), 'figures')
