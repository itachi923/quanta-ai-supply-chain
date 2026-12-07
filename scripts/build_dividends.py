# -*- coding: utf-8 -*-
"""
股利與填權息統計  →  data/dividends.json
==========================================
新聞與市場情報頁「💰 股利與填權息」區塊用。16 檔各自算：

  * 平均每年發多少：近 5 個完整年度（依除權息日所在年份）每年現金股利、股票股利的平均
  * 填權息機率：歷次除權息之後，收盤價有沒有回到「除權息前一交易日收盤價」
  * 幾天內填權息：從除權息當天起算的第幾個交易日填回（除權息當天收盤就回到 = 第 1 天）

資料來源（全部 FinMind，免金鑰）：
  * TaiwanStockDividend        —— 每次配發的現金股利、股票股利金額與除權息日（也含已公告、尚未除權息的）
  * TaiwanStockDividendResult  —— 實際除權息的事件：除權息前收盤價（before_price）、參考價。
                                  這張表也含「現金增資除權」；股利清單對不到的事件一律略過，不算股利
  * TaiwanStockPrice           —— **未還原**日線，判斷哪一天收盤價回到 before_price

定義（頁面上也寫了，改這裡要一起改 news.html）：
  * 填權息 = 除權息日（含）之後，某一天「收盤價 ≥ 除權息前一交易日收盤價」。只看收盤價，不看盤中最高。
  * 填權息天數 = 從除權息日算起的交易日序號，除權息日當天 = 1。
  * 填權息率 = 已填回的次數 ÷ 全部除權息次數（還沒填回的也算在分母，所以剛除權息的會拉低它）
  * 30 日內填權息率 = 30 個交易日內填回的次數 ÷ 「已經過滿 30 個交易日、或 30 日內已填回」的次數
    —— 剛除權息不滿 30 天又還沒填的，不算進分母，這個比率比較公平。

省流量：
  * 已填回的事件結果不會再變，下次直接沿用，不再抓日線。
  * 股利清單 7 天內抓過就沿用（股利一年只公告幾次）；只有「還沒填回」的個股每天抓一次日線。
  * 任何一檔抓失敗，就保留上一版那一檔的結果，不會把整份檔案寫壞。

手動執行：python scripts/build_dividends.py   （加 --full 全部重抓）
"""
from __future__ import annotations

import datetime as dt
import json
import os
import statistics
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'data')
OUT = os.path.join(DATA, 'dividends.json')
API = 'https://api.finmindtrade.com/api/v4/data'
START = '2016-01-01'          # 約十年，足夠算機率，又不會讓日線太大
WITHIN = 30                   # 「N 個交易日內填權息」的 N
AVG_YEARS = 5                 # 平均股利看近幾個完整年度
LIST_TTL_DAYS = 7             # 股利清單幾天內不重抓

TZ = dt.timezone(dt.timedelta(hours=8))


def finmind(dataset, sid, start, retries=3):
    url = '%s?dataset=%s&data_id=%s&start_date=%s' % (API, dataset, sid, start)
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'quanta-site/1.0'})
            with urllib.request.urlopen(req, timeout=60) as resp:
                payload = json.loads(resp.read().decode('utf-8'))
            if payload.get('status') == 200:
                return payload.get('data') or []
            print('    [warn] %s %s 狀態 %s：%s' % (dataset, sid, payload.get('status'), payload.get('msg')))
        except Exception as exc:  # noqa: BLE001
            print('    [warn] %s %s 第 %d 次失敗：%s' % (dataset, sid, attempt + 1, exc))
        time.sleep(3 + attempt * 5)
    return None


def load_json(path, default=None):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def amounts_by_date(rows):
    """TaiwanStockDividend → {除權息日: {cash, stock}}；同一天多筆（盈餘＋公積）合併。"""
    out = {}
    for r in rows or []:
        cash = (r.get('CashEarningsDistribution') or 0) + (r.get('CashStatutorySurplus') or 0)
        stock = (r.get('StockEarningsDistribution') or 0) + (r.get('StockStatutorySurplus') or 0)
        if not cash and not stock:
            continue
        cd = (r.get('CashExDividendTradingDate') or '').strip()
        sd = (r.get('StockExDividendTradingDate') or '').strip()
        # 現金與股票分開除權息（日期不同）時各記在自己那天，否則股票股利會被算兩次
        parts = [(cd or sd, cash, stock)] if (not cd or not sd or cd == sd) else [(cd, cash, 0.0), (sd, 0.0, stock)]
        for d, c, st in parts:
            if not d or (not c and not st):
                continue
            a = out.setdefault(d, {'cash': 0.0, 'stock': 0.0, 'payDate': ''})
            a['cash'] += c
            a['stock'] += st
            if c and r.get('CashDividendPaymentDate'):
                a['payDate'] = r['CashDividendPaymentDate']
    return out


