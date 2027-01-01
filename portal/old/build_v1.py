#!/usr/bin/env python3
"""ポータルの静的サイト生成。

data/shops/*.json  → dist/shops/<slug>/index.html（店舗ページ）＋ dist/shops/index.html（一覧）
data/items/*.json  → dist/goods/<slug>/index.html（商材PRページ）＋ dist/goods/index.html（一覧）

1件＝1データファイル。ファイルを足すだけでページが増えます。
Cloudflare Pages ではビルドコマンド `python3 portal/build.py`、出力先 `portal/dist` を想定。
標準ライブラリだけで動きます。
"""
import html, json, pathlib, shutil

ROOT = pathlib.Path(__file__).parent
DIST = ROOT / "dist"
LAYOUT = (ROOT / "templates" / "layout.html").read_text(encoding="utf-8")
ALC = "※20歳未満の飲酒は法律で禁止されています。"
PR_LEGAL = "「PR」表記のある掲載・記事・投稿は広告を含みます。"

e = lambda s: html.escape(str(s or ""), quote=True)


def page(title, desc, body, root, updated, pr_note="", alcohol=True):
    prbar = f'<div class="prbar">PR｜{e(pr_note)}</div>' if pr_note else ""
    legal = (ALC + " " if alcohol else "") + PR_LEGAL
    out = LAYOUT
    for k, v in {"title": e(title), "description": e(desc), "root": root, "prbar": prbar,
                 "body": body, "legal": e(legal), "updated": e(updated)}.items():
        out = out.replace("{{" + k + "}}", v)
    return out


def media(img="", video="", label=""):
    if video:
        return f'<video src="{e(video)}" autoplay muted loop playsinline preload="metadata"></video>'
    if img:
        return f'<img src="{e(img)}" alt="{e(label)}" loading="lazy">'
    return e(label)


def shop_page(d):
    pr = d.get("pr", {})
    menu = "".join(
        f'<div><div class="slot">{media(m.get("image"), "", "写真：" + m["name"])}</div><b>{e(m["name"])}</b><span>{e(m.get("price"))}</span></div>'
        for m in d.get("menu", []))
    rep = d.get("report") or {}
    report = ""
    if rep:
        report = f'''<section class="blk dark" id="report"><div class="wrap grid2">
  <div class="slot" style="aspect-ratio:9/16;max-height:520px">{media("", rep.get("video"), "インフルエンサーの縦型動画")}</div>
  <div><h2>実食レポ</h2>{'<span class="pr">PR</span>' if pr.get("is_pr") else ''}
  <p>{e(rep.get("text"))}</p><p class="note">レポート：{e(rep.get("by"))}</p>
  {f'<a href="{e(rep["article_url"])}">記事を読む →</a>' if rep.get("article_url") else ''}
  {f'<p class="note">※本レポートは{e(pr.get("sponsor"))}からの依頼・提供を受けたPRです。</p>' if pr.get("is_pr") else ''}</div>
</div></section>'''
    info = "".join(f'<div class="kv"><span>{e(k)}</span><span>{e(v)}</span></div>' for k, v in d.get("info", []))
    links = d.get("links", {})
    btns = "".join(
        f'<a class="btn{cls}" href="{e(links[k])}" target="_blank" rel="noopener">{lab}</a> '
        for k, lab, cls in (("reserve", "予約する", ""), ("instagram", "Instagram", " ghost")) if links.get(k))
    mapq = links.get("map_query")
    mapbox = (f'<iframe title="地図" style="width:100%;aspect-ratio:4/3;border:0;border-radius:12px" loading="lazy" '
              f'src="https://maps.google.com/maps?q={e(mapq)}&output=embed"></iframe>') if mapq else '<div class="slot" style="aspect-ratio:4/3">地図</div>'
    body = f'''<section class="hero">{media(d.get("hero", {}).get("image"), d.get("hero", {}).get("video"), "")}
  <div class="in"><span class="en" style="color:var(--orange);font-size:13px">{e(d.get("type_en"))} ／ {e(d.get("area"))}</span>
  <h1>{e(d["name"])}</h1><p>{e(d.get("catch"))}</p></div></section>
<nav class="tabs"><a href="#menu">看板メニュー</a>{'<a href="#report">実食レポ</a>' if rep else ''}<a href="#info">店舗情報</a><a href="#info">アクセス</a></nav>
<section class="blk" id="menu"><div class="wrap"><h2>看板メニュー</h2><div class="grid3 menu">{menu}</div></div></section>
{report}
<section class="blk" id="info"><div class="wrap grid2"><div><h2>店舗情報</h2>{info}</div><div>{mapbox}<p style="margin-top:14px">{btns}</p></div></div></section>'''
    return page(d["name"], d.get("catch", ""), body, "../../", d.get("updated", ""),
                pr.get("note") if pr.get("is_pr") else "", True)


