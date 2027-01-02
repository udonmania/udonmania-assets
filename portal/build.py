#!/usr/bin/env python3
"""ヨリミチ Step1 静的サイト生成。

使い方: python3 portal/build.py  → portal/dist/ に全ページを書き出す。
Cloudflare Pages では build command に `python3 portal/build.py`、
output directory に `portal/dist` を指定する。

- 入り口演出＋トップ: portal/entrance/index.html（B案）をそのまま使う
- お店: data/shops/*.json 1件＝1ページ。"sample": true は「掲載イメージ」としてのみ表示
- グッズ: data/items/*.json 1件＝1ページ
"""
import html, json, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
SITE = "ヨリミチ"
SITE_URL = "https://yorimichi-sakaba.com"
UPDATED = "2027-01-01"
E = lambda s: html.escape(str(s or ""))

NAV = [("shops/", "お店をさがす"), ("goods/", "グッズの市場"), ("for-shops/", "お店の方へ"),
       ("for-creators/", "インフルエンサーの方へ"), ("contact/", "お問い合わせ")]
LEGAL = [("about/", "運営者情報"), ("tokushoho/", "特定商取引法に基づく表記"),
         ("privacy/", "プライバシーポリシー"), ("ad-policy/", "広告表記ポリシー")]

CSS = """
:root{--ink:#07070f;--panel:#10111d;--white:#f6f7fb;--mute:rgba(246,247,251,.68);--pink:#ff3d8b;--amber:#ffb36b;--line:rgba(246,247,251,.14);--jp:"Zen Kaku Gothic New",sans-serif;--en:"Montserrat",sans-serif}
*{box-sizing:border-box;margin:0;padding:0}
html{scroll-behavior:smooth}
body{background:var(--ink);color:var(--white);font-family:var(--jp);line-height:1.9;-webkit-font-smoothing:antialiased}
a{color:inherit}
img{max-width:100%;display:block}
.hd{position:sticky;top:0;z-index:20;display:flex;align-items:center;gap:26px;flex-wrap:wrap;padding:16px 5vw;background:rgba(7,7,15,.82);backdrop-filter:blur(10px);border-bottom:1px solid var(--line)}
.hd .logo{font-weight:900;font-size:18px;letter-spacing:.16em;text-decoration:none}
.hd nav{flex:1;display:flex;gap:22px;flex-wrap:wrap;font-weight:700;font-size:13px;letter-spacing:.08em}
.hd nav a{text-decoration:none;opacity:.85}
.hd nav a:hover,.hd nav a[aria-current]{opacity:1;color:#ffc2d9}
.prbar{background:var(--pink);color:#fff;font-weight:700;font-size:13px;letter-spacing:.06em;text-align:center;padding:8px 5vw}
.hero{position:relative;min-height:46vh;display:flex;align-items:flex-end;padding:0 5vw 48px;overflow:hidden}
.hero img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;filter:brightness(.55)}
.hero::after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,transparent 30%,var(--ink))}
.hero>div{position:relative;z-index:1;max-width:820px}
.kicker{font-family:var(--en);font-weight:500;font-size:12px;letter-spacing:.45em;color:var(--pink)}
h1{font-weight:900;font-size:clamp(28px,4.4vw,52px);line-height:1.4;letter-spacing:.05em;margin:10px 0 12px}
.lead{color:var(--mute);font-weight:700;letter-spacing:.06em}
main{max-width:1100px;margin:0 auto;padding:56px 5vw 80px}
h2{font-weight:900;font-size:clamp(20px,2.4vw,28px);letter-spacing:.06em;margin:56px 0 18px;display:flex;align-items:baseline;gap:14px}
h2 small{font-family:var(--en);font-weight:500;font-size:11px;letter-spacing:.4em;color:var(--pink)}
h2:first-child{margin-top:0}
h3{font-weight:900;font-size:18px;letter-spacing:.05em;margin:28px 0 8px}
p,li{color:var(--mute)}
p+p{margin-top:12px}
ul.dots{padding-left:1.2em}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:20px}
.card{position:relative;display:flex;flex-direction:column;gap:8px;background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:26px;text-decoration:none;transition:transform .4s cubic-bezier(.2,.8,.2,1),border-color .3s}
a.card:hover{transform:translateY(-4px);border-color:var(--pink)}
.card .en{font-family:var(--en);font-size:11px;letter-spacing:.35em;color:var(--amber)}
.card b{font-weight:900;font-size:20px;letter-spacing:.05em}
.card .price{font-weight:900;font-size:28px;color:var(--white)}
.card .price small{font-size:13px;color:var(--mute);font-weight:700}
.card.feature{border-color:var(--pink);box-shadow:0 0 40px rgba(255,61,139,.18)}
.tag{display:inline-block;align-self:flex-start;font-size:11px;font-weight:700;letter-spacing:.08em;padding:3px 10px;border-radius:999px;border:1px solid var(--line);color:var(--mute)}
.tag.pr{background:var(--pink);border-color:var(--pink);color:#fff}
.tag.sample{border-color:var(--amber);color:var(--amber)}
.btn{display:inline-flex;align-items:center;gap:10px;font-family:var(--jp);font-weight:900;font-size:15px;letter-spacing:.08em;color:#fff;background:var(--pink);border:none;border-radius:999px;padding:14px 30px;text-decoration:none;cursor:pointer;transition:transform .2s,box-shadow .2s}
.btn:hover{transform:translateY(-2px);box-shadow:0 10px 30px rgba(255,61,139,.35)}
.btn.ghost{background:none;border:1px solid var(--line)}
.steps{counter-reset:s;display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:16px;list-style:none}
.steps li{counter-increment:s;background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:20px}
.steps li::before{content:"0" counter(s);display:block;font-family:var(--en);font-size:22px;color:var(--pink);margin-bottom:6px}
.notice{border:1px solid var(--amber);border-radius:12px;padding:18px 22px;color:var(--amber);font-weight:700;font-size:14px}
table{width:100%;border-collapse:collapse;font-size:14px}
th,td{text-align:left;vertical-align:top;padding:14px 12px;border-bottom:1px solid var(--line)}
th{width:32%;color:var(--white);font-weight:700}
td{color:var(--mute)}
form{display:grid;gap:18px;max-width:720px}
label{display:grid;gap:6px;font-weight:700;font-size:14px}
label span.req{color:var(--pink);font-size:12px;margin-left:6px}
input,select,textarea{font:inherit;color:var(--white);background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:12px 14px}
input:focus,select:focus,textarea:focus{outline:2px solid var(--pink);outline-offset:1px}
textarea{min-height:140px}
.check{display:flex;gap:10px;align-items:flex-start;font-weight:500;color:var(--mute)}
.check input{margin-top:6px}
.hp{position:absolute;left:-9999px}
fieldset.radios{border:none;display:flex;gap:10px 28px;flex-wrap:wrap;align-items:center}
fieldset.radios legend{font-weight:700;font-size:14px;width:100%;margin-bottom:6px}
.formmsg{font-weight:700}
.shop-hero{display:grid;grid-template-columns:1.2fr 1fr;gap:28px;align-items:center}
.ph{aspect-ratio:16/10;border-radius:14px;background:linear-gradient(135deg,#1a1c2e,#2a1626);display:flex;align-items:center;justify-content:center;color:var(--mute);font-size:13px;overflow:hidden}
.ph img{width:100%;height:100%;object-fit:cover}
.menu{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:16px}
.menu div{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:16px}
.menu b{display:block;color:var(--white)}
.item{display:grid;grid-template-columns:1fr 1.1fr;gap:36px;align-items:start}
.item .img{background:#fff;border-radius:14px;padding:20px}
.ft{border-top:1px solid var(--line);padding:36px 5vw 44px;display:grid;gap:14px;font-size:12px;color:var(--mute)}
.ft nav{display:flex;gap:20px;flex-wrap:wrap}
.ft .logo{font-weight:900;font-size:16px;letter-spacing:.16em;color:var(--white)}
@media(max-width:760px){.shop-hero,.item{grid-template-columns:1fr}th{width:38%}.hd{gap:10px;padding:12px 4vw}.hd nav{flex:0 0 100%;order:2;flex-wrap:nowrap;overflow-x:auto;gap:18px;font-size:12px;white-space:nowrap;scrollbar-width:none;-webkit-overflow-scrolling:touch}.hd nav::-webkit-scrollbar{display:none}h2{flex-direction:column;gap:4px}}
"""

