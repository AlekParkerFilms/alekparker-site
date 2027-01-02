#!/usr/bin/env python3
"""Build the Alek Parker Films site.

Content lives in content/site.json and content/projects.json.
Run:  python3 build.py   ->  writes the finished site to dist/
To add new work: add an entry to content/projects.json (and its slug to
"selected_work" in site.json if it should show on the homepage), then rebuild.
"""
import hashlib, html, json, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
# Changes whenever the stylesheet or script changes, so browsers never pair new pages with an old cached stylesheet.
ASSET_V = hashlib.sha1((ROOT / "static/css/style.css").read_bytes() + (ROOT / "static/js/site.js").read_bytes()).hexdigest()[:10]
# Vimeo players may play, go full screen and open links in a new tab, but may never take over the whole page
# (without this, Vimeo's security check can replace the site with its bare player page on phones).
VIMEO_SANDBOX = "allow-scripts allow-same-origin allow-presentation allow-popups allow-popups-to-escape-sandbox allow-forms"
OUT = ROOT / "dist"
site = json.loads((ROOT / "content/site.json").read_text())
projects = json.loads((ROOT / "content/projects.json").read_text())
P = {p["slug"]: p for p in projects}
CATS = {c["slug"]: c for c in site["categories"]}
e = lambda s: html.escape(s or "", quote=True)

ICON_OPEN = '<svg class="i-open" width="22" height="22" viewBox="0 0 22 22" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M3 6h16M3 11h16M3 16h16"/></svg>'
ICON_CLOSE = '<svg class="i-close" width="22" height="22" viewBox="0 0 22 22" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M4 4l14 14M18 4L4 18"/></svg>'


def vimeo_src(vid, background=False):
    vid, _, h = vid.partition("/")
    q = ["dnt=1", "autopause=1"]
    if h:
        q.append("h=" + h)
    if background:
        q.remove("autopause=1")
        q += ["autoplay=1", "muted=1", "loop=1", "controls=0", "playsinline=1", "autopause=0",
              "title=0", "byline=0", "portrait=0"]
    else:
        q += ["title=0", "byline=0", "portrait=0", "color=A0784E"]
    return f"https://player.vimeo.com/video/{vid}?{'&amp;'.join(q)}"


THUMBS_FILE = ROOT / "content/vimeo_thumbs.json"
_thumbs = json.loads(THUMBS_FILE.read_text()) if THUMBS_FILE.exists() else {}
_thumb_misses = set()


def vimeo_thumb(vid):
    """Vimeo's own poster image for a video (used when a project has no still of its own).
    Looked up once through Vimeo's public oEmbed API and remembered in content/vimeo_thumbs.json."""
    vid = vid.split("/")[0]
    if vid in _thumbs:
        return _thumbs[vid]
    if vid in _thumb_misses:
        return ""
    try:
        import urllib.request
        url = f"https://vimeo.com/api/oembed.json?url=https%3A//vimeo.com/{vid}&width=1920"
        with urllib.request.urlopen(url, timeout=8) as r:
            data = json.loads(r.read().decode())
        thumb = data.get("thumbnail_url", "")
        if thumb:
            thumb = thumb.split("?")[0]
            import re as _re
            thumb = _re.sub(r"_\d+x\d+$", "_1920x1080", thumb)
            _thumbs[vid] = thumb
            THUMBS_FILE.write_text(json.dumps(_thumbs, indent=2) + "\n")
        return thumb
    except Exception:
        _thumb_misses.add(vid)
        return ""


