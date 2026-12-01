"""
validate_knockout.py - reconstruct batter and bowler figures from the built JSON and diff
against the official scorecard for WBBL 2026/27 Knockout (Melbourne Renegades Women vs Brisbane Heat Women).
"""

import json, os
from collections import defaultdict

_HERE = os.path.dirname(__file__)
JSON_PATH = os.path.join(_HERE, 'wbbl_2026_knockout_renegades_vs_heat.json')

# expected_by_team[batting_team][batter] = (runs, balls, fours, sixes, status_substring)
EXPECTED_BATTING = {'Melbourne Renegades Women': {'Tess Flintoff': (31, 26, 2, 1, 'bowled'),
                               'Hayley Matthews': (23, 22, 2, 1, 'caught and bowled'),
                               'Sophie Molineux': (17, 17, 2, 0, 'caught'),
                               'Georgia Wareham': (0, 2, 0, 0, 'caught'),
                               'Chloe Tryon': (19, 20, 0, 1, 'caught'),
                               'Nicole Faltum': (0, 1, 0, 0, 'bowled'),
                               'Courtney Webb': (10, 9, 1, 0, 'caught and bowled'),
                               'Deandra Dottin': (19, 10, 4, 0, 'caught'),
                               'Annie Wikman': (8, 7, 0, 0, 'not out'),
                               'Milly Illingworth': (0, 3, 0, 0, 'bowled'),
                               'Tayla Vlaeminck': (1, 1, 0, 0, 'run out')},
 'Brisbane Heat Women': {'Charli Knott': (44, 46, 5, 1, 'caught'),
                         'Grace Harris': (29, 25, 4, 1, 'caught'),
                         'Georgia Redmayne': (22, 19, 2, 0, 'bowled'),
                         'Orla Prendergast': (10, 12, 1, 0, 'bowled'),
                         "Annie O'Neil": (4, 9, 0, 0, 'run out'),
                         'Lucy Hamilton': (13, 7, 1, 0, 'caught'),
                         'Sianna Ginger': (1, 1, 0, 0, 'run out'),
                         'Lucinda Bourke': (1, 1, 0, 0, 'not out')}}

# expected_bowling[batting_team][bowler] = (overs, runs, wickets)
EXPECTED_BOWLING = {'Melbourne Renegades Women': {'Lily Bassingthwaighte': (2.0, 9, 0),
                               'Charli Knott': (2.0, 17, 0),
                               'Lucy Hamilton': (4.0, 27, 2),
                               'Sarah Glenn': (4.0, 37, 1),
                               'Ayaka Kato-Stafford': (4.0, 19, 4),
                               'Sianna Ginger': (2.0, 15, 0),
                               'Grace Harris': (1.4, 7, 2)},
 'Brisbane Heat Women': {'Tayla Vlaeminck': (3.0, 25, 0),
                         'Sophie Molineux': (4.0, 28, 1),
                         'Georgia Wareham': (4.0, 18, 1),
                         'Hayley Matthews': (4.0, 28, 1),
                         'Milly Illingworth': (1.0, 12, 0),
                         'Chloe Tryon': (4.0, 17, 2)}}

EXPECTED_EXTRAS = {'Melbourne Renegades Women': {'byes': 0, 'legbyes': 2, 'noballs': 0, 'wides': 3},
 'Brisbane Heat Women': {'byes': 1, 'legbyes': 4, 'noballs': 0, 'wides': 4}}

EXPECTED_TOTALS = {'Melbourne Renegades Women': (133, 10), 'Brisbane Heat Women': (133, 7)}

# (batting_team, player_out) -> fielder(s) expected from the scorecard
EXPECTED_FIELDERS = {('Melbourne Renegades Women', 'Sophie Molineux'): ['Lily Bassingthwaighte'],
 ('Melbourne Renegades Women', 'Georgia Wareham'): ['Georgia Redmayne'],
 ('Melbourne Renegades Women', 'Chloe Tryon'): ['Georgia Redmayne'],
 ('Melbourne Renegades Women', 'Deandra Dottin'): ['Lily Bassingthwaighte'],
 ('Melbourne Renegades Women', 'Tayla Vlaeminck'): ['Sianna Ginger', 'Georgia Redmayne'],
 ('Brisbane Heat Women', 'Charli Knott'): ['Deandra Dottin'],
 ('Brisbane Heat Women', 'Grace Harris'): ['Georgia Wareham'],
 ('Brisbane Heat Women', "Annie O'Neil"): ['Tess Flintoff', 'Chloe Tryon'],
 ('Brisbane Heat Women', 'Lucy Hamilton'): ['Sophie Molineux'],
 ('Brisbane Heat Women', 'Sianna Ginger'): ['Milly Illingworth', 'Nicole Faltum']}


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
