"""
validate_match36.py - reconstruct batter and bowler figures from the built JSON and diff
against the official scorecard for WBBL 2026/27 Match 36 (Perth Scorchers vs Hobart
Hurricanes, WACA Ground, Perth, 2026-11-27).
"""

import json, os
from collections import defaultdict

_HERE = os.path.dirname(__file__)
JSON_PATH = os.path.join(_HERE, 'wbbl_2026_match36_scorchers_vs_hurricanes.json')

# expected_by_team[batting_team][batter] = (runs, balls, fours, sixes, status_substring)
EXPECTED_BATTING = {
    'Perth Scorchers Women': {
        'Beth Mooney': (7, 6, 1, 0, 'caught'),
        'Ines Mckeon': (21, 16, 4, 0, 'caught'),
        'Chloe Piparo': (7, 7, 1, 0, 'caught'),
        'Sophie Devine': (20, 26, 2, 0, 'caught'),
        'Mikayla Hinkley': (1, 3, 0, 0, 'lbw'),
        'Freya Kemp': (58, 38, 8, 1, 'caught'),
        'Chloe Ainsworth': (24, 18, 2, 1, 'not out'),
        'Taneale Peschel': (13, 7, 2, 0, 'not out'),
    },
    'Hobart Hurricanes Women': {
        'Lizelle Lee': (4, 4, 1, 0, 'caught'),
        'Kate Pelle': (2, 8, 0, 0, 'caught'),
        'Rachel Trenaman': (15, 19, 2, 0, 'caught'),
        'Nicola Carey': (54, 39, 7, 0, 'bowled'),
        'Maddy Green': (40, 31, 3, 2, 'bowled'),
        'Chinelle Henry': (4, 6, 0, 0, 'caught'),
        'Hayley Silver-Holmes': (4, 7, 0, 0, 'not out'),
        'Lauren Smith': (14, 6, 1, 1, 'not out'),
    },
}

# expected_bowling[batting_team][bowler] = (overs, runs, wickets)
EXPECTED_BOWLING = {
    'Perth Scorchers Women': {  # bowled by Hobart Hurricanes
        'Lauren Smith': (3.0, 36, 0),
        'Nicola Carey': (3.0, 26, 1),
        'Hayley Silver-Holmes': (3.0, 20, 1),
        'Linsey Smith': (4.0, 38, 1),
        'Molly Strano': (4.0, 25, 1),
        'Isabella Malgioglio': (3.0, 19, 2),
    },
    'Hobart Hurricanes Women': {  # bowled by Perth Scorchers
        'Chloe Ainsworth': (4.0, 18, 1),
        'Sophie Devine': (3.0, 23, 1),
        'Ruby Strange': (3.0, 25, 0),
        'Lilly Mills': (4.0, 30, 1),
        'Amy Edgar': (2.0, 22, 1),
        'Taneale Peschel': (4.0, 24, 2),
    },
}

EXPECTED_EXTRAS = {
    'Perth Scorchers Women': {'byes': 2, 'legbyes': 1, 'noballs': 1, 'wides': 12},
    'Hobart Hurricanes Women': {'byes': 4, 'legbyes': 4, 'wides': 5},
}

EXPECTED_TOTALS = {'Perth Scorchers Women': (167, 6), 'Hobart Hurricanes Women': (150, 6)}

# (batting_team, player_out) -> fielder(s) expected from the scorecard
EXPECTED_FIELDERS = {
    ('Perth Scorchers Women', 'Beth Mooney'): ['Maddy Green'],
    ('Perth Scorchers Women', 'Ines Mckeon'): ['Chinelle Henry'],
    ('Perth Scorchers Women', 'Chloe Piparo'): ['Linsey Smith'],
    ('Perth Scorchers Women', 'Sophie Devine'): ['Molly Strano'],
    ('Perth Scorchers Women', 'Freya Kemp'): ['Lauren Smith'],
    ('Hobart Hurricanes Women', 'Lizelle Lee'): ['Ruby Strange'],
    ('Hobart Hurricanes Women', 'Kate Pelle'): ['Mikayla Hinkley'],
    ('Hobart Hurricanes Women', 'Rachel Trenaman'): ['Sophie Devine'],
    ('Hobart Hurricanes Women', 'Chinelle Henry'): ['Ruby Strange'],
}


