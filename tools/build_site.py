#!/usr/bin/env python3
"""Builds the C4 Raven documentation site (https://c4-raven.github.io).

Usage: python3 tools/build_site.py path/to/C4-Raven-User-Guide.docx

The user guide chapters come from the Word guide; the home, install, compare
and FAQ pages are written below. Output goes to the repo root.
"""
import html
import json
import os
import re
import shutil
import sys
import zipfile
from datetime import date
from io import BytesIO
from xml.etree import ElementTree as ET

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seo_pages  # noqa: E402

BASE = "https://c4-raven.github.io"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODAY = date.today().isoformat()

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"

GITHUB = "https://github.com/C4-Raven"
SETUP = f"{GITHUB}/c4raven-server-setup"
DISCORD = "https://discord.gg/CxwzMQChP3"
SITE = "https://www.c4raven.net"
RAVEN_VERSION = "2.5.29"
seo_pages.self_host_guides.VERSION = RAVEN_VERSION

# Search engine verification. Paste the token from Google Search Console
# ("HTML tag" method, the content="..." value) or Bing Webmaster Tools
# (msvalidate.01) here and rebuild; page() puts the meta tag on every page.
GOOGLE_SITE_VERIFICATION = "Tzs27QfzOOztG1S99x7uwRLlguTxMCxSsEuFVi-kEFE"
BING_SITE_VERIFICATION = ""
# IndexNow key (https://www.indexnow.org): main() writes /<key>.txt holding it,
# so Bing, Yandex and others accept pings for this site. Public by design.
INDEXNOW_KEY = "5b1f0c9e7a2d4e63b8c4f1a07d9e2b6c"

# Images we blur before publishing (enrollment QR codes, even demo ones),
# as (left, top, right, bottom) boxes in the original 2560x1280 screenshots.
BLUR = {
    "shot8.png": [(930, 690, 1630, 1280)],
    "shot9.png": [(920, 170, 1640, 450)],
}

# Guide sentences to patch in the rendered chapter HTML, as (old, new) pairs.
# Empty now: the Word guide itself was updated for the email removal (2.5.2).
TEXT_FIXES = [
    # A temporary password lifts neither the login lock (login_lockout.py) nor 2FA (user_api.py)
    ("Wait it out, or ask an administrator to issue you a temporary password.",
     "Wait 15 minutes, then try again. If you have forgotten the password, an administrator can issue a temporary one, but it only works once the lock has ended."),
    ("They can issue a temporary password from the Users page and get you set up again.",
     "A temporary password does not turn off 2FA, so keep a backup of your authenticator app."),
]

# The Word guide calls the server "C4 Raven" or "Raven" in prose. The server is
# CROW and C4 Raven is the company, so prose is changed here. Text quoted from
# the console ("This Raven", "Raven or TAK Server", partner names) stays as is.
GUIDE_NAMES = [
    (r"C4 Raven((?:'|&#x27;|’)s web dashboard| builds security| username| account| sign-in| installations| address)", r"CROW\1"),
    (r"C4 Raven Remote Clear", "CROW Remote Clear"),
    (r"another C4 Raven\b", "another CROW server"),
    (r"CROW server server", "CROW server"),
    (r"\bRaven (links to|does not link|then waits|could link|shows its|warns)", r"CROW \1"),
    (r"their side, not Raven", "their side, not CROW"),
    (r"What you do in Raven", "What you do in CROW"),
    (r"removed in Raven 2", "removed in CROW 2"),
]


def crow_names(text):
    for pat, new in GUIDE_NAMES:
        text = re.sub(pat, new, text)
    return text


def esc(text):
    """HTML-escape text once. Text read from the Word guide arrives already escaped
    (&#x27;, &quot;, &amp;), so unescape it first or it shows up as &amp;#x27; on the page."""
    return html.escape(html.unescape(text))


# --------------------------------------------------------------------------
# Word guide -> blocks
# --------------------------------------------------------------------------

def load_numbering(z):
    """numId -> {ilvl: numFmt}"""
    try:
        root = ET.fromstring(z.read("word/numbering.xml"))
    except KeyError:
        return {}
    abstract = {}
    for an in root.findall(W + "abstractNum"):
        lv = {}
        for l in an.findall(W + "lvl"):
            fmt = l.find(W + "numFmt")
            lv[l.get(W + "ilvl")] = fmt.get(W + "val") if fmt is not None else "bullet"
        abstract[an.get(W + "abstractNumId")] = lv
    out = {}
    for n in root.findall(W + "num"):
        aid = n.find(W + "abstractNumId").get(W + "val")
        out[n.get(W + "numId")] = abstract.get(aid, {})
    return out


def para_html(p, rels, z, images):
    """Inline HTML for one paragraph; images are collected, not inlined."""
    parts = []
    for r in p.iter(W + "r"):
        rpr = r.find(W + "rPr")
        bold = rpr is not None and rpr.find(W + "b") is not None and rpr.find(W + "b").get(W + "val") not in ("0", "false")
        mono = False
        if rpr is not None:
            f = rpr.find(W + "rFonts")
            if f is not None and any("mono" in (f.get(W + k) or "").lower() or "consol" in (f.get(W + k) or "").lower() or "courier" in (f.get(W + k) or "").lower() for k in ("ascii", "hAnsi")):
                mono = True
        text = ""
        for c in r:
            if c.tag == W + "t":
                text += c.text or ""
            elif c.tag == W + "tab":
                text += " "
            elif c.tag == W + "br":
                text += "\n"
        for blip in r.iter(A + "blip"):
            tgt = rels.get(blip.get(R + "embed"), "")
            images.append(os.path.basename(tgt))
        if not text:
            continue
        t = esc(text).replace("\n", "<br>")
        if mono:
            t = f"<code>{t}</code>"
        if bold:
            t = f"<strong>{t}</strong>"
        parts.append(t)
    s = "".join(parts)
    s = s.replace("</strong><strong>", "").replace("</code><code>", "")
    return s.strip()


def parse_docx(path):
    z = zipfile.ZipFile(path)
    rels = {r.get("Id"): r.get("Target") for r in ET.fromstring(z.read("word/_rels/document.xml.rels"))}
    numbering = load_numbering(z)
    body = ET.fromstring(z.read("word/document.xml")).find(W + "body")
    blocks = []
    for el in body:
        if el.tag == W + "p":
            ppr = el.find(W + "pPr")
            style = ""
            num = None
            if ppr is not None:
                st = ppr.find(W + "pStyle")
                style = st.get(W + "val") if st is not None else ""
                np_ = ppr.find(W + "numPr")
                if np_ is not None:
                    ilvl = np_.find(W + "ilvl")
                    nid = np_.find(W + "numId")
                    lvl = ilvl.get(W + "val") if ilvl is not None else "0"
                    nid = nid.get(W + "val") if nid is not None else "0"
                    fmt = numbering.get(nid, {}).get(lvl, "bullet")
                    num = (int(lvl), "ol" if fmt not in ("bullet", "none") else "ul", nid)
            images = []
            h = para_html(el, rels, z, images)
            for img in images:
                blocks.append(("img", img))
            if not h:
                continue
            m = re.match(r"Heading(\d)", style)
            if m:
                blocks.append(("h" + m.group(1), re.sub(r"<[^>]+>", "", h)))
            elif num:
                blocks.append(("li", h, num))
            elif re.match(r"Figure \d+\.", re.sub(r"<[^>]+>", "", h)):
                blocks.append(("caption", h))
            else:
                blocks.append(("p", h))
        elif el.tag == W + "tbl":
            rows = []
            for tr in el.findall(W + "tr"):
                cells = []
                for tc in tr.findall(W + "tc"):
                    cells.append([para_html(p, rels, z, []) for p in tc.findall(W + "p")])
                rows.append(cells)
            if len(rows) == 1 and len(rows[0]) == 1:
                paras = [p for p in rows[0][0] if p]
                title = re.sub(r"</?strong>", "", paras[0]) if paras else ""
                blocks.append(("callout", title, paras[1:]))
            else:
                blocks.append(("table", rows))
    return z, rels, blocks


def chapters_from(blocks):
    """Split at Heading 1, dropping the cover and the Contents list."""
    chapters = []
    cur = None
    for b in blocks:
        if b[0] == "h1":
            title = b[1]
            if title.lower() == "contents":
                cur = None
                continue
            m = re.match(r"(\d+)\.\s*(.*)", title)
            n, name = (int(m.group(1)), m.group(2)) if m else (len(chapters) + 1, title)
            cur = {"n": n, "title": name, "blocks": []}
            chapters.append(cur)
        elif cur is not None:
            cur["blocks"].append(b)
    for c in chapters:
        c["slug"] = re.sub(r"[^a-z0-9]+", "-", re.sub(r"\(.*?\)", "", c["title"].lower())).strip("-")
    return chapters


def slugify(t):
    t = re.sub(r"['\u2019\"\u201c\u201d]", "", html.unescape(t))
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")


