# -*- coding: utf-8 -*-
"""
年報週行情比較 (Annual-Report Week Event Study)
================================================
回答一個問題：**每年年報公布的那一週，這 16 檔會不會有明顯的漲跌？**

為什麼錨點是「法定申報期限」而不是實際公布日
--------------------------------------------
FinMind 的 `TaiwanStockFinancialStatements` 只給**會計期間結束日**
（26Q3 = 2026-09-30），沒有「這份財報哪一天公布」這個欄位；
公開資訊觀測站有，但要爬 POST 表單，對一個每日排程的靜態站太脆弱。

所以本腳本用台股的**法定申報期限**當錨點：
年報（含第四季）依證交法規定須於次年 **3/31** 前公告申報。
絕大多數公司會壓在期限前幾天公布，因此「3/31 之前的那一週」會涵蓋到多數年報。

> ⚠️ 這個口徑只精確到「哪一週」，不是「哪一天」。
>    頁面上必須把這件事寫清楚，不能讓人以為這是公布當日的反應。

定義
----
* **年報週**：3/31（含）之前最近一個交易日往前推，共 5 個交易日。
* **基準期**：該檔全期扣掉所有年報週之後的其餘交易日。
* **波動放大倍數**：年報週日報酬標準差 ÷ 基準期日報酬標準差。
  1.0 = 沒差；> 1 = 年報週真的比較會動。用它當主角，是因為
  漲跌會互相抵消，平均報酬很容易看起來「沒事發生」。
* **相對同業**：該檔年報週報酬 − 同一週 16 檔等權平均報酬。
  用自家 16 檔當基準，不需要外部指數，口徑自足。

資料來源
--------
`data/history_long.json`（16 檔 2023-01 起的還原日線，由 fetch_long_history.py 產生，
已 gitignore、不會部署）。本腳本把算完的結果寫成 `data/earnings_week.json` 供前端讀取。

**手動執行，不在每日排程**（與 backtest_signals.py 同理）：
年報週一年只有一次，而且上游的 history_long.json 也是手動更新的。

    python scripts/build_earnings_week.py
"""
import io
import json
import os
import statistics
import sys
from datetime import date, datetime

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(BASE, 'data')

WINDOW_DAYS = 5          # 年報週 = 5 個交易日
DEADLINE_MONTH = 3       # 年報法定申報期限 3/31
DEADLINE_DAY = 31


def load(name):
    with io.open(os.path.join(DATA, name), encoding='utf-8') as f:
        return json.load(f)


def pct(a, b):
    """b -> a 的報酬率（%）。"""
    if not b:
        return None
    return (a / b - 1.0) * 100.0


