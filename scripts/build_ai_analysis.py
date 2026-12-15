# -*- coding: utf-8 -*-
"""把「廣達 AI 投資分析實作」的筆記（Markdown）轉成 data/ai_analysis.json。

**手動執行，不在每日排程裡。** 這一頁是課堂作業的快照，不跟著每日資料更新。
筆記放在 repo 外面的課程資料夾（預設是 repo 的上一層），GitHub Actions 讀不到，
所以改了筆記之後要在本機重跑一次、把 JSON 一起提交：

    python scripts/build_ai_analysis.py            # 預設讀 ../
    python scripts/build_ai_analysis.py D:/notes   # 指定筆記資料夾

「一鍵複製」的內容 = 指令 + 資料表。資料表**刻意不含答案**：
判定、情緒、象限、燈號結果這些欄位都會先拿掉，否則貼給另一個 AI 時等於先把答案告訴它。
要調整哪些段落會被放進去，改 INSTRUCTIONS 的 data / cut / dropcols。
"""
import html
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(ROOT)
OUT = os.path.join(ROOT, 'data', 'ai_analysis.json')

SNAPSHOT = '2026-12-15'
PRICE_DATE = '2026-12-14'
PRICE = 265.0

# level：ok 綠 / warn 黃 / bad 紅 / info 藍
# data：要放進「一鍵複製」的段落（以標題開頭比對）；cut：段落裡從這個字串起截掉
# dropcols：表格要拿掉的欄位（欄名完全相符）
INSTRUCTIONS = [
    dict(no='①', key='獲利體質', file='指令①_廣達獲利體質.md', ask='會不會賺？賺的是本業還是業外？',
         verdict='警戒：獲利成長，但利潤率下滑', level='warn',
         data=['一、', '二、', '二之一、'], cut=['**看出來的']),
    dict(no='②', key='現金流健康檢查', file='指令②_廣達現金流.md', ask='錢有沒有真的進來？',
         verdict='警戒', level='warn', data=['一、']),
    dict(no='③', key='負債檢查', file='指令③_廣達負債.md', ask='債會不會壓死人？',
         verdict='警戒', level='warn', data=['一、', '二、', '三、']),
    dict(no='④', key='六指標檢核表', file='指令④_廣達六指標.md', ask='體質總檢',
         verdict='警戒（3 健康、2 警戒、1 高風險）', level='warn', data=['一、', '二、']),
    dict(no='⑤', key='商業模式與護城河', file='指令⑤_廣達護城河.md', ask='憑什麼長期活下去？',
         verdict='普通', level='info', data=['一、', '二、', '三、'],
         cut=['**四象限的解讀**', '> **本報告採用的切分線**'], dropcols=['象限']),
    dict(no='⑥', key='同業競爭力比較', file='指令⑥_廣達同業比較.md', ask='跟同業比，強在哪、弱在哪？',
         verdict='緯穎贏三項，廣達中段', level='info', data=['一、']),
    dict(no='⑦', key='估值與進場區', file='指令⑦_廣達估值.md', ask='現在的價格貴不貴？',
         verdict='合理（250～410 元）', level='info', data=['一、', '二、', '三、']),
    dict(no='⑧', key='風險與情境分析', file='指令⑧_廣達壓力測試.md', ask='營收少兩成會怎樣？',
         verdict='最大雷點：砍單＋存貨卡住', level='bad', data=['一、']),
    dict(no='⑨', key='每週巡檢', file='指令⑨_廣達每週巡檢.md', ask='這週要不要動作？',
         verdict='本週無動作', level='info', data=['一、', '二、']),
    dict(no='⑩', key='每季體檢', file='指令⑩_廣達每季體檢.md', ask='還能不能續抱？',
         verdict='需觀察（亮 2 燈）', level='warn', data=['一、', '二、'],
         dropcols=['2026Q3 數字', '結果'], cut=['**2026 第三季結果'], dropquotes=True,
         # 燈號④要用的原始數字原本寫在被拿掉的「2026Q3 數字」欄裡，得另外補回來，否則 AI 沒有資料可以算
         extra='燈號④的原始數字：2026Q3 單季存貨呆滯及跌價損失 49.2 億、單季營業利益 322.0 億；'
               '2025Q3 分別為 13.1 億、183.7 億。（2026 第三季合併財報附註「存貨」、法說會簡報）'),
    dict(no='⑪', key='股票資訊摘要', file='指令⑪_廣達公司摘要.md', ask='這家公司在做什麼？',
         verdict='一頁摘要', level='info', data=[],
         attach='這一題要先把廣達 2025 年度年報與 2026 年第三季法說會簡報上傳給 AI（公開資訊觀測站可下載），再貼指令。'),
    dict(no='⑫', key='新聞情緒分析', file='指令⑫_廣達新聞情緒.md', ask='新聞說的跟財報一致嗎？',
         verdict='正 47%／負 27%／中 27%', level='info', data=['NEWS']),
]

