# -*- coding: utf-8 -*-
"""
多指數強弱對照資料建構（台股類股／大盤 + 美股權威指數）
=========================================================
產出 data/index_compare.json 供首頁的資金輪動強弱對照圖使用。

資料來源
--------
1. 台股：證交所 MI_INDEX（每日收盤行情 - 類股指數）
   https://www.twse.com.tw/rwd/zh/afterTrading/MI_INDEX?date=YYYYMMDD&type=IND&response=json
   - **單次請求就含所有台股指數**，所以多抓幾個台股指數不會多打任何一次 API。
   - FinMind 只有大盤（TaiwanStockPrice data_id=TAIEX），**沒有類股指數**。
   - TWSE 不送 CORS 標頭，一律後端抓好寫成 JSON，前端讀同源靜態檔。

2. 美股：Yahoo Finance chart API
   https://query1.finance.yahoo.com/v8/finance/chart/%5EGSPC?range=2y&interval=1d
   - 一個指數一次請求就拿到整段歷史，所以**不做增量**，每次重抓覆蓋。
   - 先前測過 Stooq 的 CSV 端點，已被 bot 檢查擋掉（回 JavaScript 驗證頁），不要再用。
   - 同樣沒有 CORS，必須後端抓。

時間軸的處理（重要）
--------------------
以**台股交易日**為主軸。美股在台股的某個交易日沒有開盤時（美股假日），
沿用前一個美股交易日的收盤 —— 圖上會看到一小段水平，這是正確的，不是資料錯誤。

⚠️ 時差：美股某日的收盤發生在台股同日收盤**之後**。同列並排是為了方便比較走勢，
不代表台股當日收盤時就知道美股那個數字。前端已標註這件事，不要拿掉。

增量與回補
----------
台股部分是增量更新，但**只要某一天缺少任何一個現在要的指數欄位就會重抓那一天**
（新增指數時會自動回補歷史，不必手動刪檔）。
"""

import io
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

MI_INDEX_URL = "https://www.twse.com.tw/rwd/zh/afterTrading/MI_INDEX"
YAHOO_URL = "https://query1.finance.yahoo.com/v8/finance/chart/%s?range=%s&interval=1d"

TPE = timezone(timedelta(hours=8))

# 首次建立時的起始日（約一年）
DEFAULT_START = "2026-01-01"

# 禮貌性間隔，避免對證交所造成壓力
REQUEST_DELAY = 0.45

# ----------------------------------------------------------------------
# 要抓的台股指數：key -> 證交所 MI_INDEX 裡的指數名稱
#   market 與 sector 兩個 key 不可改名 ——
#   build_signals.py 與 backtest_signals.py 都直接讀這兩個欄位。
# ----------------------------------------------------------------------
TW_INDICES = [
    ("sector",  "電腦及週邊設備類指數", "電腦及週邊設備類指數"),
    ("market",  "發行量加權股價指數",   "大盤加權指數"),
    ("semi",    "半導體類指數",         "半導體類指數"),
    ("elec",    "電子工業類指數",       "電子工業類指數"),
    ("compo",   "電子零組件類指數",     "電子零組件類指數"),
    ("tw50",    "臺灣50指數",           "臺灣 50 指數"),
    ("exelec",  "未含電子指數",         "未含電子指數"),
]

# 美股：key -> (Yahoo 代號, 顯示名稱)
US_INDICES = [
    ("spx",  "^GSPC", "標普 500 (S&P 500)"),
    ("ixic", "^IXIC", "那斯達克綜合指數"),
    ("dji",  "^DJI",  "道瓊工業指數"),
    ("sox",  "^SOX",  "費城半導體指數"),
]

TW_KEYS = [k for k, _, _ in TW_INDICES]
US_KEYS = [k for k, _, _ in US_INDICES]


def _num(text):
    """'38,195.43' -> 38195.43；'--' 或空值 -> None"""
    if text is None:
        return None
    t = str(text).replace(",", "").strip()
    if not t or t in ("--", "-"):
        return None
    try:
        return float(t)
    except ValueError:
        return None


