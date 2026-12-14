#!/usr/bin/env python3
"""Baut den vollständigen Redesign-Entwurf: Template + Inhalte der Live-Seite.

Nutzung: python3 build_full.py [--live]
  ohne --live: Dokument-Links absolut (für Mail-Vorschau), Logo/Folie eingebettet
  mit  --live: relative Links (für den Livegang)
"""
import re, sys, html as H

LIVE = '--live' in sys.argv
SITE = '/home/simon/nahwaerme-website/index.html'
TPL = '/home/simon/nahwaerme-redesign/template.html'
OUT = '/home/simon/nahwaerme-redesign/' + ('index-live.html' if LIVE else 'energie-rinnenthal-redesign-entwurf.html')
BASE = '' if LIVE else 'https://energie-rinnenthal.de/'
SCR = '/tmp/claude-1000/s/064807705722/scratchpad/'

src = open(SITE, encoding='utf-8').read()
t = open(TPL, encoding='utf-8').read()

def rep(a, b):
    global t
    assert t.count(a) == 1, (t.count(a), a[:80])
    t = t.replace(a, b)

def page(pid):
    s = src.index(f'id="page-{pid}"')
    e = src.find('<div class="page"', s + 10)
    e = src.index('<!-- =====', s) if e == -1 else min(e, src.index('<!-- =====', s))
    return src[s:e]

def inner(block, start_marker, end_marker):
    s = block.index(start_marker) + len(start_marker)
    return block[s:block.index(end_marker, s)]

# ---------- Kopf: Meta + JSON-LD von der Live-Seite ----------
head = src[:src.index('<style')]
metas = re.findall(r'^\s*(<meta (?:name="(?:description|robots|author|geo\.[^"]*)"|property="og:[^"]*"|name="twitter:[^"]*")[^>]*>)', head, re.M)
links = re.findall(r'^\s*(<link rel="(?:canonical|icon|apple-touch-icon)"[^>]*>)', head, re.M)
ld = re.findall(r'<script type="application/ld\+json">.*?</script>', src, re.S)
rep('<title>Entwurf · Energie Rinnenthal eG – Neues Design</title>',
    '<title>Energie Rinnenthal eG – Nahwärme für Rinnenthal bei Friedberg (Bayern)</title>\n'
    + '\n'.join(metas + links) + '\n' + '\n'.join(ld))

# ---------- FAQ ----------
faq_block = page('faq')
qs = re.findall(r'class="faq-question"[^>]*>(.*?)<span class="faq-arrow".*?<div class="faq-answer-inner">(.*?)</div></div></div>', faq_block, re.S)
assert len(qs) == 12, len(qs)
def fix_links(x):
    x = x.replace('href="docs/', f'href="{BASE}docs/')
    for a, b in [('#warum-nahwaerme', '#warum'), ('#mitglied-werden', '#mitmachen'), ('#ueber-uns', '#menschen')]:
        x = x.replace(f'href="{a}"', f'href="{b}"')
    x = x.replace(' So günstig wie in der Gründungsphase wird der spätere Beitritt nicht mehr!', '')
    return x.replace('class="link-primary"', 'class="ilink"')
faq_html = '\n'.join(f'<details class="faq"><summary>{q.strip()}<span class="pm" aria-hidden="true"></span></summary><div class="faq-a">{fix_links(a.strip())}</div></details>' for q, a in qs)

# ---------- Blogbeiträge, Impressum, Datenschutz ----------
def blog(pid):
    b = page(pid)
    date = re.search(r'<time class="blog-post-date"[^>]*>(.*?)</time>', b).group(1)
    title = re.search(r'<h1 class="blog-post-title">(.*?)</h1>', b).group(1)
    body = inner(b, '<div class="blog-post-body">', '</div>\n                <nav')
    return date, title, fix_links(body)

def legal(pid):
    b = page(pid)
    s = b.index('<div class="section-inner">') + len('<div class="section-inner">')
    body = b[s:b.rindex('</section>')]
    body = body[:body.rindex('</div>')]
    body = re.sub(r'<div class="section-header">.*?</h2>\s*</div>', '', body, count=1, flags=re.S)
    return fix_links(body)