STEPS = [
    dict(id='s1', no='步驟一', key='問對問題', file='步驟一_問對問題.md',
         lead='把「廣達會漲嗎？」改寫成可以用數字檢查的指令，並實際跑一次前後對照。'),
    dict(id='s2', no='步驟二', key='打造 AI 專業分身', file='步驟二_打造AI專業分身.md',
         lead='近三年年報與財報組成知識庫，規定 AI 只能根據檔案回答，再用五個已知答案的問題抽查。'),
    dict(id='s3', no='步驟三', key='四種思考者壓力測試', file='步驟三_四種思考者壓力測試.md',
         lead='批判、創意、溝通、互動四種思考者審查「現價該不該買」，把質疑分成致命、需監控、過度擔心。'),
    dict(id='s4', no='步驟四', key='AI 質詢＋投資方法 skill', file='步驟四_AI質詢與投資方法skill.md',
         lead='讓 AI 扮演資深投資人質詢，再把整套方法寫成 skill，換一檔股票也能用同一套標準。'),
]


# ---------------------------------------------------------------- 讀檔與切段
def read(name):
    with io.open(os.path.join(SRC, name), encoding='utf-8') as f:
        return clean(f.read().replace('\r\n', '\n'))


def clean(s):
    """拿掉只有本機才有意義的字句（檔名、資料夾）。"""
    s = re.sub(r'`?(指令[①-⑫])_[^`\s」）]*?\.md`?', r'\1', s)
    s = re.sub(r'`?(步驟[一二三四])_[^`\s」）]*?\.md`?', r'\1', s)
    s = s.replace('`投資方法skill/SKILL.md`', '本頁最下方的「投資方法 skill」')
    s = s.replace('「年報圖表轉文字_廣達.md」', '「年報圖表轉文字」').replace('年報圖表轉文字_廣達.md', '年報圖表轉文字檔')
    s = re.sub(r'（(?:來源：)?都(?:已下載)?在 `廣達財報資料` 資料夾）', '', s)
    s = s.replace('，已下載在 `廣達財報資料` 資料夾', '').replace('（都已下載在 `廣達財報資料` 資料夾）', '')
    s = s.replace('`廣達財報資料` 資料夾裡的 PDF', '下載的 PDF').replace('`廣達財報資料` 資料夾', '下載的原始文件')
    s = s.replace('放在 `0923` 資料夾。', '').replace('（指令檔在 `0923` 資料夾，檔名「指令①～⑫」）', '')
    return public_only(s)


# 只給報告人自己看的提示（「報告時可以這樣說」「老師可能會問」…）不放到公開頁面
PRIVATE = re.compile(r'報告時|報告前|老師|第 ?\d+ ?週|口頭回答')
DROP_LINE = re.compile(r'報告時可以這樣(?:說|介紹)')