def frame(p=None, label="", embed=False, extra_class="", vimeo=None, background=False, title=""):
    """A 16:9 media frame: player, still image, or labelled placeholder."""
    cls = ("frame " + extra_class).strip()
    vimeo = vimeo if vimeo is not None else (p or {}).get("vimeo", "")
    title = title or (p or {}).get("title", "")
    if embed and vimeo:
        allow = "autoplay; fullscreen; picture-in-picture"
        return (f'<div class="{cls}"><iframe src="{vimeo_src(vimeo, background)}" title="{e(title)}" '
                f'allow="{allow}" allowfullscreen sandbox="{VIMEO_SANDBOX}" loading="lazy"></iframe></div>')
    if p and p.get("still"):
        return f'<div class="{cls}"><img src="/assets/stills/{e(p["still"])}" alt="{e(title)}" loading="lazy"></div>'
    thumb = vimeo_thumb(vimeo) if vimeo else ""
    if thumb:
        return f'<div class="{cls}"><img src="{e(thumb)}" alt="{e(title)}" loading="lazy"></div>'
    return f'<div class="{cls}"><span class="frame__label">[ {e(label or title)} ]</span></div>'


def page(title, body, current="", description=""):
    desc = description or site["description"]
    full_title = f"{title} — {site['site_name']}" if title else f"{site['site_name']} — Documentary, Branded & Commercial Films"
    robots = '<meta name="robots" content="noindex, nofollow">' if site.get("staging") else ""
    vimeo_js = '<script src="https://player.vimeo.com/api/player.js" defer></script>' if "player.vimeo.com" in body else ""
    banner = '<div class="staging-banner">Private preview — not yet public</div>' if site.get("staging") else ""
    nav = []
    for href, label, key in [("/work/", "Work", "work"), ("/#services", "Services", "services"), ("/about/", "About", "about"), ("/about/#contact", "Contact", "contact")]:
        cur = ' aria-current="page"' if key == current else ""
        nav.append(f'<a href="{href}"{cur}>{label.upper()}</a>')
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(full_title)}</title>
<meta name="description" content="{e(desc)}">
{robots}
<meta property="og:title" content="{e(full_title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:type" content="website">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@400;500;600;700&amp;display=swap" rel="stylesheet">
<link rel="stylesheet" href="/css/style.css?v={ASSET_V}">
</head>
<body>
{banner}
<header class="site-header wrap">
<a class="logo" href="/">{e(site['logo_text'])}</a>
<button class="menu-btn" type="button" aria-label="Open menu" aria-expanded="false">{ICON_OPEN}{ICON_CLOSE}</button>
<nav class="nav" aria-label="Main">{''.join(nav)}</nav>
</header>
<main>
{body}
</main>
<footer class="site-footer wrap">
<span>© 2026 {e(site['site_name'])}</span>
<span>Documentary · Branded · Commercial</span>
</footer>
{vimeo_js}<script src="/js/site.js?v={ASSET_V}" defer></script>
</body>
</html>
"""


def tile(p, large=False):
    anchor = f'#{p["anchor"]}' if p.get("anchor") else ""
    return (f'<a class="tile" href="/work/{p["slug"]}/{anchor}">{frame(p)}'
            f'<span class="tile__t">{e(p["title"])}</span><span class="tile__m">{e(p["meta"])}</span></a>')


def cta_band(text="Let’s connect"):
    return (f'<section class="wrap section" style="padding-bottom:120px"><div class="cta-band">'
            f'<div class="cta-band__t">{e(text)}</div>'
            f'<a class="btn btn--solid" href="/about/#contact">{"Get in touch" if text == "Let’s connect" else "Let’s connect"}</a></div></section>')


def contact_block():
    return f"""<section id="contact" class="wrap section" style="padding-bottom:120px">
