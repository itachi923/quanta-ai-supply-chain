# -*- coding: utf-8 -*-
"""
歷年財報資料（取代人工填寫的獲利三率）
======================================
抓 16 檔個股的季度財務報表與股利，產出 data/financials_history.json，
並把算出來的真實數字**回寫到 data/sector_stocks.json 的 financials 欄位**。

為什麼需要這一支（2026-11-29 發現的問題）：
  原本 sector_stocks.json 的 financials（毛利率、營益率、ROE、EPS…）
  全部是人工填在 build_sector_data.py 的 STOCKS_CONFIG 裡的估計值，
  與實際財報有明顯落差。實測 2026Q3：
      廣達 站上 8.7%  / 實際 4.8%
      川湖 站上 68.2% / 實際 88.2%
      奇鋐 站上 24.2% / 實際 33.9%
  營收則是對的（廣達 Q3 實際 1.1155 兆，站上寫 1.11 兆），
  所以不是基準誤判，是那幾個比率本身沒有根據。

  個股專頁要畫「獲利三率趨勢圖」就一定得用真實財報，
  否則圖上的線會和旁邊卡片的數字互相矛盾 —— 那是最糟的情況。

⚠️ 執行順序（重要）：
  **必須排在 build_sector_data.py 之後。**
  build_sector_data.py 每次都會用 STOCKS_CONFIG 的硬寫值覆寫 financials，
  本腳本再把它改成真實值。順序顛倒的話，站上就會變回估計值。

資料來源與單季/累計的驗證：
  FinMind TaiwanStockFinancialStatements 的台股資料是**單季**值
  （已用廣達 2026Q3 營收 1.1155 兆 對照站上「單季 1.11 兆」驗證）。
  比率一律用同一季的分子分母相除，不跨季混用。
"""

import json
import os
import time
import urllib.request
from datetime import datetime, timedelta, timezone

TPE = timezone(timedelta(hours=8))
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(REPO, 'data')

API = 'https://api.finmindtrade.com/api/v4/data'
START = '2021-01-01'
DELAY = 1.2
RETRIES = 3


def fetch(dataset, sid, start=START):
    url = '{}?dataset={}&data_id={}&start_date={}'.format(API, dataset, sid, start)
    for a in range(RETRIES):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=60) as r:
                p = json.loads(r.read().decode('utf-8'))
            if p.get('status') != 200:
                raise RuntimeError('status {} {}'.format(p.get('status'), p.get('msg')))
            return p.get('data', [])
        except Exception as e:
            print('    [warn] {} {} 第 {} 次失敗：{}'.format(sid, dataset, a + 1, e))
            time.sleep(3 + a * 4)
    return []