def render_blocks(blocks, img_map):
    out = []
    list_stack = []  # (tag, level)

    def close_lists(to_level=-1):
        while list_stack and list_stack[-1][1] > to_level:
            out.append(f"</li></{list_stack.pop()[0]}>")

    i = 0
    while i < len(blocks):
        b = blocks[i]
        kind = b[0]
        if kind != "li":
            close_lists()
        if kind in ("h2", "h3"):
            text = b[1]
            anchor = slugify(re.sub(r"^\d+(\.\d+)*\s*", "", text))
            out.append(f'<{kind} id="{anchor}">{esc(text)}</{kind}>')
        elif kind == "p":
            out.append(f"<p>{b[1]}</p>")
        elif kind == "li":
            lvl, tag, _ = b[2]
            # Word often starts a separate bullet list for the options under a
            # numbered step; nest it under that step instead of continuing the count
            if tag == "ul" and list_stack and list_stack[0][0] == "ol":
                lvl += 1
            if not list_stack or lvl > list_stack[-1][1]:
                out.append(f"<{tag}><li>{b[1]}")
                list_stack.append((tag, lvl))
            else:
                close_lists(lvl)
                if list_stack and list_stack[-1][1] == lvl:
                    out.append(f"</li><li>{b[1]}")
                else:
                    out.append(f"<{tag}><li>{b[1]}")
                    list_stack.append((tag, lvl))
        elif kind == "img":
            name = b[1]
            if name not in img_map:
                i += 1
                continue
            src, w, h = img_map[name]
            cap = ""
            if i + 1 < len(blocks) and blocks[i + 1][0] == "caption":
                cap = blocks[i + 1][1]
                i += 1
            alt = esc(re.sub(r"<[^>]+>", "", re.sub(r"^(<strong>)?Figure \d+\.\s*(</strong>)?", "", cap)).strip())
            out.append(
                f'<figure><a href="{src}"><img src="{src}" alt="{alt}" width="{w}" height="{h}" loading="lazy" decoding="async"></a>'
                + (f"<figcaption>{cap}</figcaption>" if cap else "")
                + "</figure>"
            )
        elif kind == "caption":
            out.append(f'<p class="caption">{b[1]}</p>')
        elif kind == "callout":
            body = "".join(f"<p>{p}</p>" for p in b[2])
            out.append(f'<aside class="callout"><p class="callout-title">{esc(b[1])}</p>{body}</aside>')
        elif kind == "table":
            rows = b[1]
            t = ['<div class="table-wrap"><table>']
            for ri, row in enumerate(rows):
                cell = "th" if ri == 0 else "td"
                t.append("<tr>" + "".join(f"<{cell}>{'<br>'.join(p for p in c if p)}</{cell}>" for c in row) + "</tr>")
            t.append("</table></div>")
            out.append("".join(t))
        i += 1
    close_lists()
    return "\n".join(out)


def export_images(z, rels, chapters):
    used = [b[1] for c in chapters for b in c["blocks"] if b[0] == "img"]
    outdir = os.path.join(ROOT, "img", "guide")
    shutil.rmtree(outdir, ignore_errors=True)
    os.makedirs(outdir)
    by_name = {os.path.basename(t): t for t in rels.values()}
    img_map = {}
    from PIL import ImageFilter
    for name in used:
        if name in img_map or name not in by_name:
            continue
        im = Image.open(BytesIO(z.read("word/" + by_name[name]))).convert("RGB")
        for box in BLUR.get(name, []):
            region = im.crop(box).filter(ImageFilter.GaussianBlur(28))
            im.paste(region, box)
        if im.width > 1600:
            im = im.resize((1600, round(im.height * 1600 / im.width)), Image.LANCZOS)
        out = os.path.splitext(name)[0] + ".webp"
        im.save(os.path.join(outdir, out), "WEBP", quality=82, method=6)
        img_map[name] = (f"/img/guide/{out}", im.width, im.height)
    return img_map


# --------------------------------------------------------------------------
# Page shell
# --------------------------------------------------------------------------

NAV = [
    ("/", "Home"),
    ("/install.html", "Install"),
    ("/download.html", "Download"),
    ("/guide/", "User guide"),
    ("/compare.html", "Compare"),
    ("/plugins.html", "Plugins"),
    ("/faq.html", "FAQ"),
]

# Guide chapters that are not published on the site (features taken out of CROW)
SKIP_CHAPTERS = set()

# Plugin text lives in /plugins.json, the APKs in /downloads/ (see plugins_from_folder)


def page(path, title, description, content, *, sidebar="", jsonld=None, wide=False, noindex=False,
         og=("/img/og.png", "CROW by C4 Raven: free, self-hosted TAK server"), extra=""):
    url = BASE + path
    nav = "".join(
        f'<a href="{href}"{" aria-current=page" if (href == path or (href != "/" and path.startswith(href))) else ""}>{label}</a>'
        for href, label in NAV
    )
    ld = ""
    for obj in jsonld or []:
        ld += f'<script type="application/ld+json">{json.dumps(obj, ensure_ascii=False)}</script>\n'
    full_title = title if "C4 Raven" in title else f"{title} | C4 Raven"
    layout = "layout with-sidebar" if sidebar else "layout"
    head = ('<meta name="robots" content="noindex">' if noindex else f'<link rel="canonical" href="{url}">')
    if GOOGLE_SITE_VERIFICATION:
        head += f'\n<meta name="google-site-verification" content="{esc(GOOGLE_SITE_VERIFICATION)}">'
    if BING_SITE_VERIFICATION:
        head += f'\n<meta name="msvalidate.01" content="{esc(BING_SITE_VERIFICATION)}">'
    topics = " · ".join(f'<a href="{t["path"]}">{esc(t["short"])}</a>' for t in seo_pages.TOPICS)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(description)}">
{head}
<meta property="og:type" content="website">
<meta property="og:locale" content="en_AU">
<meta property="og:site_name" content="C4 Raven">
<meta property="og:title" content="{esc(full_title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{BASE}{og[0]}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(og[1])}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(full_title)}">
<meta name="twitter:description" content="{esc(description)}">
<meta name="twitter:image" content="{BASE}{og[0]}">
<link rel="icon" href="/img/icon.png">
<link rel="stylesheet" href="/style.css">
{extra}{ld}</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="site-header">
  <a class="brand" href="/"><img src="/img/icon.png" alt="" width="28" height="28"><span>C4 Raven</span></a>
  <nav aria-label="Main">{nav}<a href="{SETUP}" class="gh">GitHub</a></nav>
</header>
<div class="{layout}{' wide' if wide else ''}">
{sidebar}
<main id="main">
{content}
</main>
</div>
<footer class="site-footer">
  <p><strong>C4 Raven</strong> makes CROW, the free, open-source, self-hosted TAK server, and provides TAK hosting, integration and training.</p>
  <p class="small">How-to: {topics}</p>
  <p><a href="{SITE}">c4raven.net</a> · <a href="{GITHUB}">GitHub</a> · <a href="{DISCORD}">Discord</a> · <a href="https://www.instagram.com/c4ravenofficial/">Instagram</a> · <a href="mailto:support@c4raven.net">support@c4raven.net</a></p>
  <p class="small">CROW is free software under the GPL-3.0-or-later. It began as a fork of OpenTAKServer by Brian Wallen and contributors, and C4 Raven has since rewritten and extended almost all of the code. ATAK, iTAK, WinTAK and TAK are products of the TAK Product Center; C4 Raven is not affiliated with or endorsed by it.</p>
</footer>
</body>
</html>
"""


ORG = {
    "@context": "https://schema.org",
    "@type": "Organization",
    "name": "C4 Raven",
    "url": SITE,
    "logo": BASE + "/img/icon.png",
    "email": "support@c4raven.net",
    "address": {"@type": "PostalAddress", "addressRegion": "Queensland", "addressCountry": "AU"},
    "sameAs": [GITHUB, "https://www.instagram.com/c4ravenofficial/", BASE],
}

SOFTWARE = {
    "@context": "https://schema.org",
    "@type": "SoftwareApplication",
    "name": "CROW TAK Server",
    "alternateName": ["CROW", "CROW by C4 Raven", "CROW Network", "Raven TAK Server"],
    "description": "Free, open-source, self-hosted TAK (Team Awareness Kit) server for ATAK, iTAK, WinTAK and other TAK clients, with a web admin console.",
    "applicationCategory": "BusinessApplication",
    "operatingSystem": "Ubuntu 24.04, 25.10, 26.04; Rocky Linux, AlmaLinux, RHEL 9",
    "softwareVersion": RAVEN_VERSION,
    "license": "https://www.gnu.org/licenses/gpl-3.0.html",
    "isAccessibleForFree": True,
    "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
    "url": BASE,
    "downloadUrl": BASE + "/download.html",
    "installUrl": BASE + "/install.html",
    "releaseNotes": f"{SETUP}/blob/master/docs/CHANGELOG.md",
    "screenshot": BASE + "/img/guide/shot4.webp",
    "featureList": ["ATAK, iTAK and WinTAK server", "QR-code device enrollment, including over a VPN or by IP address",
                    "Web admin console", "Offline install bundle", "Federation through TAK Server Federation Hub",
                    "Video streaming over RTSP, RTMP and SRT", "Built-in certificate authority and revocation",
                    "Optional two-factor sign-in"],
    "author": {"@type": "Organization", "name": "C4 Raven", "url": SITE},
}


# --------------------------------------------------------------------------
# Hand-written pages
# --------------------------------------------------------------------------

INSTALL_CMD = "curl -fsSL https://raw.githubusercontent.com/C4-Raven/c4raven-server-setup/master/install.sh | bash"

FEATURES = [
    ("Free and open source", "GPL-3.0-or-later. No licence fee, no per-user cost, and a running server sends no telemetry to C4 Raven."),
    ("One-command install", "Ubuntu 24.04, 25.10 or 26.04, or Rocky, Alma or RHEL 9: from a script, a .deb package, a container, or a fully offline bundle for closed networks."),
    ("Every TAK client", "ATAK, iTAK, WinTAK, TAKX, TAKAware, CloudTAK and PyTAK. Devices connect over TLS; a plain TCP port for radios that can't use certificates is off by default."),
    ("One-scan onboarding", "Enroll ATAK and WinTAK with a QR code. Over a VPN or by IP address, ATAK scans a QR code, and iTAK and WinTAK import a connection package."),
    ("Secure by default", "Optional two-factor login with an authenticator app, a built-in certificate authority, certificate revocation, login lockout, read-only admins and a full audit trail."),
    ("Groups that mean it", "Groups decide who sees whom, with a visual Who Can See Whom editor. A data package limited to a group is only visible to its members and to administrators."),
    ("Device management", "Data packages, ATAK plugin updates (including from a linked TAK.gov account), device profiles and Remote Clear for lost devices. A dot shows who is online, and the dashboard keeps an hour of server history."),
    ("Video built in", "Publish over RTSP, RTMP or SRT, watch in the browser, and record, with no separate video server to set up."),
    ("Federation", "Link to other CROW servers and to TAK Servers through Federation Hub, managed from the web console."),
]


def home_page(chapters):
    feats = "".join(f"<li><h3>{esc(t)}</h3><p>{esc(d)}</p></li>" for t, d in FEATURES)
    shots = [("dashboard", "shot4"), ("users", "shot20"), ("groups", "shot30"), ("federation", "shot43")]
    content = f"""
