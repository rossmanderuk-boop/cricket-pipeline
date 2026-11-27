"""
build_match36.py - WBBL 2026/27, 36th Match (day/night), Perth Scorchers vs Hobart Hurricanes,
WACA Ground, Perth, 2026-11-27.

Team names use the "<Team> Women" form, matching the earlier WBBL manual_jsons on Drive. Name normalisation is
team-aware (TEAM1_MAP / TEAM2_MAP). The Hurricanes have two Smiths: commentary writes
"Lauren Smith to ..." for Lauren (LG) Smith and a bare "Smith to ..." for Linsey (LCN) Smith,
which the bowling snapshots confirm. Kemp's dismissal line says only "c Smith"; the scorecard
says "c LG Smith", so FIELDER_OVERRIDES pins that catch to Lauren Smith.
"""

import sys, json, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..', 'scripts'))
from parse_cricinfo import parse_deliveries

# =============================================================================
# CONFIG
# =============================================================================

_HERE = os.path.dirname(__file__)
INNINGS1_FILE = os.path.join(_HERE, 'innings1.txt')   # Perth Scorchers (batted first)
INNINGS2_FILE = os.path.join(_HERE, 'innings2.txt')   # Hobart Hurricanes (chased)

TEAM1_NAME = 'Perth Scorchers Women'
TEAM2_NAME = 'Hobart Hurricanes Women'

TEAM1_XI = [
    'Beth Mooney', 'Ines Mckeon', 'Chloe Piparo', 'Sophie Devine', 'Mikayla Hinkley',
    'Freya Kemp', 'Chloe Ainsworth', 'Taneale Peschel', 'Lilly Mills', 'Amy Edgar',
    'Ruby Strange',
]
TEAM2_XI = [
    'Lizelle Lee', 'Kate Pelle', 'Rachel Trenaman', 'Nicola Carey', 'Maddy Green',
    'Chinelle Henry', 'Hayley Silver-Holmes', 'Lauren Smith', 'Molly Strano',
    'Isabella Malgioglio', 'Linsey Smith',
]

TEAM1_MAP = {  # Perth Scorchers
    'Mooney': 'Beth Mooney', 'Beth Mooney': 'Beth Mooney',
    'Mckeon': 'Ines Mckeon', 'Ines Mckeon': 'Ines Mckeon',
    'Piparo': 'Chloe Piparo', 'Chloe Piparo': 'Chloe Piparo',
    'Devine': 'Sophie Devine', 'Sophie Devine': 'Sophie Devine',
    'Hinkley': 'Mikayla Hinkley', 'Mikayla Hinkley': 'Mikayla Hinkley',
    'Kemp': 'Freya Kemp', 'Freya Kemp': 'Freya Kemp',
    'Ainsworth': 'Chloe Ainsworth', 'Chloe Ainsworth': 'Chloe Ainsworth',
    'Peschel': 'Taneale Peschel', 'Taneale Peschel': 'Taneale Peschel',
    'Mills': 'Lilly Mills', 'Lilly Mills': 'Lilly Mills',
    'Edgar': 'Amy Edgar', 'Amy Edgar': 'Amy Edgar',
    'Strange': 'Ruby Strange', 'Ruby Strange': 'Ruby Strange',
}
TEAM2_MAP = {  # Hobart Hurricanes
    'Lee': 'Lizelle Lee', 'Lizelle Lee': 'Lizelle Lee',
    'Pelle': 'Kate Pelle', 'Kate Pelle': 'Kate Pelle',
    'Trenaman': 'Rachel Trenaman', 'Rachel Trenaman': 'Rachel Trenaman',
    'Carey': 'Nicola Carey', 'Nicola Carey': 'Nicola Carey',
    'Green': 'Maddy Green', 'Maddy Green': 'Maddy Green',
    'Henry': 'Chinelle Henry', 'Chinelle Henry': 'Chinelle Henry',
    'Silver-Holmes': 'Hayley Silver-Holmes', 'Hayley Silver-Holmes': 'Hayley Silver-Holmes',
    'Lauren Smith': 'Lauren Smith', 'LG Smith': 'Lauren Smith',
    'Smith': 'Linsey Smith',  # bare "Smith" as bowler = Linsey (see docstring)
    'Linsey Smith': 'Linsey Smith', 'LCN Smith': 'Linsey Smith',
    'Strano': 'Molly Strano', 'Molly Strano': 'Molly Strano',
    'Malgioglio': 'Isabella Malgioglio', 'Isabella Malgioglio': 'Isabella Malgioglio',
}
NAME_MAP = {}  # fallback only; team maps take precedence

