"""
build_match40.py - WBBL 2026/27, 40th Match, Adelaide Strikers vs Hobart Hurricanes,
Karen Rolton Oval, Adelaide, 2026-11-29.

Team names use the "<Team> Women" form, as on Drive. The Hurricanes have two Smiths:
commentary writes "Lauren Smith" for Lauren (LG) Smith and a bare "Smith" for Linsey (LCN)
Smith, both bowling (confirmed by the bowling snapshots) and batting (19.3 Lauren out, 19.4
"Smith" = Linsey, not out 1). McGrath's dismissal line says "b Smith"; scorecard: b LCN Smith.
"""

import sys, json, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..', 'scripts'))
from parse_cricinfo import parse_deliveries

# =============================================================================
# CONFIG
# =============================================================================

_HERE = os.path.dirname(__file__)
INNINGS1_FILE = os.path.join(_HERE, 'innings1.txt')   # Adelaide Strikers Women (batted first)
INNINGS2_FILE = os.path.join(_HERE, 'innings2.txt')   # Hobart Hurricanes Women (chased)

TEAM1_NAME = 'Adelaide Strikers Women'
TEAM2_NAME = 'Hobart Hurricanes Women'

TEAM1_XI = ['Maia Bouchier',
 'Emma de Broughe',
 'Laura Wolvaardt',
 'Tahlia McGrath',
 'Madeline Penna',
 'Bridget Patterson',
 'Amanda-Jade Wellington',
 'Eleanor Larosa',
 'Ella Wilson',
 'Megan Schutt',
 'Anesu Mushangwe']
TEAM2_XI = ['Lizelle Lee',
 'Ella Hayward',
 'Rachel Trenaman',
 'Nicola Carey',
 'Maddy Green',
 'Chinelle Henry',
 'Hayley Silver-Holmes',
 'Molly Strano',
 'Lauren Smith',
 'Linsey Smith',
 'Isabella Malgioglio']

TEAM1_MAP = {'Maia Bouchier': 'Maia Bouchier',
 'Emma de Broughe': 'Emma de Broughe',
 'Laura Wolvaardt': 'Laura Wolvaardt',
 'Tahlia McGrath': 'Tahlia McGrath',
 'Madeline Penna': 'Madeline Penna',
 'Bridget Patterson': 'Bridget Patterson',
 'Amanda-Jade Wellington': 'Amanda-Jade Wellington',
 'Eleanor Larosa': 'Eleanor Larosa',
 'Ella Wilson': 'Ella Wilson',
 'Megan Schutt': 'Megan Schutt',
 'Anesu Mushangwe': 'Anesu Mushangwe',
 'Bouchier': 'Maia Bouchier',
 'Broughe': 'Emma de Broughe',
 'Wolvaardt': 'Laura Wolvaardt',
 'McGrath': 'Tahlia McGrath',
 'Penna': 'Madeline Penna',
 'Patterson': 'Bridget Patterson',
 'Wellington': 'Amanda-Jade Wellington',
 'Larosa': 'Eleanor Larosa',
 'Wilson': 'Ella Wilson',
 'Schutt': 'Megan Schutt',
 'Mushangwe': 'Anesu Mushangwe',
 'de Broughe': 'Emma de Broughe'}
TEAM2_MAP = {'Lizelle Lee': 'Lizelle Lee',
 'Ella Hayward': 'Ella Hayward',
 'Rachel Trenaman': 'Rachel Trenaman',
 'Nicola Carey': 'Nicola Carey',
 'Maddy Green': 'Maddy Green',
 'Chinelle Henry': 'Chinelle Henry',
 'Hayley Silver-Holmes': 'Hayley Silver-Holmes',
 'Molly Strano': 'Molly Strano',
 'Lauren Smith': 'Lauren Smith',
 'Linsey Smith': 'Linsey Smith',
 'Isabella Malgioglio': 'Isabella Malgioglio',
 'Lee': 'Lizelle Lee',
 'Hayward': 'Ella Hayward',
 'Trenaman': 'Rachel Trenaman',
 'Carey': 'Nicola Carey',
 'Green': 'Maddy Green',
 'Henry': 'Chinelle Henry',
 'Silver-Holmes': 'Hayley Silver-Holmes',
 'Strano': 'Molly Strano',
 'Smith': 'Linsey Smith',
 'Malgioglio': 'Isabella Malgioglio',
 'LCN Smith': 'Linsey Smith',
 'LG Smith': 'Lauren Smith'}
NAME_MAP = {}  # fallback only; team maps take precedence

BOWLER_OVERRIDES = {}
# (innings_number, zero-based over, ball) -> fielder
FIELDER_OVERRIDES = {}

INNINGS2_TARGET = {'overs': 20, 'runs': 217}

MATCH_INFO = {'balls_per_over': 6,
 'city': 'Adelaide',
 'dates': ['2026-11-29'],
 'event': {'name': "Women's Big Bash League", 'match_number': 40},
 'gender': 'female',
 'match_type': 'T20',
 'outcome': {'winner': 'Hobart Hurricanes Women', 'by': {'wickets': 2}},
 'overs': 20,
 'player_of_match': ['Lizelle Lee'],
 'season': '2026/27',
 'team_type': 'club',
 'toss': {'winner': 'Adelaide Strikers Women', 'decision': 'bat'},
 'venue': 'Karen Rolton Oval, Adelaide',
 'officials': {'umpires': ['Peter George', 'Rob Stewart'],
               'tv_umpires': ['Eloise Sheridan'],
               'reserve_umpires': ['Dhaval Bhatt'],
               'match_referees': ['Simon Fry']}}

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
    innings2['target'] = INNINGS2_TARGET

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
    build_match_json(os.path.join(_HERE, 'wbbl_2026_match40_strikers_vs_hurricanes.json'))