<div class="contact">
<div class="contact__text"><h2 class="h2">Let’s connect</h2>
<p>Brand docs, athlete and founder profiles, campaigns. Tell us what you're making and we'll come back with an approach and a budget range.</p></div>
<div class="contact__actions">
<a class="btn btn--solid" href="mailto:{e(site['email'])}">{e(site['email'])}</a>
<a class="btn" href="{e(site['instagram'])}" rel="noopener">Instagram {e(site['instagram_handle'])}</a>
<div class="contact__loc">{e(site['location'])}</div>
</div></div></section>"""


def build_home():
    hw = site["how_we_work"]
    hero_overlay = hero_caption = ""
    if site.get("hero_vimeo_id"):
        hero_caption = (f'<p class="hero__title meta">{e(site.get("hero_title", ""))}</p>' if site.get("hero_title") else "")
        hero_overlay = ('<button class="hero__sound" type="button" aria-pressed="false" aria-label="Turn sound on">'
                         '<svg class="i-muted" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M4 9h4l5-4v14l-5-4H4z"/><path d="M17 9l5 6M22 9l-5 6"/></svg>'
                         '<svg class="i-sound" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M4 9h4l5-4v14l-5-4H4z"/><path d="M16.5 8.5a5 5 0 0 1 0 7M19 6a8.5 8.5 0 0 1 0 12"/></svg>'
                         '</button>')
    hero_wide = frame(label="Hero reel — 30–60 sec loop, muted", embed=True, extra_class="frame--wide",
                      vimeo=site.get("hero_vimeo_id", ""), background=True, title="Showreel")
    steps = "".join(f'<li><span class="steps__n">{i:02d}</span><div><div class="steps__t">{e(s["title"])}</div>'
                    f'<div class="steps__b">{e(s["body"])}</div></div></li>' for i, s in enumerate(hw["steps"], 1))
    cards = "".join(f'<a class="card" href="/{c["slug"]}/"><span class="card__t">{e(c["title"])}</span>'
                    f'<span class="card__b">{e(c["card"])}</span><span class="card__cta">View work →</span></a>'
                    for c in site["categories"])
    feats = []
    for i, slug in enumerate(site["featured"]):
        p = P[slug]
        link = "View the series →" if p.get("episodes") else "Watch the film →"
        feats.append(f'<div class="feature{" feature--flip" if i % 2 else ""}">'
                     f'<a class="feature__media" href="/work/{slug}/">{frame(p)}</a>'
                     f'<div class="feature__text"><h2 class="h2">{e(p["title"])}</h2><div class="meta">{e(p["meta"])}</div>'
                     f'<p>{e(p.get("summary", ""))}</p><a class="textlink" href="/work/{slug}/">{link}</a></div></div>')
    work = "".join(tile(P[s]) for s in site["selected_work"])
    clients = "".join(f"<li>{e(c)}</li>" for c in site["clients"])
    sv = site.get("services")
    services_html = ""
    if sv:
        items = "".join(f'<li><span class="services__t">{e(i["title"])}</span><span class="services__b">{e(i["body"])}</span></li>' for i in sv["items"])
        services_html = (f'<section id="services" class="wrap section"><div class="split">'
                         f'<div class="split__a"><p class="eyebrow">Services</p><h2 class="h2">{e(sv["title"])}</h2>'
                         f'<p class="lede" style="font-size:17px;line-height:1.6;margin-top:20px">{e(sv["body"])}</p>'
                         f'<a class="btn" style="margin-top:28px" href="/about/#contact">Check availability</a></div>'
                         f'<ul class="services split__b">{items}</ul></div></section>')
    body = f"""<section class="hero wrap">