def overs_to_balls(overs_str):
    o, _, b = str(overs_str).partition('.')
    return int(o) * 6 + (int(b) if b else 0)


def main():
    d = json.load(open(JSON_PATH))
    all_ok = True

    for inn in d['innings']:
        team = inn['team']
        print(f'=== {team} (batting) ===')

        runs = defaultdict(int); balls = defaultdict(int)
        fours = defaultdict(int); sixes = defaultdict(int); outs = {}
        bowler_balls = defaultdict(int); bowler_runs = defaultdict(int); bowler_wkts = defaultdict(int)
        extras_total = defaultdict(int)

        for over in inn['overs']:
            for deliv in over['deliveries']:
                b = deliv['batter']
                bwl = deliv['bowler']
                ex = deliv.get('extras', {})

                for k, v in ex.items():
                    extras_total[k] += v

                legal_ball = 'wides' not in ex and 'noballs' not in ex
                if 'wides' not in ex:
                    balls[b] += 1
                if legal_ball:
                    bowler_balls[bwl] += 1
                bowler_runs[bwl] += deliv['runs']['total'] - ex.get('byes', 0) - ex.get('legbyes', 0)

                if not ex or 'noballs' in ex:
                    runs[b] += deliv['runs']['batter']
                    if deliv['runs']['batter'] == 4: fours[b] += 1
                    if deliv['runs']['batter'] == 6: sixes[b] += 1

                for w in deliv.get('wickets', []):
                    outs[w['player_out']] = w['kind']
                    if w['kind'] not in ('run out', 'retired out'):
                        bowler_wkts[bwl] += 1

        print('-- Batting --')
        for name, (er, eb, ef, es, estatus) in EXPECTED_BATTING[team].items():
            ar, ab, af, aS = runs[name], balls[name], fours[name], sixes[name]
            astatus = outs.get(name, 'not out')
            ok = (ar, ab, af, aS) == (er, eb, ef, es) and estatus in astatus
            all_ok &= ok
            print(f"  {name}: got {ar}({ab}) 4s{af} 6s{aS} [{astatus}] vs expected "
                  f"{er}({eb}) 4s{ef} 6s{es} [{estatus}]", 'OK' if ok else '*** MISMATCH ***')

        print('-- Bowling --')
        for name, (eo, er, ew) in EXPECTED_BOWLING[team].items():
            got_overs = f"{bowler_balls[name] // 6}.{bowler_balls[name] % 6}"
            ok = bowler_balls[name] == overs_to_balls(eo) and bowler_runs[name] == er and bowler_wkts[name] == ew
            all_ok &= ok
            print(f"  {name}: got {got_overs}-{bowler_runs[name]}-{bowler_wkts[name]} vs expected "
                  f"{eo}-{er}-{ew}", 'OK' if ok else '*** MISMATCH ***')

        print('-- Extras --')
        for k, v in EXPECTED_EXTRAS[team].items():
            ok = extras_total.get(k, 0) == v
            all_ok &= ok
            print(f"  {k}: got {extras_total.get(k, 0)} vs expected {v}", 'OK' if ok else '*** MISMATCH ***')

        tot = sum(dl['runs']['total'] for o in inn['overs'] for dl in o['deliveries'])
        wk = sum(len(dl.get('wickets', [])) for o in inn['overs'] for dl in o['deliveries'])
        ok = (tot, wk) == EXPECTED_TOTALS[team]
        all_ok &= ok
        print(f"-- Total: got {tot}/{wk} vs expected {EXPECTED_TOTALS[team][0]}/{EXPECTED_TOTALS[team][1]}",
              'OK' if ok else '*** MISMATCH ***')

    print('-- Fielders --')
    for inn in d['innings']:
        for o in inn['overs']:
            for dl in o['deliveries']:
                for w in dl.get('wickets', []):
                    key = (inn['team'], w['player_out'])
                    if key in EXPECTED_FIELDERS:
                        got = [f['name'] for f in w.get('fielders', [])]
                        ok = got == EXPECTED_FIELDERS[key]
                        all_ok &= ok
                        print(f"  {w['player_out']}: got {got} vs expected {EXPECTED_FIELDERS[key]}",
                              'OK' if ok else '*** MISMATCH ***')

    print()
    print('ALL OK' if all_ok else '*** SOME MISMATCHES - fix before using this file ***')
    return all_ok


if __name__ == '__main__':
    main()