BOWLER_OVERRIDES = {}
# (innings_number, zero-based over, ball) -> fielder
FIELDER_OVERRIDES = {
    (1, 17, 3): 'Lauren Smith',  # Kemp c LG Smith b Silver-Holmes (scorecard)
}

MATCH_INFO = {
    'balls_per_over': 6,
    'city': 'Perth',
    'dates': ['2026-11-27'],
    'event': {'name': "Women's Big Bash League", 'match_number': 36},
    'gender': 'female',
    'match_type': 'T20',
    'outcome': {'winner': 'Perth Scorchers Women', 'by': {'runs': 17}},
    'overs': 20,
    'player_of_match': ['Freya Kemp'],
    'season': '2026/27',
    'team_type': 'club',
    'toss': {'winner': 'Hobart Hurricanes Women', 'decision': 'field'},
    'venue': 'Western Australia Cricket Association Ground, Perth',
}

KNOWN_IDS = {}


# =============================================================================
# Reusable logic - shouldn't need to change per match
# =============================================================================

def norm(name, team_map):
    n = name.strip()
    return team_map.get(n, NAME_MAP.get(n, n))


def normalise_deliveries(deliveries, bat_map, bowl_map):
    # Role-aware: batter/player_out resolve against the batting side, bowler/fielders against
    # the bowling side (needed because 'Wilson' = Tahlia Wilson batting, Ella Wilson bowling).
    for d in deliveries:
        d['batter'] = norm(d['batter'], bat_map)
        d['bowler'] = norm(d['bowler'], bowl_map)
        if d['wicket']:
            d['wicket']['player_out'] = norm(d['wicket']['player_out'], bat_map)
            if d['wicket'].get('fielder'):
                parts = [norm(p, bowl_map) for p in d['wicket']['fielder'].split('/')]
                d['wicket']['fielder'] = '/'.join(parts)
    return deliveries


def build_innings(deliveries, team_name):
    pair = []
    over_list = []
    over_cursor = -1
    cur = None

    dismissed = set()
    batted_order = []
    xi = TEAM1_XI if team_name == TEAM1_NAME else TEAM2_XI

    def find_partner(i, current):
        # The other batter at the crease hasn't faced yet: look ahead for the next new name,
        # as striker or as a dismissed player (e.g. non-striker run out before facing).
        for f in deliveries[i:]:
            cands = [f['batter']] + ([f['wicket']['player_out']] if f['wicket'] else [])
            for c in cands:
                if c != current and c not in dismissed and c not in pair:
                    return c
        # Never appears again (innings ended): next unused name in the XI.
        return next((p for p in xi if p not in batted_order and p != current), None)

    for i, d in enumerate(deliveries):
        if d['over'] != over_cursor:
            if cur is not None:
                over_list.append({'over': over_cursor, 'deliveries': cur})
            over_cursor = d['over']
            cur = []

        batter = d['batter']
        if batter not in pair:
            if len(pair) < 2:
                pair.append(batter)
            else:
                pair[-1] = batter
        if len(pair) < 2:
            partner = find_partner(i, batter)
            if partner:
                pair.append(partner)
        for p in pair:
            if p not in batted_order:
                batted_order.append(p)
        non_striker = next((p for p in pair if p != batter), batter)

        extras = {}
        extras_total = 0
        if d['extra_type']:
            extras[d['extra_type']] = d['extra_runs']
            extras_total = d['extra_runs']

        deliv = {
            'batter': batter, 'bowler': d['bowler'], 'non_striker': non_striker,
            'runs': {'batter': d['runs_batter'], 'extras': extras_total,
                     'total': d['runs_batter'] + extras_total},
        }
        if extras:
            deliv['extras'] = extras
        if d['wicket']:
            w = d['wicket']
            wk = {'kind': w['kind'], 'player_out': w['player_out']}
            if w.get('fielder'):
                wk['fielders'] = [{'name': n} for n in w['fielder'].split('/')]
            deliv['wickets'] = [wk]
            dismissed.add(w['player_out'])
            if w['player_out'] in pair:
                pair.remove(w['player_out'])

        cur.append(deliv)

    if cur is not None:
        over_list.append({'over': over_cursor, 'deliveries': cur})
    return {'team': team_name, 'overs': over_list}


