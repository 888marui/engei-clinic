#!/usr/bin/env python3
"""園芸クリニックの静的ビルド。

articles.py のデータから public/ に HTML を生成する（kitchen-point-note の fetch.py と同じ型）。
使い方: python3 build.py   → public/ 以下にトップ・カテゴリハブ・症状ハブ・記事・sitemap.xml・robots.txt を出力。
依存ライブラリなし（Python 標準ライブラリのみ）。
"""
import csv
import html
import io
import json
import re
import shutil
from pathlib import Path

from articles import ARTICLES, CATEGORIES, SYMPTOMS

BASE = "https://engei-clinic.com"
SITE_NAME = "園芸クリニック"  # 2026-11-27 正式決定
OUT = Path(__file__).parent / "public"

# --- ドメイン確定後に差し込むプレースホルダ（手順は README.md） ---
GA4_ID = "G-N5HMER8B3F"  # engei-clinic プロパティ（2026-11-27 作成）。空なら計測タグを出さない
GSC_VERIFICATION = ""  # Google Search Console の所有権確認メタタグの content 値。空なら出さない
BING_VERIFICATION = "75022CA463B8E61A9D78668E08B2905A"  # Bing Webmaster Tools の所有権確認メタタグ（msvalidate.01、2026-11-28 登録）。空なら出さない

CSS = """*{box-sizing:border-box}body{margin:0;font-family:-apple-system,BlinkMacSystemFont,"Hiragino Sans","Hiragino Kaku Gothic ProN","Noto Sans JP","Yu Gothic UI",Meiryo,sans-serif;color:#26302a;background:#fbfbf8;line-height:1.8}
a{color:#2e6b34}header.site{background:#2e6b34;color:#fff;padding:16px}header.site a{color:#fff;text-decoration:none;font-weight:700;font-size:20px}header.site .tag{display:block;font-size:12px;font-weight:400;opacity:.85}
main{max-width:760px;margin:0 auto;padding:20px 16px 48px}h1{font-size:26px;line-height:1.45;margin:8px 0 12px}h2{font-size:20px;border-left:5px solid #2e6b34;padding-left:12px;margin:32px 0 12px}h3{font-size:17px;margin:24px 0 8px}
.lead{color:#4c5a50}.conclusion{background:#eef5ee;border:1px solid #cfe0cf;border-radius:8px;padding:16px}.conclusion b{display:block;margin-bottom:4px}
.exit{background:#fdf8ec;border:1px solid #e3d194;border-radius:8px;padding:14px 16px;margin:28px 0}.exit .exit-head{font-weight:700;margin:0 0 6px}.pr-badge{display:inline-block;background:#8a6d1a;color:#fff;font-size:12px;font-weight:700;border-radius:4px;padding:1px 8px;margin-right:8px;vertical-align:2px}.exit p{margin:6px 0}.exit ul{margin:8px 0;padding-left:20px}.exit .figcap{margin-top:8px}
table.cmp{border-collapse:collapse;width:100%;margin:12px 0;font-size:15px}table.cmp th,table.cmp td{border:1px solid #d5ddd5;padding:8px 12px;text-align:left;vertical-align:top}table.cmp thead th{background:#eef5ee}
ul.chk{padding-left:20px}figure.photo{margin:16px 0}figure.photo img{max-width:100%;height:auto;border-radius:6px;display:block}figure.photo figcaption{font-size:13px;color:#66736a;margin-top:4px}.figcap{font-size:13px;color:#66736a}.card{border:1px solid #d5ddd5;border-radius:8px;padding:12px 16px;margin:12px 0;background:#fff}.card a{font-weight:700;text-decoration:none}
nav.hubs{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0}nav.hubs a{border:1px solid #2e6b34;border-radius:8px;padding:4px 16px;text-decoration:none;font-size:14px}
header.site .search{display:flex;gap:8px;margin-top:12px;max-width:520px}header.site .search input{flex:1;min-width:0;min-height:44px;padding:10px 12px;border:1px solid #fff;border-radius:8px;font-size:16px}header.site .search button{background:#fff;color:#2e6b34;border:1px solid #fff;border-radius:8px;min-height:44px;padding:10px 18px;font-weight:700;font-size:15px;cursor:pointer;white-space:nowrap}
.search-form{display:flex;gap:8px;margin:16px 0 8px}.search-form input{flex:1;min-width:0;min-height:48px;padding:12px 14px;border:1px solid #cfe0cf;border-radius:8px;font-size:17px;background:#fff}.search-form button{background:#2e6b34;color:#fff;border:1px solid #2e6b34;border-radius:8px;min-height:48px;padding:12px 20px;font-weight:700;font-size:15px;cursor:pointer;white-space:nowrap}
.search-status{font-size:15px;color:#26302a;margin:8px 0}
.examples{display:flex;flex-wrap:wrap;gap:8px;margin:4px 0 16px}.examples a{border:1px solid #2e6b34;border-radius:999px;padding:8px 14px;text-decoration:none;font-size:14px;background:#fff}
.result{border:1px solid #d5ddd5;border-radius:8px;padding:14px 16px;margin:12px 0;background:#fff}.result a{font-weight:700;text-decoration:none;font-size:17px;line-height:1.5;display:inline-block;padding:2px 0}.result .cat{display:inline-block;background:#eef5ee;border:1px solid #cfe0cf;color:#2e6b34;border-radius:999px;padding:1px 10px;font-size:12px;margin:4px 0 6px}.result p{margin:4px 0}
footer.site{border-top:1px solid #d5ddd5;padding:16px;font-size:13px;color:#66736a;text-align:center}.faq h3{margin-bottom:4px}.src{font-size:14px}
nav.breadcrumb{font-size:13px;color:#66736a;margin:4px 0 8px}nav.breadcrumb ol{display:flex;flex-wrap:wrap;gap:4px;list-style:none;margin:0;padding:0}nav.breadcrumb li+li:before{content:"›";margin-right:4px;color:#98a69b}nav.breadcrumb a{text-decoration:none}nav.breadcrumb [aria-current="page"]{color:#4c5a50}
nav.toc{background:#fff;border:1px solid #d5ddd5;border-radius:8px;padding:12px 16px;margin:16px 0}nav.toc b{display:block;margin-bottom:4px}nav.toc ol{margin:0;padding-left:22px}nav.toc li{margin:2px 0}nav.toc a{text-decoration:none}
.card.next{border:2px solid #2e6b34;background:#eef5ee}.next-badge{display:inline-block;background:#2e6b34;color:#fff;font-size:12px;font-weight:700;border-radius:4px;padding:1px 8px;margin-bottom:6px}
details.src-fold{border:1px solid #d5ddd5;border-radius:8px;background:#fff;padding:12px 16px;margin:28px 0}details.src-fold summary{font-weight:700;cursor:pointer;min-height:44px;display:flex;align-items:center}
"""


def esc(s):
    return html.escape(s, quote=True)