def public_only(s):
    s = s.replace('## 六、抽查結果', '## 五、抽查結果').replace('### 報告時可以這樣說', '### 一段話總結').replace('（報告時要誠實說）', '').replace('（草稿）', '')
    s = re.sub(r'（第 ?\d+ ?週的作業內容）', '', s).replace('作業第 9 週說', '作業說').replace('這是第 8 週的內容（指令⑤），', '')
    s = s.replace('題庫的建議回答', '預先擬好的回答').replace('（題庫沒有這題）', '（這題沒有事先準備到）')
    s = re.sub(r'（建議回答 Q\d+）', '', s)
    out, fence = [], False
    for ln in s.split('\n'):
        if ln.startswith('```'):
            fence = not fence
        if fence or ln.startswith('```') or ln.startswith('|') or not PRIVATE.search(ln):
            out.append(ln)
            continue
        if DROP_LINE.search(ln):
            continue
        # 逐句拿掉；引號裡或粗體中間的句號不切，免得留下半個「」或 **
        m = re.match(r'^(\s*(?:> ?)?(?:[-*] |\d+\. )?)(.*)$', ln)
        head, body, sents, cur, depth = m.group(1), m.group(2), [], '', 0
        for ch in body:
            cur += ch
            depth += (ch in '「（') - (ch in '」）')
            if ch == '。' and depth <= 0 and cur.count('**') % 2 == 0:
                sents.append(cur)
                cur = ''
        if cur:
            sents.append(cur)
        kept = ''.join(x for x in sents if not PRIVATE.search(x)).strip()
        if kept:
            out.append(head + kept)
    return '\n'.join(out)


def sections(md, level=2):
    """切成 [(標題, 內文)]；程式碼區塊裡的 # 不算標題。第一段標題為空字串。"""
    out, title, buf, fence = [], '', [], False
    mark = '#' * level + ' '
    for ln in md.split('\n'):
        if ln.startswith('```'):
            fence = not fence
        if not fence and ln.startswith(mark):
            out.append((title, '\n'.join(buf)))
            title, buf = ln[len(mark):].strip(), []
        else:
            buf.append(ln)
    out.append((title, '\n'.join(buf)))
    return out


def strip_rule(body):
    return re.sub(r'\n-{3,}\s*$', '', body.strip('\n')).strip('\n')


def first_fence(body):
    m = re.search(r'```[a-z]*\n(.*?)\n```', body, re.S)
    return m.group(1) if m else ''


# ---------------------------------------------------------------- 一鍵複製的資料
def split_row(ln):
    return [c.strip() for c in ln.strip().strip('|').split('|')]


def drop_columns(body, names):
    if not names:
        return body
    out, idx = [], None
    for ln in body.split('\n'):
        if ln.lstrip().startswith('|'):
            cells = split_row(ln)
            if idx is None:
                idx = [i for i, c in enumerate(cells) if c.strip('*') in names]
            if idx:
                cells = [c for i, c in enumerate(cells) if i not in idx]
            out.append('| ' + ' | '.join(cells) + ' |')
        else:
            idx = None
            out.append(ln)
    return '\n'.join(out)


def news_rows(body):
    """新聞：只留日期、摘要、來源；把被排除的論壇貼文混回去，讓 AI 自己判斷要不要排除。"""
    rows = []
    for ln in body.split('\n'):
        if ln.startswith('|') and re.match(r'^\| (?:[A-G]|\d) \|', ln):
            c = split_row(ln)
            text = re.sub(r'\*\*', '', c[2])
            src = re.sub(r'\[([^\]]+)\]\([^)]*\)', r'\1', c[3]).replace('**', '')
            rows.append((c[1], text, src))
    rows.append(('12-14', '2382 廣達- 待拉回量縮買進，勝算大', 'CMoney 股市爆料同學會'))
    rows.append(('12-12', '2382 廣達- 30萬根免費拔！彰化芬園拔蘿蔔1/9登場', 'CMoney 股市爆料同學會'))
    assert len(rows) == 17, len(rows)
    return '| 日期 | 標題與摘要 | 來源 |\n|---|---|---|\n' + '\n'.join('| %s | %s | %s |' % r for r in rows)