subs = []
for pid in ['news-2026-12', 'news-2026-10']:
    d, ti, bo = blog(pid)
    subs.append(f'''<section class="sub" id="{pid}"><div class="wrap narrow">
  <a class="back" href="#aktuelles">← Alle Beiträge</a>
  <p class="mono" style="color:var(--ember);margin:30px 0 12px">{d}</p>
  <h1 class="sub-h">{ti}</h1>
  <div class="prose">{bo}</div>
  <p style="margin-top:40px;display:flex;gap:12px;flex-wrap:wrap"><a class="btn" href="#aktuelles">← Zur Übersicht</a><a class="btn solid" href="#kontakt">Fragen? Kontakt →</a></p>
</div></section>''')
for pid, ti in [('impressum', 'Impressum'), ('datenschutz', 'Datenschutzerklärung')]:
    subs.append(f'''<section class="sub" id="{pid}"><div class="wrap narrow">
  <a class="back" href="#top">← Zur Startseite</a>
  <h1 class="sub-h" style="margin-top:30px">{ti}</h1>
  <div class="prose legal">{legal(pid)}</div>
</div></section>''')

# ---------- Dokumente: alle von der Live-Seite ----------
docs = re.findall(r'<a href="(docs/[^"]*)"[^>]*><span class="file-badge [a-z]*">([A-Z]*)</span><span class="file-name">([^<]*)</span>', page('dokumente'))
assert len(docs) >= 20, len(docs)
def cat(p):
    if p.startswith('docs/genossenschaft'): return 'g', 'Genossenschaft'
    if p.startswith('docs/nahwaermenetz'): return 'n', 'Nahwärmenetz'
    if p.startswith('docs/infobriefe'): return 'i', 'Infobrief'
    if 'mv-2026-12-14' in p: return 'v', 'MV 14.12.2026'
    if 'gv-2026-06-12' in p: return 'v', '2. GV 12.06.2026'
    if 'infoveranstaltung' in p: return 'v', 'Infoabend 10.11.2025'
    return 'v', '1. GV Mai 2025'
seen = set(); rows = []
for p, ty, n in docs:
    if p in seen: continue
    seen.add(p); c, lab = cat(p)
    new = ' new' if 'mv-2026-12-14' in p else ''
    if 'trassenplan' in p: lab = 'Stand 04.12.2026'
    rows.append(f'<a class="doc{new}" data-c="{c}" href="{BASE}{p}" target="_blank" rel="noopener"><span class="type">{ty}</span><span class="n">{n}</span><span class="c">{lab}</span><span class="go">→</span></a>')
s = t.index('    <div class="docs reveal">'); e = t.index('</p>\n', t.index('Auszug · im Live-System', s)) + 5
t = t[:s] + '    <div class="docs reveal">\n      ' + '\n      '.join(rows) + '\n    </div>\n' + t[e:]
rep(">Dokumente</a></li>", ">Dokumente</a></li>\n      <li><a href=\"#faq\">FAQ</a></li>\n      <li><a href=\"#kontakt\">Kontakt</a></li>")
rep('<li><a href="#projekt">Projekt</a></li>\n', '')
rep('<li><a href="#warum">Warum Nahwärme</a></li>', '<li><a href="#warum">Nahwärme</a></li>')
t = t.replace('@media (max-width:1120px){\n  .nav-links{display:none}', '@media (max-width:1240px){.nav-links{display:none}.burger{display:grid;margin-left:auto}.nav-links.open{display:flex;flex-direction:column;position:absolute;top:72px;left:0;right:0;background:var(--paper);padding:14px 22px 22px;border-bottom:1px solid var(--line)}}\n@media (max-width:1120px){\n  .nav-links{display:none}', 1)
# Links im Template auf echte Ziele
t = t.replace('href="#dokumente">Fragebogen herunterladen', f'href="{BASE}docs/veranstaltungen/mv-2026-12-14/fragebogen-eigenleistung.pdf">Fragebogen herunterladen')

# ---------- Warum Nahwärme: Erklärung + 6 Vorteile ----------
rep('    <figure class="folie reveal">', '''    <div class="how reveal">
      <div class="how-step"><span class="how-n">1</span><h3>Heizhaus</h3><p>Ein zentraler Hackschnitzelkessel erzeugt die Wärme – mit Holz aus regionaler Forstwirtschaft.</p></div>
      <div class="how-arrow" aria-hidden="true"></div>
      <div class="how-step"><span class="how-n">2</span><h3>Leitungsnetz</h3><p>Gut gedämmte Leitungen unter der Straße bringen das warme Wasser zu den Häusern.</p></div>
      <div class="how-arrow" aria-hidden="true"></div>
      <div class="how-step"><span class="how-n">3</span><h3>Übergabestation</h3><p>Eine kompakte Station im Keller ersetzt den Heizkessel. Die Heizkörper bleiben.</p></div>
    </div>
    <figure class="folie reveal" style="margin-top:70px">''')