# --- 出口（アフィリエイト枠）：articles.py の各記事の任意キー "exit" を描画する ---
# 許可する ASP と、URL のホストの対応。許可リストに無い ASP・ホストの不一致・確認日なしはビルドを落とす。
EXIT_ASP_HOSTS = {
    "amazon": "www.amazon.co.jp",
    "rakuten": "hb.afl.rakuten.co.jp",
    "moshimo": "af.moshimo.com",
    "a8": "px.a8.net",
    "afb": "www.afi-b.com",
    "eclick": None,       # ホストは提携リンク発行後に確定するため、許可リストのみで判定
    "accesstrade": None,  # 同上
}
EXIT_HEADS = {
    "goods": "対処で使う道具・資材",
    "service": "自分で対処するのが難しいとき",
}


def _check_exit_link(slug, url, asp):
    from urllib.parse import urlparse
    if asp not in EXIT_ASP_HOSTS:
        raise ValueError(f"{slug}: exit の asp が許可リストにありません: {asp}")
    if not url.startswith("https://"):
        raise ValueError(f"{slug}: exit の url は https で始めてください: {url}")
    host = EXIT_ASP_HOSTS[asp]
    if host and urlparse(url).netloc != host:
        raise ValueError(f"{slug}: exit の url のホストが asp={asp} と一致しません: {url}")
    if asp == "amazon" and "tag=aishinchaku-22" not in url:
        raise ValueError(f"{slug}: Amazon リンクに tag=aishinchaku-22 がありません: {url}")


def render_exit(a):
    """記事の exit キーを「次の一手」枠として描画する。無い記事では空文字（従来どおり）。"""
    ex = a.get("exit")
    if not ex:
        return ""
    slug = a["slug"]
    if ex.get("type") not in EXIT_HEADS:
        raise ValueError(f"{slug}: exit.type は goods / service のいずれかにしてください")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", ex.get("checked", "")):
        raise ValueError(f"{slug}: exit.checked（確認日 YYYY-MM-DD）がありません")
    links = []
    if ex["type"] == "goods":
        items = ex.get("items") or []
        if not 1 <= len(items) <= 3:
            raise ValueError(f"{slug}: exit.items は1〜3点にしてください（現在 {len(items)} 点）")
        links = [(i["label"], i["url"], i["asp"], i.get("price_note", "")) for i in items]
    else:
        links = [(ex["label"], ex["url"], ex["asp"], "")]
    lis = []
    for label, url, asp, price_note in links:
        _check_exit_link(slug, url, asp)
        pn = f'<span class="figcap">（{esc(price_note)}）</span>' if price_note else ""
        lis.append(
            f'<li><a href="{esc(url)}" rel="sponsored nofollow noopener" target="_blank" '
            f'data-exit="{slug}:{asp}">{esc(label)}</a>{pn}</li>')
    note = f'<p>{esc(ex["note"])}</p>' if ex.get("note") else ""
    return f"""
<div class="exit"><p class="exit-head"><span class="pr-badge">PR（広告）</span>{EXIT_HEADS[ex["type"]]}</p>
{note}<ul>{''.join(lis)}</ul>
<p class="figcap">リンク先は販売ページです。価格・在庫は販売ページでご確認ください（リンク確認日：{esc(ex["checked"])}）</p></div>
"""


ORG = {"@type": "Organization", "name": SITE_NAME, "url": BASE + "/"}


def ld_scripts(objs):
    if not objs:
        return ""
    return "".join(
        f'<script type="application/ld+json">{json.dumps(o, ensure_ascii=False)}</script>'
        for o in objs)


def breadcrumb(items):
    """items: [(name, path), ...]（最後は path=None で現在ページ）"""
    els = []
    for i, (name, path) in enumerate(items, 1):
        el = {"@type": "ListItem", "position": i, "name": name}
        if path:
            el["item"] = BASE + path
        els.append(el)
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": els}


def visible_breadcrumb(items):
    """items: [(name, path), ...]（最後は path=None で現在ページ）。構造化データの breadcrumb() と同じ並びを画面にも出す。"""
    lis = []
    for name, path in items:
        if path:
            lis.append(f'<li><a href="{esc(path)}">{esc(name)}</a></li>')
        else:
            lis.append(f'<li aria-current="page">{esc(name)}</li>')
    return f'<nav class="breadcrumb" aria-label="パンくずリスト"><ol>{"".join(lis)}</ol></nav>'


def add_h2_ids(body_html):
    """本文の h2 に sec-1, sec-2, ... の id を振り、(加工後HTML, [(id, 見出しテキスト)]) を返す。"""
    heads = []

    def repl(m):
        hid = f"sec-{len(heads) + 1}"
        heads.append((hid, strip_tags(m.group(1))))
        return f'<h2 id="{hid}">{m.group(1)}</h2>'

    return re.sub(r"<h2>(.*?)</h2>", repl, body_html, flags=re.S), heads


def toc_nav(heads):
    """heads: [(id, label)] を目次にする。見出しが2件未満なら出さない。"""
    if len(heads) < 2:
        return ""
    items = "".join(f'<li><a href="#{esc(hid)}">{esc(label)}</a></li>' for hid, label in heads)
    return f'<nav class="toc" aria-label="目次"><b>目次</b><ol>{items}</ol></nav>'


# 関連記事の自動提示（UIバッチB、2026-12-27）：本文の事実は変えず、カテゴリ・症状・
# slug の植物名トークンの近さだけで並べる。農薬製品名などの新規事実は出さない。
_RELATED_STOP_TOKENS = {"jiki", "leaf", "fruit", "fail", "denai", "tsukanai", "guide"}


def related_articles(a, limit=4):
    """本文・after_exit で既にリンク済みの記事を除き、近い記事を limit 件返す。"""
    linked = set(re.findall(r'href="/guide/([^"]+)/"', a["body"] + a.get("after_exit", "")))
    a_tokens = set(a["slug"].split("-")) - _RELATED_STOP_TOKENS
    a_plant = a["slug"].split("-")[0]
    scored = []
    for i, b in enumerate(ARTICLES):
        if b["slug"] == a["slug"] or b["slug"] in linked:
            continue
        score = 0
        if b["slug"].split("-")[0] == a_plant:
            score += 10
        score += 2 * len(a_tokens & (set(b["slug"].split("-")) - _RELATED_STOP_TOKENS))
        if b["cat"] == a["cat"]:
            score += 4
        score += 2 * len(set(a["symptoms"]) & set(b["symptoms"]))
        if a["symptoms"] and b["symptoms"] and a["symptoms"][0] == b["symptoms"][0]:
            score += 1
        scored.append((-score, i, b))
    scored.sort(key=lambda x: (x[0], x[1]))
    return [b for _, _, b in scored[:limit]]