def item_page(d):
    pr = d.get("pr", {})
    imgs = d.get("images") or [""]
    gallery = "".join(f'<div class="slot" style="aspect-ratio:1">{media(i, "", d["name"])}</div>' for i in imgs[:4])
    specs = "".join(f'<div class="kv"><span>{e(k)}</span><span>{e(v)}</span></div>' for k, v in d.get("specs", []))
    buy = "".join(f'<a class="btn" href="{e(b["url"])}" target="_blank" rel="noopener">{e(b["label"])}</a> ' for b in d.get("buy", []))
    body = f'''<section class="blk"><div class="wrap grid2">
  <div style="display:grid;gap:12px">{gallery}</div>
  <div><span class="en" style="color:var(--orange);font-size:13px">{e(d.get("brand"))}</span>
  {'<p><span class="pr">PR</span></p>' if pr.get("is_pr") else ''}
  <h1 style="font-size:clamp(30px,4vw,44px);margin-top:8px">{e(d["name"])}</h1>
  <p style="font-size:18px;color:#e4e4e7">{e(d.get("catch"))}</p>
  <p style="font-family:'Dela Gothic One';font-size:28px;color:var(--pink);margin:8px 0">{e(d.get("price"))}</p>
  <p>{e(d.get("body"))}</p>{specs}<p style="margin-top:18px">{buy}</p>
  <p class="note">購入は外部ショップ（新しいタブ）で行います。</p></div>
</div></section>'''
    return page(d["name"], d.get("catch", ""), body, "../../", d.get("updated", ""),
                pr.get("note") if pr.get("is_pr") else "", d.get("alcohol", True))


def index_page(title, lead, cards, root="../"):
    body = f'<section class="blk"><div class="wrap"><h1 style="font-size:44px;margin-bottom:10px">{e(title)}</h1><p class="note" style="font-size:14px">{e(lead)}</p><div class="grid3" style="margin-top:24px">{cards}</div></div></section>'
    return page(title, lead, body, root, "", "", True)


def card(href, name, sub, pr, img=""):
    return (f'<a href="{href}" style="text-decoration:none;color:inherit;background:var(--card);border:1px solid var(--line);border-radius:14px;overflow:hidden;display:block">'
            f'<div class="slot" style="aspect-ratio:16/10;border-radius:0;position:relative">{media(img, "", "写真")}'
            f'{"<span class=pr style=position:absolute;top:10px;left:10px>PR</span>" if pr else ""}</div>'
            f'<div style="padding:16px"><b style="font-size:18px;display:block">{e(name)}</b><span class="note" style="font-size:13px">{e(sub)}</span></div></a>')


def main():
    if DIST.exists():
        shutil.rmtree(DIST)
    (DIST / "static").mkdir(parents=True)
    shutil.copy(ROOT / "static" / "site.css", DIST / "static" / "site.css")
    for kind, folder, render, title, lead in (
        ("shops", "shops", shop_page, "お店をさがす", "うどん居酒屋・居酒屋・うどん屋。「PR」表記の店舗は掲載料をいただいているお店です。"),
        ("items", "goods", item_page, "グッズの市場", "休肝日なんて知らねーよストアと、横丁が推す逸品。"),
    ):
        cards = []
        for f in sorted((ROOT / "data" / kind).glob("*.json")):
            d = json.loads(f.read_text(encoding="utf-8"))
            out = DIST / folder / d["slug"] / "index.html"
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(render(d), encoding="utf-8")
            sub = f'{d.get("type", d.get("brand", ""))}・{d.get("area", d.get("price", ""))}'
            img = (d.get("hero", {}) or {}).get("image") or (d.get("images") or [""])[0]
            cards.append(card(f'{d["slug"]}/index.html', d["name"], sub, (d.get("pr") or {}).get("is_pr"), img))
            print("built", out.relative_to(ROOT))
        (DIST / folder / "index.html").write_text(index_page(title, lead, "".join(cards)), encoding="utf-8")


if __name__ == "__main__":
    main()
