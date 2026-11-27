"""
fix_non_striker.py - repair `non_striker` in an existing Cricsheet-format match JSON.

Older builds (before the build_innings fix) only learned who the non-striker was once that
player faced a ball, so the opening balls of an innings, and a new batter's balls at the
non-striker's end before they first faced, recorded the striker as their own non-striker.

This rebuilds non_striker from the deliveries alone (batter sequence + wickets), using the
same rule as build_match_json_template.build_innings: when only one batter at the crease is
known, look ahead for the next new name (as striker or as a dismissed player), falling back
to the next unused name in the XI. No other field is touched.

Usage: python3 fix_non_striker.py IN.json OUT.json
"""

import json, sys


def fix_innings(inn, xi):
    deliveries = [x for o in inn['overs'] for x in o['deliveries']]
    pair, dismissed, batted = [], set(), []

    def find_partner(i, current):
        for f in deliveries[i:]:
            cands = [f['batter']] + [w['player_out'] for w in f.get('wickets', [])]
            for c in cands:
                if c != current and c not in dismissed and c not in pair:
                    return c
        return next((p for p in xi if p not in batted and p != current), None)

    for i, d in enumerate(deliveries):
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
            if p not in batted:
                batted.append(p)
        d['non_striker'] = next((p for p in pair if p != batter), batter)
        for w in d.get('wickets', []):
            dismissed.add(w['player_out'])
            if w['player_out'] in pair:
                pair.remove(w['player_out'])


def fix_match(m):
    players = m['info'].get('players', {})
    for inn in m['innings']:
        fix_innings(inn, players.get(inn['team'], []))
    return m


if __name__ == '__main__':
    src, dst = sys.argv[1], sys.argv[2]
    m = fix_match(json.load(open(src)))
    with open(dst, 'w') as f:
        json.dump(m, f, indent=2)
    print('Saved', dst)