def build_data(cfg, secs):
    parts = []
    for want in cfg['data']:
        if want == 'NEWS':
            body = [b for t, b in secs if t.startswith('一、')][0]
            parts.append('## 新聞清單\n\n' + news_rows(body))
            continue
        hit = [(t, b) for t, b in secs if t.startswith(want)]
        assert len(hit) == 1, (cfg['file'], want, [t for t, _ in hit])
        title, body = hit[0]
        for c in cfg.get('cut', []):
            if c in body:
                body = body[:body.index(c)]
        body = drop_columns(strip_rule(body), cfg.get('dropcols'))
        if cfg.get('dropquotes'):
            body = re.sub(r'\n{3,}', '\n\n', re.sub(r'(?m)^>.*\n?', '', body))
        parts.append('## ' + title + '\n\n' + body.strip())
    if cfg.get('extra'):
        parts.append(cfg['extra'])
    return '\n\n'.join(parts)


def fill_prompt(prompt, data):
    """把「（貼上…）」那一行（可能跨行）換成真正的資料。"""
    lines, out, skipping, used = prompt.split('\n'), [], False, False
    for ln in lines:
        s = ln.strip()
        if not skipping and (s.startswith('（貼上') or s.startswith('（在這裡貼上')):
            if data and not used:
                out.append('=== 資料開始 ===\n' + data + '\n=== 資料結束 ===')
                used = True
            skipping = not s.endswith('）')
            continue
        if skipping:
            skipping = not s.endswith('）')
            continue
        out.append(ln)
    if data and not used:
        out.append('\n=== 資料開始 ===\n' + data + '\n=== 資料結束 ===')
    return '\n'.join(out).strip()


# ---------------------------------------------------------------- Markdown → HTML（只支援筆記用到的語法）
def inline(s):
    codes = []

    def keep(m):
        codes.append('<code>' + html.escape(m.group(1)) + '</code>')
        return '\x00%d\x00' % (len(codes) - 1)
    s = re.sub(r'`([^`]+)`', keep, s)
    s = html.escape(s, quote=False)
    s = re.sub(r'\[([^\]]+)\]\((https?://[^)\s]+)\)',
               lambda m: '<a href="%s" target="_blank" rel="noopener">%s</a>' % (m.group(2).replace('"', '%22'), m.group(1)), s)
    s = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', s)
    s = re.sub(r'~~(.+?)~~', r'<del>\1</del>', s)
    return re.sub('\x00(\\d+)\x00', lambda m: codes[int(m.group(1))], s)


def table_html(rows):
    head, sep, body = split_row(rows[0]), split_row(rows[1]), [split_row(r) for r in rows[2:]]
    right = [c.endswith(':') and not c.startswith(':') for c in sep]

    def cell(tag, i, c):
        cls = ' class="r"' if i < len(right) and right[i] else ''
        return '<%s%s>%s</%s>' % (tag, cls, inline(c), tag)
    h = '<div class="table-wrap"><table class="t"><thead><tr>'
    h += ''.join(cell('th', i, c) for i, c in enumerate(head)) + '</tr></thead><tbody>'
    for r in body:
        h += '<tr>' + ''.join(cell('td', i, c) for i, c in enumerate(r)) + '</tr>'
    return h + '</tbody></table></div>'