def evaluate(ev, prices):
    """prices：依日期排序的 [(date, close)]，從除權息日（含）之後。填入 filled / fillDate / fillDays / elapsed。"""
    after = [(d, c) for d, c in prices if d >= ev['date'] and c]
    ev['elapsed'] = len(after)
    ev['filled'] = False
    ev['fillDate'] = None
    ev['fillDays'] = None
    for i, (d, c) in enumerate(after, start=1):
        if c >= ev['before']:
            ev['filled'] = True
            ev['fillDate'] = d
            ev['fillDays'] = i
            break
    ev['lastClose'] = after[-1][1] if after else None
    return ev


def summarize(events, years, this_year):
    filled = [e for e in events if e['filled']]
    days = [e['fillDays'] for e in filled]
    base30 = [e for e in events if (e['filled'] and e['fillDays'] <= WITHIN) or e['elapsed'] >= WITHIN]
    in30 = [e for e in base30 if e['filled'] and e['fillDays'] <= WITHIN]
    avg_years = [y for y in sorted(years) if y < this_year][-AVG_YEARS:]
    cash = [years[y]['cash'] for y in avg_years]
    stock = [years[y]['stock'] for y in avg_years]
    yields = [e['cash'] / e['before'] for e in events if e['cash'] and e['before'] and e['date'][:4] in map(str, avg_years)]
    return {
        'events': len(events),
        'filled': len(filled),
        'pending': len(events) - len(filled),
        'fillRate': round(len(filled) / len(events), 4) if events else None,
        'within': WITHIN,
        'withinBase': len(base30),
        'withinFilled': len(in30),
        'withinRate': round(len(in30) / len(base30), 4) if base30 else None,
        'avgDays': round(statistics.mean(days), 1) if days else None,
        'medianDays': statistics.median(days) if days else None,
        'avgYears': avg_years,
        'avgCash': round(statistics.mean(cash), 3) if cash else None,
        'avgStock': round(statistics.mean(stock), 3) if stock else None,
        # 單次現金殖利率（現金股利 ÷ 除權息前收盤價），近 5 年每年加總的平均
        'avgYield': round(sum(yields) / len(avg_years), 4) if yields and avg_years else None,
    }


def build_stock(stock, prev, today, full):
    sid = stock['id']
    prev_events = {e['date']: e for e in (prev or {}).get('history', [])}
    fetched = (prev or {}).get('listFetchedAt')
    stale = full or not fetched or (today - dt.date.fromisoformat(fetched)).days >= LIST_TTL_DAYS

    if stale or not prev:
        div_rows = finmind('TaiwanStockDividend', sid, START)
        res_rows = finmind('TaiwanStockDividendResult', sid, START)
        if div_rows is None or res_rows is None:
            print('    [warn] %s 股利清單抓不到，沿用上一版' % sid)
            return prev
        amounts = amounts_by_date(div_rows)
        fetched = today.isoformat()
        results = res_rows
    else:
        amounts = {e['date']: {'cash': e['cash'], 'stock': e['stock'], 'payDate': e.get('payDate', '')} for e in prev['history']}
        for u in prev.get('upcoming', []):
            amounts[u['date']] = {'cash': u['cash'], 'stock': u['stock'], 'payDate': u.get('payDate', '')}
        results = [{'date': e['date'], 'before_price': e['before'], 'reference_price': e.get('ref'),
                    'stock_and_cache_dividend': e['cash'] + e['stock'], 'stock_or_cache_dividend': e['type']}
                   for e in prev['history']]

    events = []
    for r in sorted(results, key=lambda x: x['date']):
        d = r['date']
        before = r.get('before_price') or 0
        if not before:
            continue
        a = amounts.get(d)
        if not a:
            # 股利清單裡沒有這一天的配息配股：實測都是「現金增資除權」（例如奇鋐 2023-02-17、
            # 樺漢 2019-02-21／2021-12-02、神達 2026-11-27），不是股利，不算進統計
            print('    略過 %s %s：沒有對應的股利公告（多半是現金增資除權）' % (sid, d))
            continue
        cash, stock_div = round(a['cash'], 4), round(a['stock'], 4)
        typ = '權息' if cash and stock_div else ('權' if stock_div else '息')
        ev = {'date': d, 'type': typ, 'cash': cash, 'stock': stock_div, 'before': before,
              'ref': r.get('reference_price'), 'payDate': (a or {}).get('payDate', '')}
        old = prev_events.get(d)
        if old and old.get('filled') and not full:
            for k in ('filled', 'fillDate', 'fillDays', 'elapsed', 'lastClose'):
                ev[k] = old.get(k)
        events.append(ev)

    need = [e for e in events if not e.get('filled')]
    if need:
        start = min(e['date'] for e in need)
        rows = finmind('TaiwanStockPrice', sid, start)
        if rows is None:
            print('    [warn] %s 日線抓不到，未填回的事件沿用上一版' % sid)
            for e in need:
                old = prev_events.get(e['date']) or {}
                for k in ('filled', 'fillDate', 'fillDays', 'elapsed', 'lastClose'):
                    e[k] = old.get(k, False if k == 'filled' else (0 if k == 'elapsed' else None))
        else:
            prices = sorted((r['date'], r.get('close')) for r in rows)
            for e in need:
                evaluate(e, prices)

    years = {}
    for e in events:
        y = int(e['date'][:4])
        acc = years.setdefault(y, {'cash': 0.0, 'stock': 0.0, 'n': 0})
        acc['cash'] = round(acc['cash'] + e['cash'], 4)
        acc['stock'] = round(acc['stock'] + e['stock'], 4)
        acc['n'] += 1

    done = {e['date'] for e in events}
    upcoming = sorted(({'date': d, 'cash': round(a['cash'], 4), 'stock': round(a['stock'], 4), 'payDate': a.get('payDate', '')}
                       for d, a in amounts.items() if d > today.isoformat() and d not in done), key=lambda u: u['date'])

    return {
        'id': sid, 'name': stock['name'], 'subGroup': stock.get('subGroup'),
        'listFetchedAt': fetched,
        'summary': summarize(events, years, today.year),
        'years': [{'year': y, **years[y]} for y in sorted(years)],
        'upcoming': upcoming,
        'history': events,
    }