FORM_JS = """
document.querySelectorAll('form[data-form]').forEach((f)=>{
  f.addEventListener('submit',async(e)=>{
    e.preventDefault();
    const msg=f.querySelector('.formmsg'),btn=f.querySelector('button[type=submit]');
    if(!f.reportValidity())return;
    btn.disabled=true;msg.textContent='送信しています…';
    try{
      const r=await fetch('/api/form',{method:'POST',body:new FormData(f)});
      if(!r.ok)throw new Error(r.status);
      f.reset();msg.textContent='送信しました。内容を確認のうえ、ご連絡します。';
    }catch(err){msg.textContent='送信できませんでした。時間をおいて、もう一度お試しください。';}
    btn.disabled=false;
  });
});
"""


def page(path, title, body, *, desc="", hero=None, is_pr=False, alcohol=True, current=""):
    depth = path.count("/")
    root = "../" * depth
    nav = "".join(f'<a href="{root}{h}"{" aria-current=\"page\"" if h == current else ""}>{t}</a>' for h, t in NAV)
    legal = "".join(f'<a href="{root}{h}">{t}</a>' for h, t in LEGAL)
    prbar = '<div class="prbar">PR｜このページは掲載店からの依頼による広告を含みます</div>' if is_pr else ""
    hero_html = ""
    if hero:
        img, kicker, h1, lead = hero
        hero_html = (f'<section class="hero"><img src="{root}assets/{img}" alt=""><div>'
                     f'<p class="kicker">{kicker}</p><h1>{h1}</h1><p class="lead">{lead}</p></div></section>')
    notes = []
    if alcohol:
        notes.append("※20歳未満の飲酒は法律で禁止されています。飲酒運転は法律で禁止されています。お酒は適量で。")
    notes.append("※「PR」「広告」の表示があるページ・記事は、掲載店などからの依頼により作成した広告です。")
    doc = f"""<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}｜{SITE}</title><meta name="description" content="{E(desc) or "酒好きが集うお店と、酒好きのためのグッズが集まる、宵の路地。"}"><link rel="canonical" href="{SITE_URL}/{path if path.endswith("/") else path}"><meta property="og:title" content="{E(title)}｜{SITE}"><meta property="og:type" content="website"><meta property="og:url" content="{SITE_URL}/{path}"><meta property="og:image" content="{SITE_URL}/assets/anime01.jpg"><meta name="twitter:card" content="summary_large_image">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Zen+Kaku+Gothic+New:wght@500;700;900&family=Montserrat:wght@500&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{root}site.css"></head><body>
<header class="hd"><a class="logo" href="{root}">{SITE}</a><nav>{nav}</nav></header>
{prbar}{hero_html}<main>{body}</main>
<footer class="ft"><span class="logo">{SITE}</span><nav>{legal}</nav>{''.join(f'<p>{n}</p>' for n in notes)}<p>© 2027 {SITE}（休肝日なんて知らねーよストア）</p></footer>
<script>{FORM_JS}</script></body></html>"""
    out = DIST / path / "index.html" if not path.endswith(".html") else DIST / path
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(doc, encoding="utf-8")


