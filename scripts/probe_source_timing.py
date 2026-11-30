# -*- coding: utf-8 -*-
"""
資料源出現時間探測（診斷工具，不在每日排程裡）
================================================
回答一個很具體的問題：**收盤後，各個資料源各自幾點才有當天的資料？**

為什麼需要量：
    主排程原本排在 17:15，是為了「等籌碼」而設的保守時間。
    但 2026-11-30 實測發現 15:08 時股價、日線、類股指數都已經齊了，
    只有三大法人與外資持股還沒出。
    如果知道每個來源確切的出現時間，就能把排程切在剛剛好的位置，
    而不是一律等到 17:15。

做法：
    從啟動時間開始，每隔 INTERVAL 秒輪詢一次下列五個來源，
    記下每一個「第一次看到當天資料」的時刻。
    某個來源一旦找到就不再打它，找齊全部或超過 DEADLINE 就結束。

輸出：
    logs/source_timing_YYYY-MM-DD.log   人看的逐筆紀錄
    logs/source_timing_YYYY-MM-DD.json  機器讀的結果摘要

手動執行：
    python scripts\\probe_source_timing.py            # 持續探測到找齊或 18:00
    python scripts\\probe_source_timing.py --once     # 只看現在的狀態，馬上結束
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

TPE = timezone(timedelta(hours=8))

INTERVAL = 300          # 每 5 分鐘探一次（對證交所禮貌一點）
DEADLINE_HOUR = 18      # 超過台北 18:00 就收工
STOCK = "2382"          # 以廣達當代表；它是本站的交易日曆基準

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG_DIR = os.path.join(BASE, "logs")


def now():
    return datetime.now(TPE)


def log(msg, path):
    line = "[%s] %s" % (now().strftime("%Y-%m-%d %H:%M:%S"), msg)
    print(line)
    with io.open(path, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def get(url, headers=None, timeout=25):
    req = urllib.request.Request(url, headers=headers or {"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


# ----------------------------------------------------------------------
# 五個探針：各自回傳 (是否已有當天資料, 補充說明)
# ----------------------------------------------------------------------
def probe_mis(today):
    """證交所 MIS —— 網站顯示的收盤價就是讀這個（見 refresh_quotes.ps1）。"""
    j = json.loads(get(
        "https://mis.twse.com.tw/stock/api/getStockInfo.jsp?ex_ch=tse_%s.tw&json=1&delay=0" % STOCK,
        {"User-Agent": "Mozilla/5.0", "Referer": "https://mis.twse.com.tw/stock/"}))
    row = (j.get("msgArray") or [{}])[0]
    d = row.get("d") or ""
    t = row.get("t") or ""
    ok = (d == today.replace("-", "")) and t >= "13:30:00"
    return ok, "d=%s t=%s z=%s" % (d, t, row.get("z"))


def probe_finmind_price(today):
    """FinMind 日線 —— K 線最後一根、60 日 history、財報圖都靠它。"""
    j = json.loads(get(
        "https://api.finmindtrade.com/api/v4/data?dataset=TaiwanStockPrice&data_id=%s&start_date=%s"
        % (STOCK, today)))
    rows = j.get("data") or []
    return bool(rows), "今天筆數=%d%s" % (len(rows), ("，close=%s" % rows[-1].get("close")) if rows else "")


def probe_twse_index(today):
    """證交所 MI_INDEX —— 台股七個指數一次全拿。"""
    # User-Agent 要和 build_index_compare.py 用同一個。
    # 實測用一般的 "Mozilla/5.0" 會被 TWSE 回 307 Temporary Redirect 擋掉。
    j = json.loads(get(
        "https://www.twse.com.tw/rwd/zh/afterTrading/MI_INDEX?date=%s&type=IND&response=json"
        % today.replace("-", ""),
        {"User-Agent": "Mozilla/5.0 (compatible; quanta-sector-site/1.0)",
         "Referer": "https://www.twse.com.tw/"}))
    if j.get("stat") != "OK":
        return False, "stat=%s" % j.get("stat")
    # 真的要看到本類股那一列才算數，不能只看 stat
    for table in j.get("tables") or []:
        for row in table.get("data") or []:
            if row and str(row[0]).strip() == "電腦及週邊設備類指數":
                return True, "電腦及週邊設備類指數=%s" % row[1]
    return False, "stat=OK 但還沒有類股指數那一列"


def probe_finmind_inst(today):
    """FinMind 三大法人 —— 籌碼面與訊號的輸入。"""
    j = json.loads(get(
        "https://api.finmindtrade.com/api/v4/data?dataset=TaiwanStockInstitutionalInvestorsBuySell"
        "&data_id=%s&start_date=%s" % (STOCK, today)))
    rows = j.get("data") or []
    return bool(rows), "今天筆數=%d" % len(rows)


def probe_finmind_shareholding(today):
    """FinMind 外資持股 —— 申報值，本來就常晚一天。"""
    start = (now() - timedelta(days=12)).strftime("%Y-%m-%d")
    j = json.loads(get(
        "https://api.finmindtrade.com/api/v4/data?dataset=TaiwanStockShareholding"
        "&data_id=%s&start_date=%s" % (STOCK, start)))
    rows = j.get("data") or []
    latest = rows[-1].get("date") if rows else None
    return (latest == today), "最新日期=%s" % latest


PROBES = [
    ("mis",           "證交所 MIS（顯示用收盤價）",      probe_mis),
    ("finmind_price", "FinMind 日線（K 線／財報）",       probe_finmind_price),
    ("twse_index",    "證交所 MI_INDEX（類股指數）",      probe_twse_index),
    ("inst",          "FinMind 三大法人（籌碼／訊號）",   probe_finmind_inst),
    ("shareholding",  "FinMind 外資持股",                 probe_finmind_shareholding),
]


def main():
    once = "--once" in sys.argv
    os.makedirs(LOG_DIR, exist_ok=True)
    start = now()
    today = start.strftime("%Y-%m-%d")
    log_path = os.path.join(LOG_DIR, "source_timing_%s.log" % today)
    out_path = os.path.join(LOG_DIR, "source_timing_%s.json" % today)

    log("===== 開始探測各資料源出現時間（代表股 %s）=====" % STOCK, log_path)
    log("目標日期 %s，每 %d 秒一輪，最晚到 %02d:00%s"
        % (today, INTERVAL, DEADLINE_HOUR, "（--once 模式，只探一輪）" if once else ""), log_path)

    found = {}
    deadline = start.replace(hour=DEADLINE_HOUR, minute=0, second=0, microsecond=0)

    while True:
        for key, label, fn in PROBES:
            if key in found:
                continue
            try:
                ok, detail = fn(today)
            except Exception as exc:
                log("  %-28s 探測失敗：%s" % (label, exc), log_path)
                continue
            if ok:
                found[key] = now().strftime("%H:%M:%S")
                log("  ✅ %-28s 首次出現 %s　（%s）" % (label, found[key], detail), log_path)
            else:
                log("  ⏳ %-28s 尚未出現　（%s）" % (label, detail), log_path)

        remaining = [k for k, _, _ in PROBES if k not in found]
        if not remaining:
            log("全部找齊，結束。", log_path)
            break
        if once:
            log("--once 模式，探一輪就結束。未出現：%s" % "、".join(remaining), log_path)
            break
        if now() >= deadline:
            log("已到 %02d:00 收工。仍未出現：%s" % (DEADLINE_HOUR, "、".join(remaining)), log_path)
            break
        time.sleep(INTERVAL)

    result = {
        "date": today,
        "stock": STOCK,
        "probeStarted": start.strftime("%H:%M:%S"),
        "probeEnded": now().strftime("%H:%M:%S"),
        "intervalSec": INTERVAL,
        "firstSeen": {k: found.get(k) for k, _, _ in PROBES},
        "labels": {k: lbl for k, lbl, _ in PROBES},
        "note": "firstSeen 是「探測到的時刻」，不是資料源實際發布的時刻；"
                "解析度等於輪詢間隔（%d 秒），且早於探測啟動時間就有的會記成第一輪的時間。" % INTERVAL,
    }
    with io.open(out_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)

    log("--- 結果摘要 ---", log_path)
    for k, lbl, _ in PROBES:
        log("  %-28s %s" % (lbl, found.get(k) or "（到收工都沒出現）"), log_path)
    log("已寫入 %s" % out_path, log_path)
    log("===== 結束 =====", log_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