def list_html(lines):
    """巢狀清單，依縮排分層。"""
    items = []
    for ln in lines:
        m = re.match(r'^(\s*)([-*]|\d+\.)\s+(.*)$', ln)
        if m:
            items.append([len(m.group(1)), m.group(2)[0].isdigit(), m.group(3)])
        elif items:
            items[-1][2] += ' ' + ln.strip()

    def render(i, indent):
        ordered = items[i][1]
        tag = 'ol' if ordered else 'ul'
        h = '<%s>' % tag
        while i < len(items) and items[i][0] >= indent:
            text = re.sub(r'^\[x\]\s*', '☑ ', re.sub(r'^\[ \]\s*', '☐ ', items[i][2]))
            h += '<li>' + inline(text)
            i += 1
            if i < len(items) and items[i][0] > indent:
                sub, i = render(i, items[i][0])
                h += sub
            h += '</li>'
        return h + '</%s>' % tag, i
    out, i = '', 0
    while i < len(items):
        h, i = render(i, items[i][0])
        out += h
    return out


def md2html(md):
    L, out, i = md.split('\n'), [], 0
    is_list = lambda x: re.match(r'^\s*([-*]|\d+\.)\s+', x)
    while i < len(L):
        ln = L[i]
        if not ln.strip():
            i += 1
        elif ln.startswith('```'):
            j = i + 1
            while not L[j].startswith('```'):
                j += 1
            out.append('<pre>' + html.escape('\n'.join(L[i + 1:j]), quote=False) + '</pre>')
            i = j + 1
        elif re.match(r'^-{3,}\s*$', ln):
            i += 1
        elif ln.startswith('#'):
            n = len(ln) - len(ln.lstrip('#'))
            out.append('<h%d>%s</h%d>' % (min(n + 1, 5), inline(ln.lstrip('#').strip()), min(n + 1, 5)))
            i += 1
        elif ln.startswith('|') and i + 1 < len(L) and re.match(r'^\|[\s:|-]+\|\s*$', L[i + 1]):
            j = i
            while j < len(L) and L[j].startswith('|'):
                j += 1
            out.append(table_html(L[i:j]))
            i = j
        elif ln.startswith('>'):
            j, buf = i, []
            while j < len(L) and L[j].startswith('>'):
                buf.append(re.sub(r'^> ?', '', L[j]))
                j += 1
            out.append('<blockquote>' + md2html('\n'.join(buf)) + '</blockquote>')
            i = j
        elif is_list(ln):
            j = i
            while j < len(L) and L[j].strip() and (is_list(L[j]) or L[j].startswith(' ')):
                j += 1
            out.append(list_html(L[i:j]))
            i = j
        else:
            j, buf = i, []
            while j < len(L) and L[j].strip() and not re.match(r'^(#|```|\||>|-{3,}\s*$)', L[j]) and not (j > i and is_list(L[j])):
                buf.append(inline(L[j]))
                j += 1
            if j == i:          # 落單的 | 開頭列：當一般文字，避免無窮迴圈
                buf, j = [inline(L[i])], i + 1
            out.append('<p>' + '<br>'.join(buf) + '</p>')
            i = j
    return ''.join(out)