def form(kind, fields, submit):
    rows = []
    for f in fields:
        name, label, typ = f[0], f[1], f[2]
        req = len(f) > 3 and f[3]
        r = ' required' if req else ''
        mark = '<span class="req">必須</span>' if req else ''
        if typ == "textarea":
            ctl = f'<textarea name="{name}"{r}></textarea>'
        elif isinstance(typ, list):
            ctl = f'<select name="{name}"{r}><option value="">選んでください</option>' + "".join(f"<option>{E(o)}</option>" for o in typ) + "</select>"
        elif isinstance(typ, tuple) and typ[0] == "radio":
            opts = "".join(f'<label class="check"><input type="radio" name="{name}" value="{E(o)}"{r}> {E(o)}</label>' for o in typ[1])
            rows.append(f'<fieldset class="radios"><legend>{label}{mark}</legend>{opts}</fieldset>')
            continue
        elif typ == "check":
            rows.append(f'<label class="check"><input type="checkbox" name="{name}" value="yes"{r}> {label}</label>')
            continue
        else:
            ctl = f'<input type="{typ}" name="{name}"{r}>'
        rows.append(f'<label>{label}{mark}{ctl}</label>')
    rows.append('<label class="check"><input type="checkbox" name="privacy" value="yes" required> <span><a href="../privacy/">プライバシーポリシー</a>に同意します</span></label>')
    return (f'<form data-form><input type="hidden" name="kind" value="{kind}">'
            f'<input class="hp" type="text" name="website" tabindex="-1" autocomplete="off" aria-hidden="true">'
            + "".join(rows) + f'<div><button class="btn" type="submit">{submit}</button></div><p class="formmsg" aria-live="polite"></p></form>')


