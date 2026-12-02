# -*- coding: utf-8 -*-
"""
年報行情比較 · 公布前後各兩週 (Annual-Report Event Study, 5 phases)
====================================================================
回答：**年報公布前後，這 16 檔的漲跌與波動長什麼樣子？**
切成五段分開看，而不是只看當週：

    前兩週 (W-2) │ 前一週 (W-1) │ 年報週 (W0) │ 後一週 (W+1) │ 後兩週 (W+2)

每一段都是 5 個交易日。W0 的最後一天是「3/31（含）之前最近的交易日」。

為什麼錨點是「法定申報期限」而不是實際公布日
--------------------------------------------
FinMind 的 `TaiwanStockFinancialStatements` 只給**會計期間結束日**
（26Q3 = 2026-09-30），沒有「這份財報哪一天公布」這個欄位；
公開資訊觀測站有，但要爬 POST 表單，對一個每日排程的靜態站太脆弱。

所以用台股的**法定申報期限**當錨點：年報須於次年 **3/31** 前公告申報。

> ⚠️ 兩個必須講清楚的事：
>   1. 這個口徑只精確到「哪一週」，不是「哪一天」。
>   2. **W-2 與 W-1 不是乾淨的對照組** —— 公司是「在期限前」陸續公布的，
>      很多家實際上就落在這兩週裡。所以前兩段本身也含事件，
>      它們和 W0 的差別比較像是「早公布 vs 壓線公布」，不是「事件前 vs 事件」。
>      真正比較接近事件後的是 W+1 與 W+2。

定義
----
* **各段報酬**：該段最後一個收盤 ÷ 該段第一天的前一個收盤 − 1。
* **基準期**：該檔全期扣掉「全部五段」之後的其餘交易日。
* **波動倍數**：該段日報酬標準差 ÷ 基準期日報酬標準差（1.0 = 和平常一樣）。
* **相對同業**：該檔該段報酬 − 同一段 16 檔等權平均報酬。

資料來源
--------
`data/history_long.json`（16 檔 2023-01 起的還原日線，由 fetch_long_history.py 產生，
已 gitignore、不會部署）。結果寫成 `data/earnings_week.json` 供前端讀取。

**手動執行，不在每日排程**（與 backtest_signals.py 同理）：

    python scripts/build_earnings_week.py
"""
import io
import json
import os
import statistics
import sys
from datetime import datetime

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(BASE, 'data')

SPAN = 5                 # 每一段 5 個交易日
DEADLINE_MONTH = 3       # 年報法定申報期限 3/31
DEADLINE_DAY = 31

# key, 標籤, 相對 W0 的段位移（-2 = 前兩週）
PHASES = [
    ('W-2', '前兩週', -2),
    ('W-1', '前一週', -1),
    ('W0', '年報週', 0),
    ('W+1', '後一週', 1),
    ('W+2', '後兩週', 2),
]


def load(name):
    with io.open(os.path.join(DATA, name), encoding='utf-8') as f:
        return json.load(f)


def ret(a, b):
    return None if not b else (a / b - 1.0) * 100.0


def agg(rows, key):
    """rows = [{...}]，取某個欄位的平均；空的回 None。"""
    vals = [r[key] for r in rows if r.get(key) is not None]
    return round(statistics.mean(vals), 2) if vals else None