<section class="hero">
  <p class="eyebrow">Free · Open source · Self-hosted</p>
  <h1>CROW: the free, self-hosted TAK server</h1>
  <p class="lede">Run your own Team Awareness Kit (TAK) server for ATAK, iTAK and WinTAK on your own hardware, managed entirely from a web console. One command to install on Ubuntu or Rocky Linux, with or without internet. No TAK.gov account needed.</p>
  <div class="cta"><a class="btn primary" href="/install.html">Install CROW</a><a class="btn" href="/self-host-tak-server.html">Setup guide with pictures</a><a class="btn" href="/guide/">Read the user guide</a></div>
</section>

<figure class="hero-shot"><img src="/img/guide/shot4.webp" alt="The CROW dashboard: EUDs online and an hour of CPU, memory, disk and network history" width="1600" height="800" fetchpriority="high"></figure>

<h2>What is CROW?</h2>
<p><strong>CROW is a free, open-source TAK server made by <a href="{SITE}">C4 Raven</a>.</strong> C4 Raven is the company; CROW is the server. <a href="/what-is-a-tak-server.html">A TAK server</a> connects TAK apps such as ATAK (Android), iTAK (iPhone and iPad) and WinTAK (Windows) so a team shares positions, chat, markers, files, missions and video in real time. CROW gives you that server for free, on an Ubuntu or Rocky Linux machine you control, with a modern web console instead of config files.</p>
<p>CROW is free software under the GPL-3.0-or-later, with no licence fee and no user limit, and a running server sends no telemetry. The current release is {RAVEN_VERSION}.</p>
<p>It is built for government, defence, emergency services and commercial teams, and anyone who needs situational awareness on their own infrastructure, including networks with no internet at all.</p>

<h2>Features</h2>
<ul class="features">{feats}</ul>

<h2>Install in one command</h2>
<p>New to Linux or servers? Follow <a href="/self-host-tak-server.html">How to self-host a TAK server</a>, with a picture of every screen. On a fresh Ubuntu 24.04, 25.10 or 26.04 server, as a normal user with sudo:</p>
<pre><code>{esc(INSTALL_CMD)}</code></pre>
<p>On Rocky, Alma or RHEL 9, see <a href="/tak-server-rocky-linux.html">TAK server on Rocky Linux</a>. In a container, see <a href="/tak-server-docker.html">Docker</a> or <a href="/tak-server-podman.html">Podman</a>.</p>
<p>The installer asks a few questions, then prints the address to sign in at. Sign in with username <code>Admin</code> and password <code>password</code>, and set your own. <a href="/install.html">Full install options</a>, including the offline bundle and installing on top of an existing TAK Server.</p>

<h2>Need help running it?</h2>
<p>C4 Raven also provides hosted TAK Server access, TAK networking, implementation and integration, and TAK training. <a href="{SITE}">Contact C4 Raven</a> or email <a href="mailto:support@c4raven.net">support@c4raven.net</a>. Community help is on <a href="{DISCORD}">Discord</a>.</p>

<h2>How-to guides</h2>
<ul class="link-list">
  <li><a href="/self-host-tak-server.html"><strong>How to self-host a TAK server</strong></a>: the full guide with pictures, from an empty computer or Proxmox to ATAK connected</li>
  <li><a href="/what-is-a-tak-server.html">What is a TAK server?</a> What it does, whether you need one, and which to choose</li>
  <li><a href="/install.html">Install a free TAK server on Ubuntu, step by step</a></li>
  <li><a href="/connect-atak-itak-wintak.html">Connect ATAK, iTAK and WinTAK</a>: Quick Connect, QR codes and connection packages</li>
  <li><a href="/offline-tak-server.html">Offline and air-gapped TAK server</a></li>
  <li><a href="/tak-server-federation.html">TAK server federation with Federation Hub</a></li>
  <li><a href="/tak-server-rocky-linux.html">TAK server on Rocky Linux, AlmaLinux and RHEL 9</a>: full guide with pictures</li>
  <li><a href="/tak-server-docker.html">TAK server in Docker</a>: full guide with pictures</li>
  <li><a href="/tak-server-podman.html">TAK server in Podman</a>: full guide with pictures</li>
  <li><a href="/free-tak-server.html">Free TAK server options</a></li>
</ul>

<h2>Learn more</h2>
<ul class="link-list">
  <li><a href="/guide/">User guide</a>: every page of the web console, step by step</li>
  <li><a href="/compare.html">How CROW compares</a> with TAK Server, OpenTAKServer and FreeTAKServer</li>
  <li><a href="/plugins.html">Free ATAK plugins</a>: FPV Streamer and CROW Remote Clear, signed by TAK.gov</li>
  <li><a href="/faq.html">Frequently asked questions</a></li>
  <li><a href="{GITHUB}">Source code on GitHub</a></li>
</ul>
"""
    website = {"@context": "https://schema.org", "@type": "WebSite", "name": "C4 Raven", "url": BASE + "/",
               "publisher": {"@type": "Organization", "name": "C4 Raven", "url": SITE}}
    source = {"@context": "https://schema.org", "@type": "SoftwareSourceCode", "name": "CROW TAK Server",
              "codeRepository": f"{GITHUB}/c4raven-server", "programmingLanguage": "Python",
              "license": "https://www.gnu.org/licenses/gpl-3.0.html"}
    return page("/", "CROW: free, open-source, self-hosted TAK server | C4 Raven",
                "CROW is a free, open-source, self-hosted TAK server for ATAK, iTAK and WinTAK. One-command install on Ubuntu or Rocky Linux, or fully offline.",
                content, jsonld=[SOFTWARE, source, ORG, website])


def install_page():
    content = f"""
<h1>How to set up a free TAK server on Ubuntu</h1>
<p class="lede">CROW, the free TAK server by C4 Raven, installs on a fresh Ubuntu 24.04, 25.10 or 26.04 server with one command, and asks only a few questions. You can also install it on Rocky Linux 9, from a .deb package, in a container, with no internet at all from the offline bundle, or on top of an existing TAK Server. No TAK.gov account is needed.</p>
<div class="callout"><p class="callout-title">First time doing this?</p><p><a href="/self-host-tak-server.html">How to self-host a TAK server</a> starts from an empty computer or a Proxmox VM, and shows every screen and every question the installer asks.</p></div>

<h2 id="requirements">Requirements</h2>
<div class="table-wrap"><table>
<tr><th>System</th><td>A fresh Ubuntu 24.04, 25.10 or 26.04 server (amd64), or Rocky, Alma or RHEL 9 (x86_64). arm64 is untested.</td></tr>
<tr><th>Disk</th><td>At least 20 GB free. The install takes about 4 to 5 GB; the rest is room for video recordings, data packages and the database.</td></tr>
<tr><th>Memory</th><td>4 GB recommended.</td></tr>
<tr><th>User</th><td>A normal user with sudo, not root.</td></tr>
</table></div>

