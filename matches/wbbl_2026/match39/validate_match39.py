"""
validate_match39.py - reconstruct batter and bowler figures from the built JSON and diff
against the official scorecard for WBBL 2026/27 Match 39 (Perth Scorchers Women vs Brisbane Heat Women).
"""

import json, os
from collections import defaultdict

_HERE = os.path.dirname(__file__)
JSON_PATH = os.path.join(_HERE, 'wbbl_2026_match39_scorchers_vs_heat.json')

# expected_by_team[batting_team][batter] = (runs, balls, fours, sixes, status_substring)
EXPECTED_BATTING = {'Perth Scorchers Women': {'Ines Mckeon': (43, 28, 1, 4, 'caught'),
                           'Beth Mooney': (23, 17, 2, 0, 'caught'),
                           'Sophie Devine': (17, 21, 2, 0, 'caught'),
                           'Chloe Piparo': (14, 12, 2, 0, 'bowled'),
                           'Freya Kemp': (40, 20, 5, 1, 'caught'),
                           'Mikayla Hinkley': (0, 1, 0, 0, 'bowled'),
                           'Chloe Ainsworth': (14, 13, 1, 0, 'caught'),
                           'Alana King': (7, 6, 1, 0, 'not out'),
                           'Taneale Peschel': (0, 2, 0, 0, 'bowled')},
 'Brisbane Heat Women': {'Charli Knott': (10, 13, 2, 0, 'caught'),
                         'Grace Harris': (37, 32, 3, 2, 'bowled'),
                         'Georgia Redmayne': (78, 44, 13, 0, 'not out'),
                         'Orla Prendergast': (33, 23, 4, 0, 'not out')}}

# expected_bowling[batting_team][bowler] = (overs, runs, wickets)
EXPECTED_BOWLING = {'Perth Scorchers Women': {'Charli Knott': (2.0, 15, 1),
                           'Lily Bassingthwaighte': (2.0, 25, 0),
                           'Lucy Hamilton': (4.0, 19, 5),
                           'Sianna Ginger': (3.0, 28, 0),
                           'Sarah Glenn': (4.0, 29, 1),
                           'Orla Prendergast': (3.0, 25, 1),
                           'Grace Harris': (2.0, 20, 0)},
 'Brisbane Heat Women': {'Chloe Ainsworth': (4.0, 17, 0),
                         'Sophie Devine': (3.4, 27, 1),
                         'Alana King': (4.0, 38, 1),
                         'Ruby Strange': (2.0, 26, 0),
                         'Taneale Peschel': (2.0, 22, 0),
                         'Lilly Mills': (3.0, 31, 0)}}

EXPECTED_EXTRAS = {'Perth Scorchers Women': {'byes': 0, 'legbyes': 0, 'noballs': 0, 'wides': 3},
 'Brisbane Heat Women': {'byes': 0, 'legbyes': 1, 'noballs': 0, 'wides': 3}}

EXPECTED_TOTALS = {'Perth Scorchers Women': (161, 8), 'Brisbane Heat Women': (162, 2)}

# (batting_team, player_out) -> fielder(s) expected from the scorecard
EXPECTED_FIELDERS = {('Perth Scorchers Women', 'Ines Mckeon'): ['Georgia Redmayne'],
 ('Perth Scorchers Women', 'Beth Mooney'): ["Annie O'Neil"],
 ('Perth Scorchers Women', 'Sophie Devine'): ['Grace Harris'],
 ('Perth Scorchers Women', 'Freya Kemp'): ['Grace Harris'],
 ('Perth Scorchers Women', 'Chloe Ainsworth'): ['Yastika Bhatia'],
 ('Brisbane Heat Women', 'Charli Knott'): ['Chloe Ainsworth']}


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