def load(kind):
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted((ROOT / "data" / kind).glob("*.json"))]


def shops_pages(shops):
    real = [s for s in shops if not s.get("sample")]
    samples = [s for s in shops if s.get("sample")]
    if real:
        cards = "".join(f'<a class="card" href="{E(s["slug"])}/"><span class="tag{" pr" if s["pr"]["is_pr"] else ""}">{"PR" if s["pr"]["is_pr"] else E(s["type"])}</span>'
                        f'<span class="en">{E(s.get("type_en"))}</span><b>{E(s["name"])}</b><p>{E(s["area"])}｜{E(s["catch"])}</p></a>' for s in real)
        listing = f'<div class="grid">{cards}</div>'
    else:
        listing = ('<div class="notice">ただいま、最初の掲載店を募集しています。お酒好きが集まるお店を、順次ご紹介していきます。</div>'
                   '<p style="margin-top:18px"><a class="btn" href="../for-shops/">掲載について見る</a></p>')
    sample_html = ""
    if samples:
        sample_html = "<h2><small>SAMPLE</small>掲載イメージ</h2><p>掲載すると、このようなお店のページができます（架空の店舗によるサンプルです）。</p><div class=\"grid\">" + "".join(
            f'<a class="card" href="{E(s["slug"])}/"><span class="tag sample">サンプル（架空の店舗）</span><b>{E(s["name"])}</b><p>{E(s["catch"])}</p></a>' for s in samples) + "</div>"
    page("shops/", "お店をさがす", f"<h2><small>SHOPS</small>掲載店</h2>{listing}{sample_html}",
         desc="酒好きが集うお店を探す", hero=("anime01.jpg", "FIND A SHOP", "今夜の一軒に、出会う。", "酒好きが集うお店を、エリアや雰囲気から。"), current="shops/")
    for s in shops:
        is_pr = s["pr"]["is_pr"]
        sample_note = '<div class="notice" style="margin-bottom:28px">これは掲載イメージのサンプルです。店舗・人物・内容はすべて架空です。</div>' if s.get("sample") else ""
        menu = "".join(f'<div><b>{E(m["name"])}</b>{E(m["price"])}</div>' for m in s["menu"])
        info = "".join(f"<tr><th>{E(k)}</th><td>{E(v)}</td></tr>" for k, v in s["info"])
        rep = s.get("report") or {}
        report = ""
        if rep.get("text"):
            report = (f'<h2><small>REPORT</small>実食レポ</h2><div class="card">{"<span class=\"tag pr\">PR</span>" if is_pr else ""}'
                      f'<p>{E(rep["text"])}</p><p style="font-size:13px">レポート：{E(rep.get("by"))}'
                      f'{"（" + E(s["pr"]["sponsor"]) + "の提供によるPR）" if is_pr else ""}</p></div>')
        btns = []
        if s["links"].get("reserve"): btns.append(f'<a class="btn" href="{E(s["links"]["reserve"])}" rel="noopener">予約する</a>')
        if s["links"].get("instagram"): btns.append(f'<a class="btn ghost" href="{E(s["links"]["instagram"])}" rel="noopener">Instagram</a>')
        body = (f'{sample_note}<div class="shop-hero"><div class="ph">店舗写真・動画</div><div>'
                f'{"<span class=\"tag pr\">PR</span> " if is_pr else ""}<span class="tag">{E(s["type"])}</span>'
                f'<h1 style="font-size:clamp(24px,3.4vw,38px)">{E(s["name"])}</h1><p class="lead">{E(s["area"])}</p><p>{E(s["catch"])}</p>'
                f'<p style="margin-top:18px;display:flex;gap:12px;flex-wrap:wrap">{"".join(btns)}</p></div></div>'
                f'<h2><small>MENU</small>看板メニュー</h2><div class="menu">{menu}</div>{report}'
                f'<h2><small>INFO</small>店舗情報</h2><table>{info}</table>'
                f'{"<p style=\"margin-top:18px;font-size:13px\">" + E(s["pr"]["note"]) + "</p>" if is_pr else ""}')
        page(f"shops/{s['slug']}/", s["name"], body, desc=s["catch"], is_pr=is_pr, current="shops/")