<div class="hero__media">{hero_wide}{hero_overlay}</div>{hero_caption}
<div class="hero__below"><p class="hero__desc">{e(site['description'])}</p>
<div class="btn-row"><a class="btn btn--solid" href="#selected-work">View work</a><a class="btn" href="/about/#contact">Let’s connect</a></div></div>
</section>
<section class="wrap section"><p class="eyebrow">What we make</p><div class="cards">{cards}</div></section>
<section id="work" class="wrap section"><p class="eyebrow">Featured documentary</p>{''.join(feats)}</section>
<section id="selected-work" class="wrap section"><p class="eyebrow">Selected work</p><div class="grid">{work}</div>
<div class="all-work"><a class="btn" href="/work/">All work</a></div></section>
<section class="wrap section"><div class="split">
<div class="split__a"><p class="eyebrow">How we work</p><h2 class="h2">{e(hw['title'])}</h2><p class="lede" style="font-size:17px;line-height:1.6;margin-top:20px">{e(hw['body'])}</p></div>
<ol class="steps split__b">{steps}</ol></div></section>
{services_html}
<section class="wrap section"><p class="eyebrow">Clients</p><ul class="clients">{clients}</ul></section>
{contact_block()}"""
    write("index.html", page("", body, current="work"))


def build_category(c):
    if c.get("order"):
        # A hand-set order: "slug" for a project, or "slug#film-N" for one film of a multi-film project.
        tiles = []
        for item in c["order"]:
            slug, _, anchor = item.partition("#")
            p = P[slug]
            if anchor:
                wt = next(w for w in p["work_tiles"] if w.get("anchor") == anchor)
                tiles.append(tile({**p, **wt}))
            else:
                tiles.append(tile(p))
        grid = "".join(tiles)
    else:
        films = [p for p in projects if c["slug"] in p.get("categories", [])]
        # A project marked category_split shows one tile per film here too.
        # category_films can limit which of its films a split project shows on a given category page.
        def split_tiles(p):
            keep = p.get("category_films", {}).get(c["slug"])
            return "".join(tile({**p, **wt}) for wt in p["work_tiles"] if not keep or wt.get("anchor") in keep)
        grid = "".join(split_tiles(p) if p.get("category_split") and p.get("work_tiles") else tile(p) for p in films)
    others = "".join(f'<a href="/{o["slug"]}/">{e(o["title"])} <span aria-hidden="true">→</span></a>'
                     for o in site["categories"] if o["slug"] != c["slug"])
    body = f"""<section class="wrap page-head"><a class="back" href="/">← Home</a>