def _get(url, headers, retries=3, timeout=30):
    last = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read().decode("utf-8", "replace")
        except (urllib.error.URLError, urllib.error.HTTPError,
                TimeoutError, ValueError) as exc:
            last = exc
            time.sleep(2 + attempt * 3)
    raise last if last else RuntimeError("unknown fetch error")


# ----------------------------------------------------------------------
# 台股
# ----------------------------------------------------------------------
def fetch_tw_day(date_str):
    """抓一個交易日的所有台股指數。回傳 {key: 收盤}；非交易日回傳 None。"""
    url = "%s?date=%s&type=IND&response=json" % (MI_INDEX_URL, date_str)
    try:
        raw = _get(url, {
            "User-Agent": "Mozilla/5.0 (compatible; quanta-sector-site/1.0)",
            "Referer": "https://www.twse.com.tw/",
        })
        payload = json.loads(raw)
    except Exception as exc:
        print("    [warn] %s 抓取失敗：%s" % (date_str, exc))
        return None

    if payload.get("stat") != "OK":
        return None   # 非交易日

    by_name = {}
    for table in payload.get("tables") or []:
        for row in table.get("data") or []:
            if not row:
                continue
            by_name.setdefault(str(row[0]).strip(), _num(row[1] if len(row) > 1 else None))

    out = {}
    for key, tw_name, _label in TW_INDICES:
        v = by_name.get(tw_name)
        if v is not None:
            out[key] = v
    # 大盤與本類股是必要欄位，缺了就當這天沒抓到
    if "market" not in out or "sector" not in out:
        return None
    return out


# ----------------------------------------------------------------------
# 美股
# ----------------------------------------------------------------------
def fetch_us(symbol, period="2y"):
    """回傳 {YYYY-MM-DD: 收盤}。失敗回傳空 dict（不讓整支腳本掛掉）。"""
    url = YAHOO_URL % (urllib.parse.quote(symbol), period)
    try:
        raw = _get(url, {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
            "Accept": "application/json",
        })
        j = json.loads(raw)
        res = (j.get("chart") or {}).get("result") or []
        if not res:
            print("    [warn] %s 無資料：%s" % (symbol, (j.get("chart") or {}).get("error")))
            return {}
        res = res[0]
        meta = res.get("meta") or {}
        stamps = res.get("timestamp") or []
        closes = (((res.get("indicators") or {}).get("quote") or [{}])[0]).get("close") or []
        out = {}
        for ts, close in zip(stamps, closes):
            if close is None:
                continue
            # 美股時間戳是當地收盤，轉成美東日期即可（用 UTC 日期會在夏令時間出錯，
            # 所以減 5 小時再取日期，涵蓋 EST/EDT 兩種情況都落在同一天）
            d = datetime.fromtimestamp(ts - 5 * 3600, tz=timezone.utc).strftime("%Y-%m-%d")
            # Yahoo 回的是 float64，寫進 JSON 會變成 7297.490234375 這種長尾巴，
            # 指數只需要小數兩位，順便讓檔案小一點
            out[d] = round(float(close), 2)

        # ------------------------------------------------------------------
        # 丟掉「還沒收盤那一盤」的 K 棒（2026-11-30 實際踩到）
        # ------------------------------------------------------------------
        # 美股交易中時，Yahoo 當天那根日線的 close 是「當下的盤中價」，
        # 長得和收盤價一模一樣，寫進去就變成假的收盤價。
        # 11-30 19:05 UTC（美東 14:05，交易中）那次把 S&P 500 寫成 7350.36，
        # 真收盤是 7344.73 —— 差十幾點，不是捨入誤差。
        #
        # 以前的對策是一條靠人記住的規矩（「台北 22:30~05:00 不要跑這支」），
        # 但排程不會記得，GitHub Actions 延遲 9~13 小時更不會。改成從資料本身判斷：
        # meta.currentTradingPeriod.regular 給的是「這一盤」的 start / end（epoch 秒），
        # 現在還沒到 end 就代表這一盤沒結束，那一天的 K 棒不能用。
        cp = (meta.get("currentTradingPeriod") or {}).get("regular") or {}
        start, end = cp.get("start"), cp.get("end")
        if isinstance(start, int) and isinstance(end, int):
            if time.time() < end:
                d_open = datetime.fromtimestamp(
                    start - 5 * 3600, tz=timezone.utc).strftime("%Y-%m-%d")
                if d_open in out:
                    print("    [盤中] %s %s 這一盤還沒收，丟掉盤中值 %s"
                          % (symbol, d_open, out.pop(d_open)))
        else:
            # 判斷不了就維持原狀並說出來 —— 不要在不確定的情況下安靜地沿用舊行為
            print("    [warn] %s 的 meta 沒有 currentTradingPeriod，"
                  "無法判斷是否盤中，最後一根可能是盤中價" % symbol)
        return out
    except Exception as exc:
        print("    [warn] %s 抓取失敗：%s" % (symbol, exc))
        return {}