rep('<div class="benefit"><svg viewBox="0 0 24 24" fill="none" stroke-width="1.4"><circle cx="12" cy="12" r="9"/><path d="M8 12l3 3 5-6"/></svg><h3>Rundum versorgt</h3><p>Kein Öltank, kein Schornsteinfeger, keine Wartung im Haus.</p></div>',
    '<div class="benefit"><svg viewBox="0 0 24 24" fill="none" stroke-width="1.4"><circle cx="12" cy="12" r="9"/><path d="M8 12l3 3 5-6"/></svg><h3>Rundum versorgt</h3><p>Kein Öltank, kein Schornsteinfeger, keine Wartung im Haus.</p></div>'
    '<div class="benefit"><svg viewBox="0 0 24 24" fill="none" stroke-width="1.4"><path d="M3 17l6-6 4 4 8-8"/><path d="M15 7h6v6"/></svg><h3>Wertsteigerung</h3><p>Ein Nahwärmeanschluss erfüllt das Gebäudeenergiegesetz und macht die Immobilie zukunftssicher.</p></div>'
    '<div class="benefit"><svg viewBox="0 0 24 24" fill="none" stroke-width="1.4"><path d="M12 21s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 11c0 5.6-7 10-7 10z"/></svg><h3>Gemeinschaft</h3><p>Wie in Derching, Inchenhofen und Ried: Ein gemeinsames Netz stärkt den Zusammenhalt im Ort.</p></div>')

# ---------- Mitglied werden: ausführliche Schritte ----------
s = t.index('      <div class="steps" id="steps">'); e = t.index('</div>\n      <div class="join-cta">', s) + 7
t = t[:s] + f'''      <div class="steps" id="steps">
        <div class="step"><h3>Kontakt aufnehmen</h3><p>Bitte <strong>vor</strong> dem Ausfüllen der Formulare per Mail melden. Wir klären, ob ein Anschluss an Ihrem Standort technisch möglich und wirtschaftlich tragfähig ist.</p></div>
        <div class="step"><h3>Erhebungsbogen</h3><p>Nach positiver Rückmeldung erfassen Sie Wärmebedarf, Heizungstyp und Leitungswege.</p><a class="dl" href="{BASE}docs/genossenschaft/erhebungsbogen.pdf" target="_blank" rel="noopener">Erhebungsbogen (PDF) ↓</a></div>
        <div class="step"><h3>Beitrittserklärung</h3><p>Ausfüllen und an den Vorstand senden. Nach positivem Feedback sind Sie Mitglied der Genossenschaft.</p><a class="dl" href="{BASE}docs/genossenschaft/beitrittserklaerung.docx">Beitrittserklärung (DOCX) ↓</a></div>
        <div class="step"><h3>Geschäftsanteil</h3><p>Nach Annahme zahlen Sie den Geschäftsanteil ein. Höhe und Bankverbindung erhalten Sie vom Vorstand.</p></div>
        <div class="step"><h3>Liefer- und Leistungsvertrag</h3><p>Der LLV regelt den Anschluss. Damit können Sie mit einem Energieberater die Förderung für Anschluss und Umfeldmaßnahmen beantragen.</p></div>
      </div>
''' + t[e:]

# ---------- Über uns: Text, Gründung, Fachbereiche ----------
rep('<p>Die Genossenschaft gehört ihren Mitgliedern. Geplant und gebaut wird mit der Firma Enerpipe, unterstützt von der Stadt Friedberg.</p>',
    '<p>Die Energie Rinnenthal eG wurde am 9. April 2025 gegründet – ein Zusammenschluss von Hauseigentümern aus Rinnenthal, einem Ortsteil von Friedberg im Landkreis Aichach-Friedberg. Geplant und gebaut wird mit der Firma Enerpipe, die bereits in Derching, Inchenhofen und Ried Nahwärmenetze umgesetzt hat. Die <a class="ilink" href="https://www.friedberg.de/ortsteile/rinnenthal/nahwaerme-fuer-rinnenthal/" target="_blank" rel="noopener">Stadt Friedberg</a> unterstützt das Projekt, unter anderem mit einer Bürgschaft.</p>')
