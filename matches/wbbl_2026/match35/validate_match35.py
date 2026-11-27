"""
validate_match35.py - reconstruct batter and bowler figures from the built JSON and diff
against the official scorecard for WBBL 2026/27 Match 35 (Melbourne Stars vs Sydney
Sixers, North Sydney Oval, 2026-11-26).
"""

import json, os
from collections import defaultdict

_HERE = os.path.dirname(__file__)
JSON_PATH = os.path.join(_HERE, 'wbbl_2026_match35_stars_vs_sixers.json')

# expected_by_team[batting_team][batter] = (runs, balls, fours, sixes, status_substring)
EXPECTED_BATTING = {
    'Melbourne Stars Women': {
        'Amy Jones': (10, 9, 2, 0, 'caught'),
        'Meg Lanning': (23, 22, 4, 0, 'caught'),
        'Carly Leeson': (4, 5, 1, 0, 'lbw'),
        'Naomi Stalenberg': (47, 36, 7, 0, 'caught'),
        'Zoe Samuel': (15, 9, 1, 1, 'caught'),
        'Charlie Dean': (2, 4, 0, 0, 'lbw'),
        'Dani Gibson': (15, 14, 0, 1, 'caught'),
        'Georgia Prestwidge': (22, 13, 4, 0, 'not out'),
        'Rhys McKenna': (6, 8, 1, 0, 'not out'),
    },
    'Sydney Sixers Women': {
        'Ellyse Perry': (84, 60, 11, 2, 'not out'),
        'Sophia Dunkley': (4, 3, 1, 0, 'caught'),
        'Melie Kerr': (14, 16, 2, 0, 'lbw'),
        'Ashleigh Gardner': (1, 4, 0, 0, 'caught'),
        'Alice Capsey': (27, 17, 3, 1, 'caught'),
        'Erin Burns': (22, 19, 2, 0, 'not out'),
    },
}

# expected_bowling[batting_team][bowler] = (overs, runs, wickets)
EXPECTED_BOWLING = {
    'Melbourne Stars Women': {  # bowled by Sydney Sixers
        'Caoimhe Bray': (4.0, 21, 1),
        'Lauren Cheatle': (4.0, 24, 0),
        'Melie Kerr': (4.0, 38, 1),
        'Ashleigh Gardner': (4.0, 35, 3),
        'Frankie Nicklin': (1.0, 12, 1),
        'Sarah Coyte': (3.0, 24, 1),
    },
    'Sydney Sixers Women': {  # bowled by Melbourne Stars
        'Rhys McKenna': (4.0, 31, 2),
        'Sophie Day': (4.0, 17, 1),
        'Charlie Dean': (3.4, 38, 0),
        'Georgia Prestwidge': (4.0, 40, 1),
        'Dani Gibson': (2.0, 19, 0),
        'Maisy Gibson': (2.0, 15, 0),
    },
}

EXPECTED_EXTRAS = {
    'Melbourne Stars Women': {'legbyes': 6, 'wides': 10},
    'Sydney Sixers Women': {'legbyes': 1, 'noballs': 1, 'wides': 7},
}

EXPECTED_TOTALS = {'Melbourne Stars Women': (160, 7), 'Sydney Sixers Women': (161, 4)}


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