def us_date_for(all_us_dates, dates):
    """
    每個台股交易日實際採用的「美股日期」。
    本機排程是台北 17:30 跑，那時美股當天還沒收盤（美東 04:15），
    所以當天那一列拿到的會是前一個美股交易日的收盤 ——
    隔天再跑時美股資料補齊，同一列就會被更正。
    把這個日期存進 JSON，前端才能誠實標出「美股截至哪一天」。
    """
    out = {}
    us_sorted = sorted(all_us_dates)
    i = 0
    last = None
    for d in dates:
        while i < len(us_sorted) and us_sorted[i] <= d:
            last = us_sorted[i]
            i += 1
        if last is not None:
            out[d] = last
    return out


def align_us(us_map, dates):
    """
    把美股的日期→收盤，對齊到台股交易日。
    某個台股交易日若美股休市，沿用**前一個**美股交易日的收盤。
    回傳 {台股日期: 收盤}；對齊不到（例如比美股資料起點還早）就不給值。
    """
    if not us_map:
        return {}
    us_dates = sorted(us_map.keys())
    out = {}
    i = 0
    last = None
    for d in dates:
        while i < len(us_dates) and us_dates[i] <= d:
            last = us_map[us_dates[i]]
            i += 1
        if last is not None:
            out[d] = last
    return out