rep('.people{display:grid;grid-template-columns:1fr 1fr;gap:28px}', '.people{display:grid;grid-template-columns:1fr 1fr 1.25fr;gap:28px}')
s = t.index('<div class="pcard reveal"><h3 class="mono">Aufsichtsrat</h3>'); e = t.index('</ul></div>', s) + len('</ul></div>')
t = t[:e] + '''
      <div class="pcard reveal"><h3 class="mono">Fachbereiche im Ehrenamt</h3>
        <p class="fb-t">Bau &amp; Technik</p><p class="fb-n">Michael Werner · Emil Treffler · Herbert Stumpf · Rainer Treffler · Josef Fischer · Benedikt Habersetzer · Manfred Bradl · Dominik Kreitmair · Matthias Stegmeir · Christian Treffler</p>
        <p class="fb-t">Finanzen</p><p class="fb-n">Inno Lindemeyer · Dr. Jochen Schneider · Matthias Stegmeir · Simon Pletschacher</p>
        <p class="fb-t">Verwaltung</p><p class="fb-n">Christa Waldmüller · Dr. Jochen Schneider</p>
      </div>''' + t[e:]

# ---------- Aktuelles: echte Links + Archiv ----------
rep('<a class="story feature reveal" href="#">', '<a class="story feature reveal" href="#news-2026-12">')
rep('<a class="story reveal" href="#"><div class="meta"><span class="tag mono">Projektfortschritt</span>', '<a class="story reveal" href="#news-2026-10"><div class="meta"><span class="tag mono">Projektfortschritt</span>')
rep('<a class="story reveal" href="#"><div class="meta"><span class="tag mono">Generalversammlung</span>', '<a class="story reveal" href="#dokumente"><div class="meta"><span class="tag mono">Generalversammlung</span>')
s = t.index('<section id="aktuelles"'); e = t.index('</section>', s)
arch = '''
    <div class="archive reveal">
      <p class="mono" style="color:var(--ink-2);margin-bottom:8px">Archiv</p>
      <div class="arch-row"><span class="mono">Mär 2026</span><span><b>Förderanträge eingereicht – Vergabe in Vorbereitung.</b> Die Anträge (Bundesförderung für effiziente Wärmenetze) sind eingereicht, die Angebote regionaler Firmen werden ausgewertet.</span></div>
      <div class="arch-row"><span class="mono">Nov 2025</span><span><b>Infoveranstaltung im Sportheim BCR.</b> Am 10.11.2025 informierte die Genossenschaft im vollbesetzten Sportheim über den Projektstand; vier Energieberater stellten die Fördermöglichkeiten vor.</span></div>
      <div class="arch-row"><span class="mono">Okt 2025</span><span><b>Angebote von regionalen Unternehmen.</b> Die Leistungsbeschreibungen für den Bau wurden erstellt und an regionale Unternehmen versendet.</span></div>
      <div class="arch-row"><span class="mono">Apr 2025</span><span><b>Gründung der Energie Rinnenthal eG.</b> Am 9. April 2025 unter reger Beteiligung der Rinnenthaler Bürgerinnen und Bürger gegründet.</span></div>
    </div>
  '''
k = t.rindex('</div>\n</section>', s, e + 12)
t = t[:k] + arch + t[k:]

# ---------- FAQ + Kontakt vor </main> ----------
rep('</main>', f'''<section id="faq" style="background:var(--paper-2);border-top:1px solid var(--line)">
  <div class="wrap">
    <div class="sec-head reveal"><div class="num">07 — FAQ</div><div><h2>Häufige <em>Fragen</em>.</h2></div></div>
    <div class="faqs reveal">{faq_html}</div>
  </div>
</section>
<section id="kontakt">
  <div class="wrap">
    <div class="sec-head reveal"><div class="num">08 — Kontakt</div><div><h2>Sprechen Sie <em>uns an</em>.</h2><p>Wir stehen Hauseigentümern in Rinnenthal und Umgebung für alle Fragen rund um das Nahwärmenetz, den Beitritt und die Heizungsumstellung zur Verfügung.</p></div></div>
    <div class="contact reveal">
      <div class="ccard"><span class="mono">E-Mail</span><a class="cbig" href="mailto:vorstand@energie-rinnenthal.de">vorstand@energie-rinnenthal.de</a><p>Antwort in der Regel innerhalb von 2 Werktagen.</p></div>
      <div class="ccard"><span class="mono">Adresse</span><p class="cbig">Energie Rinnenthal eG<br>Aretinstraße 25<br>86316 Friedberg</p></div>
      <div class="ccard"><span class="mono">Lage</span><p>Rinnenthal ist ein Ortsteil von Friedberg im Landkreis Aichach-Friedberg (Bayern).</p><a class="dl" href="{BASE}docs/nahwaermenetz/trassenplan-nahwaermenetz.pdf" target="_blank" rel="noopener">Trassenplan ansehen (PDF) →</a></div>
    </div>
  </div>
</section>
</main>
{chr(10).join(subs)}''')