def related_section(a):
    """関連記事（先頭1件は「次に読む」として強調）。"""
    rel = related_articles(a)
    if not rel:
        return ""
    cards = []
    for i, b in enumerate(rel):
        sym_names = "・".join(SYMPTOMS[s]["name"] for s in b["symptoms"])
        meta = f'<p class="figcap">{esc(CATEGORIES[b["cat"]]["name"])}｜症状：{esc(sym_names)}</p>'
        if i == 0:
            cards.append(
                f'<div class="card next"><span class="next-badge">次に読む</span><br>'
                f'<a href="/guide/{b["slug"]}/">{esc(b["h1"])}</a>{meta}<p>{esc(b["desc"])}</p></div>')
        else:
            cards.append(
                f'<div class="card"><a href="/guide/{b["slug"]}/">{esc(b["h1"])}</a>{meta}<p>{esc(b["desc"])}</p></div>')
    return f'<h2 id="related">関連記事</h2>{"".join(cards)}'


def strip_tags(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s)).strip()


def extract_tables(a):
    """記事本文の切り分け表（table.cmp）を構造化データとして取り出す。"""
    out = []
    for t in re.findall(r'<table class="cmp">(.*?)</table>', a["body"], re.S):
        head = re.search(r"<thead>(.*?)</thead>", t, re.S)
        headers = [strip_tags(x) for x in re.findall(r"<th>(.*?)</th>", head.group(1), re.S)] if head else []
        rows = []
        body = re.search(r"<tbody>(.*?)</tbody>", t, re.S)
        scope = body.group(1) if body else t
        for tr in re.findall(r"<tr>(.*?)</tr>", scope, re.S):
            cells = [strip_tags(x) for x in re.findall(r"<td>(.*?)</td>", tr, re.S)]
            if cells:
                rows.append(dict(zip(headers, cells)) if headers and len(headers) == len(cells) else cells)
        out.append({"headers": headers, "rows": rows})
    return out


def ga_tag():
    if not GA4_ID:
        return "<!-- GA4: 測定IDは未設定（README の手順で差し込む） -->"
    return (
        f'<script async src="https://www.googletagmanager.com/gtag/js?id={GA4_ID}"></script>'
        f"<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments)}}"
        f"gtag('js',new Date());gtag('config','{GA4_ID}');</script>"
    )


def page(path, title, body, desc="", ld=None):
    url = BASE + path
    gsc = f'<meta name="google-site-verification" content="{GSC_VERIFICATION}">' if GSC_VERIFICATION else ""
    if BING_VERIFICATION:
        gsc += f'<meta name="msvalidate.01" content="{BING_VERIFICATION}">'  # Bing 所有権確認
    doc = f"""<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title><meta name="description" content="{esc(desc)}"><link rel="canonical" href="{url}">
{gsc}{ga_tag()}{ld_scripts(ld)}
<style>{CSS}</style></head>
<body>
<header class="site"><a href="/">{SITE_NAME}</a><span class="tag">園芸・家庭菜園のトラブル解決（症状から探せる）</span><form class="search" action="/search/" method="get" role="search"><input type="search" name="q" placeholder="症状・野菜の名前で探す（例：うどんこ病）" aria-label="サイト内検索"><button type="submit">検索</button></form></header>
<main>
{body}
</main>
<footer class="site">{SITE_NAME}｜病害の確定診断はできません。判断に迷う場合は地域の病害虫防除所・JAにご相談ください。<br>当サイトはアフィリエイトプログラムに参加しています。広告にあたるリンクには「PR（広告）」と表示します。<br><a href="/contact/">お問い合わせ</a>｜<a href="/privacy/">プライバシーポリシー</a></footer>
</body></html>
"""
    dest = OUT / path.strip("/")
    if path == "/":
        dest = OUT
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "index.html").write_text(doc, encoding="utf-8")
    return path


def article_card(a):
    return f'<div class="card"><a href="/guide/{a["slug"]}/">{esc(a["h1"])}</a><p>{esc(a["desc"])}</p></div>'


def hub_nav():
    cats = "".join(f'<a href="/category/{k}/">{esc(v["name"])}</a>' for k, v in CATEGORIES.items())
    syms = "".join(f'<a href="/symptom/{k}/">{esc(v["name"])}</a>' for k, v in SYMPTOMS.items())
    return f"<h2>対象から探す</h2><nav class=\"hubs\">{cats}</nav><h2>症状から探す</h2><nav class=\"hubs\">{syms}</nav>"


# --- 一覧のグループ化・ジャンプ（UIバッチA、2026-12-27） ---
# トップ・カテゴリ・症状の一覧だけを対象にする。記事テンプレートと共通CSSは変えない
# （計測中ページの表示に波及させないため、新規クラスも足さず既存クラスで組む）。

def cat_items(key):
    return [a for a in ARTICLES if a["cat"] == key]


def sym_items(key):
    return [a for a in ARTICLES if key in a["symptoms"]]


def jump_nav(links):
    """links: [(href, label, count)] を件数つきのジャンプリンク列にする。"""
    items = "".join(f'<a href="{esc(href)}">{esc(label)}（{count}件）</a>'
                    for href, label, count in links)
    return f'<nav class="hubs" aria-label="ページ内・一覧へのジャンプ">{items}</nav>'


def hub_links(kind, exclude=None):
    """カテゴリ／症状ハブへの件数つきリンク。kind は category / symptom。"""
    src = CATEGORIES if kind == "category" else SYMPTOMS
    count = cat_items if kind == "category" else sym_items
    return [(f"/{kind}/{k}/", v["name"], len(count(k)))
            for k, v in src.items() if k != exclude]


def item_list_ld(items, name):
    return {"@context": "https://schema.org", "@type": "ItemList", "name": name,
            "numberOfItems": len(items),
            "itemListElement": [
                {"@type": "ListItem", "position": i, "name": a["h1"],
                 "url": f'{BASE}/guide/{a["slug"]}/'}
                for i, a in enumerate(items, 1)]}


def grouped_sections(groups):
    """groups: [(anchor_id, heading, items)] を見出し＋カード列にする。空グループは出さない。"""
    out = []
    for anchor, heading, items in groups:
        if not items:
            continue
        cards = "".join(article_card(a) for a in items)
        out.append(f'<h2 id="{esc(anchor)}">{esc(heading)}（{len(items)}件）</h2>{cards}')
    return "".join(out)


TOP_EXCERPT_PER_CATEGORY = 6