<p class="eyebrow">What we make</p><h1 class="h1">{e(c['title'])}</h1><p class="lede">{e(c['intro'])}</p></section>
<section class="wrap" style="padding-top:72px"><div class="grid grid--large">{grid}</div></section>
<section class="wrap section"><p class="eyebrow">More of what we make</p><div class="more">{others}</div></section>
{cta_band()}"""
    write(f"{c['slug']}/index.html", page(c["title"], body, description=c["intro"]))


def build_project(p):
    cats = [CATS[s] for s in p.get("categories", []) if s in CATS]
    back = f'<a class="back" href="/{cats[0]["slug"]}/">← {e(cats[0]["title"])}</a>' if cats else '<a class="back" href="/">← Home</a>'
    if p.get("youtube_playlist") and p.get("vimeo"):
        player = (frame(p, embed=True, label="Trailer", title=p["title"] + " — Trailer").replace('<div class="frame"', '<div class="frame" id="main-player"', 1) +
                  f'<a class="textlink" style="margin-top:16px" href="https://www.youtube.com/playlist?list={e(p["youtube_playlist"])}" rel="noopener">Watch all {len(p.get("episodes", []))} episodes on the World Surf League YouTube channel →</a>')
    elif p.get("youtube_playlist"):
        player = (f'<div class="frame"><iframe src="https://www.youtube-nocookie.com/embed/videoseries?list={e(p["youtube_playlist"])}" '
                  f'title="{e(p["title"])}" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen loading="lazy"></iframe></div>'
                  f'<a class="textlink" style="margin-top:16px" href="https://www.youtube.com/playlist?list={e(p["youtube_playlist"])}" rel="noopener">Watch all {len(p.get("episodes", []))} episodes on the World Surf League YouTube channel →</a>')
    elif p.get("films"):
        # Several films for one client, stacked full width, each with its own title and note.
        cells = []
        for n, f in enumerate(p["films"], 1):
            src = vimeo_src(f["vimeo"]) + "&amp;autoplay=1"
            media = (f'<div class="frame"><button class="yt-facade" type="button" data-src="{src}" aria-label="Play {e(f["title"])}">'
                     f'<img src="/assets/stills/{e(f["still"])}" alt="" loading="lazy"><span class="ep-play" aria-hidden="true"></span></button></div>')
            sub = f'<div class="meta" style="margin-top:6px">{e(f["meta"])}</div>' if f.get("meta") else ""
            note = f'<p class="film__note">{e(f["note"])}</p>' if f.get("note") else ""
            cells.append(f'<div class="film" id="film-{n}">{media}<div class="film__t">{e(f["title"])}</div>{sub}{note}</div>')
        player = '<div class="films">' + "".join(cells) + "</div>"
    elif p.get("vimeo_parts"):
        stills = p.get("still_parts") or []
        cells = []
        for i, v in enumerate(p["vimeo_parts"], 1):
            part = dict(p, still=stills[i - 1] if i <= len(stills) else "")
            lab = (p.get("part_labels") or [])[i - 1] if i <= len(p.get("part_labels") or []) else f"Part {i}"
            if p.get("poster_players") and part["still"]:
                # Show the custom thumbnail with a play button; load the Vimeo player only when clicked.
                src = vimeo_src(v) + "&amp;autoplay=1"
                media = (f'<div class="frame"><button class="yt-facade" type="button" data-src="{src}" aria-label="Play {e(p["title"] + " — " + lab)}">'
                         f'<img src="/assets/stills/{e(part["still"])}" alt="" loading="lazy"><span class="ep-play" aria-hidden="true"></span></button></div>')
            else:
                media = frame(part, embed=True, vimeo=v, label=lab, title=p["title"] + " — " + lab)
            cells.append(f'<div>{media}'
                         f'<div class="meta">{e(lab)}</div></div>')
        player = '<div class="parts">' + "".join(cells) + "</div>"
    else:
        if p.get("vertical_films"):
            # Several vertical films shown together as tall players, three across.
            cells = []
            for f in p["vertical_films"]:
                src = vimeo_src(f["vimeo"]) + "&amp;autoplay=1"
                if f.get("still"):
                    media = (f'<div class="frame frame--tall"><button class="yt-facade" type="button" data-src="{src}" aria-label="Play {e(f["title"])}">'
                             f'<img src="/assets/stills/{e(f["still"])}" alt="" loading="lazy"><span class="ep-play" aria-hidden="true"></span></button></div>')
                else:
                    media = frame(p, embed=True, vimeo=f["vimeo"], label=f["title"], title=f["title"], extra_class="frame--tall")
                cells.append(f'<div>{media}<div class="meta">{e(f["title"])}</div></div>')
            player = '<div class="social-grid social-grid--tall">' + "".join(cells) + "</div>"
        elif p.get("vertical") and p.get("still_vertical") and p.get("vimeo"):
            # Vertical film: tall player with its own vertical thumbnail, centered.
            src = vimeo_src(p["vimeo"]) + "&amp;autoplay=1"
            player = (f'<div class="tall-player"><div class="frame frame--tall"><button class="yt-facade" type="button" data-src="{src}" aria-label="Play {e(p["title"])}">'
                      f'<img src="/assets/stills/{e(p["still_vertical"])}" alt="" loading="lazy"><span class="ep-play" aria-hidden="true"></span></button></div></div>')
        else:
            player = frame(p, embed=True, label="Vimeo embed")
        if p.get("player_label"):
            player += f'<div class="meta" style="margin-top:12px">{e(p["player_label"])}</div>'
    text = ""
    if p.get("lede"):
        text += f'<p class="big">{e(p["lede"])}</p>'
    for para in p.get("body", []) or ([p["summary"]] if p.get("summary") else []):
        text += f"<p>{e(para)}</p>"
    if p.get("related"):
        text += f'<a class="textlink" style="align-self:flex-start" href="{e(p["related"]["href"])}">{e(p["related"]["label"])}</a>'
    if p.get("note"):
        text += (f'<p class="eyebrow" style="margin:20px 0 -8px">{e(p.get("note_title", ""))}</p>'
                 f'<p>{e(p["note"])}</p>')
    credits = "".join(f"<div><dt>{e(k)}</dt><dd>{e(v)}</dd></div>" for k, v in p.get("credits", []))
    details = ""
    if text or credits:
        details = (f'<section class="wrap"><div class="project-body"><div class="project-body__text">{text}</div>'
                   f'{"<dl class=credits>" + credits + "</dl>" if credits else ""}</div></section>')
    trailers = ""
    if p.get("trailers"):
        def extra(tr):
            if tr.get("youtube") and tr.get("still"):
                media = (f'<div class="frame"><button class="yt-facade" type="button" data-yt="{e(tr["youtube"])}" aria-label="Play {e(tr["title"])}">'
                         f'<img src="/assets/stills/{e(tr["still"])}" alt="" loading="lazy"><span class="ep-play" aria-hidden="true"></span></button></div>')
            elif tr.get("youtube"):
                media = (f'<div class="frame"><iframe src="https://www.youtube-nocookie.com/embed/{e(tr["youtube"])}?rel=0" '
                         f'title="{e(tr["title"])}" allow="encrypted-media; picture-in-picture; fullscreen" allowfullscreen loading="lazy"></iframe></div>')
            elif tr.get("vimeo") and tr.get("still"):
                src = vimeo_src(tr["vimeo"]) + "&amp;autoplay=1"
                media = (f'<div class="frame"><button class="yt-facade" type="button" data-src="{src}" aria-label="Play {e(tr["title"])}">'
                         f'<img src="/assets/stills/{e(tr["still"])}" alt="" loading="lazy"><span class="ep-play" aria-hidden="true"></span></button></div>')
            else:
                media = frame(p, embed=True, vimeo=tr["vimeo"], label=tr["title"], title=p["title"] + " — " + tr["title"])
            note = f'<p style="margin-top:8px;font-size:15px;line-height:1.55;color:var(--ink-3)">{e(tr["note"])}</p>' if tr.get("note") else ""
            sub = f'<div class="meta" style="margin-top:4px">{e(tr["meta"])}</div>' if tr.get("meta") else ""
            style = ' style="color:var(--ink)"' if tr.get("note") else ""
            return f'<div>{media}<div class="meta"{style}>{e(tr["title"])}</div>{sub}{note}</div>'
        cells = "".join(extra(tr) for tr in p["trailers"])
        trailers = f'<section class="wrap section"><p class="eyebrow">{e(p.get("extras_title", "Trailers"))}</p><div class="parts">{cells}</div></section>'
    if p.get("social"):
        # Vertical social cuts: shown only on this project page, using Vimeo's own thumbnails.
        def social_media(sv):
            if sv.get("still"):
                src = vimeo_src(sv["vimeo"]) + "&amp;autoplay=1"
                return (f'<div class="frame{" frame--tall" if p.get("social_vertical") else ""}"><button class="yt-facade" type="button" data-src="{src}" aria-label="Play {e(sv["title"])}">'
                        f'<img src="/assets/stills/{e(sv["still"])}" alt="" loading="lazy"><span class="ep-play" aria-hidden="true"></span></button></div>')
            return frame(p, embed=True, vimeo=sv["vimeo"], label=sv["title"], title=sv["title"])
        cells = "".join(
            f'<div>{social_media(sv)}'
            f'<div class="meta">{e(sv["title"])}</div></div>' for sv in p["social"])
        trailers += f'<section class="wrap section"><p class="eyebrow">{e(p.get("social_title", "Social"))}</p><div class="social-grid{" social-grid--tall" if p.get("social_vertical") else ""}">{cells}</div></section>'
    eps = ""
    if p.get("episodes"):
        cards = []
        for i, ep in enumerate(p["episodes"], 1):
            ep = ep if isinstance(ep, dict) else {"title": ep, "youtube": ""}
            yid = ep.get("youtube", "")
            if yid:
                img = (f'<div class="frame"><img src="https://i.ytimg.com/vi/{e(yid)}/maxresdefault.jpg" '
                       f'onerror="this.onerror=null;this.src=\'https://i.ytimg.com/vi/{e(yid)}/hqdefault.jpg\'" alt="" loading="lazy">'
                       f'<span class="ep-play" aria-hidden="true"></span></div>')
                href = f"https://www.youtube.com/watch?v={e(yid)}"
            else:
                img, href = '<div class="frame"><span class="frame__label">[ Episode still ]</span></div>', "#"
            cards.append(f'<a class="tile ep" href="{href}" data-yt="{e(yid)}" rel="noopener">{img}'
                         f'<span class="tile__m">Episode {i:02d}</span><span class="tile__t">{e(ep["title"])}</span></a>')
        eps = (f'<section class="wrap section"><p class="eyebrow">Episodes</p>'
               f'<p class="muted" style="margin:-12px 0 24px;font-size:15px">Select an episode to play it above.</p>'
               f'<div class="grid">{"".join(cards)}</div></section>')
    body = f"""<section class="wrap page-head">{back}