def goods_pages(items):
    cards = "".join(f'<a class="card" href="{E(i["slug"])}/"><div class="ph" style="background:#fff"><img src="{E(i["images"][0])}" alt="{E(i["name"])}" loading="lazy" style="object-fit:contain;padding:14px"></div>'
                    f'{"<span class=\"tag pr\">PR</span>" if i["pr"]["is_pr"] else "<span class=\"tag\">" + E(i["brand"]) + "</span>"}'
                    f'<b>{E(i["name"])}</b><p>{E(i["catch"])}</p><span class="price">{E(i["price"])}</span></a>' for i in items)
    body = (f'<h2><small>OUR BRAND</small>休肝日なんて知らねーよストア</h2><p>ヨリミチを運営する、酒好きのためのグッズブランドです。</p>'
            f'<div class="grid" style="margin-top:20px">{cards}</div>'
            f'<p style="margin-top:28px"><a class="btn ghost" href="https://suzuri.jp/udonmania" rel="noopener">すべての商品をSUZURIで見る →</a></p>'
            f'<p style="margin-top:14px;font-size:13px">※商品の購入・お支払い・配送は、販売サイト（SUZURI）で行われます。</p>')
    page("goods/", "グッズの市場", body, desc="酒好きのためのグッズ",
         hero=("anime02.jpg", "GOODS MARKET", "飲む時間を、少し粋に。", "酒好きのためのグッズが集まる市場。"), current="goods/")
    for i in items:
        specs = "".join(f"<tr><th>{E(k)}</th><td>{E(v)}</td></tr>" for k, v in i["specs"])
        buy = "".join(f'<a class="btn" href="{E(b["url"])}" rel="noopener">{E(b["label"])} →</a>' for b in i["buy"])
        body = (f'<div class="item"><div class="img"><img src="{E(i["images"][0])}" alt="{E(i["name"])}"></div><div>'
                f'{"<span class=\"tag pr\">PR</span> " if i["pr"]["is_pr"] else ""}<span class="tag">{E(i["brand"])}</span>'
                f'<h1 style="font-size:clamp(24px,3.2vw,36px)">{E(i["name"])}</h1><p class="lead">{E(i["catch"])}</p>'
                f'<p class="price" style="font-size:28px;font-weight:900;color:var(--white);margin:14px 0">{E(i["price"])}</p><p>{E(i["body"])}</p>'
                f'<p style="margin:22px 0">{buy}</p><table>{specs}</table>'
                f'<p style="margin-top:14px;font-size:13px">※購入・お支払い・配送は販売サイトで行われます。</p></div></div>')
        page(f"goods/{i['slug']}/", i["name"], body, desc=i["catch"], is_pr=i["pr"]["is_pr"], current="goods/")