def build_match_json(out_path):
    t1 = open(INNINGS1_FILE).read()
    t2 = open(INNINGS2_FILE).read()
    d1 = normalise_deliveries(parse_deliveries(t1), TEAM1_MAP, TEAM2_MAP)
    d2 = normalise_deliveries(parse_deliveries(t2), TEAM2_MAP, TEAM1_MAP)
    for inn_no, dels in ((1, d1), (2, d2)):
        for d in dels:
            if (inn_no, d['over']) in BOWLER_OVERRIDES:
                d['bowler'] = BOWLER_OVERRIDES[(inn_no, d['over'])]
            key = (inn_no, d['over'], d['ball'])
            if d['wicket'] and key in FIELDER_OVERRIDES:
                d['wicket']['fielder'] = FIELDER_OVERRIDES[key]

    innings1 = build_innings(d1, TEAM1_NAME)
    innings2 = build_innings(d2, TEAM2_NAME)

    registry = {name: pid for name, pid in KNOWN_IDS.items() if name in TEAM1_XI + TEAM2_XI}

    info = dict(MATCH_INFO)
    info['players'] = {TEAM1_NAME: TEAM1_XI, TEAM2_NAME: TEAM2_XI}
    info['registry'] = {'people': registry}
    info['teams'] = [TEAM1_NAME, TEAM2_NAME]

    match_json = {
        'meta': {'data_version': '1.2.0', 'revision': 1,
                  'source_note': 'Reconstructed from ball-by-ball commentary + scorecard. '
                                  'Not an official Cricsheet file. Cross-validate all figures '
                                  'against the scorecard before use.'},
        'info': info,
        'innings': [innings1, innings2],
    }

    with open(out_path, 'w') as f:
        json.dump(match_json, f, indent=2)
    print('Saved', out_path)

    for inn in match_json['innings']:
        total = sum(deliv['runs']['total'] for over in inn['overs'] for deliv in over['deliveries'])
        print(f"  {inn['team']}: total {total}")

    return match_json


def validate_from_json(json_path, expected_by_team):
    """expected_by_team: {team_name: {player_name: (runs, balls, fours, sixes, status)}}"""
    from collections import defaultdict
    d = json.load(open(json_path))
    all_ok = True
    for inn in d['innings']:
        team = inn['team']
        if team not in expected_by_team:
            continue
        runs = defaultdict(int); balls = defaultdict(int)
        fours = defaultdict(int); sixes = defaultdict(int); outs = {}
        for over in inn['overs']:
            for deliv in over['deliveries']:
                b = deliv['batter']
                ex = deliv.get('extras', {})
                if 'wides' not in ex:
                    balls[b] += 1
                if not ex or 'noballs' in ex:
                    runs[b] += deliv['runs']['batter']
                    if deliv['runs']['batter'] == 4: fours[b] += 1
                    if deliv['runs']['batter'] == 6: sixes[b] += 1
                for w in deliv.get('wickets', []):
                    outs[w['player_out']] = w['kind']
        print(f'--- {team} ---')
        for name, (er, eb, ef, es, estatus) in expected_by_team[team].items():
            ar, ab, af, aS = runs[name], balls[name], fours[name], sixes[name]
            astatus = outs.get(name, 'not out')
            ok = (ar, ab, af, aS) == (er, eb, ef, es) and estatus in astatus
            if not ok:
                all_ok = False
            print(f"  {name}: got {ar}({ab}) 4s{af} 6s{aS} [{astatus}] vs expected "
                  f"{er}({eb}) 4s{ef} 6s{es} [{estatus}]", 'OK' if ok else '*** MISMATCH ***')
    print('ALL OK' if all_ok else '*** SOME MISMATCHES - fix before using this file ***')
    return all_ok


if __name__ == '__main__':
    build_match_json(os.path.join(_HERE, 'wbbl_2026_match36_scorchers_vs_hurricanes.json'))