<h1 class="h1" style="margin-top:16px">{e(p['title'])}</h1><div class="meta" style="margin-top:16px;color:var(--accent)">{e(p['meta'])}</div>
<div style="margin-top:40px">{player}</div></section>
{details}{trailers}{eps}
{cta_band("Want a film like this for your brand?")}"""
    write(f"work/{p['slug']}/index.html", page(p["title"], body, description=p.get("summary", "")))


def build_all_work():
    order = []
    for s in site["featured"] + site["selected_work"] + [p["slug"] for p in projects]:
        if s in P and s not in order:
            order.append(s)
    def work_tiles(p):
        # A project with several films can show one tile per film on All Work, all linking to its page.
        if not p.get("work_tiles"):
            return tile(p)
        return "".join(tile({**p, **t}) for t in p["work_tiles"])
    # Projects with a thumbnail first; projects still waiting on one go to the bottom (order otherwise unchanged).
    order.sort(key=lambda s: 0 if (P[s].get("still") or P[s].get("work_tiles")) else 1)
    grid = "".join(work_tiles(P[s]) for s in order)
    chips = "".join(f'<a class="chip" href="/{c["slug"]}/">{e(c["title"])}</a>' for c in site["categories"])
    body = f"""<section class="wrap page-head"><a class="back" href="/">← Home</a>
