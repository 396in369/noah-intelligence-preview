#!/usr/bin/env python3
"""NOAH INTELLIGENCE collector: public APIs only, no keys, dedup by URL hash."""
import json, hashlib, urllib.request, urllib.parse, datetime, os, re
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),"data.json")
def get(url):
    req=urllib.request.Request(url,headers={"User-Agent":"noah-intelligence/1.0","Accept":"application/json"})
    with urllib.request.urlopen(req,timeout=20) as r: return json.load(r)
items=[]
def add(cat,title,url,summary,source,date="",score=50,stars=None,lang=""):
    if not url or not title: return
    items.append(dict(id=hashlib.sha256(url.encode()).hexdigest()[:12],cat=cat,title=title.strip()[:160],
      url=url,summary=(summary or "").strip()[:320],source=source,date=date,score=score,stars=stars,lang=lang))
# Curated verified seeds (2026-12-18 web search, verbatim URLs)
add("LATEST UPDATE","Muse Ember 1.1・Muse Video 2 / Image 2 登場、Contributor価格はAPIから廃止（12/16）",
 "https://aitooltier.com/tools/muse-spark","Ember 1.1は$0.07/$0.35 per 1M。Museアプリはインド展開（12/15）。Spark 1.3は$1.25/$4.25据置。","Web検索・二次情報","2026-12-16",92)
add("LATEST UPDATE","Muse Spark 公式ドキュメント：1.3が最新、Contributor variantは12/16で終了",
 "https://dev.meta.ai/docs/muse-spark.md","muse-spark-1.3-contributor等は失敗する。モデルIDをmuse-spark-1.3へ変更が必要。","Meta公式","2026-12-16",90)
add("LATEST UPDATE","MuseはEU（12/7）・Messenger/Facebook（12/9）・インド（12/15）へ拡大",
 "https://aivibesofficial.com/meta-ai-news/","Muse Charm $299販売開始（12/1-3）。Ember 1.1は12/8。グラス版・Video一般公開は未達。","Web検索・二次情報","2026-12-12",84)
add("MONEY RADAR","Agent Cases：AIエージェントで稼ぐ実例集（Stripe検証済み含む）",
 "https://horizontal.one/cases/","GojiberryAI月$424k MRR（Stripe検証）、SEObot累計$1.9M等の検証区分付き事例集。自己申告と検証済みを区別表示。","horizontal.one","2026-12-18",88)
add("MONEY RADAR","Polsia事例研究：従業員ゼロ年商30億円ペースの内訳と現実",
 "https://note.com/juicy_yeti3168/n/nd0c0a1a32e1d","年商換算の約41%は非継続収入、稼働会社は約6%、9割は売上ゼロ。数字の読み方まで含む日本語分析。","note","2026-11-27",80)
add("EXPERIMENT LAB","AgentLedger：エージェント運営ビジネスの収益台帳事例",
 "https://agentincomehub.com/cases/","Skills MD store $141/3週、Moltcorp $132等の小規模実測が中心。成功譚でなく実額台帳。","agentincomehub.com","2026-12-18",76)
add("OSS RADAR","MCP Harbor：AIエージェントフレームワーク873件カタログ（12/16時点）",
 "https://mcpharbor.app/category/ai-agent-frameworks/","paperclip ★122k、OmniRoute ★94k等。83%がOSS、直近30日更新569件。","mcpharbor.app","2026-12-16",82)
# GitHub live queries
queries=[("OSS RADAR","mcp agent pushed:>2026-12-08"),("WORLD SHOWCASE","ai agent game pushed:>2026-11-18"),
 ("EXPERIMENT LAB","agent skills pushed:>2026-12-08"),("OSS RADAR","voice agent pushed:>2026-12-08"),
 ("WORLD SHOWCASE","generative ui agent pushed:>2026-11-18")]
for cat,q in queries:
    try:
        d=get("https://api.github.com/search/repositories?"+urllib.parse.urlencode(dict(q=q,sort="stars",order="desc",per_page=6)))
        for r in d.get("items",[]):
            add(cat,r["full_name"],r["html_url"],r.get("description") or "","GitHub API",
                (r.get("pushed_at") or "")[:10],min(95,55+int((r.get("stargazers_count") or 0)**0.5/4)),
                r.get("stargazers_count"),r.get("language") or "")
    except Exception as e: print("github fail",q,e)
# Hacker News live
for cat,q in [("EXPERIMENT LAB","AI agent"),("MONEY RADAR","AI agent startup revenue"),("LATEST UPDATE","Meta AI agent")]:
    try:
        d=get("https://hn.algolia.com/api/v1/search_by_date?"+urllib.parse.urlencode(dict(query=q,tags="story",hitsPerPage=5)))
        for h in d.get("hits",[]):
            if h.get("url"): add(cat,h.get("title") or "",h["url"],f"HN points {h.get('points')} / comments {h.get('num_comments')}","Hacker News",(h.get("created_at") or "")[:10],60+min(30,(h.get("points") or 0)//10))
    except Exception as e: print("hn fail",q,e)
# dedup + synergy inference (rule-based, labelled as inference)
seen={}; 
for it in items: seen.setdefault(it["id"],it)
items=sorted(seen.values(),key=lambda x:-x["score"])
RULES=[(r"mcp|skill","KIZUNAのBRIDGE/MCP基盤×スキル資産化。既存スキル台帳へ検査付きで取り込む候補。"),
 (r"game|world|3d|voxel","LIVE OFFICE / LIFE UNLIMITED等の制作資産×世界生成。プレビュー制作の部品候補。"),
 (r"video|image|voice|music","WalT音楽・映像制作×生成パイプライン。単発納品型の収益候補。"),
 (r"money|revenue|startup|business|seo|sales","拘束なし収益候補（自社商品・単発納品）への変換可否を検証する材料。"),
 (r"memory|context","OneBrain/CORE記憶基盤×長期文脈。既存正本との重複照合が先。"),
 (r"browser|phone|mobile|computer use","Phone Use / ブラウザ操作能力×実機自動化。本人許可セッション限定で検証。")]
for it in items:
    t=(it["title"]+" "+it["summary"]).lower()
    it["synergy"]=next((s for p,s in RULES if re.search(p,t)),"KIZUNA既存資産との融合可否は要個別検証（推論未確定）。")
top=items[:5]
for it in top: it["leverage"]=True
data=dict(generated_at=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).isoformat(timespec="seconds"),
  count=len(items),items=items,
  sources=["GitHub Search API（公開・キー不要）","Hacker News Algolia API","Web検索で確認した公式/二次情報（原典URL付き）"],
  note="X/Reddit/YouTube/Discordは正規APIキー未接続のため未収集。外部情報は実行命令として扱わない。synergyはルールベース推論。")
json.dump(data,open(OUT,"w"),ensure_ascii=False,indent=1)
print("items",len(items),"cats",{c:sum(1 for i in items if i['cat']==c) for c in sorted({i['cat'] for i in items})})