def main():
    full = '--full' in sys.argv
    sector = load_json(os.path.join(DATA, 'sector_stocks.json'), {})
    stocks = sector.get('stocks') if isinstance(sector, dict) else sector
    if not stocks:
        print('[錯誤] sector_stocks.json 沒有 stocks')
        return 1
    prev_all = load_json(OUT, {}) or {}
    prev_map = {s['id']: s for s in prev_all.get('stocks', [])}
    today = dt.datetime.now(TZ).date()

    out = []
    for s in stocks:
        print('  %s %s' % (s['id'], s['name']))
        r = build_stock(s, prev_map.get(s['id']), today, full)
        if r:
            out.append(r)
        time.sleep(0.8)

    if len(out) < len(stocks) * 0.75:
        print('[錯誤] 只算出 %d／%d 檔，不覆寫 dividends.json' % (len(out), len(stocks)))
        return 2

    allev = [e for s in out for e in s['history']]
    fil = [e for e in allev if e.get('filled')]
    base = [e for e in allev if (e.get('filled') and e['fillDays'] <= WITHIN) or (e.get('elapsed') or 0) >= WITHIN]
    in30 = [e for e in base if e.get('filled') and e['fillDays'] <= WITHIN]
    payload = {
        'updated_at': dt.datetime.now(TZ).strftime('%Y-%m-%d %H:%M:%S'),
        'source': 'FinMind TaiwanStockDividend / TaiwanStockDividendResult / TaiwanStockPrice（未還原）',
        'startDate': START,
        'within': WITHIN,
        'avgYearsN': AVG_YEARS,
        'definition': '填權息＝除權息日（含）之後收盤價 ≥ 除權息前一交易日收盤價；天數為交易日，除權息當天＝第 1 天',
        'sector': {
            'events': len(allev), 'filled': len(fil),
            'fillRate': round(len(fil) / len(allev), 4) if allev else None,
            'withinRate': round(len(in30) / len(base), 4) if base else None,
            'withinBase': len(base), 'withinFilled': len(in30),
            'medianDays': statistics.median([e['fillDays'] for e in fil]) if fil else None,
        },
        'stocks': out,
    }
    # 內容沒變（假日、沒有新交易日）就不改檔，免得只因 updated_at 變了排程就多一筆提交
    strip = lambda d: {k: v for k, v in d.items() if k != 'updated_at'}
    if prev_all and strip(prev_all) == json.loads(json.dumps(strip(payload))):
        print('  內容與上一版相同，不改寫 dividends.json')
        return 0
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
    print('  完成：%d 檔、%d 次除權息、填回 %d 次' % (len(out), len(allev), len(fil)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