def build():
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out_path = os.path.join(base, "data", "index_compare.json")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)

    # ---- 既有資料：增量更新 ----
    existing = {}
    if os.path.exists(out_path):
        try:
            with io.open(out_path, encoding="utf-8") as f:
                prev = json.load(f)
            for row in prev.get("series") or []:
                existing[row["date"]] = row
            print("已載入既有資料 %d 筆" % len(existing))
        except Exception as exc:
            print("[warn] 既有檔案讀取失敗，將重新建立：%s" % exc)

    # ---- 交易日曆：取自廣達日線，不會把週末與休市日也打一遍 ----
    calendar = []
    quanta_path = os.path.join(base, "data", "quanta_latest.json")
    if os.path.exists(quanta_path):
        with io.open(quanta_path, encoding="utf-8") as f:
            q = json.load(f)
        calendar = [r["date"] for r in (q.get("daily_prices") or [])
                    if r.get("date", "") >= DEFAULT_START]

    if not calendar:
        d = datetime.strptime(DEFAULT_START, "%Y-%m-%d")
        end = datetime.now(TPE).replace(tzinfo=None)
        while d <= end:
            if d.weekday() < 5:
                calendar.append(d.strftime("%Y-%m-%d"))
            d += timedelta(days=1)

    # 缺任何一個台股指數欄位就重抓那一天 —— 新增指數時會自動回補歷史
    def tw_complete(row):
        return all(k in row for k in TW_KEYS)

    todo = [d for d in calendar
            if d not in existing or not tw_complete(existing[d])]
    print("交易日曆 %d 天，需抓取（含回補）%d 天" % (len(calendar), len(todo)))

    # ------------------------------------------------------------------
    # 交易日曆可不可信（2026-11-30 實際踩到，2026-12-01 補上檢查）
    # ------------------------------------------------------------------
    # update_stock.py 失敗時 quanta_latest.json 不會被改寫，交易日曆就少了今天。
    # 這支腳本於是印「需抓取 0 天」正常結束 —— 不報錯，指數卻從此停在昨天，
    # 主排程只會標一個步驟失敗，實際上壞了兩個。
    #
    # realtime.json 的 marketDate 來自證交所 MIS，是一份獨立於 FinMind 的
    # 「最後收盤日」，拿它跟日曆比對就分得出來：
    #   日曆最後一天 == marketDate -> 沒有新交易日（週末、休市日、或本來就最新）
    #   日曆最後一天 <  marketDate -> 日曆落後，上游沒跑成功
    # 只在「日曆落後」時報錯，所以週末與休市日不會誤報。
    problems = []
    if calendar:
        rt_path = os.path.join(base, "data", "realtime.json")
        market_date = None
        if os.path.exists(rt_path):
            try:
                with io.open(rt_path, encoding="utf-8") as f:
                    market_date = (json.load(f) or {}).get("marketDate")
            except Exception as exc:
                print("[warn] realtime.json 讀取失敗，略過交易日曆檢查：%s" % exc)
        cal_last = max(calendar)
        if market_date and market_date > cal_last:
            print("[錯誤] 交易日曆最後一天是 %s，但 realtime.json 的最後收盤日是 %s。"
                  % (cal_last, market_date))
            print("       日曆來自 quanta_latest.json ——")
            print("       代表 update_stock.py 這次沒跑成功，指數會安靜地停在 %s。" % cal_last)
            print("       先修好 update_stock.py 再重跑這一支，不要只看這支的結束碼。")
            problems.append("交易日曆落後（%s < %s）" % (cal_last, market_date))

    fetched = failed = 0
    for i, date_str in enumerate(todo, 1):
        vals = fetch_tw_day(date_str.replace("-", ""))
        if vals:
            row = existing.get(date_str) or {"date": date_str}
            row.update(vals)
            existing[date_str] = row
            fetched += 1
        else:
            failed += 1
        if i % 25 == 0 or i == len(todo):
            print("  台股進度 %d/%d（成功 %d、略過 %d）" % (i, len(todo), fetched, failed))
        time.sleep(REQUEST_DELAY)

    # 有要抓卻一天都沒抓到 = 指數沒有前進，同樣不能以 0 結束。
    # 證交所 MI_INDEX 實測會間歇性回 307 轉址或直接關閉連線
    # （12-01 16:11~16:56 連續失敗 28 次），所以這不是假設性的情況。
    if todo and fetched == 0:
        print("[錯誤] 有 %d 天要抓，但一天都沒抓到（證交所 MI_INDEX 異常），指數沒有前進。"
              % len(todo))
        problems.append("%d 天全部抓取失敗" % len(todo))

    dates = sorted(existing.keys())
    if not dates:
        print("沒有取得任何資料，不寫檔。")
        return 2

    # ---- 美股：一次抓整段，不做增量，直接覆蓋 ----
    print("抓取美股指數…")
    us_ok = []
    all_us_dates = set()
    for key, symbol, label in US_INDICES:
        raw_map = fetch_us(symbol)
        all_us_dates.update(raw_map.keys())
        aligned = align_us(raw_map, dates)
        if aligned:
            us_ok.append(key)
            for d, v in aligned.items():
                existing[d][key] = v
            print("  %s（%s）對齊 %d / %d 個台股交易日" % (label, symbol, len(aligned), len(dates)))
        else:
            # 抓不到就讓既有值留著（可能是上一次抓到的），不清空
            print("  %s（%s）抓取失敗，保留既有值" % (label, symbol))
            if any(key in existing[d] for d in dates):
                us_ok.append(key)
        time.sleep(0.4)

    # 每一列標上它採用的美股日期（可能與台股日期不同，見 us_date_for 的說明）
    if all_us_dates:
        usd = us_date_for(all_us_dates, dates)
        for d in dates:
            if d in usd:
                existing[d]["usDate"] = usd[d]

    series = [existing[d] for d in dates]
    us_latest = max(all_us_dates) if all_us_dates else None

    # ---- 指數清單（給前端生成切換鈕用，前端不要再寫死名稱）----
    indices = []
    for key, _tw_name, label in TW_INDICES:
        if any(key in r for r in series):
            indices.append({"key": key, "label": label, "market": "tw"})
    for key, symbol, label in US_INDICES:
        if key in us_ok:
            indices.append({"key": key, "label": label, "market": "us", "symbol": symbol})

    result = {
        "updated_at": datetime.now(TPE).strftime("%Y-%m-%d %H:%M:%S"),
        "source": "TWSE MI_INDEX (www.twse.com.tw) + Yahoo Finance chart API",
        "sectorName": "電腦及週邊設備類指數",
        "marketName": "發行量加權股價指數",
        "note": "以台股交易日為主軸；美股休市日沿用前一個美股交易日收盤。"
                "因時差，美股同日收盤發生在台股收盤之後；"
                "每一列的 usDate 是該列實際採用的美股日期。",
        "usLatestDate": us_latest,
        "indices": indices,
        "count": len(series),
        "series": series,
    }

    # 內容沒變就不要重寫檔案。
    # updated_at 每次都會變，若照寫，排程每天都會產生一個「只有時間戳不同」的提交 ——
    # 清晨那支補正排程（refresh_index.ps1）在美股休市日會天天製造這種雜訊。
    def payload_without_timestamp(obj):
        return {k: v for k, v in obj.items() if k != "updated_at"}

    if os.path.exists(out_path):
        try:
            with io.open(out_path, encoding="utf-8") as f:
                old = json.load(f)
            if payload_without_timestamp(old) == payload_without_timestamp(result):
                print("")
                print("內容與既有檔案相同（只有時間戳會變），不重寫檔案。")
                print("  區間 %s ~ %s，共 %d 筆" % (series[0]["date"], series[-1]["date"], len(series)))
                return finish(problems)
        except Exception as exc:
            print("[warn] 既有檔案比對失敗，直接覆寫：%s" % exc)

    with io.open(out_path, "w", encoding="utf-8", newline="") as f:
        json.dump(result, f, ensure_ascii=False, separators=(",", ":"))

    size_kb = os.path.getsize(out_path) / 1024
    first, last = series[0], series[-1]
    print("\n完成：%s（%.1f KB，共 %d 筆）" % (out_path, size_kb, len(series)))
    print("  區間 %s ~ %s" % (first["date"], last["date"]))
    if us_latest:
        print("  美股資料截至 %s（最後一列台股 %s 採用 %s）"
              % (us_latest, last["date"], last.get("usDate")))
    for item in indices:
        k = item["key"]
        a = first.get(k)
        b = last.get(k)
        if a and b:
            print("  %-16s %10.2f -> %10.2f（%+.2f%%）" % (item["label"], a, b, (b / a - 1) * 100))
        else:
            print("  %-16s 區間端點缺值（a=%s, b=%s）" % (item["label"], a, b))
    return finish(problems)


def finish(problems):
    """把檢查結果轉成結束碼。0 = 沒問題，2 = 有問題但已盡量把能寫的寫進去。"""
    if problems:
        print("")
        print("[結束碼 2] 這次有問題沒解決：%s" % "、".join(problems))
        return 2
    return 0


if __name__ == "__main__":
    # build() 回傳的是「結束碼」不是筆數 —— 原本回 len(series)，
    # 若直接拿去當結束碼會變成 219。包裝腳本會把它傳給工作排程器。
    sys.exit(build())