def build_top():
    total = len(ARTICLES)
    jump = [(f"#cat-{k}", v["name"], len(cat_items(k))) for k, v in CATEGORIES.items()]
    sections = []
    for k, v in CATEGORIES.items():
        items = cat_items(k)
        cards = "".join(article_card(a) for a in items[:TOP_EXCERPT_PER_CATEGORY])
        sections.append(
            f'<h3 id="cat-{k}">{esc(v["name"])}（{len(items)}件）</h3>{cards}'
            f'<p><a href="/category/{k}/">{esc(v["name"])}の全{len(items)}件を見る →</a></p>')
    body = f"""
<h1>園芸・家庭菜園のトラブル解決</h1>
<p class="lead">症状から原因の切り分けと対処を探せるサイトです（全{total}記事）。病害の同定は断定せず、見分け方と相談先まで案内します。</p>
<h2>探し方</h2>
<ul>
<li><a href="#symptoms">症状から探す</a>：葉・実・株全体・害虫の様子から</li>
<li><a href="#categories">対象から探す</a>：野菜・観葉植物・果樹・庭木・花・バラから</li>
<li><a href="/search/">キーワードで探す</a>：植物名・症状・病名の一部で検索</li>
<li><a href="/data/">データで使う</a>：切り分け表のCSV・JSON（出典明記で再利用可）</li>
</ul>
<h2 id="symptoms">症状から探す</h2>
{jump_nav(hub_links("symptom"))}
<h2 id="categories">対象から探す</h2>
{jump_nav(hub_links("category"))}
<h2>カテゴリ別記事（抜粋）</h2>
<p>各カテゴリの代表記事を{TOP_EXCERPT_PER_CATEGORY}件ずつ載せています。全記事はカテゴリの一覧ページで、主な症状別に分けて掲載しています。</p>
{jump_nav(jump)}
{''.join(sections)}
<h2>公開データ</h2>
<p>各記事の「原因の切り分け表」を、CSV・JSONのデータとして公開しています。再利用の条件と引用のしかたは<a href="/data/">公開データのページ</a>にまとめています。</p>
"""
    ld = [
        {"@context": "https://schema.org", "@type": "WebSite", "name": SITE_NAME, "url": BASE + "/"},
        {"@context": "https://schema.org", **ORG},
    ]
    path = page("/", f"{SITE_NAME}｜園芸・家庭菜園のトラブル解決", body,
                "園芸・家庭菜園のトラブルを症状から探せるサイト。野菜・観葉植物・果樹・庭木・花バラの症状の見分け方と対処を、一次情報を確認してまとめます。",
                ld)
    return path, max(a["checked"] for a in ARTICLES)


def build_category(key):
    c = CATEGORIES[key]
    items = cat_items(key)
    # 主な症状（symptoms の先頭）で分類し、各記事は1回だけ載せる（件数の合計＝カテゴリ総数）
    groups = [(f"sym-{sk}", sv["name"],
               [a for a in items if a["symptoms"] and a["symptoms"][0] == sk])
              for sk, sv in SYMPTOMS.items()]
    jump = [(f"#{anchor}", heading, len(g)) for anchor, heading, g in groups if g]
    body = f"""
{visible_breadcrumb([("トップ", "/"), (c["name"], None)])}
<h1>{esc(c['name'])}のトラブル</h1>
<p class="lead">{esc(c['desc'])}全{len(items)}件を、主な症状別に分けています。</p>
{jump_nav(jump)}
{grouped_sections(groups) or "<p>記事は準備中です。</p>"}
<h2>他の対象から探す</h2>
{jump_nav(hub_links("category", exclude=key))}
<h2>症状から探す</h2>
{jump_nav(hub_links("symptom"))}
"""
    ld = [breadcrumb([("トップ", "/"), (c["name"], None)]),
          item_list_ld(items, f'{c["name"]}のトラブル記事一覧')]
    path = page(f"/category/{key}/", f'{c["name"]}のトラブル｜{SITE_NAME}',
                body, c["desc"], ld)
    return path, max((a["checked"] for a in items), default=max(a["checked"] for a in ARTICLES))


def build_symptom(key):
    s = SYMPTOMS[key]
    items = sym_items(key)
    groups = [(f"cat-{ck}", cv["name"], [a for a in items if a["cat"] == ck])
              for ck, cv in CATEGORIES.items()]
    jump = [(f"#{anchor}", heading, len(g)) for anchor, heading, g in groups if g]
    body = f"""
{visible_breadcrumb([("トップ", "/"), (s["name"], None)])}
<h1>{esc(s['name'])}</h1>
<p class="lead">{esc(s['desc'])}全{len(items)}件を、対象（カテゴリ）別に分けています。</p>
{jump_nav(jump)}
{grouped_sections(groups) or "<p>記事は準備中です。</p>"}
<h2>他の症状から探す</h2>
{jump_nav(hub_links("symptom", exclude=key))}
<h2>対象から探す</h2>
{jump_nav(hub_links("category"))}
"""
    ld = [breadcrumb([("トップ", "/"), (s["name"], None)]),
          item_list_ld(items, f'{s["name"]}の記事一覧')]
    title = f'{s["name"]}｜{SITE_NAME}'
    desc = s["desc"]
    if key == "kabu":
        # 検索意図語（しおれる・枯れる）をtitle/descに出す（2026-12-28）。
        # SYMPTOMSのname/descはパンくず・llms.txt等に波及するため変えず、ここだけ上書きする。件数は動的値。
        title = f"植物が急にしおれる・枯れる原因｜株全体の異変から探す｜{SITE_NAME}"
        desc = (f"植物が急にしおれる、枯れる、育たないなど株全体の異変{len(items)}件を対象別に整理しました。"
                "水切れ・根腐れ・土壌病害など、症状から原因の切り分け記事を探せます。")
    path = page(f"/symptom/{key}/", title, body, desc, ld)
    return path, max((a["checked"] for a in items), default=max(a["checked"] for a in ARTICLES))


# 冒頭PR表記：広告（exit枠）掲載記事だけ、タイトル（h1）直下に1行入れる（ステマ規制の分かりやすさ対応、2026-12-16）。
# 計測対象記事も除外しない（2026-12-16是正：リンク近傍PR＋フッターのみではファーストビュー表示として不十分と判断し、法令・ASP規約を計測より優先）。


def pr_notice(a):
    if not a.get("exit") and "sponsored" not in a["body"] and "sponsored" not in a.get("after_exit", ""):
        return ""
    return '<p class="figcap">当ページには広告（PR）が含まれます</p>\n'


