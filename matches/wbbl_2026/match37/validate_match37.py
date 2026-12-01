"""
validate_match37.py - reconstruct batter and bowler figures from the built JSON and diff
against the official scorecard for WBBL 2026/27 Match 37 (Melbourne Stars vs Melbourne
Renegades, Junction Oval, Melbourne, 2026-11-28).
"""

import json, os
from collections import defaultdict

_HERE = os.path.dirname(__file__)
JSON_PATH = os.path.join(_HERE, 'wbbl_2026_match37_stars_vs_renegades.json')

# expected_by_team[batting_team][batter] = (runs, balls, fours, sixes, status_substring)
EXPECTED_BATTING = {
    'Melbourne Stars Women': {
        'Meg Lanning': (38, 28, 8, 0, 'not out'),
        'Amy Jones': (34, 25, 6, 0, 'not out'),
    },
    'Melbourne Renegades Women': {
        'Tess Flintoff': (6, 5, 1, 0, 'bowled'),
        'Hayley Matthews': (18, 12, 3, 0, 'caught'),
        'Georgia Wareham': (0, 1, 0, 0, 'caught'),
        'Sophie Molineux': (2, 4, 0, 0, 'caught'),
        'Chloe Tryon': (56, 17, 6, 4, 'not out'),
        'Deandra Dottin': (11, 6, 2, 0, 'bowled'),
        'Nicole Faltum': (3, 3, 0, 0, 'not out'),
    },
}

# expected_bowling[batting_team][bowler] = (overs, runs, wickets)
EXPECTED_BOWLING = {
    'Melbourne Stars Women': {  # bowled by Melbourne Renegades
        'Tayla Vlaeminck': (2.0, 12, 0),
        'Sophie Molineux': (2.0, 19, 0),
        'Georgia Wareham': (1.5, 22, 0),
        'Milly Illingworth': (2.0, 17, 0),
        'Hayley Matthews': (1.0, 5, 0),
    },
    'Melbourne Renegades Women': {  # bowled by Melbourne Stars
        'Kim Garth': (2.0, 37, 0),
        'Rhys McKenna': (1.0, 8, 2),
        'Georgia Prestwidge': (1.0, 9, 0),
        'Charlie Dean': (2.0, 27, 2),
        'Sophie Day': (1.5, 21, 1),
    },
}

EXPECTED_EXTRAS = {
    'Melbourne Stars Women': {'byes': 0, 'legbyes': 0, 'noballs': 0, 'wides': 3},
    'Melbourne Renegades Women': {'byes': 0, 'legbyes': 1, 'noballs': 1, 'wides': 5},
}

EXPECTED_TOTALS = {'Melbourne Stars Women': (75, 0), 'Melbourne Renegades Women': (103, 5)}

# (batting_team, player_out) -> fielder(s) expected from the scorecard
EXPECTED_FIELDERS = {
    ('Melbourne Renegades Women', 'Hayley Matthews'): ['Rhys McKenna'],
    ('Melbourne Renegades Women', 'Georgia Wareham'): ['Amy Jones'],
    ('Melbourne Renegades Women', 'Sophie Molineux'): ['Georgia Prestwidge'],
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