def main():
    hist_path = os.path.join(DATA, 'history_long.json')
    if not os.path.exists(hist_path):
        print('[錯誤] 找不到 data/history_long.json。')
        print('       它是回測／本腳本專用的長期日線，已 gitignore，')
        print('       請先執行：python scripts/fetch_long_history.py')
        return 2

    hist = load('history_long.json')
    sector = load('sector_stocks.json')
    meta = {}
    for s in sector:
        meta[s['id']] = {
            'name': s.get('name'),
            'sub': s.get('subGroupName') or s.get('categoryName'),
            'isLeader': bool(s.get('isLeader')),
        }

    stocks = hist.get('stocks') or {}
    if not stocks:
        print('[錯誤] history_long.json 沒有 stocks。')
        return 2

    # ---- 先用任一檔的日期軸決定有哪些年報週（交易日曆共用）----
    any_id = sorted(stocks.keys())[0]
    cal = list(stocks[any_id]['date'])
    cal_set = set(cal)
    idx_of = {d: i for i, d in enumerate(cal)}

    years = sorted({int(d[:4]) for d in cal})
    windows = []     # [{year, start, end, dates:[...]}]
    for y in years:
        deadline = '%04d-%02d-%02d' % (y, DEADLINE_MONTH, DEADLINE_DAY)
        # 3/31（含）之前最近的交易日
        anchor = None
        for d in reversed(cal):
            if d <= deadline:
                anchor = d
                break
        if anchor is None:
            continue
        i = idx_of[anchor]
        if i + 1 < WINDOW_DAYS:
            continue                      # 資料起點不足一週，跳過
        win = cal[i - WINDOW_DAYS + 1:i + 1]
        # 視窗必須真的落在當年（避免資料起點那年取到前一年的尾巴）
        if win[0][:4] != str(y):
            continue
        windows.append({'year': y, 'start': win[0], 'end': win[-1], 'dates': win})

    if not windows:
        print('[錯誤] 算不出任何年報週，請檢查日線範圍。')
        return 2

    win_dates = set()
    for w in windows:
        win_dates.update(w['dates'])

    print('年報週（錨點 = 每年 3/31 之前最近交易日，往前共 %d 個交易日）：' % WINDOW_DAYS)
    for w in windows:
        print('  %d 年：%s ~ %s' % (w['year'], w['start'], w['end']))
    print()

    # ---- 每檔的日報酬 ----
    rets = {}        # id -> {date: 日報酬%}
    closes = {}      # id -> {date: 收盤}
    for sid, rec in stocks.items():
        ds, cs = rec['date'], rec['close']
        c = {}
        r = {}
        prev = None
        for d, px in zip(ds, cs):
            if px is None:
                continue
            c[d] = px
            if prev is not None:
                v = pct(px, prev)
                if v is not None:
                    r[d] = v
            prev = px
        closes[sid] = c
        rets[sid] = r

    # ---- 同業等權基準：每一天 16 檔日報酬的平均 ----
    peer = {}
    for d in cal:
        vals = [rets[s][d] for s in rets if d in rets[s]]
        if vals:
            peer[d] = sum(vals) / len(vals)

    # ---- 逐檔逐年 ----
    per_stock = []
    for sid in sorted(stocks.keys()):
        m = meta.get(sid) or {}
        r = rets[sid]
        c = closes[sid]

        base_vals = [v for d, v in r.items() if d not in win_dates]
        base_sd = statistics.pstdev(base_vals) if len(base_vals) > 2 else None

        events = []
        for w in windows:
            ds = [d for d in w['dates'] if d in c]
            if len(ds) < WINDOW_DAYS:
                continue                     # 該檔那一週資料不全就不算
            i0 = idx_of[w['dates'][0]]
            prev_d = cal[i0 - 1] if i0 >= 1 else None
            if not prev_d or prev_d not in c:
                continue
            wr = pct(c[ds[-1]], c[prev_d])          # 整週報酬（從前一個收盤起算）
            dayvals = [r[d] for d in ds if d in r]
            if len(dayvals) < 2:
                continue
            w_sd = statistics.pstdev(dayvals)
            peer_w = sum(peer.get(d, 0.0) for d in ds)
            events.append({
                'year': w['year'],
                'start': w['start'],
                'end': w['end'],
                'ret': round(wr, 2),
                'rel': round(wr - peer_w, 2),       # 相對 16 檔等權
                'sd': round(w_sd, 3),
                'maxAbsDay': round(max(abs(v) for v in dayvals), 2),
            })

        if not events:
            continue
        amp = None
        if base_sd and base_sd > 0:
            amp = round(statistics.mean(e['sd'] for e in events) / base_sd, 2)

        per_stock.append({
            'id': sid,
            'name': m.get('name') or sid,
            'sub': m.get('sub') or '其他',
            'isLeader': m.get('isLeader', False),
            'n': len(events),
            'avgRet': round(statistics.mean(e['ret'] for e in events), 2),
            'medRet': round(statistics.median(e['ret'] for e in events), 2),
            'avgRel': round(statistics.mean(e['rel'] for e in events), 2),
            'upRate': round(100.0 * sum(1 for e in events if e['ret'] > 0) / len(events), 1),
            'baseSd': round(base_sd, 3) if base_sd else None,
            'ampl': amp,
            'avgMaxAbsDay': round(statistics.mean(e['maxAbsDay'] for e in events), 2),
            'events': events,
        })

    # ---- 依子族群彙總 ----
    groups = {}
    for s in per_stock:
        groups.setdefault(s['sub'], []).append(s)
    per_group = []
    for sub, members in groups.items():
        amps = [m['ampl'] for m in members if m['ampl'] is not None]
        per_group.append({
            'sub': sub,
            'n': len(members),
            'ampl': round(statistics.median(amps), 2) if amps else None,
            'avgRet': round(statistics.mean(m['avgRet'] for m in members), 2),
            'avgRel': round(statistics.mean(m['avgRel'] for m in members), 2),
            'upRate': round(statistics.mean(m['upRate'] for m in members), 1),
            'avgMaxAbsDay': round(statistics.mean(m['avgMaxAbsDay'] for m in members), 2),
            'members': [m['id'] for m in members],
        })
    per_group.sort(key=lambda g: (g['ampl'] is None, -(g['ampl'] or 0)))

    # ---- 逐年彙總：四年裡哪幾年漲、哪幾年跌，是這份資料最該先看的一張表 ----
    per_year = []
    for w in windows:
        rs, sds, rels = [], [], []
        for s in per_stock:
            for e in s['events']:
                if e['year'] == w['year']:
                    rs.append(e['ret']); sds.append(e['sd']); rels.append(e['rel'])
        if not rs:
            continue
        per_year.append({
            'year': w['year'],
            'start': w['start'],
            'end': w['end'],
            'n': len(rs),
            'avgRet': round(statistics.mean(rs), 2),
            'medRet': round(statistics.median(rs), 2),
            'up': sum(1 for r in rs if r > 0),
            'avgSd': round(statistics.mean(sds), 2),
            'avgRel': round(statistics.mean(rels), 2),
            'best': round(max(rs), 2),
            'worst': round(min(rs), 2),
        })

    all_amps = [s['ampl'] for s in per_stock if s['ampl'] is not None]
    overall = {
        'stocks': len(per_stock),
        'events': sum(s['n'] for s in per_stock),
        'medAmpl': round(statistics.median(all_amps), 2) if all_amps else None,
        'overHalf': sum(1 for a in all_amps if a > 1.0),
        'avgRet': round(statistics.mean(s['avgRet'] for s in per_stock), 2),
        'avgRel': round(statistics.mean(s['avgRel'] for s in per_stock), 2),
        'upRate': round(statistics.mean(s['upRate'] for s in per_stock), 1),
        'avgBaseSd': round(statistics.mean(s['baseSd'] for s in per_stock if s['baseSd']), 2),
    }

    out = {
        'updated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'updated_at_tz': '+08:00',
        'source': 'data/history_long.json（還原日線）+ 台股年報法定申報期限 3/31',
        'method': {
            'anchor': '每年 3/31（年報法定申報期限）之前最近一個交易日',
            'window': '往前共 %d 個交易日，即「年報截止那一週」' % WINDOW_DAYS,
            'baseline': '該檔全期扣掉所有年報週之後的其餘交易日',
            'ampl': '年報週日報酬標準差 ÷ 基準期日報酬標準差（1.0 = 沒有差別）',
            'rel': '該檔該週報酬 − 同一週 16 檔等權平均報酬',
            'caveat': '錨點是法定申報期限、不是實際公布日，只精確到「哪一週」。'
                      '多數公司會壓在期限前幾天公布，故視窗涵蓋得到，但無法指認某一天。',
        },
        'dataRange': {'start': cal[0], 'end': cal[-1], 'tradingDays': len(cal)},
        'windows': [{'year': w['year'], 'start': w['start'], 'end': w['end']} for w in windows],
        'overall': overall,
        'years': per_year,
        'groups': per_group,
        'stocks': sorted(per_stock, key=lambda s: (s['ampl'] is None, -(s['ampl'] or 0))),
    }

    path = os.path.join(DATA, 'earnings_week.json')
    with io.open(path, 'w', encoding='utf-8', newline='') as f:
        json.dump(out, f, ensure_ascii=False, separators=(',', ':'))

    size = os.path.getsize(path) / 1024
    print('已寫入 %s（%.1f KB）' % (path, size))
    print('樣本：%d 檔 × %d 次年報週 = %d 個事件，資料 %s ~ %s'
          % (overall['stocks'], len(windows), overall['events'], cal[0], cal[-1]))
    print()
    print('整體：波動放大倍數中位數 %.2f，%d/%d 檔大於 1.0'
          % (overall['medAmpl'], overall['overHalf'], len(all_amps)))
    print('      年報週平均報酬 %+.2f%%，相對同業 %+.2f%%，上漲比率 %.1f%%'
          % (overall['avgRet'], overall['avgRel'], overall['upRate']))
    print()
    print('%-22s %4s %7s %9s %9s %8s' % ('子族群', '檔數', '放大倍數', '平均報酬', '相對同業', '上漲率'))
    for g in per_group:
        print('%-22s %4d %7s %8.2f%% %8.2f%% %7.1f%%'
              % (g['sub'], g['n'], g['ampl'], g['avgRet'], g['avgRel'], g['upRate']))
    print()
    print('%-14s %7s %9s %9s %8s' % ('個股', '放大倍數', '平均報酬', '相對同業', '上漲率'))
    for s in out['stocks']:
        print('%-14s %7s %8.2f%% %8.2f%% %7.1f%%'
              % ('%s %s' % (s['id'], s['name']), s['ampl'], s['avgRet'], s['avgRel'], s['upRate']))
    return 0


if __name__ == '__main__':
    sys.exit(main())