def build_article(a):
    if len(a["faq"]) > 5:
        raise ValueError(f'{a["slug"]}: FAQ は5件まで（現在 {len(a["faq"])} 件）')
    faq = "".join(f'<h3>Q. {esc(f["q"])}</h3><p>{esc(f["a"])}</p>' for f in a["faq"])
    srcs = []
    for s in a["sources"]:
        if s["url"]:
            srcs.append(f'<li><a href="{esc(s["url"])}" rel="nofollow noopener" target="_blank">{esc(s["label"])}</a></li>')
        else:
            srcs.append(f"<li>{esc(s['label'])}</li>")
    cat = CATEGORIES[a["cat"]]
    sym_links = "・".join(
        f'<a href="/symptom/{s}/">{esc(SYMPTOMS[s]["name"])}</a>' for s in a["symptoms"])
    # 目次：本文 h2（自動生成）＋末尾の関連記事・FAQ・出典。末尾の並びは
    # 関連記事 → FAQ → 出典・確認日（折りたたみ）。更新履歴のデータは無いため、
    # 最終確認日（checked）を出典とあわせて折りたたみ内に示す（UIバッチB、2026-12-27）。
    body_html, heads = add_h2_ids(a["body"])
    related = related_section(a)
    toc_heads = heads + ([("related", "関連記事")] if related else []) + [
        ("faq", "よくある質問"), ("sources", "出典・確認日")]
    body = f"""
{visible_breadcrumb([("トップ", "/"), (cat['name'], f"/category/{a['cat']}/"), (a["h1"], None)])}
<p class="figcap">症状：{sym_links}</p>
<h1>{esc(a["h1"])}</h1>
{pr_notice(a)}<p class="lead">{esc(a["lead"])}</p>
<div class="conclusion"><b>結論</b>{esc(a["conclusion"])}</div>
{toc_nav(toc_heads)}
{body_html}
{render_exit(a)}{a.get("after_exit", "")}{related}
<div class="faq"><h2 id="faq">よくある質問</h2>{faq}</div>
<details class="src-fold" id="sources"><summary>出典・確認日（最終確認：{esc(a["checked"])}）</summary>
<ul class="src">{''.join(srcs)}</ul>
<p class="figcap">確認日：{esc(a["checked"])}（確認できた範囲だけを書いています）</p>
</details>
"""
    url = f'{BASE}/guide/{a["slug"]}/'
    art = {"@context": "https://schema.org", "@type": "Article",
           "headline": a["h1"], "description": a["desc"], "url": url,
           "mainEntityOfPage": url, "dateModified": a["checked"],
           "author": ORG, "publisher": ORG}
    img = re.search(r'<img src="(/assets/[^"]+)"', a["body"])
    if img:
        art["image"] = BASE + img.group(1)
    ld = [art, breadcrumb([("トップ", "/"), (cat["name"], f'/category/{a["cat"]}/'), (a["h1"], None)])]
    if a["faq"]:
        ld.append({"@context": "https://schema.org", "@type": "FAQPage",
                   "mainEntity": [{"@type": "Question", "name": f["q"],
                                   "acceptedAnswer": {"@type": "Answer", "text": f["a"]}}
                                  for f in a["faq"]]})
    return page(f'/guide/{a["slug"]}/', a["title"], body, a["desc"], ld)


