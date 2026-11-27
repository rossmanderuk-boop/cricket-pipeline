"""
validate_match34.py - reconstruct batter and bowler figures from the built JSON and diff
against the official scorecard for WBBL 2026/27 Match 34 (Sydney Thunder vs Adelaide
Strikers, North Sydney Oval, 2026-11-26).
"""

import json, os
from collections import defaultdict

_HERE = os.path.dirname(__file__)
JSON_PATH = os.path.join(_HERE, 'wbbl_2026_match34_thunder_vs_strikers.json')

# expected_by_team[batting_team][batter] = (runs, balls, fours, sixes, status_substring)
EXPECTED_BATTING = {
    'Sydney Thunder Women': {
        'Phoebe Litchfield': (121, 67, 15, 5, 'not out'),
        'Tahlia Wilson': (38, 24, 7, 1, 'caught'),
        'Anika Learoyd': (5, 3, 1, 0, 'bowled'),
        'Heather Knight': (47, 18, 5, 3, 'caught'),
        'Laura Harris': (20, 7, 1, 2, 'caught'),
        'Nadine de Klerk': (2, 2, 0, 0, 'not out'),
    },
    'Adelaide Strikers Women': {
        'Maia Bouchier': (16, 9, 4, 0, 'caught'),
        'Emma de Broughe': (28, 20, 4, 0, 'lbw'),
        'Laura Wolvaardt': (60, 34, 9, 1, 'caught'),
        'Madeline Penna': (75, 34, 7, 6, 'not out'),
        'Tahlia McGrath': (46, 25, 4, 3, 'not out'),
    },
}

# expected_bowling[batting_team][bowler] = (overs, runs, wickets)
EXPECTED_BOWLING = {
    'Sydney Thunder Women': {  # bowled by Adelaide Strikers
        'Eleanor Larosa': (4.0, 50, 0),
        'Megan Schutt': (3.0, 47, 1),
        'Ella Wilson': (4.0, 34, 1),
        'Amanda-Jade Wellington': (3.0, 47, 0),
        'Tahlia McGrath': (4.0, 34, 1),
        'Anesu Mushangwe': (2.0, 28, 1),
    },
    'Adelaide Strikers Women': {  # bowled by Sydney Thunder
        'Samantha Bates': (4.0, 34, 1),
        'Nicola Hancock': (4.0, 50, 1),
        'Lauren Bell': (4.0, 65, 0),
        'Nadine de Klerk': (4.0, 49, 0),
        'Hasrat Gill': (3.0, 25, 1),
        'Jemma Barsby': (1.0, 9, 0),
    },
}

EXPECTED_EXTRAS = {
    'Sydney Thunder Women': {'noballs': 1, 'wides': 6},
    'Adelaide Strikers Women': {'legbyes': 1, 'noballs': 2, 'wides': 5},
}

EXPECTED_TOTALS = {'Sydney Thunder Women': (240, 4), 'Adelaide Strikers Women': (233, 3)}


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

    print()
    print('ALL OK' if all_ok else '*** SOME MISMATCHES - fix before using this file ***')
    return all_ok


if __name__ == '__main__':
    main()