def static_pages():
    # お店の方へ
    body = """
<h2><small>WHY YORIMICHI</small>ヨリミチに載せると</h2>
<div class="grid">
<div class="card"><span class="en">01</span><b>世界観ごと伝わる</b><p>アニメ調の世界観の中で、お店の魅力を「今夜行きたくなる」形でご紹介します。</p></div>
<div class="card"><span class="en">02</span><b>発信者とつながる</b><p>お酒好きのインフルエンサーによる実食PRを、ヨリミチが間に入って手配します。</p></div>
<div class="card"><span class="en">03</span><b>SNS運用も任せられる</b><p>投稿の企画・制作・運用まで、まとめてご相談いただけます。</p></div>
</div>
<h2><small>PLANS</small>プラン</h2>
<div class="grid">
<div class="card feature"><span class="en">STANDARD</span><b>掲載＋PR</b><span class="price">9,800円<small> ／月（税込）</small></span><ul class="dots"><li>お店の専用ページ（写真・メニュー・地図・予約導線）</li><li>SNSでの紹介</li><li>掲載内容の更新</li></ul></div>
<div class="card"><span class="en">OPTION</span><b>インフルエンサーPR</b><span class="price">個別見積</span><ul class="dots"><li>お店に合う発信者の選定・依頼</li><li>実食レポの記事化・動画化</li><li>PR表記のルールに沿った投稿管理</li></ul></div>
<div class="card"><span class="en">PREMIUM</span><b>SNS運用代行</b><span class="price">個別見積</span><ul class="dots"><li>投稿の企画・撮影ディレクション</li><li>リール・ストーリーズ制作</li><li>月次レポート</li></ul></div>
</div>
<h2><small>FLOW</small>掲載までの流れ</h2>
<ol class="steps"><li>下のフォームからお申し込み</li><li>対面またはオンラインでヒアリング（約30分）</li><li>お店ページの制作・ご確認</li><li>掲載スタート</li></ol>
<h2><small>PR RULES</small>PR表記について</h2>
<p>掲載ページやインフルエンサーの投稿など、ヨリミチを通じたPRには、すべて「PR」「広告」と分かる表示を入れます。詳しくは<a href="../ad-policy/">広告表記ポリシー</a>をご覧ください。</p>
<h2 id="apply"><small>APPLY</small>お申し込み・ご相談</h2>
""" + form("shop", [("shop_name", "店舗名", "text", True), ("type", "業態", ("radio", ["飲食店・居酒屋", "バー・その他"]), True),
                  ("area", "エリア（市区町村まで）", "text", True), ("person", "ご担当者名", "text", True), ("email", "メールアドレス", "email", True),
                  ("tel", "電話番号（任意）", "tel"), ("plan", "ご希望のプラン", ["掲載＋PR（月額9,800円・税込）", "インフルエンサーPR", "SNS運用代行", "まずは相談したい"], True),
                  ("message", "ご質問・ご要望", "textarea")], "申し込む・相談する")
    page("for-shops/", "お店の方へ", body, desc="ヨリミチへの掲載・PRのご案内",
         hero=("anime03.jpg", "FOR SHOPS", "あなたのお店を、<br>今夜の寄り道先に。", "最初の掲載店を募集しています。"), current="for-shops/")

    body = """
<h2><small>FOR CREATORS</small>お酒好きの発信者を募集しています</h2>
<p>お店の実食PRの案件を、ヨリミチからご紹介します。まずは登録だけでも大丈夫です。案件が決まり次第、ご連絡します。</p>
<h3>ご登録の条件</h3>
<ul class="dots"><li>20歳以上の方</li><li>お酒やお店の魅力を、自分の言葉で発信できる方</li><li>PR投稿には必ず「PR」「広告」などの表示を入れていただける方</li></ul>
<h2><small>ENTRY</small>登録フォーム</h2>
""" + form("creator", [("name", "お名前（活動名）", "text", True), ("email", "メールアドレス", "email", True),
                     ("sns", "メインのSNSアカウントURL", "url", True), ("followers", "フォロワー数（だいたいで大丈夫です）", "text"),
                     ("area", "活動エリア", "text"), ("message", "得意なジャンル・自己紹介", "textarea"),
                     ("adult", "20歳以上です", "check", True)], "登録する")
    page("for-creators/", "インフルエンサーの方へ", body, desc="お酒好きの発信者募集",
         hero=("anime01.jpg", "FOR CREATORS", "呑んで、伝える。", "お店と発信者をつなぐPRマッチング。"), current="for-creators/")

    body = "<h2><small>CONTACT</small>お問い合わせ</h2><p>ご用件に近いものを選んで、お送りください。</p>" + form(
        "contact", [("topic", "ご用件", ["掲載・PRについて", "インフルエンサー登録について", "グッズについて", "その他"], True),
                    ("name", "お名前", "text", True), ("email", "メールアドレス", "email", True), ("message", "内容", "textarea", True)], "送信する")
    page("contact/", "お問い合わせ", body, current="contact/")

    # 法務
    page("about/", "運営者情報", """
<h2><small>ABOUT</small>運営者情報</h2>
<table><tr><th>サイト名</th><td>ヨリミチ</td></tr><tr><th>運営</th><td>ヨリミチ運営事務局（休肝日なんて知らねーよストア）</td></tr>
<tr><th>事業内容</th><td>飲食店の紹介・PR支援、インフルエンサーとの仲介、SNS運用支援、オリジナルグッズの企画</td></tr>
<tr><th>お問い合わせ</th><td><a href="../contact/">お問い合わせフォーム</a>よりご連絡ください</td></tr></table>""")
    page("tokushoho/", "特定商取引法に基づく表記", """
<h2><small>LEGAL</small>特定商取引法に基づく表記</h2>
<table>
<tr><th>販売業者</th><td>ヨリミチ運営事務局</td></tr>
<tr><th>運営責任者・所在地・電話番号</th><td>ご請求があれば、遅滞なく電子メールにて開示いたします。<a href="../contact/">お問い合わせフォーム</a>からご連絡ください。</td></tr>
<tr><th>お問い合わせ先</th><td><a href="../contact/">お問い合わせフォーム</a>よりご連絡ください</td></tr>
<tr><th>販売価格</th><td>掲載＋PRプラン：月額9,800円（税込）。その他のプランは個別にお見積りします。</td></tr>
<tr><th>商品代金以外の必要料金</th><td>振込手数料などはお客様のご負担となります</td></tr>
<tr><th>お支払い方法</th><td>銀行振込（請求書をお送りします）</td></tr>
<tr><th>お支払い時期</th><td>初月分は掲載開始前、以降は毎月末までに翌月分をお支払いください</td></tr>
<tr><th>サービスの提供時期</th><td>お申し込み・お支払いの確認後、ご案内した時期から提供します</td></tr>
<tr><th>契約期間</th><td>最低契約期間はありません（1か月単位）</td></tr>
<tr><th>解約・キャンセル</th><td>前月末までにご連絡いただければ、翌月分から停止します。お支払い済みの月の日割り返金はいたしかねます</td></tr>
<tr><th>グッズの販売</th><td>グッズの購入・お支払い・配送は、各販売サイト（SUZURIなど）で行われ、各サイトの表記が適用されます。</td></tr>
</table>""")
    page("privacy/", "プライバシーポリシー", """
<h2><small>PRIVACY</small>プライバシーポリシー</h2>
<p>ヨリミチ運営事務局（以下「当事務局」）は、お預かりする個人情報を次のとおり取り扱います。</p>
<h3>1. 取得する情報</h3><p>フォームでご入力いただいたお名前、店舗名、メールアドレス、電話番号、SNSアカウント、お問い合わせ内容など。</p>
<h3>2. 利用目的</h3><ul class="dots"><li>お問い合わせ・お申し込みへの対応</li><li>掲載・PR案件のご案内と連絡</li><li>サービスの改善</li></ul>
<h3>3. 第三者への提供</h3><p>法令に基づく場合を除き、ご本人の同意なく第三者に提供しません。PR案件の仲介でお店とインフルエンサーの間で情報を共有する場合は、事前にご本人の了承を得ます。</p>
<h3>4. アクセス解析</h3><p>サイトの利用状況を把握するため、アクセス解析ツールを使う場合があります。［使用するツールを確定後に記載］</p>
<h3>5. 開示・訂正・削除</h3><p>ご本人からのご請求があれば、<a href="../contact/">お問い合わせフォーム</a>から受け付け、適切に対応します。</p>
<p style="margin-top:20px">制定日：［公開日を記載］</p>""")
    page("ad-policy/", "広告表記ポリシー", """
<h2><small>AD POLICY</small>広告表記ポリシー</h2>
<p>ヨリミチでは、読む人が広告かどうかをすぐに判断できるよう、次のルールで表示します。</p>
<h3>1. 掲載店のページ</h3><p>料金をいただいて掲載しているお店のページには、ページ上部に「PR」の帯と、広告である旨の一文を表示します。</p>
<h3>2. PR記事・実食レポ</h3><p>タイトルの近くに「PR」のラベルと「［店名］の提供によるPR記事」の表示を入れ、文末にも広告である旨を記載します。</p>
<h3>3. インフルエンサーの投稿</h3><p>ヨリミチが仲介した投稿には、冒頭など分かりやすい位置に「PR」「広告」「#PR」などの表示を入れていただきます。表示のない投稿は、案件の対象外とします。</p>
<h3>4. 自社グッズ</h3><p>運営元のブランド「休肝日なんて知らねーよストア」の商品であることを明記します。</p>
<h3>5. お酒に関する表示</h3><p>お酒が登場するページには、20歳未満の飲酒禁止の表示を入れます。</p>""", alcohol=True)


def main():
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir()
    # 入り口演出＋トップ
    shutil.copytree(ROOT / "entrance" / "assets", DIST / "assets")
    top = (ROOT / "entrance" / "index.html").read_text(encoding="utf-8")
    DIST.joinpath("index.html").write_text(top, encoding="utf-8")
    (DIST / "site.css").write_text(CSS, encoding="utf-8")
    shops_pages(load("shops"))
    goods_pages(load("items"))
    static_pages()
    paths = [""] + sorted(str(p.parent.relative_to(DIST)) + "/" for p in DIST.rglob("index.html") if p.parent != DIST)
    urls = "".join(f"<url><loc>{SITE_URL}/{u}</loc><lastmod>{UPDATED}</lastmod></url>" for u in paths)
    (DIST / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>', encoding="utf-8")
    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n", encoding="utf-8")
    n = len(list(DIST.rglob("index.html")))
    print(f"built {n} pages -> {DIST}")


if __name__ == "__main__":
    main()