def main():
    hist_path = os.path.join(DATA, 'history_long.json')
    if not os.path.exists(hist_path):
        print('[錯誤] 找不到 data/history_long.json（回測／本腳本專用的長期日線，已 gitignore）。')
        print('       請先執行：python scripts/fetch_long_history.py')
        return 2

    hist = load('history_long.json')
    sector = load('sector_stocks.json')
    meta = {s['id']: {'name': s.get('name'),
                      'sub': s.get('subGroupName') or s.get('categoryName'),
                      'isLeader': bool(s.get('isLeader'))} for s in sector}

    stocks = hist.get('stocks') or {}
    if not stocks:
        print('[錯誤] history_long.json 沒有 stocks。')
        return 2

    cal = list(stocks[sorted(stocks.keys())[0]]['date'])
    idx_of = {d: i for i, d in enumerate(cal)}
    years = sorted({int(d[:4]) for d in cal})

    # ---- 每年算出五段的日期 ----
    windows = []          # [{year, phases:{key:[dates]}, anchor}]
    for y in years:
        deadline = '%04d-%02d-%02d' % (y, DEADLINE_MONTH, DEADLINE_DAY)
        anchor = None
        for d in reversed(cal):
            if d <= deadline:
                anchor = d
                break
        if anchor is None:
            continue
        ai = idx_of[anchor]
        if cal[ai][:4] != str(y):
            continue
        ph = {}
        ok = True
        for key, _label, off in PHASES:
            end = ai + off * SPAN            # 該段最後一天的索引
            start = end - SPAN + 1
            if start - 1 < 0 or end >= len(cal):
                ok = False                   # 連前一個收盤都要有，不然算不出報酬
                break
            ph[key] = cal[start:end + 1]
        if not ok:
            continue
        windows.append({'year': y, 'anchor': anchor, 'phases': ph})

    if not windows:
        print('[錯誤] 算不出任何完整的五段視窗，請檢查日線範圍。')
        return 2

    event_dates = set()
    for w in windows:
        for ds in w['phases'].values():
            event_dates.update(ds)

    print('年報前後五段（W0 最後一天 = 每年 3/31 之前最近的交易日，每段 %d 個交易日）：' % SPAN)
    for w in windows:
        p = w['phases']
        print('  %d 年：W-2 %s~%s │ W0 %s~%s │ W+2 %s~%s'
              % (w['year'], p['W-2'][0], p['W-2'][-1],
                 p['W0'][0], p['W0'][-1], p['W+2'][0], p['W+2'][-1]))
    print()

    # ---- 日報酬與收盤 ----
    rets, closes = {}, {}
    for sid, rec in stocks.items():
        c, r, prev = {}, {}, None
        for d, px in zip(rec['date'], rec['close']):
            if px is None:
                continue
            c[d] = px
            if prev is not None:
                v = ret(px, prev)
                if v is not None:
                    r[d] = v
            prev = px
        closes[sid], rets[sid] = c, r

    # 同業等權基準（每日）
    peer = {}
    for d in cal:
        vals = [rets[s][d] for s in rets if d in rets[s]]
        if vals:
            peer[d] = sum(vals) / len(vals)

    # ---- 逐檔 × 逐年 × 逐段 ----
    per_stock = []
    for sid in sorted(stocks.keys()):
        m = meta.get(sid, {})
        r, c = rets[sid], closes[sid]

        base_vals = [v for d, v in r.items() if d not in event_dates]
        base_sd = statistics.pstdev(base_vals) if len(base_vals) > 2 else None

        obs = []          # 每一筆 = 某年某段
        for w in windows:
            for key, label, _off in PHASES:
                ds = [d for d in w['phases'][key] if d in c]
                if len(ds) < SPAN:
                    continue
                i0 = idx_of[w['phases'][key][0]]
                prev_d = cal[i0 - 1]
                if prev_d not in c:
                    continue
                dayvals = [r[d] for d in ds if d in r]
                if len(dayvals) < 2:
                    continue
                pr = ret(c[ds[-1]], c[prev_d])
                obs.append({
                    'year': w['year'], 'phase': key, 'label': label,
                    'start': ds[0], 'end': ds[-1],
                    'ret': round(pr, 2),
                    'rel': round(pr - sum(peer.get(d, 0.0) for d in ds), 2),
                    'sd': round(statistics.pstdev(dayvals), 3),
                })
        if not obs:
            continue

        phases = {}
        for key, label, _off in PHASES:
            rows = [o for o in obs if o['phase'] == key]
            if not rows:
                continue
            amp = None
            if base_sd and base_sd > 0:
                amp = round(statistics.mean(o['sd'] for o in rows) / base_sd, 2)
            phases[key] = {
                'n': len(rows),
                'avgRet': agg(rows, 'ret'),
                'medRet': round(statistics.median(o['ret'] for o in rows), 2),
                'avgRel': agg(rows, 'rel'),
                'upRate': round(100.0 * sum(1 for o in rows if o['ret'] > 0) / len(rows), 1),
                'ampl': amp,
            }

        per_stock.append({
            'id': sid, 'name': m.get('name') or sid,
            'sub': m.get('sub') or '其他', 'isLeader': m.get('isLeader', False),
            'baseSd': round(base_sd, 3) if base_sd else None,
            'phases': phases,
            'obs': obs,
        })

    # ---- 全體 × 逐段 ----
    by_phase = []
    for key, label, off in PHASES:
        rows = [o for s in per_stock for o in s['obs'] if o['phase'] == key]
        amps = [s['phases'][key]['ampl'] for s in per_stock
                if key in s['phases'] and s['phases'][key]['ampl'] is not None]
        if not rows:
            continue
        # 穩健性：逐一拿掉某一年再算一次平均。
        # 四個觀測年裡只要有一年是大事件（例如 2025 年 4 月的關稅急殺），
        # 平均值就會被它一手決定 —— 把範圍攤出來，讀的人才看得出哪一段的結論站得住。
        loo = []
        for drop in sorted({o['year'] for o in rows}):
            rest = [o for o in rows if o['year'] != drop]
            if rest:
                loo.append({'drop': drop,
                            'avgRet': round(statistics.mean(o['ret'] for o in rest), 2)})
        loo_vals = [x['avgRet'] for x in loo]
        full_avg = statistics.mean(o['ret'] for o in rows)
        sign_stable = all((v > 0) == (full_avg > 0) for v in loo_vals) if loo_vals else True

        by_phase.append({
            'key': key, 'label': label, 'offset': off, 'n': len(rows),
            'loo': loo,
            'looMin': min(loo_vals) if loo_vals else None,
            'looMax': max(loo_vals) if loo_vals else None,
            'signStable': sign_stable,
            'avgRet': round(statistics.mean(o['ret'] for o in rows), 2),
            'medRet': round(statistics.median(o['ret'] for o in rows), 2),
            'avgRel': round(statistics.mean(o['rel'] for o in rows), 2),
            'upRate': round(100.0 * sum(1 for o in rows if o['ret'] > 0) / len(rows), 1),
            'ampl': round(statistics.median(amps), 2) if amps else None,
            'overHalf': sum(1 for a in amps if a > 1.0),
            'avgSd': round(statistics.mean(o['sd'] for o in rows), 2),
        })

    # ---- 年 × 段（平均報酬矩陣）----
    by_year = []
    for w in windows:
        cells = {}
        for key, _label, _off in PHASES:
            rows = [o for s in per_stock for o in s['obs']
                    if o['phase'] == key and o['year'] == w['year']]
            if rows:
                cells[key] = {
                    'avgRet': round(statistics.mean(o['ret'] for o in rows), 2),
                    'up': sum(1 for o in rows if o['ret'] > 0),
                    'n': len(rows),
                }
        by_year.append({'year': w['year'],
                        'w0': [w['phases']['W0'][0], w['phases']['W0'][-1]],
                        'cells': cells})

    # ---- 子族群 × 段 ----
    groups = {}
    for s in per_stock:
        groups.setdefault(s['sub'], []).append(s)
    by_group = []
    for sub, members in groups.items():
        cells = {}
        for key, _label, _off in PHASES:
            rets_ = [m['phases'][key]['avgRet'] for m in members if key in m['phases']]
            rels_ = [m['phases'][key]['avgRel'] for m in members if key in m['phases']]
            amps_ = [m['phases'][key]['ampl'] for m in members
                     if key in m['phases'] and m['phases'][key]['ampl'] is not None]
            if rets_:
                cells[key] = {
                    'avgRet': round(statistics.mean(rets_), 2),
                    'avgRel': round(statistics.mean(rels_), 2),
                    'ampl': round(statistics.median(amps_), 2) if amps_ else None,
                }
        by_group.append({'sub': sub, 'n': len(members), 'cells': cells})
    by_group.sort(key=lambda g: -(g['cells'].get('W0', {}).get('avgRet') or 0))

    all_base = [s['baseSd'] for s in per_stock if s['baseSd']]
    out = {
        'updated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'updated_at_tz': '+08:00',
        'source': 'data/history_long.json（還原日線）+ 台股年報法定申報期限 3/31',
        'span': SPAN,
        'phases': [{'key': k, 'label': l, 'offset': o} for k, l, o in PHASES],
        'method': {
            'anchor': '每年 3/31（年報法定申報期限）之前最近一個交易日，為 W0 的最後一天',
            'window': '以 W0 為中心，前後各切兩段，每段 %d 個交易日' % SPAN,
            'baseline': '該檔全期扣掉全部五段之後的其餘交易日',
            'ampl': '該段日報酬標準差 ÷ 基準期日報酬標準差（1.0 = 和平常一樣）',
            'rel': '該檔該段報酬 − 同一段 16 檔等權平均報酬',
            'caveat': '錨點是法定申報期限、不是實際公布日，只精確到「哪一週」。',
            'caveat2': 'W-2 與 W-1 不是乾淨的對照組：公司是在期限前陸續公布的，'
                       '很多家實際上就落在這兩段裡，所以它們本身也含事件。'
                       '比較接近「事件後」的是 W+1 與 W+2。',
        },
        'dataRange': {'start': cal[0], 'end': cal[-1], 'tradingDays': len(cal)},
        'years': [w['year'] for w in windows],
        'avgBaseSd': round(statistics.mean(all_base), 2) if all_base else None,
        'byPhase': by_phase,
        'byYear': by_year,
        'byGroup': by_group,
        'stocks': per_stock,
    }

    path = os.path.join(DATA, 'earnings_week.json')
    with io.open(path, 'w', encoding='utf-8', newline='') as f:
        json.dump(out, f, ensure_ascii=False, separators=(',', ':'))

    print('已寫入 %s（%.1f KB）' % (path, os.path.getsize(path) / 1024))
    print('樣本：%d 檔 × %d 年 × %d 段，資料 %s ~ %s（基準期平均單日波動 %.2f%%）'
          % (len(per_stock), len(windows), len(PHASES), cal[0], cal[-1], out['avgBaseSd']))
    print()
    print('%-8s %9s %9s %8s %9s %-22s' %
          ('段別', '平均報酬', '中位數', '上漲率', '波動倍數', '拿掉任一年後的平均範圍'))
    for p in by_phase:
        rng = ('%+.2f%% ~ %+.2f%%' % (p['looMin'], p['looMax'])) if p['looMin'] is not None else '—'
        flag = '' if p['signStable'] else '  ← 方向會翻轉'
        print('%-8s %8.2f%% %8.2f%% %7.1f%% %8s  %s%s'
              % (p['label'], p['avgRet'], p['medRet'], p['upRate'], p['ampl'], rng, flag))
    print()
    print('逐年 × 段（平均報酬）')
    hdr = '%-8s' % '年份'
    for k, l, _ in PHASES:
        hdr += '%10s' % l
    print(hdr)
    for y in by_year:
        line = '%-8d' % y['year']
        for k, _l, _o in PHASES:
            cell = y['cells'].get(k)
            line += '%9s ' % (('%+.2f%%' % cell['avgRet']) if cell else '—')
        print(line)
    print()
    print('子族群 × 段（平均報酬）')
    hdr = '%-24s' % '子族群'
    for k, l, _ in PHASES:
        hdr += '%10s' % l
    print(hdr)
    for g in by_group:
        line = '%-24s' % g['sub']
        for k, _l, _o in PHASES:
            cell = g['cells'].get(k)
            line += '%9s ' % (('%+.2f%%' % cell['avgRet']) if cell else '—')
        print(line)
    return 0


if __name__ == '__main__':
    sys.exit(main())