<h2 id="ubuntu">Ubuntu, step by step (recommended)</h2>
<ol class="steps">
<li><strong>Get a server.</strong> A fresh Ubuntu 24.04, 25.10 or 26.04 machine: a cloud server, a virtual machine or a mini PC. Sign in as a normal user with sudo.</li>
<li><strong>Optional: point a domain at it.</strong> With a domain name, the installer gets a Let's Encrypt certificate and ATAK can use Quick Connect. Without one, devices enroll by QR code over a VPN or by IP address.</li>
<li><strong>Run the installer:</strong>
<pre><code>{esc(INSTALL_CMD)}</code></pre></li>
<li><strong>Answer its questions:</strong> the domain name, Cloudflare Turnstile, whether to turn on the web map, and whether to open the unencrypted device port 8088 (only for radios that can't use certificates). It opens the firewall ports it needs, then prints the address to sign in at.</li>
<li><strong>Sign in</strong> at that address with username <code>Admin</code> and password <code>password</code>. CROW makes you set your own password straight away.</li>
<li><strong>Add users</strong> on the Users page. Each new user signs in to the web console once and sets their own password.</li>
<li><strong>Connect devices:</strong> see <a href="#connect">Connect devices</a> below.</li>
<li><strong>Check that it works:</strong> connect two devices with two different users who share a group. Each should appear on the other's map, and both should show as online in the web console. If a device can't connect from outside your network, check that port 8089 is open in your cloud firewall or forwarded on your router.</li>
</ol>
<p>If the install stops, run the same command again: it picks up where it stopped.</p>

<h2 id="deb">Ubuntu, .deb package</h2>
<p>Download the latest <code>c4raven-server_*_all.deb</code> from <a href="{SETUP}/releases">Releases</a>, then:</p>
<pre><code>sudo apt install ./c4raven-server_*_all.deb</code></pre>
<p>On Ubuntu 24.04, install Node.js 22 first (<a href="{SETUP}/blob/master/docs/install-details.md#option-1-deb-package">how</a>).</p>

<h2 id="rocky">Rocky, Alma or RHEL 9</h2>
<pre><code>curl -fsSL https://raw.githubusercontent.com/C4-Raven/c4raven-server-setup/master/install-rocky.sh | bash</code></pre>
<p>Details, offline install and VM notes: <a href="/tak-server-rocky-linux.html">TAK server on Rocky Linux, AlmaLinux and RHEL 9</a>.</p>

<h2 id="containers">Docker or Podman</h2>
<p>CROW runs as one container. Full guides with pictures: <a href="/tak-server-docker.html">Docker</a> and <a href="/tak-server-podman.html">Podman</a>.</p>

<h2 id="offline">No internet on the server</h2>
<p>Download the offline bundle for your Ubuntu release from <a href="{SETUP}/releases">Releases</a> (<code>noble</code> = 24.04, <code>questing</code> = 25.10, <code>resolute</code> = 26.04), copy it to the server, then:</p>
<pre><code>tar -xf c4raven-server-offline_&lt;version&gt;_&lt;release&gt;_amd64.tar
cd c4raven-server-offline_&lt;version&gt;_&lt;release&gt;_amd64
sudo ./install.sh</code></pre>
<p>More, including Federation Hub with no internet: <a href="/offline-tak-server.html">Offline and air-gapped TAK server</a>.</p>

<h2 id="existing-tak-server">On top of an existing TAK Server</h2>
<p>Already run a TAK Server from TAK.gov? CROW can add its web console and extras on top of it. See <a href="{SETUP}#on-top-of-an-existing-tak-server">the setup instructions</a>.</p>

<h2 id="connect">Connect devices</h2>
<ul>
<li><strong>With a domain name:</strong> in ATAK use Quick Connect with the domain, username and password, or scan the enrollment QR code from the web console.</li>
<li><strong>Over a VPN or by IP address:</strong> an administrator opens Users, chooses Enroll device from the user's menu, then Connect over VPN / IP, and ATAK scans the QR code. iTAK and WinTAK import a connection package from the same window.</li>
</ul>
<p>Step by step: <a href="/connect-atak-itak-wintak.html">Connect ATAK, iTAK and WinTAK</a>, <a href="/guide/connecting-a-tak-device.html">Connecting a TAK device</a> and <a href="/guide/administration.html#enrolling-users-and-devices">Enrolling users and devices</a>.</p>

<h2 id="federation-hub">Federation Hub</h2>
<p>To link CROW to other TAK servers, the installer can also set up TAK Server Federation Hub. Federation Hub is licensed by TAK.gov, so download <code>takserver-fed-hub_&lt;version&gt;_all.deb</code> from <a href="https://tak.gov">TAK.gov</a> into <code>~/Downloads</code> before you run the installer. A separate <a href="{GITHUB}/federation-hub-setup">Federation Hub installer</a> is also available. Connecting partners: <a href="/tak-server-federation.html">TAK server federation</a>.</p>

<h2 id="ports">Ports</h2>
<p>The installer opens these in ufw or firewalld. A cloud firewall or router port forward you open yourself.</p>
{seo_pages.PORTS_TABLE}

<h2 id="update">Update</h2>
<pre><code>cd ~/c4raven-updater &amp;&amp; git pull --ff-only &amp;&amp; ./update.sh</code></pre>
<p>The <a href="{GITHUB}/c4raven-updater">updater</a> backs up the database, data, web console and nginx config first, and is safe to run again. It is for servers installed with the Ubuntu command above. Other installs:</p>
<ul>
<li><strong>Rocky / RHEL 9, online:</strong> run the install command again.</li>
<li><strong>.deb package:</strong> install the newer .deb.</li>
<li><strong>Offline bundle:</strong> use the newer bundle.</li>
<li><strong>Container:</strong> see <a href="/tak-server-docker.html">Docker</a> or <a href="/tak-server-podman.html">Podman</a>.</li>
</ul>

<p>Everything else, including troubleshooting, is in the <a href="{SETUP}">setup repository on GitHub</a>. Questions: <a href="{DISCORD}">Discord</a> or <a href="mailto:support@c4raven.net">support@c4raven.net</a>.</p>
"""
    howto = {
        "@context": "https://schema.org", "@type": "HowTo",
        "name": "Install a free TAK server (CROW) on Ubuntu",
        "description": "Install the free, open-source CROW TAK server on Ubuntu 24.04, 25.10 or 26.04 with one command.",
        "supply": [{"@type": "HowToSupply", "name": "A fresh Ubuntu 24.04, 25.10 or 26.04 server (amd64), 20 GB free disk, 4 GB memory"}],
        "tool": [{"@type": "HowToTool", "name": "A user account with sudo"}],
        "step": [
            {"@type": "HowToStep", "name": "Get a server", "text": "Sign in to a fresh Ubuntu 24.04, 25.10 or 26.04 server as a normal user with sudo."},
            {"@type": "HowToStep", "name": "Run the installer", "text": f"Run: {INSTALL_CMD}"},
            {"@type": "HowToStep", "name": "Answer the questions", "text": "Answer the installer's questions: domain name, Cloudflare Turnstile, the web map and the unencrypted device port. It opens the firewall ports and prints the address to sign in at."},
            {"@type": "HowToStep", "name": "Sign in", "text": "Sign in at that address as Admin with the password password, and set your own password."},
            {"@type": "HowToStep", "name": "Add users and connect devices", "text": "Add users on the Users page, then enroll ATAK with Quick Connect or a QR code; iTAK and WinTAK import a connection package."},
        ],
    }
    crumbs = seo_pages.crumbs([("/", "CROW"), ("/install.html", "Install")])
    return page("/install.html", "TAK server setup: install a free TAK server on Ubuntu",
                "Install the free CROW TAK server on Ubuntu 24.04 to 26.04 with one command, or on Rocky / RHEL 9, in Docker or offline. Ports and first sign-in.",
                content, jsonld=[howto, crumbs])


# (system, file, size, needs internet). Sizes from the GitHub release; update with RAVEN_VERSION.
DOWNLOADS = [
    ("Ubuntu 24.04, 25.10 or 26.04", "c4raven-server_{v}_all.deb", "74 KB", "Yes"),
    ("Ubuntu 24.04", "c4raven-server-offline_{v}_noble_amd64.tar", "676 MB", "No"),
    ("Ubuntu 25.10", "c4raven-server-offline_{v}_questing_amd64.tar", "662 MB", "No"),
    ("Ubuntu 26.04", "c4raven-server-offline_{v}_resolute_amd64.tar", "670 MB", "No"),
    ("Rocky, Alma or RHEL 9", "c4raven-server-online_{v}_el9.tar.gz", "418 KB", "Yes"),
    ("Rocky, Alma or RHEL 9", "c4raven-server-offline_{v}_el9_x86_64.tar", "585 MB", "No"),
    ("Docker or Podman", "c4raven-server-container_{v}_x86_64.tar", "535 MB", "No"),
]


def download_page():
    base = f"{SETUP}/releases/download/v{RAVEN_VERSION}"
    rows = "".join(f'<tr><th scope="row">{esc(o)}</th><td><a href="{base}/{f.format(v=RAVEN_VERSION)}">{f.format(v=RAVEN_VERSION)}</a></td><td>{z}</td><td>{n}</td></tr>' for o, f, z, n in DOWNLOADS)
    content = f"""
<h1>Download a free TAK server</h1>
<p class="lede">CROW is a free, open-source TAK server by C4 Raven. On Ubuntu or Rocky Linux with internet you don't download a file: one command installs it. No TAK.gov account is needed.</p>

<h2 id="command">Install with one command</h2>
<p>Ubuntu 24.04, 25.10 or 26.04:</p>
<pre><code>{esc(INSTALL_CMD)}</code></pre>
<p>Rocky, Alma or RHEL 9:</p>
<pre><code>{esc(seo_pages.ROCKY_CMD)}</code></pre>
<p>First time? <a href="/self-host-tak-server.html">How to self-host a TAK server</a> shows every screen, from an empty computer to ATAK connected. The short version is on the <a href="/install.html">install page</a>.</p>

<h2 id="files">Download files</h2>
<p>The current release is {RAVEN_VERSION}. All files are for 64-bit x86 (amd64). The offline files hold everything, for a server with no internet.</p>
<div class="table-wrap"><table>
<tr><th scope="col">Your system</th><th scope="col">File</th><th scope="col">Size</th><th scope="col">Server needs internet?</th></tr>
{rows}
</table></div>
<p>How to use them: <a href="/install.html#deb">.deb package</a>, <a href="/offline-tak-server.html">offline bundles</a>, <a href="/tak-server-rocky-linux.html">Rocky / RHEL 9</a>, <a href="/tak-server-docker.html">Docker</a> or <a href="/tak-server-podman.html">Podman</a>. Older versions, release notes and the Federation Hub bundles are on <a href="{SETUP}/releases">GitHub Releases</a>.</p>

<h2 id="check">Check your download</h2>
<p>Put <a href="{base}/SHA256SUMS">SHA256SUMS</a> beside the file and run:</p>
<pre><code>sha256sum -c --ignore-missing SHA256SUMS</code></pre>

<h2 id="official">Looking for the official TAK Server?</h2>
<p>That one is made by the TAK Product Center. Its packages are on <a href="https://tak.gov/products/tak-server">TAK.gov</a> and need an account. CROW is separate software that works with the same apps. See <a href="/compare.html">how they compare</a>.</p>

<h2 id="apps">The apps and plugins</h2>
<p>ATAK is on Google Play, iTAK is on the App Store, and WinTAK is on TAK.gov. C4 Raven's free ATAK plugins are on the <a href="/plugins.html">Plugins page</a>.</p>
"""
    return page("/download.html", "TAK server download: CROW for Ubuntu, Rocky, Docker",
                "Download CROW, a free, open-source TAK server: one-command install, .deb, offline bundles for Ubuntu and Rocky / RHEL 9, and a Docker image. No account needed.",
                content, jsonld=[SOFTWARE, seo_pages.crumbs([("/", "CROW"), ("/download.html", "Download")])])


FAQ = [
    ("Is there a free TAK server I can host myself?",
     f'Yes. CROW by C4 Raven is free, open-source (GPL-3.0-or-later) TAK server software. Install it on your own Ubuntu server, virtual machine or mini PC with <a href="/install.html">one command</a>.'),
    ("What is a TAK server?",
     "A TAK (Team Awareness Kit) server connects TAK apps such as ATAK, iTAK and WinTAK so a team can share positions, chat, map markers, files, missions and video in real time, across a network or the internet. See <a href=\"/what-is-a-tak-server.html\">What is a TAK server?</a>"),
    ("Is CROW the same as Raven TAK Server?",
     'Yes. CROW is the TAK server that was previously released as Raven, or Raven TAK Server. C4 Raven is the company that makes it. The GitHub repositories, commands and file names still use <code>c4raven</code>.'),
    ("Which apps can connect to CROW?",
     'ATAK (Android), iTAK (iPhone and iPad), WinTAK (Windows), TAKX, TAKAware, CloudTAK and PyTAK. Devices connect over TLS on port 8089. See <a href="/connect-atak-itak-wintak.html">Connecting ATAK, iTAK and WinTAK</a>.'),
    ("Do I need a TAK.gov account?",
     "No. CROW installs from GitHub with no account. A TAK.gov account is only needed for optional licensed extras such as Federation Hub and downloading official ATAK plugins. C4 Raven's own plugins need no account."),
    ("What ports does a TAK server use?",
     'On CROW: 443 for the web console, 8089 for ATAK, iTAK and WinTAK (TLS), 8443 for the Marti API, 8446 for certificate enrollment, 8080 for VPN / IP onboarding, 8554, 8322, 1935 and 1936 (TCP) and 8189 and 8890 (UDP) for video, and 9100 to 9102 for Federation Hub. The installer opens them. The full table is on the <a href="/install.html#ports">install page</a>.'),
    ("Can iTAK connect to a free TAK server?",
     'Yes. iTAK connects to CROW by importing a connection package from the web console with Upload Server Package. See <a href="/connect-atak-itak-wintak.html#itak">iTAK</a>.'),
    ("How many users can CROW handle?",
     "CROW has no user limit and no per-user licence. By default it accepts up to 2,000 device connections at once on each device port, and an administrator can raise that with RAVEN_EUD_MAX_CONNECTIONS in config.yml. How many devices one server handles in practice depends on its hardware and network; 4 GB of memory is recommended."),
    ("Do I need a domain name?",
     'No. Without a domain, ATAK enrolls by scanning the Connect over VPN / IP QR code, which uses CROW\'s own certificate authority. With a domain, the installer gets a Let\'s Encrypt certificate and ATAK can use Quick Connect. See <a href="/connect-atak-itak-wintak.html">Connecting devices</a>.'),
    ("Does CROW run on Rocky Linux, RHEL or in Docker?",
     'Yes. CROW installs on Rocky, Alma and RHEL 9 with one command (<a href="/tak-server-rocky-linux.html">Rocky / RHEL 9</a>), and runs as one container under <a href="/tak-server-docker.html">Docker</a> or <a href="/tak-server-podman.html">Podman</a>. Ubuntu is the platform it is tested on most.'),
    ("Does CROW run on a Raspberry Pi?",
     "CROW runs on amd64 / x86_64 servers, virtual machines and mini PCs. arm64, including the Raspberry Pi, is untested."),
    ("Is two-factor authentication required?",
     "No. Two-factor sign-in to the web console with an authenticator app is optional; each user can turn it on."),
    ("Does CROW include WebTAK?",
     "No. CROW's web console has an optional live map, but not a full TAK client in the browser. Use ATAK, iTAK, WinTAK, TAKX or CloudTAK as the client."),
    ("Can CROW run without internet?",
     'Yes. The offline bundle installs everything on a closed network, and the web map can be turned off so browsers never contact public map servers. See <a href="/offline-tak-server.html">Offline and air-gapped TAK server</a>.'),
    ("Can CROW work with an existing TAK Server?",
     'Yes, two ways: CROW can <a href="/install.html#existing-tak-server">run on top of an existing TAK Server</a> to add its web console, and it can <a href="/tak-server-federation.html">federate with TAK Servers through Federation Hub</a>.'),
    ("How do devices connect?",
     'An administrator issues a QR code from the web console and the user scans it in ATAK or WinTAK. ATAK devices on a VPN can use a VPN / IP QR code, and iTAK and WinTAK import a connection package. See <a href="/guide/connecting-a-tak-device.html">Connecting a TAK device</a>.'),
    ("What happens if a device is lost?",
     'Revoke its certificate from the Users page: the device is disconnected straight away and can\'t enroll again. With the <a href="/plugins.html">Remote Clear plugin</a>, an admin can also wipe ATAK content on the device. See <a href="/guide/administration.html#revoking-certificates">Revoking certificates</a>.'),
    ("A new user can't sign in to the website, TAKX or CloudTAK. Why?",
     'They must change their password in the web UI first. Every account an administrator adds is flagged to pick its own password: the user signs in to the server\'s web page with the password they were given and sets a new one. Until they do, the website only offers the Change Password page and TAKX and CloudTAK sign-in are refused with a "You must change your password" message. ATAK, iTAK and WinTAK enroll and work straight away; a device that saved the first password may need the new one once it changes. See <a href="/guide/administration.html#users">Users</a>.'),
    ("Where do I get the plugins?",
     'C4 Raven\'s ATAK plugins, FPV Streamer and CROW Remote Clear, are free on the <a href="/plugins.html">Plugins page</a>. Each one is signed by TAK.gov, so it loads on the standard ATAK-CIV app. Other ATAK plugins come from TAK.gov, and CROW can serve plugin updates to your devices.'),
    ("Does CROW support video?",
     "Yes. Cameras, drones, encoders and TAK ICU publish over RTSP, RTMP or SRT. Streams play in the browser and in TAK clients, and can be recorded."),
    ("What does CROW cost?",
     f'The software is free. C4 Raven also offers paid hosting, networking, implementation and training services; see <a href="{SITE}">c4raven.net</a>.'),
    ("Does CROW send data to C4 Raven?",
     "No. A running CROW server never sends anything to C4 Raven, and your data stays on your server and any partners you choose to federate with. The only thing is an install counter: when an online install on Ubuntu finishes, the installer downloads one small file from CROW's GitHub release page. That request goes to GitHub only, never to C4 Raven, carries none of your data, and just adds one to the public download count. Set RAVEN_INSTALL_COUNT=0 to skip it. The offline bundles and the Rocky installer don't count at all."),
    ("Is CROW the same as C4 Raven?",
     "CROW is the TAK server; C4 Raven is the company that makes it. Some screens, commands and package names still say Raven or c4raven, and they mean the same server."),
    ("Who makes CROW?",
     "C4 Raven, a company in Queensland, Australia that provides TAK solutions. CROW began as a fork of OpenTAKServer by Brian Wallen and contributors, and we thank them for the foundation. C4 Raven has since rewritten and extended almost all of the code. The Federation Hub integration is C4 Raven's own work, not part of OpenTAKServer."),
    ("Where can I get help?",
     f'Join the <a href="{DISCORD}">C4 Raven Discord</a> or email <a href="mailto:support@c4raven.net">support@c4raven.net</a>.'),
]


APK_NAME = re.compile(r"^ATAK-Plugin-(?P<key>.+?)-(?P<version>\d[\w.]*)-(?P<rev>[\w]+)-(?P<atak>\d+\.\d+\.\d+)-(?P<flavor>[a-z]+)-release\.apk$")


def _rev_key(m):
    """Newest first: the r-number tak.gov signs (r9 > r7), then the version."""
    rev = re.match(r"r?(\d+)$", m["rev"])
    return (int(rev.group(1)) if rev else 0, [int(x) for x in re.findall(r"\d+", m["version"])])


# Counts the download, then sends the browser on to /downloads/<file> (plugins.js uses it too).
GET = "https://get.c4raven.net/"


def _size(n):
    return f"{n / 1048576:.1f} MB" if n >= 1048576 else f"{n / 1024:.0f} KB"


def plugins_from_folder():
    """Every ATAK-Plugin-*.apk in /downloads/, grouped by plugin, newest first; text from plugins.json.
    /plugins.js does the same in the browser from the GitHub API, so an upload shows without a rebuild."""
    text = json.load(open(os.path.join(ROOT, "plugins.json")))
    groups = {}
    for f in sorted(os.listdir(os.path.join(ROOT, "downloads"))):
        m = APK_NAME.match(f)
        if m:
            groups.setdefault(m["key"], []).append({**m.groupdict(), "file": f,
                                                   "size": os.path.getsize(os.path.join(ROOT, "downloads", f))})
    out = []
    for key, builds in groups.items():
        builds.sort(key=_rev_key, reverse=True)
        t = text.get(key, {})
        out.append({"key": key, "text": t, "builds": builds})
    out.sort(key=lambda g: g["text"].get("name", g["key"]).lower())
    return out


def plugin_card(g):
    t, b = g["text"], g["builds"][0]
    name = t.get("name") or re.sub(r"(?<=[a-z])(?=[A-Z])", " ", g["key"])
    features = "".join(f"<li>{esc(f)}</li>" for f in t.get("features", []))
    note = f'<div class="callout"><p>{esc(t["note"])}</p></div>' if t.get("note") else ""
    older = ""
    if len(g["builds"]) > 1:
        rows = "".join(f'<li><a href="{GET}{esc(o["file"])}" download>{esc(o["version"])} ({esc(o["rev"])}), ATAK {esc(o["atak"])}</a> · {_size(o["size"])}</li>'
                       for o in g["builds"][1:])
        older = f"<details><summary>Older versions</summary><ul>{rows}</ul></details>"
    return f"""
<section class="plugin" id="{esc(g['key'].lower())}">
<h2>{esc(name)} <span class="small">{esc(b['version'])} ({esc(b['rev'])})</span></h2>
<p>{esc(t.get('summary', 'An ATAK plugin by C4 Raven.'))}</p>
{f'<ul>{features}</ul>' if features else ''}
<div class="table-wrap"><table>
<tr><th>Needs</th><td>ATAK-CIV {esc(b['atak'])} and newer</td></tr>
{f"<tr><th>Works with</th><td>{esc(t['works_with'])}</td></tr>" if t.get('works_with') else ''}
<tr><th>Signed by</th><td>TAK.gov (TAK Product Center), so it loads on the standard ATAK-CIV app</td></tr>
</table></div>
{note}
<p class="cta"><a class="btn primary" href="{GET}{esc(b['file'])}" download>Download {esc(name)} ({_size(b['size'])})</a></p>
{older}
</section>"""


def plugins_page():
    cards = "".join(plugin_card(g) for g in plugins_from_folder())
    content = f"""
<h1>ATAK plugins</h1>
<p class="lede">Free ATAK plugins made by C4 Raven. Each one is signed by TAK.gov, so it loads on the standard ATAK-CIV app.</p>
<div id="plugin-list">{cards}</div>
<h2 id="install">Installing a plugin</h2>
<ol>
<li>Download the APK on the Android phone that runs ATAK. If you download it on a computer, copy it to the phone.</li>
<li>Open the file and install it. Android may ask you to allow installs from your browser or file manager.</li>
<li>Open ATAK. It asks whether to load the new plugin: choose <strong>OK</strong>. You can also load it later from the <strong>Plugins</strong> tool.</li>
<li>The plugin's icon appears in ATAK's toolbar menu.</li>
</ol>
<p>On a CROW server you can also push a plugin to enrolled devices from the web console, under ATAK plugin updates.</p>
<p>Questions or problems: <a href="https://discord.gg/CxwzMQChP3">Discord</a> or <a href="mailto:support@c4raven.net">support@c4raven.net</a>.</p>
<script src="/plugins.js" defer></script>
"""
    return page("/plugins.html", "Free ATAK plugins by C4 Raven",
                "Download free, TAK.gov-signed ATAK plugins by C4 Raven: FPV Streamer for drone video and CROW Remote Clear for lost devices.",
                content)


def faq_page():
    items = "".join(f'<section class="qa"><h2 id="{slugify(q)}">{esc(q)}</h2><p>{a}</p></section>' for q, a in FAQ)
    ld = {"@context": "https://schema.org", "@type": "FAQPage",
          "mainEntity": [{"@type": "Question", "name": q,
                          "acceptedAnswer": {"@type": "Answer", "text": re.sub(r"<[^>]+>", "", a)}} for q, a in FAQ]}
    crumbs = seo_pages.crumbs([("/", "CROW"), ("/faq.html", "FAQ")])
    return page("/faq.html", "TAK server FAQ: CROW, the free TAK server by C4 Raven",
                "Answers about CROW, the free self-hosted TAK server: accounts, ports, iTAK, limits, domains, offline use, Rocky, Docker, federation and lost devices.",
                f'<h1>Frequently asked questions</h1>{items}', jsonld=[ld, crumbs])


TAKGH = "https://github.com/TAK-Product-Center/Server/blob/main/src"
OTSGH = "https://github.com/brian7704/OpenTAKServer"
OTSDOC = "https://docs.opentakserver.io"
FTSDOC = "https://freetakteam.github.io/FreeTAKServer-User-Docs"

COMPARE_CHECKED = "2026-12-23"  # bump when the comparison facts are re-checked

# Sources for every non-Raven cell.
COMPARE_SOURCES = [
    ("TAK Server Configuration Guide 5.7 (March 2026)", f"{TAKGH}/docs/TAK_Server_Configuration_Guide.pdf"),
    ("TAK Server Federation Hub README", f"{TAKGH}/docs/README_fedhub.md"),
    ("TAK Server source: Video Feed Manager", f"{TAKGH}/takserver-core/src/main/webapp/Marti/VideoManager.jsp"),
    ("TAK Server source: Mission Manager", f"{TAKGH}/takserver-core/src/main/webapp/Marti/MissionManager.html"),
    ("TAK Server source: client certificates page (Revoke, Show Revoked)", f"{TAKGH}/takserver-core/src/main/webapp/Marti/clientcerts/partials/clientCertificates.html"),
    ("OpenTAKServer documentation", f"{OTSDOC}/"),
    ("OpenTAKServer README", OTSGH),
    ("OpenTAKServer 1.8.0 release notes: initial federation support", f"{OTSGH}/releases/tag/1.8.0"),
    ("OpenTAKServer federation: what is supported", "https://github.com/brian7704/OpenTAKServer-docs/blob/master/docs/federation.rst"),
    ("OpenTAKServer web UI source", "https://github.com/brian7704/OpenTAKServer-UI"),
    ("OpenTAKServer installer scripts (Ubuntu, Raspberry Pi, Rocky, Windows)", "https://github.com/brian7704/OpenTAKServer-Installer"),
    ("OpenTAKServer installer", f"{OTSDOC}/installation/installation.html"),
    ("OpenTAKServer authentication", f"{OTSDOC}/authentication.html"),
    ("OpenTAKServer certificate enrollment", f"{OTSDOC}/certificate_enrollment.html"),
    ("OpenTAKServer releases (PyPI packages, no .deb)", f"{OTSGH}/releases"),
    ("FreeTAKServer documentation", f"{FTSDOC}/"),
    ("FreeTAKServer Web Administration manual", f"{FTSDOC}/administration/Web_Admin/"),
    ("FreeTAKServer feature comparison (2022)", f"{FTSDOC}/About/FeaturesCompared/"),
    ("FreeTAKServer README", "https://github.com/FreeTAKTeam/FreeTakServer"),
    ("FreeTAKServer releases (latest 2.2.1, May 2024)", "https://github.com/FreeTAKTeam/FreeTakServer/releases"),
]

# Each row: (feature, CROW, TAK Server, OpenTAKServer, FreeTAKServer).
# A cell is "y", "p", "n", "?", "na", or (mark, short qualifier shown under the mark).
COMPARE_ROWS = [
    ("Install and updates", [
        ("One-command install", "y", ("p", "package + web wizard"), "y", ("y", "ZeroTouch")),
        ("Ubuntu", ("y", "24.04–26.04"), ("y", "22.04"), "y", ("y", "22.04")),
        ("Rocky, Alma or RHEL 9", "y", ("y", ".rpm"), ("p", "Rocky script, not in its docs"), "?"),
        (".deb package", "y", "y", ("n", "PyPI only"), ("n", "pip only")),
        ("Containers (Docker or Podman)", "y", ("y", "incl. IronBank"), ("y", "images on ghcr.io"), "y"),
        ("Offline bundle for networks with no internet", "y", "?", "?", ("p", "manual, older docs")),
        ("Installs on top of an existing TAK Server", "y", "na", "?", "?"),
        ("Documented upgrades", "y", "y", "y", "y"),
    ]),
    ("Web console", [
        ("Web admin console", "y", "y", "y", "y"),
        ("Server health dashboard", ("y", "1-hour history"), "y", "y", "y"),
        ("Live map in the browser", ("y", "optional"), ("y", "WebTAK"), "y", ("y", "WebMap")),
        ("Users managed in the browser", ("y", "online status"), "y", "y", "y"),
        ("Groups", ("y", "Who Can See Whom view"), "y", "y", ("p", "assigned, filtering not active")),
        ("Network page: radio networks, gateways, TAK and ICMP ping, disconnect", "y", "?", "?", "?"),
        ("Scheduled jobs, admin actions and error log in the browser", "y", ("p", "error log"), ("p", "scheduled jobs"), ("p", "error log")),
    ]),
    ("Devices and enrollment", [
        ("Built-in certificate authority and enrollment", "y", ("y", "CA via scripts"), "y", ("p", "cert per user, as a package")),
        ("QR-code enrollment", "y", "?", ("p", "needs a domain"), ("p", "package links only")),
        ("QR enrollment over a VPN or by IP address (no domain)", "y", "?", ("n", "needs a domain"), "?"),
        ("iTAK connection package", "y", "?", "y", "y"),
        ("Device profiles", "y", "y", "y", "?"),
        ("ATAK plugin update server", "y", "?", "y", "?"),
        ("Download official plugins from a linked TAK.gov account", "y", "?", "y", "?"),
        ("Remote Clear: wipe a lost ATAK device", ("y", "free plugin"), "?", "?", "?"),
    ]),
    ("Maps and data", [
        ("Data packages", "y", "y", "y", "y"),
        ("Data Sync (missions)", "y", "y", "y", ("p", "docs disagree")),
        ("KML export", ("y", "per mission"), ("y", "per mission"), ("p", "track history"), "y"),
        ("Alerts and CASEVAC page", "y", "?", "y", "?"),
        ("Data retention settings", "y", "y", "y", "?"),
    ]),
    ("Video", [
        ("Video feeds shared with devices", "y", "y", "y", "y"),
        ("Built-in video server", ("y", "RTSP, RTMP, SRT"), "?", "y", ("p", "separate install")),
        ("Watch streams in the browser", ("y", "WebRTC or HLS"), "?", "y", "?"),
        ("Record streams", "y", "?", "y", "?"),
    ]),
    ("Federation", [
        ("Federation with other servers", "y", "y", ("p", "outgoing only, since 1.8.0"), "y"),
        ("Federation Hub", ("y", "installed for you"), ("y", "beta"), ("p", "connects out to a hub"), "?"),
        ("Federation set up from the web console", ("y", "guided wizard"), "y", "y", "y"),
        ("Choose which groups are shared", "y", "y", ("y", "group mapping"), "?"),
        ("Users routing: choose partners per user", "y", ("p", "per group only"), ("p", "per group only"), "?"),
        ("Partner servers on a connection map", "y", "?", "?", "?"),
    ]),
    ("Security and administration", [
        ("Two-factor sign-in to the web console", "y", "?", ("y", "app or email"), "?"),
        ("Login lockout and Cloudflare Turnstile", "y", "?", "?", "?"),
        ("New users must set their own password", "y", "?", "?", "?"),
        ("Read-only admin role, per-area access, IP and secret redaction", "y", "?", "?", "?"),
        ("Revoke certificates in the web console", ("y", "with reason"), "y", "?", ("p", "by deleting the user")),
        ("Audit log of admin actions", "y", "?", "?", "?"),
        ("Security audit page with findings", "y", "?", "?", "?"),
    ]),
    ("Clients and plugins", [
        ("TAKX and CloudTAK sign-in", "y", ("p", "CloudTAK documented"), "y", "?"),
    ]),
]

COMPARE_CLIENTS = (
    "ATAK, iTAK, WinTAK, TAKX, TAKAware, CloudTAK, PyTAK",
    "ATAK, WinTAK, WebTAK",
    "ATAK, WinTAK, iTAK, TAKAware, TAKX, CloudTAK, PyTAK",
    "ATAK, WinTAK, iTAK",
)

COMPARE_MARKS = {
    "y": ('<span class="mk y" title="Yes">✓</span>', "Yes"),
    "p": ('<span class="mk p" title="Partly">partial</span>', "Partly"),
    "n": ('<span class="mk n" title="No">–</span>', "No"),
    "?": ('<span class="mk q" title="Not documented">?</span>', "Not documented"),
    "na": ('<span class="mk na" title="Not applicable">n/a</span>', "Not applicable"),
}


def compare_tables():
    def cell(c):
        kind, note = (c, None) if isinstance(c, str) else c
        mark = COMPARE_MARKS[kind][0]
        if note:
            mark += f'<span class="cn">{esc(note)}</span>'
        return f"<td>{mark}</td>"

    head = '<tr><th scope="col">Feature</th><th scope="col">CROW</th><th scope="col">TAK Server</th><th scope="col">OpenTAKServer</th><th scope="col">FreeTAKServer</th></tr>'
    out = []
    for section, rows in COMPARE_ROWS:
        body = "".join(f'<tr><th scope="row">{esc(f)}</th>{"".join(cell(c) for c in cs)}</tr>' for f, *cs in rows)
        if section == "Clients and plugins":
            body = ('<tr><th scope="row">Clients named in its docs</th>'
                    + "".join(f'<td class="txt">{esc(t)}</td>' for t in COMPARE_CLIENTS) + "</tr>") + body
        out.append(f'<h3>{esc(section)}</h3>\n<div class="table-wrap"><table class="compare grid">{head}{body}</table></div>')
    return "\n".join(out)


def compare_page():
    tables = compare_tables()
    legend = " · ".join(f"{m} {esc(t)}" for m, t in COMPARE_MARKS.values())
    sources = "".join(f'<li><a href="{u}">{esc(t)}</a></li>' for t, u in COMPARE_SOURCES)
    content = f"""
<h1>TAK server comparison: CROW, TAK Server, OpenTAKServer and FreeTAKServer</h1>
<p class="lede">There are several TAK servers you can run yourself. Here is where CROW fits, using facts each project publishes. All of them are worth a look; pick the one that suits your team.</p>

<div class="table-wrap"><table class="compare">
<tr><th></th><th>CROW</th><th>TAK Server</th><th>OpenTAKServer</th><th>FreeTAKServer</th></tr>
<tr><th>Made by</th><td>C4 Raven</td><td>TAK Product Center</td><td>Brian Wallen and contributors</td><td>FreeTAKTeam</td></tr>
<tr><th>Licence</th><td>GPL-3.0-or-later</td><td>GPL-3.0 source on GitHub; release packages from TAK.gov</td><td>GPL-3.0</td><td>EPL-2.0</td></tr>
<tr><th>Written in</th><td>Python</td><td>Java</td><td>Python</td><td>Python</td></tr>
<tr><th>Get it from</th><td><a href="{SETUP}">GitHub</a>, one-command install</td><td><a href="https://tak.gov">TAK.gov</a> (account required)</td><td><a href="https://github.com/brian7704/OpenTAKServer">GitHub</a></td><td><a href="https://github.com/FreeTAKTeam/FreeTakServer">GitHub</a></td></tr>
<tr><th>Latest release</th><td>2.5.29 (December 2026)</td><td>5.7 on GitHub (April 2026); TAK.gov may have a newer one</td><td>1.8.4 (December 2026)</td><td>2.2.1 (May 2024)</td></tr>
</table></div>

<h2>Feature by feature</h2>
<p>Each mark comes from the project's own documentation, release notes or source code; links are under <a href="#sources">Sources</a>. "Not documented" means we could not find it in their docs, not that it is missing: tell us if we got one wrong.</p>
<p class="legend">{legend}</p>
{tables}

<h2>Only in CROW</h2>
<p>None of the other three document these:</p>
<ul>
<li><strong>Users routing</strong>: choose, for each user, which federation partners receive their data.</li>
<li><strong>The Network page</strong>: radio networks and gateways on a map, TAK and ICMP ping to a radio, disconnect, and federation partners.</li>
<li><strong>Remote Clear</strong> for lost ATAK devices, queued until the device next connects.</li>
<li><strong>Ready-made offline bundles</strong> for Ubuntu and Rocky / RHEL 9, including one for Federation Hub.</li>
<li><strong>QR-code enrollment over a VPN or by IP address</strong>, with no domain name.</li>
<li><strong>Read-only admins</strong> with per-area access, who never see IP addresses or secrets.</li>
<li>A <strong>security audit</strong> page with findings, and certificate revocation with a reason and audit note.</li>
<li>Installing <strong>on top of an existing TAK Server</strong> to add CROW's web console and extras.</li>
</ul>

<h2>Where the others go further</h2>
<ul>
<li><strong>Raspberry Pi and ARM</strong>: TAK Server, OpenTAKServer and FreeTAKServer all document it. CROW runs on amd64 / x86_64; arm64 is untested.</li>
<li><strong>Windows</strong>: OpenTAKServer has a Windows installer and also runs in WSL; TAK Server's Docker version runs in WSL 2; FreeTAKServer documents a Windows install but does not officially support it.</li>
<li><strong>Scale and accreditation</strong>: TAK Server has a two-server install for more than 500 users, and hardened containers on IronBank.</li>
<li><strong>WebTAK</strong>: TAK Server ships a full TAK client in the browser.</li>
<li><strong>ExCheck</strong> checklists: TAK Server and FreeTAKServer.</li>
<li><strong>Other languages</strong>: OpenTAKServer's web UI is translated into many languages; CROW is English only.</li>
<li><strong>Meshtastic</strong>: OpenTAKServer documents a Meshtastic integration.</li>
</ul>

<h2>Choose CROW if you want</h2>
<ul>
<li>A free server that installs on Ubuntu or Rocky / RHEL 9 with <strong>one command</strong>, or <strong>completely offline</strong> from a bundle.</li>
<li>Everything in a <strong>web console</strong>: users, groups, certificates, data packages, device profiles, plugins, video, the radio network and federation, with no config files to edit.</li>
<li><strong>QR-code enrollment</strong>, including for devices that reach the server over a VPN or by IP address.</li>
<li><strong>Security tooling</strong>: two-factor login, certificate revocation with a reason and audit note, read-only admins, a security audit with findings, and Remote Clear for lost ATAK devices.</li>
<li><strong>Federation</strong> with both CROW servers and TAK Servers through Federation Hub, set up with a guided wizard, with Users routing to choose who goes to which partner.</li>
<li>Someone to call: C4 Raven offers <a href="{SITE}">hosting, integration and training</a>.</li>
</ul>

<h2>Consider TAK Server if</h2>
<p>Your organisation requires the official server from the TAK Product Center. CROW can also <a href="/install.html#existing-tak-server">run on top of an existing TAK Server</a> to add its web console, and CROW and TAK Server can federate with each other.</p>

<h2>About OpenTAKServer</h2>
<p>CROW began as a fork of OpenTAKServer by Brian Wallen and contributors, and we thank them for the foundation. Since August 2026, C4 Raven has rewritten and extended almost all of the code, and added its own installer, offline bundles, security features, onboarding, Federation Hub management and a redesigned web console. The Federation Hub integration is C4 Raven's own work, not part of OpenTAKServer.</p>

<h2>Next</h2>
<p><a href="/install.html">Set up CROW on Ubuntu</a>, <a href="/download.html">see every download</a>, or read <a href="/what-is-a-tak-server.html">what a TAK server does</a> and <a href="/free-tak-server.html">what the free ones cost to run</a>.</p>

<h2 id="sources">Sources</h2>
<ul class="small">{sources}</ul>

<p class="small">Facts checked {COMPARE_CHECKED}. Something out of date? Email <a href="mailto:support@c4raven.net">support@c4raven.net</a>.</p>
"""
    return page("/compare.html", "TAK server comparison: CROW, TAK Server, OTS and FTS",
                "CROW compared with TAK Server, OpenTAKServer and FreeTAKServer: install, web console, enrollment, video, federation and security, with sources.",
                content)


# --------------------------------------------------------------------------
# Guide pages
# --------------------------------------------------------------------------

def guide_sidebar(chapters, current):
    items = []
    for c in chapters:
        cur = ' aria-current="page"' if c is current else ""
        items.append(f'<li><a href="/guide/{c["slug"]}.html"{cur}>{c["n"]}. {esc(c["title"])}</a></li>')
    return f'<aside class="sidebar"><nav aria-label="User guide"><p class="sidebar-title"><a href="/guide/">User guide</a></p><ol>{"".join(items)}</ol></nav></aside>'


def chapter_description(c):
    for b in c["blocks"]:
        if b[0] == "p":
            t = crow_names(html.unescape(re.sub(r"<[^>]+>", "", b[1])))
            return (t[:155].rsplit(" ", 1)[0] + "…") if len(t) > 160 else t
    return f"{c['title']} in the CROW TAK server web console."


def guide_pages(chapters, img_map):
    pages = {}
    for i, c in enumerate(chapters):
        body = crow_names(render_blocks(c["blocks"], img_map))
        for old, new in TEXT_FIXES:
            body = body.replace(old, new)
        prev_ = chapters[i - 1] if i > 0 else None
        next_ = chapters[i + 1] if i + 1 < len(chapters) else None
        pager = '<nav class="pager">'
        if prev_:
            pager += f'<a href="/guide/{prev_["slug"]}.html">← {esc(prev_["title"])}</a>'
        if next_:
            pager += f'<a class="next" href="/guide/{next_["slug"]}.html">{esc(next_["title"])} →</a>'
        pager += "</nav>"
        content = f'<p class="eyebrow"><a href="/guide/">User guide</a> · Chapter {c["n"]}</p><h1>{esc(c["title"])}</h1>{body}{pager}'
        crumbs = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "CROW", "item": BASE + "/"},
            {"@type": "ListItem", "position": 2, "name": "User guide", "item": BASE + "/guide/"},
            {"@type": "ListItem", "position": 3, "name": c["title"], "item": f'{BASE}/guide/{c["slug"]}.html'}]}
        path = f'/guide/{c["slug"]}.html'
        pages[path] = page(path, f'{c["title"]}: CROW TAK server user guide', chapter_description(c), content,
                           sidebar=guide_sidebar(chapters, c), jsonld=[crumbs])
    toc = []
    for c in chapters:
        subs = [b[1] for b in c["blocks"] if b[0] == "h2"]
        sub = "".join(f'<li><a href="/guide/{c["slug"]}.html#{slugify(re.sub(r"^\d+(\.\d+)*\s*", "", s))}">{esc(re.sub(r"^\d+(\.\d+)*\s*", "", s))}</a></li>' for s in subs)
        toc.append(f'<li><a href="/guide/{c["slug"]}.html">{esc(c["title"])}</a>{f"<ul>{sub}</ul>" if sub else ""}</li>')
    index = f"""<h1>CROW user guide</h1>
<p class="lede">How to sign in, follow the live picture, connect TAK devices, share files and video, and run every admin page of a CROW TAK server, all from the web console.</p>
<p class="small">CROW is the server; C4 Raven is the company that makes it. A few console screens still label a server "Raven", and the guide quotes those as they appear.</p>
<div class="callout"><p class="callout-title">No server yet?</p><p><a href="/self-host-tak-server.html">How to self-host a TAK server</a> shows how to set one up, with a picture of every screen.</p></div>
<ol class="toc">{"".join(toc)}</ol>"""
    pages["/guide/"] = page("/guide/", "CROW TAK server user guide",
                            "The CROW TAK server user guide: signing in, the live map, connecting ATAK, iTAK and WinTAK, data packages, video, groups, certificates and federation.",
                            index, sidebar=guide_sidebar(chapters, None),
                            jsonld=[seo_pages.crumbs([("/", "CROW"), ("/guide/", "User guide")])])
    return pages


# --------------------------------------------------------------------------
# Extras: sitemap, robots, llms.txt
# --------------------------------------------------------------------------

def write(path, text):
    """Write a page; True when its content changed (for the sitemap's lastmod)."""
    full = os.path.join(ROOT, path.lstrip("/"))
    if full.endswith("/"):
        full += "index.html"
    os.makedirs(os.path.dirname(full), exist_ok=True)
    try:
        with open(full, encoding="utf-8") as f:
            if f.read() == text:
                return False
    except FileNotFoundError:
        pass
    with open(full, "w", encoding="utf-8") as f:
        f.write(text)
    return True


def old_lastmods():
    """lastmod of each URL in the current sitemap, so unchanged pages keep their date."""
    try:
        xml = open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8").read()
    except FileNotFoundError:
        return {}
    return dict(re.findall(r"<loc>([^<]+)</loc><lastmod>([^<]+)</lastmod>", xml))


def page_text(html_text):
    """Plain text of a page's <main>, for llms-full.txt."""
    m = re.search(r"<main[^>]*>(.*)</main>", html_text, re.S)
    t = m.group(1) if m else html_text
    t = re.sub(r"<script.*?</script>", "", t, flags=re.S)
    t = re.sub(r"<(h[1-4])[^>]*>", lambda m: "\n\n" + "#" * int(m.group(1)[1]) + " ", t)
    t = re.sub(r"<li[^>]*>", "\n- ", t)
    t = re.sub(r"<(p|tr|pre|figcaption|div)[^>]*>", "\n", t)
    t = re.sub(r"</t[dh]>", " | ", t)
    t = re.sub(r"<img[^>]*>", "", t)
    t = re.sub(r"</a><a ", "</a> · <a ", t)
    t = re.sub(r"<[^>]+>", "", t)
    t = html.unescape(t)
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r" *\n *", "\n", t)
    t = re.sub(r"\n- *\n+(#+ )", r"\n\n\1", t)
    return re.sub(r"\n{3,}", "\n\n", t).strip()


def llms_full_txt(pages):
    parts = [f"# CROW TAK Server (C4 Raven): full documentation\n\nEvery page of {BASE} as plain text. Short version: {BASE}/llms.txt\n"]
    for p, h in pages.items():
        title = re.search(r"<title>([^<]*)</title>", h)
        parts.append(f"\n\n---\n\nURL: {BASE}{p}\nTitle: {html.unescape(title.group(1)) if title else p}\n\n{page_text(h)}")
    return "".join(parts) + "\n"


def llms_txt(chapters):
    guide = "\n".join(f'- [{c["title"]}]({BASE}/guide/{c["slug"]}.html): {chapter_description(c)}' for c in chapters)
    howto = "\n".join(f'- [{t["h1"]}]({BASE}{t["path"]}): {t["description"]}' for t in seo_pages.TOPICS)
    return f"""# CROW TAK Server (C4 Raven)

> CROW is a free, open-source (GPL-3.0-or-later), self-hosted TAK (Team Awareness Kit) server made by C4 Raven, a company in Queensland, Australia. It serves ATAK, iTAK, WinTAK, TAKX, TAKAware, CloudTAK and PyTAK clients, installs on Ubuntu 24.04, 25.10 or 26.04 or Rocky / Alma / RHEL 9 with one command (or offline, or in a container), needs no TAK.gov account, and is managed from a web console. Current release: {RAVEN_VERSION}. C4 Raven also provides TAK hosting, networking, integration and training.

Names: CROW is the TAK server software. C4 Raven is the company that makes it. Repositories, packages and commands are named c4raven or raven, and older pages call the server "Raven"; all of these are CROW.

Key facts:
- Free and open source, no licence fee, no user limit; a running server sends no telemetry to C4 Raven (online Ubuntu installs fetch one file from the GitHub release to count installs; RAVEN_INSTALL_COUNT=0 skips it)
- Install: one command on Ubuntu (curl ... install.sh | bash) or Rocky / RHEL 9 (install-rocky.sh), a .deb package, one container for Docker or Podman, or an offline bundle for closed networks
- First sign-in: username Admin, password password; CROW makes you set your own. New users must change their password in the web console before TAKX and CloudTAK sign-in works; ATAK, iTAK and WinTAK enroll straight away
- Device enrollment: ATAK Quick Connect with a domain, or one QR scan over a VPN or by bare IP address (no domain needed); iTAK and WinTAK import a connection package
- Ports: 443 web console, 8089 devices (TLS), 8443 Marti API, 8446 enrollment, 8080 VPN onboarding, 8554/8322/1935/1936 TCP and 8189/8890 UDP video, 9100-9102 Federation Hub; plain TCP 8088 for radios is off by default
- Security: optional two-factor sign-in (authenticator app), built-in certificate authority, certificate revocation, login lockout, read-only admins, audit log and security audit page
- Groups with a visual Who Can See Whom editor, data packages, Data Sync missions, device profiles, ATAK plugin updates, a Network page for radio networks
- Dashboard with the last hour of CPU, memory, disk and network history; a live online dot on the Users page
- Video streaming (RTSP, RTMP, SRT) with browser playback (WebRTC or HLS) and recording
- Federation with CROW servers and TAK Servers through TAK Server Federation Hub (port 9102), with per-user routing
- Can run on top of an existing TAK Server to add its web console and extras
- Free TAK.gov-signed ATAK plugins: FPV Streamer and CROW Remote Clear
- Not included: CROW has no WebTAK (browser TAK client); it runs on amd64 / x86_64 (arm64 untested)
- Began as a fork of OpenTAKServer by Brian Wallen and contributors; C4 Raven has since rewritten and extended almost all of the code

## Start here
- [CROW home]({BASE}/): what CROW is and its features
- [What is a TAK server?]({BASE}/what-is-a-tak-server.html): what it does, whether you need one, the options and what it takes to run one
- [How to self-host a TAK server]({BASE}/self-host-tak-server.html): complete beginner's guide with screenshots, from Proxmox or a bare PC through Ubuntu, the CROW install, every installer question, first sign-in and connecting ATAK
- [Install CROW]({BASE}/install.html): step by step on Ubuntu, plus Rocky, .deb, offline, containers, ports
- [Download CROW]({BASE}/download.html): every download file, its size and whether it needs internet
- [Plugins]({BASE}/plugins.html): free, TAK.gov-signed ATAK plugins by C4 Raven (FPV Streamer, CROW Remote Clear)
- [FAQ]({BASE}/faq.html)
- [How CROW compares]({BASE}/compare.html): feature-by-feature comparison with TAK Server, OpenTAKServer and FreeTAKServer (install, web console, enrollment, video, federation, security), with sources
- [Full text of every page]({BASE}/llms-full.txt)

## How-to
{howto}

## User guide
{guide}

## Source and contact
- [Installer on GitHub]({SETUP})
- [Releases and downloads]({SETUP}/releases)
- [CROW server source]({GITHUB}/c4raven-server)
- [CROW web console source]({GITHUB}/c4raven-ui)
- [C4 Raven website]({SITE})
- [Discord]({DISCORD})
- Email: support@c4raven.net
"""


def main():
    docx = sys.argv[1]
    z, rels, blocks = parse_docx(docx)
    chapters = [c for c in chapters_from(blocks) if c["slug"] not in SKIP_CHAPTERS]
    for i, c in enumerate(chapters, 1):
        # Headings like "10.2 ..." follow the chapter's new number
        if c["n"] != i:
            old = re.compile(r"^%d(\.\d)" % c["n"])
            c["blocks"] = [(b[0], old.sub(str(i) + r"\1", b[1]), *b[2:])
                           if b[0] in ("h2", "h3", "h4") and isinstance(b[1], str) else b for b in c["blocks"]]
        c["n"] = i
    img_map = export_images(z, rels, chapters)
    for d in ("guide",):
        shutil.rmtree(os.path.join(ROOT, d), ignore_errors=True)
    pages = {"/": home_page(chapters), "/install.html": install_page(), "/download.html": download_page(), "/faq.html": faq_page(), "/compare.html": compare_page(), "/plugins.html": plugins_page()}
    pages.update(seo_pages.topic_pages(page, esc))
    pages.update(guide_pages(chapters, img_map))
    lastmod = old_lastmods()
    for p, t in pages.items():
        if write(p, t) or BASE + p not in lastmod:
            lastmod[BASE + p] = TODAY
    write("/404.html", page("/404.html", "Page not found", "This page does not exist.",
                            '<h1>Page not found</h1><p>Try the <a href="/">home page</a>, the <a href="/install.html">install guide</a>, <a href="/self-host-tak-server.html">how to self-host a TAK server</a>, the <a href="/guide/">user guide</a> or the <a href="/faq.html">FAQ</a>.</p>',
                            noindex=True))
    urls = "".join(f"<url><loc>{BASE}{p}</loc><lastmod>{lastmod[BASE + p]}</lastmod></url>" for p in pages)
    write("/sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n')
    write("/robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n")
    write("/llms.txt", llms_txt(chapters))
    write("/llms-full.txt", llms_full_txt(pages))
    write(f"/{INDEXNOW_KEY}.txt", INDEXNOW_KEY + "\n")
    open(os.path.join(ROOT, ".nojekyll"), "w").close()
    print(f"{len(pages)} pages, {len(img_map)} images, chapters: " + ", ".join(c["slug"] for c in chapters))


if __name__ == "__main__":
    main()