def build_data():
    """各記事の切り分け表を CSV / JSON で公開し、案内ページ（引用ガイド付き）を出す。"""
    records = []
    for a in ARTICLES:
        tables = extract_tables(a)
        records.append({
            "slug": a["slug"],
            "title": a["h1"],
            "url": f'{BASE}/guide/{a["slug"]}/',
            "category": CATEGORIES[a["cat"]]["name"],
            "symptoms": [SYMPTOMS[s]["name"] for s in a["symptoms"]],
            "checked": a["checked"],
            "sources": [s["url"] for s in a["sources"] if s["url"]],
            "tables": tables,
        })
    updated = max(a["checked"] for a in ARTICLES)
    data_dir = OUT / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "name": "園芸クリニック 症状の切り分けデータ",
        "description": "園芸・家庭菜園の症状について、様子から原因の候補と判別点を整理した切り分け表のデータ。各記事の一次情報の確認日つき。",
        "url": f"{BASE}/data/",
        "updated": updated,
        "publisher": SITE_NAME,
        "articles": records,
    }
    (data_dir / "symptoms.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["記事slug", "記事タイトル", "記事URL", "カテゴリ", "症状", "列1見出し", "列1", "列2見出し", "列2", "列3見出し", "列3", "確認日"])
    for r in records:
        for t in r["tables"]:
            hs = t["headers"]
            for row in t["rows"]:
                cells = [row.get(h, "") for h in hs] if isinstance(row, dict) else list(row)
                cells = (cells + ["", "", ""])[:3]
                h3 = (hs + ["", "", ""])[:3]
                w.writerow([r["slug"], r["title"], r["url"], r["category"], "・".join(r["symptoms"]),
                            h3[0], cells[0], h3[1], cells[1], h3[2], cells[2], r["checked"]])
    (data_dir / "symptoms.csv").write_text(buf.getvalue(), encoding="utf-8")

    n_rows = sum(len(t["rows"]) for r in records for t in r["tables"])
    body = f"""
{visible_breadcrumb([("トップ", "/"), ("公開データ", None)])}
<h1>公開データ｜症状の切り分け表（CSV・JSON）</h1>
<p class="lead">園芸クリニックの各記事に入れている「原因の切り分け表」を、機械で読みやすいデータとして公開しています。症状の様子から、原因の候補と判別点を引ける形です。</p>
<h2>ダウンロード</h2>
<ul>
<li><a href="/data/symptoms.json">symptoms.json</a>（記事ごと・表の見出しと行をそのまま構造化）</li>
<li><a href="/data/symptoms.csv">symptoms.csv</a>（1行＝切り分け表の1行に平たくしたもの）</li>
</ul>
<p>収録：記事 {len(records)} 本・切り分け {n_rows} 行（{esc(updated)} 時点）。各レコードに、記事URL・カテゴリ・症状・一次情報の確認日・出典URLを含みます。</p>
<h2>再利用と引用について</h2>
<p>出典として「園芸クリニック（engei-clinic.com）」と記事またはこのページへのリンクを明記いただければ、事前の連絡なしで引用・再利用できます。内容は一次情報（メーカー・自治体・研究機関の公開資料）を確認して整理したものですが、病害の確定診断には使えません。利用する際は、各記事の出典と確認日もあわせてご確認ください。</p>
<h2>データの作り方</h2>
<p>各記事の切り分け表をそのまま機械可読化したものです。表の見出し（例：様子／候補／判別点）は記事ごとに異なる場合があるため、CSV では見出し名も列に入れています。記事を更新すると、このデータも同じ内容に更新されます。</p>
"""
    ld = [
        {"@context": "https://schema.org", "@type": "Dataset",
         "name": "園芸クリニック 症状の切り分けデータ",
         "description": payload["description"], "url": f"{BASE}/data/",
         "dateModified": updated, "creator": ORG,
         "license": "https://creativecommons.org/licenses/by/4.0/",
         "distribution": [
             {"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": f"{BASE}/data/symptoms.json"},
             {"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": f"{BASE}/data/symptoms.csv"}]},
        breadcrumb([("トップ", "/"), ("公開データ", None)]),
    ]
    return page("/data/", f"公開データ｜{SITE_NAME}", body,
                "園芸クリニックの切り分け表をCSV・JSONで公開。症状の様子・原因の候補・判別点を、確認日と出典つきで再利用できます。", ld), updated


def build_llms():
    """llms.txt：カテゴリ見出しで分割し、記事行はタイトル・URL・確認日だけに圧縮する
    （説明文は各記事ページと /data/ の JSON にあるため、ここでは重複させない）。"""
    lines = [
        f"# {SITE_NAME}",
        "",
        f"> 園芸・家庭菜園のトラブルを、症状から原因の切り分けと対処を探せるサイトです（全{len(ARTICLES)}記事）。病害の同定は断定せず、メーカー・自治体・研究機関などの一次情報を確認して書いています。各記事に出典と確認日を載せています。更新日 {max(a['checked'] for a in ARTICLES)}。",
        "",
        "## 主要ページ",
        f"- [トップ]({BASE}/): 症状別・対象別の入口とカテゴリ別記事の抜粋",
        f"- [サイト内検索]({BASE}/search/): 植物名・症状・病名の一部で探す",
        f"- [公開データ（切り分け表 CSV・JSON）]({BASE}/data/): 各記事の切り分け表を機械可読データで公開。出典明記で再利用可。",
        "",
        "## 症状から探す",
    ]
    for k, v in SYMPTOMS.items():
        lines.append(f'- [{v["name"]}（{len(sym_items(k))}件）]({BASE}/symptom/{k}/): {v["desc"]}')
    for k, v in CATEGORIES.items():
        items = cat_items(k)
        lines += ["", f'## 記事：{v["name"]}（{len(items)}件）',
                  f'- [{v["name"]}のトラブル一覧]({BASE}/category/{k}/): {v["desc"]}']
        for a in items:
            lines.append(f'- [{a["h1"]}]({BASE}/guide/{a["slug"]}/)（確認日 {a["checked"]}）')
    lines.append("")
    return "\n".join(lines)


# --- サイト内検索（外部サービスなし。ビルド時に JSON インデックスを生成し、/search/ の JS が部分一致で探す） ---
SEARCH_JS = r"""
(function(){
  var input=document.getElementById('q'),box=document.getElementById('results'),status=document.getElementById('status');
  var index=null;
  function norm(s){return (s||'').toLowerCase().replace(/[ァ-ヶ]/g,function(c){return String.fromCharCode(c.charCodeAt(0)-0x60);});}
  function tokens(q){return norm(q).split(/[\s　]+/).filter(Boolean);}
  function search(q){
    if(!index)return;
    var ts=tokens(q);
    box.innerHTML='';
    if(!ts.length){status.textContent='キーワードを入力すると、記事とカテゴリ・症状のページから探します。';return;}
    var hits=[];
    index.forEach(function(e){
      var title=norm(e.t),meta=norm(e.c),hay=norm(e.t+' '+e.c+' '+e.d+' '+e.x),score=0,ok=true;
      ts.forEach(function(t){
        if(hay.indexOf(t)<0){ok=false;return;}
        score+=1;
        if(title.indexOf(t)>=0)score+=3;
        if(meta.indexOf(t)>=0)score+=2;
      });
      if(ok)hits.push({e:e,score:score});
    });
    hits.sort(function(a,b){return b.score-a.score;});
    if(!hits.length){
      status.textContent='「'+q+'」に合う記事は見つかりませんでした。';
      var p=document.createElement('p');
      var a=document.createElement('a');a.href='/';a.textContent='トップ';
      p.appendChild(document.createTextNode('症状や野菜の名前を短くして（例：うどんこ、トマト 葉）もう一度お試しください。カテゴリや症状からは'));
      p.appendChild(a);
      p.appendChild(document.createTextNode('で探せます。'));
      box.appendChild(p);
      return;
    }
    status.textContent=hits.length+'件見つかりました。';
    hits.slice(0,30).forEach(function(h){
      var d=document.createElement('div');d.className='result';
      var a=document.createElement('a');a.href=h.e.u;a.textContent=h.e.t;
      var br=document.createElement('br');
      var m=document.createElement('span');m.className='cat';m.textContent=h.e.c;
      var p=document.createElement('p');p.textContent=h.e.d;
      d.appendChild(a);d.appendChild(br);d.appendChild(m);d.appendChild(p);box.appendChild(d);
    });
  }
  var params=new URLSearchParams(location.search);
  if(params.get('q'))input.value=params.get('q');
  fetch('/search-index.json').then(function(r){return r.json();}).then(function(d){index=d;search(input.value);}).catch(function(){status.textContent='検索データを読み込めませんでした。時間をおいて再度お試しください。';});
  var timer=null;
  input.addEventListener('input',function(){clearTimeout(timer);timer=setTimeout(function(){search(input.value);},200);});
  document.getElementById('search-form').addEventListener('submit',function(ev){ev.preventDefault();search(input.value);});
})();
"""


def build_search_index():
    """検索インデックス（/search-index.json）を生成する。記事＋カテゴリ／症状ハブが対象。"""
    entries = []
    for a in ARTICLES:
        cat = CATEGORIES[a["cat"]]["name"]
        syms = "・".join(SYMPTOMS[s]["name"] for s in a["symptoms"])
        faq_q = " ".join(f["q"] for f in a["faq"])
        entries.append({
            "u": f'/guide/{a["slug"]}/',
            "t": a["h1"],
            "c": f"{cat}｜症状：{syms}",
            "d": a["desc"],
            "x": f'{a["lead"]} {a["conclusion"]} {faq_q} {strip_tags(a["body"])[:800]}',
        })
    for k, v in CATEGORIES.items():
        entries.append({"u": f"/category/{k}/", "t": f'{v["name"]}のトラブル',
                        "c": "カテゴリから探す", "d": v["desc"], "x": v["desc"]})
    for k, v in SYMPTOMS.items():
        entries.append({"u": f"/symptom/{k}/", "t": v["name"],
                        "c": "症状から探す", "d": v["desc"], "x": v["desc"]})
    (OUT / "search-index.json").write_text(
        json.dumps(entries, ensure_ascii=False) + "\n", encoding="utf-8")
    return len(entries)


def build_search_page():
    body = f"""
<h1>サイト内検索</h1>
<p class="lead">症状・野菜や花の名前・病名の一部を入力すると、記事とカテゴリ・症状のページから探せます（例：うどんこ、トマト 葉）。</p>
<form class="search-form" id="search-form" action="/search/" method="get" role="search">
<input type="search" id="q" name="q" placeholder="キーワードを入力" aria-label="サイト内検索">
<button type="submit">検索</button>
</form>
<div class="examples"><a href="/search/?q=%E3%81%86%E3%81%A9%E3%82%93%E3%81%93%E7%97%85">うどんこ病</a><a href="/search/?q=%E3%83%88%E3%83%9E%E3%83%88%20%E8%91%89">トマト 葉</a><a href="/search/?q=%E8%91%89%20%E9%BB%84%E8%89%B2">葉 黄色</a><a href="/search/?q=%E3%82%A2%E3%83%96%E3%83%A9%E3%83%A0%E3%82%B7">アブラムシ</a><a href="/search/?q=%E5%89%AA%E5%AE%9A">剪定</a></div>
<p id="status" class="search-status" aria-live="polite"></p>
<div id="results"></div>
<script>{SEARCH_JS}</script>
"""
    # 検索ページ自体は sitemap に載せない（page() の戻り値を urls に足さない）
    return page("/search/", f"サイト内検索｜{SITE_NAME}", body,
                "園芸クリニックのサイト内検索。症状・作物名・病名の一部から記事を探せます。")


# Instagram プロフィールからの着地ページに使う記事（冬・室内・ベランダ向け）
INSTAGRAM_LANDING_SLUGS = [
    "kannyou-kobae",          # 観葉植物のコバエ
    "kannyou-leaf-fall",      # 観葉植物の葉が落ちる
    "pansy-hana-sukanai",     # パンジー・ビオラの花が少ない
    "cyclamen-shiore",        # シクラメンがしおれる
    "planter-tsuchi-sairiyou",  # プランターの土の再利用
    "fuyugakoi",              # 冬囲い
]


def build_instagram_landing():
    """Instagram プロフィールリンクの着地ページ（/instagram/）。

    SNS の投稿で触れた「症状の切り分け」の詳しい版へ案内する最小の受け皿。
    検索ページと同様、sitemap には載せない（page() の戻り値を urls に足さない）。
    流入の分離計測は、プロフィール側リンクの UTM パラメータで行う。
    """
    by_slug = {a["slug"]: a for a in ARTICLES}
    cards = "".join(article_card(by_slug[s]) for s in INSTAGRAM_LANDING_SLUGS if s in by_slug)
    ld = [breadcrumb([("トップ", "/"), ("Instagramから来た方へ", None)])]
    body = f"""
{visible_breadcrumb([("トップ", "/"), ("Instagramから来た方へ", None)])}
<h1>Instagramから来た方へ</h1>
<p class="lead">ベランダ園芸クリニック（Instagram）の投稿で触れた内容を、症状から切り分けて詳しく読めるようにまとめた入口です。投稿は図解（カルーセル）で要点だけに絞っているため、見分け方の手順と切り分け表の詳しい版はこちらの記事に置いています。</p>
<div class="conclusion"><b>今やること</b>
1. 気になる様子が「葉」「実」「株全体」「害虫」のどれに近いかで、症状から探す<br>
2. 植物の種類が分かっている場合は、対象（カテゴリ）から探す<br>
3. 写真だけでは判別できない場合は、記事の案内に沿って地域の病害虫防除所・JA・園芸店に相談する</div>
{hub_nav()}
<h2>冬と室内の困りごと（投稿とあわせて読める記事）</h2>
{cards}
<h2>農薬・薬剤の扱いについて</h2>
<p>このサイトとInstagramでは、農薬・薬剤は公式ラベルの範囲でだけ具体的に書きます。製品名を出す場合は、対象の植物と症状に登録があることを確認できたものに限ります。登録の確認が取れないものは紹介しません。</p>
<div class="faq"><h2>よくある質問</h2>
<h3>投稿で紹介された切り分け表やチェックリストの詳しい版はどこで読めますか。</h3>
<p>投稿で触れたテーマに近い記事を、このページとトップページの一覧から探せます。サイト内検索で植物名や症状の一部（例：コバエ、葉 黄色）を入力しても探せます。</p>
<h3>うちの植物の病名を判定してもらえますか。</h3>
<p>このサイトでは病害の確定診断はできません。記事の切り分け表で候補を絞るところまでを案内し、判別できない場合の相談先（地域の病害虫防除所・JA・園芸店）を示しています。</p>
<h3>Instagramの投稿はどのくらいの頻度ですか。</h3>
<p>週5本を目安に、症状の切り分け方や資材の選び方を、図解カルーセルで投稿しています。</p></div>
<p class="src">このページの内容確認日：2026年12月9日</p>
"""
    return page("/instagram/", f"Instagramから来た方へ｜{SITE_NAME}", body,
                "園芸クリニックのInstagram（ベランダ園芸クリニック）から来た方への入口。症状の切り分け表と、冬・室内・ベランダの困りごと記事へ案内します。",
                ld)


# --- お問い合わせ・プライバシーポリシー（2026-12-24 追加） ---
# 連絡先は ai-shinchaku.com/contact/ と同じ形式・同じアドレス（新規に作らない）。
CONTACT_MAIL_JS = r"""
(function(){
  var el=document.getElementById('contact-mail');
  if(!el)return;
  var addr=['888marui','gmail.com'].join('@');
  var a=document.createElement('a');
  a.href='mailto:'+addr;
  a.textContent=addr;
  el.textContent='';
  el.appendChild(a);
})();
"""


def build_contact():
    body = f"""
{visible_breadcrumb([("トップ", "/"), ("お問い合わせ", None)])}
<h1>お問い合わせ</h1>
<p class="lead">園芸クリニックの掲載内容についてのご連絡は、メールで受け付けています。記事の誤りのご指摘や修正のご依頼は、対象ページのURLと、気になった箇所を添えていただけると確認が早くなります。</p>
<h2>連絡先</h2>
<p>メール：<span id="contact-mail">888marui ＠ gmail.com（＠を半角@に置き換えてください）</span></p>
<script>{CONTACT_MAIL_JS}</script>
<noscript><p class="figcap">JavaScriptが無効な環境では、上の「＠」を半角の「@」に置き換えてメールをお送りください。</p></noscript>
<p>運営：マルイ（{SITE_NAME}）</p>
<p>内容を確認のうえ、必要なものには返信します。すべてのお問い合わせへの返信をお約束するものではありません。返信までに数日かかる場合があります。</p>
<h2>お問い合わせいただける内容</h2>
<ul>
<li>掲載内容の誤り・古くなった情報のご指摘、修正のご依頼</li>
<li>リンク切れや表示の不具合のご連絡</li>
<li>記事や<a href="/data/">公開データ</a>の引用・再利用についてのご確認</li>
<li>その他、サイトの運営に関するご連絡</li>
</ul>
<h2>受け付けていないこと</h2>
<p>個別の栽培相談や、写真・症状の説明による病害の診断は受け付けていません。当サイトの記事は、症状から原因の候補を切り分けるための案内であり、病害の確定診断はできません。判断に迷う場合は、地域の病害虫防除所・JA・園芸店にご相談ください。</p>
<p>お問い合わせでいただいた個人情報の取り扱いは、<a href="/privacy/">プライバシーポリシー</a>をご覧ください。</p>
"""
    ld = [breadcrumb([("トップ", "/"), ("お問い合わせ", None)])]
    # lastmod は追加日（2026-12-24、上のコメント参照）
    return page("/contact/", f"お問い合わせ｜{SITE_NAME}", body,
                "園芸クリニックへのお問い合わせ先。掲載内容の誤りのご指摘・修正のご依頼などをメールで受け付けています。個別の栽培相談・病害診断は受け付けていません。",
                ld), "2026-12-24"


def build_privacy():
    body = f"""
{visible_breadcrumb([("トップ", "/"), ("プライバシーポリシー", None)])}
<h1>プライバシーポリシー</h1>
<p class="lead">{SITE_NAME}（以下「当サイト」）における個人情報などの取り扱いについて定めます。</p>
<p>運営：マルイ<br>制定日：2026年12月24日</p>
<h2>1. 個人情報の取得と利用目的</h2>
<p>お問い合わせのメールでいただいたメールアドレス・お名前（任意）・お問い合わせ内容は、そのお問い合わせへの回答と、掲載内容の確認・修正のためにのみ利用します。回答以外の目的で利用したり、法令に基づく場合を除いて第三者に提供したりすることはありません。いただいた情報は、対応に必要な期間を過ぎたら削除します。</p>
<h2>2. アクセス解析（Googleアナリティクス）</h2>
<p>当サイトでは、アクセス状況の把握のためにGoogleアナリティクス（GA4）を利用しています。GoogleアナリティクスはCookieを使って、個人を特定しない形でアクセス情報（閲覧したページ、利用環境など）を収集します。収集された情報はGoogle社のプライバシーポリシーに基づいて管理されます。Cookieはブラウザの設定で無効にできます。詳しくは<a href="https://policies.google.com/privacy" rel="nofollow noopener" target="_blank">Googleプライバシーポリシー</a>をご覧ください。</p>
<h2>3. 広告・アフィリエイトについて</h2>
<p>当サイトはアフィリエイトプログラムに参加しています。広告にあたるリンクには「PR（広告）」と表示します。アフィリエイトリンクを経由して商品・サービスが購入された場合、当サイトが紹介料を受け取ることがあります。リンク先のサイトでは、各事業者の定めによりCookieなどが利用される場合があります。価格・在庫などの条件は、リンク先の販売ページでご確認ください。</p>
<h2>4. Cookieについて</h2>
<p>当サイトおよびリンク先の事業者は、上記のアクセス解析や広告の成果計測のためにCookieを利用する場合があります。Cookieにより個人が特定されることはありません。ブラウザの設定でCookieを無効にすることもできますが、その場合、一部機能が正しく働かないことがあります。</p>
<h2>5. 免責事項</h2>
<p>当サイトの掲載内容は、メーカー・自治体・研究機関などの一次情報を確認して作成していますが、その正確性・完全性を保証するものではありません。栽培の結果は環境や管理方法によって異なります。農薬・薬剤を使用する場合は、必ず製品のラベル表示（対象の植物・病害虫、使用方法）を確認し、その範囲で使用してください。当サイトの情報を利用したことにより生じた損害について、当サイトは責任を負いかねます。</p>
<p>当サイトでは病害の確定診断はできません。判断に迷う場合は、地域の病害虫防除所・JA・園芸店にご相談ください。</p>
<h2>6. 著作権・引用について</h2>
<p>当サイトの記事・図表の著作権は運営者に帰属します。引用の際は、出典として「{SITE_NAME}（engei-clinic.com）」と対象ページへのリンクを明記してください。<a href="/data/">公開データ</a>の再利用条件は、同ページの案内によります。</p>
<h2>7. 本ポリシーの改定</h2>
<p>本ポリシーは、法令の変更やサイトの運営内容の変更に応じて、予告なく改定する場合があります。改定後の内容は、本ページに掲載した時点から適用されます。</p>
<h2>8. お問い合わせ</h2>
<p>本ポリシーに関するお問い合わせは、<a href="/contact/">お問い合わせページ</a>からご連絡ください。</p>
"""
    ld = [breadcrumb([("トップ", "/"), ("プライバシーポリシー", None)])]
    # lastmod は制定日（本文の制定日と一致させる）
    return page("/privacy/", f"プライバシーポリシー｜{SITE_NAME}", body,
                "園芸クリニックのプライバシーポリシー。お問い合わせメールの取り扱い、Googleアナリティクス（GA4）、広告・アフィリエイトのPR表記、免責事項について定めています。",
                ld), "2026-12-24"


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    # 写真などの静的アセット（assets/ があれば public/assets/ へそのままコピー）
    assets = Path(__file__).parent / "assets"
    if assets.exists():
        shutil.copytree(assets, OUT / "assets")
    # urls は (path, lastmod) の列。lastmod は実日付のみ：
    # 記事＝確認日（checked）、一覧・トップ・データ＝配下記事の確認日の最新、固定ページ＝制定・追加日。
    urls = []

    # トップ（用途別入口＋カテゴリ別抜粋）
    urls.append(build_top())

    # カテゴリハブ（主な症状別にグループ化、全件掲載）
    for key in CATEGORIES:
        urls.append(build_category(key))

    # 症状ハブ（カテゴリ別にグループ化、全件掲載）
    for key in SYMPTOMS:
        urls.append(build_symptom(key))

    # 記事（パンくず可視化・目次・関連記事→FAQ→出典折りたたみはUIバッチB、2026-12-27）
    for a in ARTICLES:
        urls.append((build_article(a), a["checked"]))

    # 公開データ（切り分け表の CSV / JSON ＋ 案内ページ）
    urls.append(build_data())

    # サイト内検索（インデックス JSON ＋ 検索ページ）
    n_search = build_search_index()
    build_search_page()

    # Instagram 着地ページ（sitemap には載せない）
    build_instagram_landing()

    # お問い合わせ・プライバシーポリシー（sitemap に載せる）
    urls.append(build_contact())
    urls.append(build_privacy())

    # llms.txt
    (OUT / "llms.txt").write_text(build_llms(), encoding="utf-8")

    # sitemap.xml / robots.txt
    for u, lastmod in urls:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", lastmod or ""):
            raise ValueError(f"sitemap lastmod が実日付（YYYY-MM-DD）ではありません: {u} {lastmod!r}")
    sm = "".join(f"<url><loc>{BASE}{u}</loc><lastmod>{lastmod}</lastmod></url>"
                 for u, lastmod in urls)
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>\n', encoding="utf-8")
    (OUT / "robots.txt").write_text(
        "User-agent: *\n"
        "Content-Signal: search=yes, ai-input=yes, ai-train=yes\n"
        "Allow: /\n\n"
        "User-agent: OAI-SearchBot\nAllow: /\n\n"
        "User-agent: PerplexityBot\nAllow: /\n\n"
        f"Sitemap: {BASE}/sitemap.xml\n", encoding="utf-8")
    (OUT / "404.html").write_text(
        f"<!DOCTYPE html><html lang=\"ja\"><head><meta charset=\"utf-8\"><title>ページが見つかりません｜{SITE_NAME}</title></head>"
        f"<body><h1>ページが見つかりません</h1><p><a href=\"/\">トップへ戻る</a></p></body></html>\n", encoding="utf-8")

    print(f"built {len(urls)} pages -> {OUT}")


if __name__ == "__main__":
    main()