# ---------------------------------------------------------------- 組裝
def main():
    record = dict((t, strip_rule(b)) for t, b in sections(read('指令①～⑫_AI回答紀錄.md')))
    items = []
    for n, cfg in enumerate(INSTRUCTIONS, 1):
        secs = sections(read(cfg['file']))
        prompt_sec = [b for t, b in secs if '可以直接貼給 AI 的指令' in t]
        assert len(prompt_sec) == 1, cfg['file']
        prompt = first_fence(prompt_sec[0])
        assert prompt.startswith('【角色】'), cfg['file']
        answer = [b for t, b in record.items() if t.startswith('指令' + cfg['no'])]
        assert len(answer) == 1, cfg['no']
        data = build_data(cfg, secs)
        secs = [(t, b) for t, b in secs if '還要你補' not in t]
        pick = lambda test: ''.join('<h3>%s</h3>%s' % (inline(t), md2html(strip_rule(b))) for t, b in secs if t and test(t))
        is_prompt = lambda t: '可以直接貼給 AI 的指令' in t
        is_note = lambda t: ('我先看出來的重點' in t or t.startswith('補充') or '回答不了的事' in t
                             or '沒有考慮的事' in t or '本週應該得到的答案' in t)
        items.append(dict(
            id='p%d' % n, no=cfg['no'], key=cfg['key'], ask=cfg['ask'],
            verdict=cfg['verdict'], level=cfg['level'], attach=cfg.get('attach', ''),
            copy=fill_prompt(prompt, data), prompt=prompt,
            answer=md2html(answer[0]),
            data=pick(lambda t: not is_prompt(t) and not is_note(t)),
            notes=pick(is_note)))

    steps = []
    for cfg in STEPS:
        md = read(cfg['file'])
        md = re.sub(r'(?m)^# (?:步驟|[一二]、).*$', '', md) if cfg['id'] != 's4' else re.sub(r'(?m)^# 步驟.*$', '', md)
        if cfg['id'] == 's4':       # 這份用「# 一、」分兩大段，降一級才會跟其他步驟同一個層次
            md = re.sub(r'(?m)^# ([一二]、)', r'## \1', re.sub(r'(?m)^## (\d\. )', r'### \1', md))
            # 「預想題庫」「質詢原則」是報告人自己練習用的，不公開
            a, z = md.index('### 2. 預想題庫'), md.index('### 4. 實際質詢紀錄')
            md = (md[:a] + md[z:]).replace('### 4. 實際質詢紀錄', '### 2. 實際質詢紀錄')
        blocks = [dict(title=t, html=md2html(strip_rule(b))) for t, b in sections(md) if t and '報告可以這樣說' not in t]
        steps.append(dict(id=cfg['id'], no=cfg['no'], key=cfg['key'], lead=cfg['lead'], blocks=blocks))

    # 步驟一、三、四也各給一份「指令＋資料」
    s1 = dict(sections(read(STEPS[0]['file'])))
    p1 = sections(read(INSTRUCTIONS[0]['file']))
    t1 = strip_rule([b for t, b in p1 if t.startswith('一、')][0])
    steps[0]['copies'] = [
        dict(label='複製改寫前的問法', text='廣達會漲嗎？'),
        dict(label='複製改寫後的指令＋資料', text=fill_prompt(first_fence(s1['三、改寫後']), t1))]
    s3 = sections(read(STEPS[2]['file']))
    board = first_fence([b for t, b in s3 if t.startswith('一、')][0])
    steps[1]['copies'] = [dict(label='複製專案指令', text=first_fence([b for t, b in sections(read(STEPS[1]['file'])) if t.startswith('二、')][0]))]
    steps[2]['copies'] = [dict(label='複製四種思考者指令＋戰情表',
                               text=fill_prompt(first_fence([b for t, b in s3 if t.startswith('二、')][0]), board))]
    s4 = read(STEPS[3]['file'])
    steps[3]['copies'] = [dict(label='複製質詢指令＋戰情表',
                               text=fill_prompt(first_fence(s4[s4.index('## 1. '):]), board))]

    skill = io.open(os.path.join(SRC, '投資方法skill', 'SKILL.md'), encoding='utf-8').read().replace('\r\n', '\n')
    out = dict(snapshot=SNAPSHOT, priceDate=PRICE_DATE, price=PRICE,
               plan=dict(batches=[250, 225, 200], stop=180, take=[410, 564], budget=100000),
               items=items, steps=steps, skill=skill,
               check=md2html([b for t, b in record.items() if t.startswith('對照檢查')][0]))
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write('\n')
    print('寫入', OUT, os.path.getsize(OUT) // 1024, 'KB；指令', len(items), '題、步驟', len(steps))
    blob = json.dumps(out, ensure_ascii=False)
    for bad in ('C:\\\\', 'Users', '.md', '0923', '貼上 AI 的回答', '報告時', '老師', '要你補', '預想題庫', '草稿'):
        for m in list(re.finditer(re.escape(bad), blob))[:3]:
            print('  注意殘留', repr(bad), '→', blob[max(0, m.start() - 40):m.end() + 25])


if __name__ == '__main__':
    main()