def q_label(date_str):
    """2026-09-30 -> 26Q3"""
    y, m, _ = date_str.split('-')
    return '{}Q{}'.format(y[2:], (int(m) - 1) // 3 + 1)


def pct(n, d, dp=1):
    if not d or n is None:
        return None
    return round(n / d * 100, dp)


def human_revenue(v):
    """以台股慣用單位呈現：億 / 兆。"""
    if v is None:
        return None
    yi = v / 1e8
    if yi >= 10000:
        return '{:,.2f} 兆元'.format(yi / 10000)
    return '{:,.0f} 億元'.format(yi)


def main():
    path_sector = os.path.join(DATA, 'sector_stocks.json')
    with open(path_sector, 'r', encoding='utf-8') as f:
        sector = json.load(f)

    out = {}
    for s in sector:
        sid, name = s['id'], s['name']
        print('--- {} {} ---'.format(sid, name))
        rows = fetch('TaiwanStockFinancialStatements', sid)
        time.sleep(DELAY)
        if not rows:
            print('    [略過] 取不到財報')
            continue

        # 依季別彙整各科目
        byq = {}
        for r in rows:
            byq.setdefault(r['date'], {})[r['type']] = r['value']

        quarters = []
        for d in sorted(byq):
            v = byq[d]
            rev = v.get('Revenue')
            if not rev:
                continue
            quarters.append({
                'date': d,
                'label': q_label(d),
                'revenue': rev,
                'grossProfit': v.get('GrossProfit'),
                'operatingIncome': v.get('OperatingIncome'),
                'netIncome': v.get('IncomeAfterTaxes'),
                'eps': v.get('EPS'),
                # 注意：損益表裡的 EquityAttributableToOwnersOfParent 是
                # 「淨利歸屬於母公司業主」，不是股東權益。股東權益要另外抓
                # 資產負債表（見下方 TaiwanStockBalanceSheet），否則 ROE
                # 會算成 TTM 淨利 ÷ 單季淨利，跑出 300~700% 這種不可能的值。
                'netIncomeToParent': v.get('EquityAttributableToOwnersOfParent'),
                'grossMargin': pct(v.get('GrossProfit'), rev, 2),
                'operatingMargin': pct(v.get('OperatingIncome'), rev, 2),
                'netMargin': pct(v.get('IncomeAfterTaxes'), rev, 2),
            })
        if not quarters:
            print('    [略過] 無有效季度')
            continue

        # 年度彙總（只收四季齊全的年份，避免半年當整年比較）
        years = {}
        for q in quarters:
            y = q['date'][:4]
            a = years.setdefault(y, {'revenue': 0, 'eps': 0, 'n': 0})
            a['revenue'] += q['revenue']
            if q['eps'] is not None:
                a['eps'] += q['eps']
            a['n'] += 1
        annual = [{'year': y, 'revenue': v['revenue'], 'eps': round(v['eps'], 2),
                   'quarters': v['n'], 'partial': v['n'] < 4}
                  for y, v in sorted(years.items())]

        last = quarters[-1]
        ttm = quarters[-4:]
        ttm_eps = round(sum(q['eps'] for q in ttm if q['eps'] is not None), 2)
        ttm_net = sum(q['netIncome'] for q in ttm if q['netIncome'] is not None)

        # 股東權益要從資產負債表取，ROE = 近四季淨利 ÷ 最新一季歸屬母公司權益
        bs = fetch('TaiwanStockBalanceSheet', sid, '2025-01-01')
        time.sleep(DELAY)
        equity = None
        if bs:
            bs_last = max(x['date'] for x in bs)
            for x in bs:
                if x['date'] == bs_last and x['type'] == 'EquityAttributableToOwnersOfParent':
                    equity = x['value']
                    break
        roe = pct(ttm_net, equity, 1) if equity else None

        # 現金殖利率：近 12 個月發放的現金股利 ÷ 最新收盤價
        divs = fetch('TaiwanStockDividend', sid, '2024-01-01')
        time.sleep(DELAY)
        cash = 0.0
        cutoff = (datetime.now(TPE) - timedelta(days=365)).strftime('%Y-%m-%d')
        for d in divs:
            ex = d.get('CashExDividendTradingDate') or d.get('date') or ''
            if ex and ex >= cutoff:
                cash += float(d.get('CashEarningsDistribution') or 0)
        dy = pct(cash, s.get('price'), 1) if s.get('price') and cash else None

        out[sid] = {
            'name': name,
            'quarters': quarters[-12:],          # 近 3 年，畫趨勢圖夠用
            'annual': annual,
            'latest': {
                'date': last['date'], 'label': last['label'],
                'revenue': last['revenue'], 'revenueText': human_revenue(last['revenue']),
                'grossMargin': last['grossMargin'],
                'operatingMargin': last['operatingMargin'],
                'netMargin': last['netMargin'],
                'eps': last['eps'],
            },
            'ttmEPS': ttm_eps,
            'equity': equity,
            'roe': roe,
            'dividendYield': dy,
            'cashDividend12m': round(cash, 2) if cash else None,
        }
        print('    {} 季 / {} 年度 | 最新 {} 毛利 {}% 營益 {}% 淨利 {}% | TTM EPS {} | ROE {}% | 殖利率 {}%'.format(
            len(quarters), len(annual), last['label'], last['grossMargin'],
            last['operatingMargin'], last['netMargin'], ttm_eps, roe, dy))

    payload = {
        'updated_at': datetime.now(TPE).strftime('%Y-%m-%d %H:%M:%S'),
        'updated_at_tz': '+08:00',
        'source': 'FinMind TaiwanStockFinancialStatements / TaiwanStockDividend',
        'note': '台股財報為單季值（已以廣達 2026Q3 營收 1.1155 兆對照驗證）。'
                '比率一律同季分子除以同季分母。',
        'count': len(out),
        'stocks': out,
    }
    p = os.path.join(DATA, 'financials_history.json')
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(payload, f, ensure_ascii=False, separators=(',', ':'))
    print('\n[financials] 已寫入 data/financials_history.json（{} 檔，{:.1f} KB）'.format(
        len(out), os.path.getsize(p) / 1024))

    # ---- 回寫 sector_stocks.json 的 financials（只改這個欄位，其餘保留）
    changed = 0
    for s in sector:
        fh = out.get(s['id'])
        if not fh:
            continue
        lat = fh['latest']
        old = dict(s.get('financials') or {})
        s['financials'] = {
            'trailingEPS': fh['ttmEPS'],
            'q3Revenue': lat['revenueText'],
            'grossMargin': '{}%'.format(lat['grossMargin']) if lat['grossMargin'] is not None else '--',
            'operatingMargin': '{}%'.format(lat['operatingMargin']) if lat['operatingMargin'] is not None else '--',
            'netMargin': '{}%'.format(lat['netMargin']) if lat['netMargin'] is not None else '--',
            'roe': '{}%'.format(fh['roe']) if fh['roe'] is not None else '--',
            'dividendYield': '{}%'.format(fh['dividendYield']) if fh['dividendYield'] is not None else '--',
            'reportQuarter': lat['label'],
        }
        if old != s['financials']:
            changed += 1
    with open(path_sector, 'w', encoding='utf-8') as f:
        # indent 要與 build_sector_data.py 一致（2），否則整個檔案會被重排，
        # 產生上萬行的假 diff，真正的改動會被淹沒。
        json.dump(sector, f, ensure_ascii=False, indent=2)
    print('[financials] 已把 {} 檔的 financials 回寫到 sector_stocks.json'.format(changed))
    print('[financials] 提醒：本腳本必須排在 build_sector_data.py 之後，否則會被硬寫值蓋回去。')


if __name__ == '__main__':
    main()