<p class="eyebrow">Work</p><h1 class="h1">All work</h1>
<nav class="chips" aria-label="Browse by category">{chips}</nav></section>
<section class="wrap" style="padding-top:56px"><div class="grid">{grid}</div></section>
{cta_band()}"""
    write("work/index.html", page("All work", body, current="work", description="Documentary, branded and commercial films by Alek Parker Films."))


def build_about():
    a = site["about"]
    paras = "".join(f"<p>{e(x)}</p>" for x in a["paragraphs"])
    portrait = (f'<div class="frame"><img src="/assets/{e(a["portrait"])}" alt="Alek Parker"></div>' if a.get("portrait")
                else '<div class="frame"><span class="frame__label">[ Portrait — on set or in the water ]</span></div>')
    credits = "".join(f'<div><span class="y">{e(c["year"])}</span><span class="t">{e(c["title"])}</span><span class="r">{e(c["role"])}</span></div>'
                      for c in a["credits"])
    if site.get("form_netlify"):
        # Netlify Forms: Netlify collects submissions and emails them; the hidden field is a spam trap.
        form_open = ('<form class="form" name="contact" method="POST" action="/thanks/" data-netlify="true" netlify-honeypot="company_website">'
                     '<input type="hidden" name="form-name" value="contact">'
                     '<p hidden><label>Leave this empty<input name="company_website"></label></p>')
    elif site.get("form_endpoint"):
        # Formspree: the form is sent in the background, then the visitor lands on /thanks/.
        form_open = (f'<form class="form" action="{e(site["form_endpoint"])}" method="POST" data-ajax-form>'
                     '<p hidden><label>Leave this empty<input name="_gotcha" tabindex="-1" autocomplete="off"></label></p>')
    else:
        form_open = f'<form class="form" action="mailto:{e(site["email"])}" method="post" enctype="text/plain">'
    body = f"""<section class="wrap page-head"><a class="back" href="/">← Home</a></section>