# ---------- Footer ----------
rep('<div><h4>Rechtliches</h4><a href="#">Impressum</a><a href="#">Datenschutz</a><a href="#">FAQ</a></div>',
    '<div><h4>Rechtliches &amp; Links</h4><a href="#impressum">Impressum</a><a href="#datenschutz">Datenschutz</a><a href="https://www.friedberg.de/ortsteile/rinnenthal/" target="_blank" rel="noopener">Rinnenthal auf friedberg.de</a><a href="https://www.friedberg.de/ortsteile/rinnenthal/nahwaerme-fuer-rinnenthal/" target="_blank" rel="noopener">Nahwärme auf friedberg.de</a><a href="https://www.enerpipe.de" target="_blank" rel="noopener">Enerpipe (Planungspartner)</a></div>')
rep('<span>GnR 1753 · Amtsgericht Augsburg</span>', '<span>GnR 1753 · Amtsgericht Augsburg · Diese Website verwendet keine Cookies</span>')

# ---------- CSS für neue Bausteine ----------
rep('/* Footer */', '''/* Wie funktioniert's */
.how{display:grid;grid-template-columns:1fr 60px 1fr 60px 1fr;align-items:center;gap:0}
.how-step{background:var(--card);border:1px solid var(--line);border-radius:var(--r);padding:28px}
.how-n{display:inline-grid;place-items:center;width:38px;height:38px;border-radius:50%;background:var(--mint);color:var(--forest-2);font-family:var(--display);font-size:1.2rem;margin-bottom:14px}
.how-step h3{font-family:var(--display);font-weight:500;font-size:1.35rem;margin-bottom:6px}
.how-step p{color:var(--ink-2);font-size:.95rem}
.how-arrow{height:3px;margin:0 10px;background:repeating-linear-gradient(90deg,var(--ember) 0 8px,transparent 8px 16px);background-size:32px 3px;animation:dash 1.2s linear infinite}
@keyframes dash{to{background-position:32px 0}}
.benefits{grid-template-columns:repeat(3,1fr)!important}
.benefit:nth-child(3n){border-right:0;margin-right:0}
.benefit:nth-child(-n+3){border-bottom:1px solid var(--line)}
.step .dl,.ccard .dl{display:inline-block;margin-top:12px;font-weight:600;font-size:.9rem;color:var(--forest-2);text-decoration:none}
.fb-t{font-weight:600;margin-top:14px}.fb-t:first-of-type{margin-top:0}
.fb-n{color:var(--ink-2);font-size:.93rem;line-height:1.7}
.archive{margin-top:44px;border-top:1px solid var(--line);padding-top:22px}
.arch-row{display:grid;grid-template-columns:110px 1fr;gap:18px;padding:14px 0;border-bottom:1px solid var(--line-2);font-size:.96rem;color:var(--ink-2)}
.arch-row b{color:var(--ink);font-weight:600}
.faqs{max-width:900px}
.faq{border-bottom:1px solid var(--line)}
.faq summary{list-style:none;cursor:pointer;display:flex;justify-content:space-between;gap:20px;padding:22px 4px;font-family:var(--display);font-size:1.25rem;font-weight:450}
.faq summary::-webkit-details-marker{display:none}
.faq .pm{flex:none;width:28px;height:28px;border-radius:50%;border:1px solid var(--line);position:relative;transition:transform .3s,background .3s}
.faq .pm::before,.faq .pm::after{content:"";position:absolute;left:8px;right:8px;top:13px;height:1.5px;background:var(--forest-2)}
.faq .pm::after{transform:rotate(90deg);transition:transform .3s}
.faq[open] .pm{background:var(--mint)}.faq[open] .pm::after{transform:rotate(0)}
.faq-a{padding:0 4px 24px;color:var(--ink-2);max-width:60em}
.ilink{color:var(--forest-2);font-weight:600}
.contact{display:grid;grid-template-columns:1.3fr 1fr 1fr;gap:24px}
.ccard{background:var(--card);border:1px solid var(--line);border-radius:var(--r);padding:30px}
.ccard .mono{color:var(--ember)}
.cbig{display:block;font-family:var(--display);font-size:1.45rem;line-height:1.3;margin:12px 0 8px;text-decoration:none;color:var(--ink)}
.ccard p{color:var(--ink-2)}
/* Unterseiten (Blog, Impressum, Datenschutz) */
.sub{display:none;padding:60px 0 100px;min-height:70vh}
.sub:target{display:block}
body:has(.sub:target) main,body:has(.sub:target) .ticker{display:none}
.narrow{max-width:820px}
.back{font-weight:600;text-decoration:none;color:var(--forest-2)}
.sub-h{font-family:var(--display);font-weight:500;font-size:clamp(2.2rem,5vw,3.6rem);line-height:1.05;letter-spacing:-.02em}
.prose{margin-top:28px;font-size:1.08rem}
.prose p{margin-bottom:1.1em}.prose h2,.prose h3{font-family:var(--display);font-weight:500;margin:1.6em 0 .5em;font-size:1.45rem}
.prose a{color:var(--forest-2)}
.legal{font-size:1rem}.legal h3{font-size:1.2rem}
@media (max-width:1120px){.how{grid-template-columns:1fr}.how-arrow{height:34px;width:3px;margin:6px auto;background:repeating-linear-gradient(180deg,var(--ember) 0 8px,transparent 8px 16px)}.contact{grid-template-columns:1fr}.benefits{grid-template-columns:1fr 1fr!important}.benefit:nth-child(3n){border-right:1px solid var(--line);margin-right:26px}.benefit:nth-child(2n){border-right:0;margin-right:0}}
@media (max-width:600px){.benefits{grid-template-columns:1fr!important}.benefit{border-right:0!important;margin-right:0!important}.arch-row{grid-template-columns:1fr;gap:4px}}
/* Footer */''')

