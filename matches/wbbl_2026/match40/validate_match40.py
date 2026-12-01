"""
validate_match40.py - reconstruct batter and bowler figures from the built JSON and diff
against the official scorecard for WBBL 2026/27 Match 40 (Adelaide Strikers Women vs Hobart Hurricanes Women).
"""

import json, os
from collections import defaultdict

_HERE = os.path.dirname(__file__)
JSON_PATH = os.path.join(_HERE, 'wbbl_2026_match40_strikers_vs_hurricanes.json')

# expected_by_team[batting_team][batter] = (runs, balls, fours, sixes, status_substring)
EXPECTED_BATTING = {'Adelaide Strikers Women': {'Maia Bouchier': (22, 22, 2, 0, 'caught'),
                             'Emma de Broughe': (18, 11, 3, 0, 'bowled'),
                             'Laura Wolvaardt': (93, 49, 9, 3, 'not out'),
                             'Tahlia McGrath': (51, 22, 8, 2, 'caught'),
                             'Madeline Penna': (28, 16, 4, 0, 'not out')},
 'Hobart Hurricanes Women': {'Lizelle Lee': (98, 44, 11, 7, 'caught'),
                             'Ella Hayward': (18, 18, 3, 0, 'caught and bowled'),
                             'Rachel Trenaman': (38, 19, 8, 0, 'caught'),
                             'Nicola Carey': (12, 6, 2, 0, 'caught'),
                             'Maddy Green': (7, 11, 0, 0, 'caught'),
                             'Chinelle Henry': (4, 3, 1, 0, 'caught'),
                             'Hayley Silver-Holmes': (15, 14, 1, 0, 'bowled'),
                             'Molly Strano': (9, 4, 1, 0, 'not out'),
                             'Lauren Smith': (0, 1, 0, 0, 'caught'),
                             'Linsey Smith': (1, 1, 0, 0, 'not out')}}

# expected_bowling[batting_team][bowler] = (overs, runs, wickets)
EXPECTED_BOWLING = {'Adelaide Strikers Women': {'Linsey Smith': (4.0, 43, 1),
                             'Nicola Carey': (4.0, 42, 1),
                             'Molly Strano': (3.0, 32, 0),
                             'Hayley Silver-Holmes': (3.0, 28, 1),
                             'Isabella Malgioglio': (3.0, 37, 0),
                             'Lauren Smith': (3.0, 34, 0)},
 'Hobart Hurricanes Women': {'Eleanor Larosa': (3.0, 37, 2),
                             'Megan Schutt': (4.0, 45, 0),
                             'Ella Wilson': (2.0, 27, 0),
                             'Anesu Mushangwe': (4.0, 34, 1),
                             'Tahlia McGrath': (3.0, 35, 3),
                             'Amanda-Jade Wellington': (4.0, 31, 2)}}

EXPECTED_EXTRAS = {'Adelaide Strikers Women': {'byes': 0, 'legbyes': 0, 'noballs': 0, 'wides': 4},
 'Hobart Hurricanes Women': {'byes': 8, 'legbyes': 0, 'noballs': 1, 'wides': 6}}

EXPECTED_TOTALS = {'Adelaide Strikers Women': (216, 3), 'Hobart Hurricanes Women': (217, 8)}

# (batting_team, player_out) -> fielder(s) expected from the scorecard
EXPECTED_FIELDERS = {('Adelaide Strikers Women', 'Maia Bouchier'): ['Chinelle Henry'],
 ('Adelaide Strikers Women', 'Tahlia McGrath'): ['Isabella Malgioglio'],
 ('Hobart Hurricanes Women', 'Lizelle Lee'): ['Emma de Broughe'],
 ('Hobart Hurricanes Women', 'Rachel Trenaman'): ['Bridget Patterson'],
 ('Hobart Hurricanes Women', 'Nicola Carey'): ['Amanda-Jade Wellington'],
 ('Hobart Hurricanes Women', 'Maddy Green'): ['Bridget Patterson'],
 ('Hobart Hurricanes Women', 'Chinelle Henry'): ['Eleanor Larosa'],
 ('Hobart Hurricanes Women', 'Lauren Smith'): ['Madeline Penna']}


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