<section class="wrap about-top">
<div class="about-top__img">{portrait}</div>
<div class="about-top__text"><p class="eyebrow">About</p><h1 class="h1">{e(a['headline'])}</h1><div class="prose">{paras}</div></div>
</section>
<section id="contact" class="wrap section" style="padding-bottom:120px"><div class="about-contact">
<div class="about-contact__text"><h2 class="h2">Let's make something.</h2>
<p>Share a little about the project and we'll reply within two business days with questions, an approach and a budget range.</p>
<a href="mailto:{e(site['email'])}">{e(site['email'])}</a><a href="{e(site['instagram'])}" rel="noopener">Instagram {e(site['instagram_handle'])}</a></div>
{form_open}
<div class="form__row"><label>Name<input type="text" name="name" autocomplete="name" required></label><label>Email<input type="email" name="email" autocomplete="email" required></label></div>
<div class="form__row"><label>Company / brand<input type="text" name="company" autocomplete="organization"></label><label>Budget range (optional)<input type="text" name="budget"></label></div>
<label>Tell us about the project<textarea name="message" rows="5" required></textarea></label>
<button class="btn btn--solid" type="submit">Send inquiry</button>
</form></div></section>"""
    write("about/index.html", page("About", body, current="about", description=a["paragraphs"][0]))


def write(rel, text):
    path = OUT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def build_extras():
    # Thank-you page after the contact form, a 404 page, and a sitemap for search engines.
    thanks = ('<section class="wrap page-head" style="padding-bottom:160px"><p class="eyebrow">Message sent</p>'
              '<h1 class="h1">Thanks for reaching out.</h1>'
              '<p class="lede">We\'ll reply within two business days with questions, an approach and a budget range.</p>'
              '<div class="btn-row" style="margin-top:32px"><a class="btn btn--solid" href="/work/">View work</a><a class="btn" href="/">Home</a></div></section>')
    write("thanks/index.html", page("Thanks", thanks))
    lost = ('<section class="wrap page-head" style="padding-bottom:160px"><p class="eyebrow">Page not found</p>'
            '<h1 class="h1">This page has moved or no longer exists.</h1>'
            '<div class="btn-row" style="margin-top:32px"><a class="btn btn--solid" href="/work/">View work</a><a class="btn" href="/">Home</a></div></section>')
    write("404.html", page("Page not found", lost))
    # Old category addresses keep working by sending visitors to the current category page.
    moved = {"fashion-jewelry": "commercial-social", "fashion-luxury": "commercial-social",
             "commercial-branded": "commercial-social", "documentary-series": "documentary-branded"}
    titles = {c["slug"]: c["title"] for c in site["categories"]}
    for old, new in moved.items():
        write(f"{old}/index.html", f'<!doctype html><meta charset="utf-8"><title>{e(titles[new])}</title>'
              f'<link rel="canonical" href="/{new}/"><meta http-equiv="refresh" content="0; url=/{new}/">'
              f'<a href="/{new}/">{e(titles[new])}</a>')
    base = site.get("site_url", "").rstrip("/")
    if base and not site.get("staging"):
        urls = ["/", "/about/", "/work/"] + [f"/{c['slug']}/" for c in site["categories"]] + [f"/work/{p['slug']}/" for p in projects]
        xml = "".join(f"<url><loc>{base}{u}</loc></url>" for u in urls)
        write("sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{xml}</urlset>\n')
        (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {base}/sitemap.xml\n")


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(ROOT / "static", OUT)
    robots = "User-agent: *\nDisallow: /\n" if site.get("staging") else "User-agent: *\nAllow: /\n"
    (OUT / "robots.txt").write_text(robots)
    build_home()
    build_about()
    build_all_work()
    for c in site["categories"]:
        build_category(c)
    for p in projects:
        build_project(p)
    build_extras()
    missing = [s for s in site["selected_work"] + site["featured"] if s not in P]
    if missing:
        raise SystemExit(f"Unknown project slugs in site.json: {missing}")
    print(f"Built {sum(1 for _ in OUT.rglob('*.html'))} pages into {OUT}")


if __name__ == "__main__":
    main()