# Entwurfs-Banner nur in der Mail-Version
if LIVE:
    t = re.sub(r'<div class="draft">.*?</div>\n', '', t, count=1)

logo = open(SCR + 'logo.b64').read().strip()
folie = open(SCR + 'folie.b64').read().strip()
if LIVE:
    t = t.replace('data:image/png;base64,__LOGO__', 'logo-192.png').replace('data:image/jpeg;base64,__FOLIE__', 'docs/veranstaltungen/mv-2026-12-14/folie-waermekosten-oel-vs-nahwaerme.jpg')
else:
    t = t.replace('__LOGO__', logo).replace('__FOLIE__', folie)
t = t.replace(' So günstig wie in der Gründungsphase wird der spätere Beitritt nicht mehr!', '')
# Datenschutz: neue Schriftarten nennen
n = t.count('„DM Serif Display" und „Source Sans 3"')
assert n == 1, n
t = t.replace('„DM Serif Display" und „Source Sans 3"', '„Fraunces", „Instrument Sans" und „IBM Plex Mono"')
if LIVE:
    # Schriften lokal statt Google, Chart/CDN gibt es nicht mehr
    g = re.search(r'<link rel="preconnect" href="https://fonts.googleapis.com">.*?display=swap" rel="stylesheet">\n', t, re.S)
    assert g
    t = t.replace(g.group(0), '')
    t = t.replace('<style>\n:root{', '<style>\n' + open(SCR + 'fonts.css').read() + '\n:root{', 1)
    assert 'googleapis' not in t and 'gstatic' not in t and 'cdn.' not in t
    # Alte Adressen (#mitglied-werden usw.) auf neue Abschnitte umleiten
    t = t.replace('</head>', """<script>(function(){var m={'startseite':'top','warum-nahwaerme':'warum','mitglied-werden':'mitmachen','ueber-uns':'menschen','news':'aktuelles'};var h=location.hash.slice(1);if(m[h])history.replaceState(null,'','#'+m[h]);})();</script>
</head>""", 1)
open(OUT, 'w', encoding='utf-8').write(t)
print('ok', OUT, len(t), 'docs', len(rows), 'faq', len(qs))
