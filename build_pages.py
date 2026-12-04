"""Builds the inner pages (about, projects, services, approach, contact) from the homepage's
shared header, estimate pop-up and footer, so every page stays identical in those parts.

Run from the site folder:  python build_pages.py
Edit the page content below, or the shared parts in index.html, then run it again.
"""
import re



# Title case (Chicago style) for headings, buttons, menu and CTA links, form labels,
# select options and short label-like text. Body copy, phone, email and user data are untouched.
# Short words stay lowercase unless first or last, or first after a period, question mark or colon.
# Both halves of a hyphenated compound are capitalized; all-caps words (PA) are kept.
SMALL = {'a', 'an', 'the', 'and', 'but', 'or', 'nor', 'for', 'as', 'at', 'by', 'in', 'of', 'on',
         'per', 'to', 'via', 'from', 'into', 'onto', 'with', 'through'}
# Words that stay capitalized as part of a verb, not a place or time ("Came In Today").
PHRASAL = {('came', 'in'), ('check', 'in'), ('sign', 'up'), ('log', 'in'), ('drop', 'off')}


def title_case(text, at_start=True, at_end=True):
    tokens = re.split(r'(\s+)', text)
    word_idx = [k for k, t in enumerate(tokens) if re.search(r'[A-Za-z]', t)]
    out, prev_word, force = [], '', at_start
    for k, t in enumerate(tokens):
        if k not in word_idx:
            out.append(t)
            continue
        first = force
        last = at_end and k == word_idx[-1]
        parts = t.split('-')
        new_parts = []
        for n, part in enumerate(parts):
            m = re.match(r'^([^A-Za-z]*)([A-Za-z][A-Za-z’\']*)(.*)$', part)
            if not m:
                new_parts.append(part)
                continue
            lead, word, tail = m.groups()
            low = word.lower()
            if len(word) > 1 and word.isupper():
                pass  # PA, BBB
            elif low in SMALL and not (n == 0 and first) and not (n == len(parts) - 1 and last) \
                    and (prev_word, low) not in PHRASAL:
                word = low
            else:
                word = word[0].upper() + word[1:]
            new_parts.append(lead + word + tail)
        t2 = '-'.join(new_parts)
        out.append(t2)
        prev_word = re.sub(r'[^a-z]', '', t2.split('-')[-1].lower())
        force = bool(re.search(r'[.?!:]["”’)]*$', t))
    return ''.join(out)


def _case_inner(inner):
    """Title-case the text of one element, leaving tags, entities and (optional) hints alone."""
    parts = re.split(r'(<[^>]+>|&[a-z#0-9]+;)', inner)
    texts = [k for k, x in enumerate(parts) if x and not x.startswith(('<', '&')) and re.search(r'[A-Za-z]', x)]
    skip = 0
    for k, x in enumerate(parts):
        if x.startswith('<span class="field__opt"'):
            skip = 1
        elif skip and x.startswith('</span'):
            skip = 0
        elif k in texts and not skip:
            parts[k] = title_case(x, at_start=(k == texts[0]), at_end=(k == texts[-1]))
    return ''.join(parts)


TC_TAGS = r'h[1-6]|button|label|option|legend|summary'
TC_CLASSES = ('reveal__label', 'tmap__town', 'svc-row__link', 'cta-band__call')


def heading_case(html):
    def fix(m):
        return m.group(1) + _case_inner(m.group(3)) + m.group(4)
    html = re.sub(r'(<(%s)(?:\s[^>]*)?>)(.*?)(</\2>)' % TC_TAGS, fix, html, flags=re.S)

    # Links: menu, buttons and CTA links. Email links and anything with an @ are left alone.
    def fix_a(m):
        attrs, inner = m.group(1), m.group(2)
        if 'footer__email' in attrs or 'mailto:' in attrs or '@' in inner:
            return m.group(0)
        return '<a' + attrs + '>' + _case_inner(inner) + '</a>'
    html = re.sub(r'<a(\s[^>]*)?>(.*?)</a>', lambda m: fix_a(m) if m.group(1) is not None else m.group(0), html, flags=re.S)

    # Short label-like spans.
    def fix_span(m):
        return m.group(1) + _case_inner(m.group(2)) + '</span>'
    html = re.sub(r'(<span class="(?:%s)[^"]*"[^>]*>)(.*?)</span>' % '|'.join(TC_CLASSES), fix_span, html, flags=re.S)
    html = re.sub(r'(<small>)(.*?)(</small>)', lambda m: m.group(1) + _case_inner(m.group(2)) + m.group(3), html)

    # Buttons that pre-select a service must match the option text exactly.
    html = re.sub(r'data-service="([^"]*)"', lambda m: 'data-service="%s"' % title_case(m.group(1)), html)
    return html


INDEX = heading_case(open('index.html', encoding='utf-8').read())

# Set to True once before-and-after photo pairs are added to BEFORE_AFTER below:
# the Projects menu item then opens a dropdown with "Projects" and "Before & after".
SHOW_BEFORE_AFTER = False

# Each pair: (before photo, after photo in site/assets, title, one line about the work, what the photos show)
BEFORE_AFTER = [
    # ('ba-1-before.jpg', 'ba-1-after.jpg', 'Front bed refresh', 'Edged and mulched', 'Front bed along a brick walk'),
]

NAV = [('about.html', 'About', None),
       ('projects.html', 'Projects', [('projects.html', 'Projects'), ('before-after.html', 'Before & after')]),
       ('services.html', 'Services', None),
       ('approach.html', 'Our approach', None),
       ('contact.html', 'Contact', None)]


def between(text, start, end, include_end=True):
    a = text.index(start)
    b = text.index(end, a) + (len(end) if include_end else 0)
    return text[a:b]


NL = '\n'
CHEVRON = '<svg viewBox="0 0 12 12" aria-hidden="true"><path d="M2.5 4.5L6 8l3.5-3.5"/></svg>'


def nav_link(href, label, current, extra=''):
    if href == current:
        return f'<a href="{href}" class="is-active" aria-current="page"{extra}>{label}</a>'
    return f'<a href="{href}"{extra}>{label}</a>'


def nav_html(current):
    links = []
    for href, label, children in NAV:
        if children and not SHOW_BEFORE_AFTER:
            children = [c for c in children if c[0] != 'before-after.html']
        if children and len(children) > 1:
            in_group = current in [c[0] for c in children]
            if in_group:
                aria = ' aria-current="page"' if current == href else ''
                top = f'<a href="{href}" class="is-active"{aria}>{label}</a>'
            else:
                top = f'<a href="{href}">{label}</a>'
            sub = NL.join('            ' + nav_link(h, l, current) for h, l in children)
            links.append(f'''        <div class="nav-group">
          {top}
          <button class="nav-group__toggle" type="button" aria-expanded="false" aria-label="More {label.lower()} pages">{CHEVRON}</button>
          <div class="nav-group__menu">
{sub}
          </div>
        </div>''')
        else:
            links.append('        ' + nav_link(href, label, current))
    links.append('        <a class="blg-btn blg-btn--primary blg-nav__mobile-cta" href="#estimate" data-open-estimate>Get an estimate</a>')
    return NL.join(links)


def shared_header(current):
    block = between(INDEX, '  <a class="skip', '  </header>')
    block = re.sub(r'(<nav class="blg-nav" id="site-nav" aria-label="Main">\n).*?(\n      </nav>)',
                   lambda m: m.group(1) + nav_html(current) + m.group(2), block, flags=re.S)
    block = block.replace('href="#top" aria-label="Breen’s Landscaping & Gardening, home"', 'href="index.html" aria-label="Breen’s Landscaping & Gardening, home"')
    block = block.replace('href="#top" aria-label="Breen\'s Landscaping & Gardening, home"', 'href="index.html" aria-label="Breen\'s Landscaping & Gardening, home"')
    return block


HEAD = INDEX[:INDEX.index('<body')]
ESTIMATE = between(INDEX, '    <!-- Estimate form, in a pop-up', '    </dialog>')
LIGHTBOX = between(INDEX, '    <dialog class="fw-lightbox"', '    </dialog>')
FOOTER = between(INDEX, '  <footer class="footer">', '  </footer>')
SCRIPT = re.search(r'  <script src="js/main\.js\?v=\d+"></script>', INDEX).group(0)

CTA = '''    <section class="cta-band blg-on-dark">
      <div class="wrap cta-band__inner">
        <div>
          <h2 class="cta-band__title">Get an estimate for your yard</h2>
          <p class="cta-band__text">Tell us what you need, or call the crew directly.</p>
        </div>
        <div class="cta-band__actions">
          <a class="blg-btn blg-btn--primary" href="#estimate" data-open-estimate>Get an estimate</a>
          <a class="cta-band__call" href="tel:+12154357010">Call (215) 435-7010</a>
        </div>
      </div>
    </section>
'''


TOWNS_LINE = 'Bensalem, Bristol, Langhorne, Morrisville, Newtown Grant and Philadelphia'


def page_hero(title, lede=None, img=None, alt=''):
    # The line under a title must say something the title can't; leave it out otherwise.
    lede_html = f'\n        <p class="page-hero__lede">{lede}</p>' if lede else ''
    out = f'''    <section class="page-hero">
      <div class="wrap">
        <h1 class="page-hero__title">{title}</h1>{lede_html}
      </div>
    </section>
'''
    if img:
        out += f'''    <div class="page-band"><img src="assets/{img}" alt="{alt}"></div>
'''
    return out


def build(filename, title, description, main, extra_dialogs='', cta=True):
    head = re.sub(r'<title>.*?</title>', f'<title>{title} | Breen’s Landscaping &amp; Gardening</title>', HEAD, flags=re.S)
    head = re.sub(r'<meta name="description" content=".*?">', f'<meta name="description" content="{description}">', head, flags=re.S)
    head = re.sub(r'<meta property="og:title" content=".*?">', f'<meta property="og:title" content="{title} | Breen&#39;s Landscaping &amp; Gardening">', head)
    head = re.sub(r'<meta property="og:description" content=".*?">', f'<meta property="og:description" content="{description}">', head)
    head = head.replace('content="https://wyttmrgn.github.io/breens-site/">', f'content="https://wyttmrgn.github.io/breens-site/{filename}">')
    html = (head + '<body class="blg-root">\n' + shared_header(filename) + '\n\n  <main id="main">\n'
            + main + (CTA if cta else '') + '\n' + extra_dialogs + ESTIMATE + '\n  </main>\n\n' + FOOTER + '\n\n' + SCRIPT + '\n</body>\n</html>\n')
    html = heading_case(html)
    open(filename, 'w', encoding='utf-8').write(html)
    print('built', filename)


# ---------------- Services ----------------
# (photo, alt, name, what gets done, the estimate form's matching service option)
SERVICES = [
    ('lawn-stripes.jpg', 'Freshly striped lawn with a zero-turn mower', 'Lawn mowing',
     'Weekly or every-other-week cuts with clean stripes, trimmed edges, and walks and drives blown off.', 'Lawn mowing'),
    ('red-mulch-2.jpg', 'Curved red mulch bed with a river stone border', 'Mulch',
     'Fresh red or black mulch, spread over weeded beds so they look finished and hold moisture.', 'Mulch'),
    ('mulch-shrubs.jpg', 'Trimmed shrubs in a fresh bed along a stone retaining wall', 'Bed edging and shrubs',
     'Hand-cut bed lines and shrubs shaped back into form, so the edges between lawn and bed stay sharp.', 'Bed edging and shrubs'),
    ('front-mulch.jpg', 'Curved front bed with shrubs, stones and black mulch', 'Planting',
     'New shrubs and plants for beds that need filling in, set into fresh mulch.', 'Planting'),
    ('lighting.jpg', 'Home at dusk with roofline and path lighting', 'Lighting',
     'Permanent roofline lights, plus path and accent lights along walks and beds.', 'Lighting'),
    # Stand-in photo: swap for a real cleanup photo when there is one
    ('mulch-deck.jpg', 'Tidy back lawn and beds along a deck', 'Seasonal cleanups',
     'Spring and fall cleanups: leaves, debris and cutbacks, so beds and lawn start the season clean.', 'Seasonal cleanup'),
]
rows = '\n'.join(f'''          <article class="svc-row">
            <div class="svc-row__media"><img src="assets/{img}" alt="{alt}" loading="lazy"></div>
            <div>
              <h2 class="svc-row__title">{name}</h2>
              <p class="svc-row__text">{text}</p>
              <a class="svc-row__link" href="#estimate" data-open-estimate data-service="{opt}">Get an estimate for {name.lower()}</a>
            </div>
          </article>''' for img, alt, name, text, opt in SERVICES)
build('services.html', 'Services',
      'Lawn mowing, mulch, bed edging, planting, lighting and seasonal cleanups from Breen’s Landscaping & Gardening in Bensalem, PA.',
      page_hero('Services', f'For homes in {TOWNS_LINE}.')
      + f'''    <section class="page-section">
      <div class="wrap">
        <div class="svc-rows">
{rows}
        </div>
      </div>
    </section>
''')

# ---------------- Projects ----------------
PROJECTS = [
    ('lawn-stripes.jpg', 'Striped back lawn', 'Weekly mowing', 'Freshly striped lawn with a zero-turn mower'),
    ('red-mulch-2.jpg', 'Curved red mulch bed', 'Mulch with a river stone border', 'Curved red mulch bed with river stone border'),
    ('lighting.jpg', 'Roofline and path lights', 'Lighting install, shown at dusk', 'Home at dusk with roofline and path lighting'),
    ('mulch-brick.jpg', 'Brick planter bed', 'Fresh black mulch', 'Fresh black mulch in a raised brick planter'),
    ('mulch-deck.jpg', 'Beds along the deck', 'New shrubs and black mulch', 'New shrubs and black mulch along a deck'),
    ('front-mulch.jpg', 'Curved front bed', 'Edging and black mulch', 'Curved front bed with shrubs, stones and black mulch'),
    ('red-mulch.jpg', 'Mailbox bed', 'Red mulch and new plants', 'Fresh red mulch bed with plants around a mailbox'),
    ('mulch-shrubs.jpg', 'Shrubs along a stone wall', 'Shrub shaping and fresh mulch', 'Trimmed shrubs in a fresh bed along a stone retaining wall'),
    ('mulch-house.jpg', 'Front walk bed', 'Black mulch along the walkway', 'Fresh black mulch bed along a front walk'),
]
cards = '\n'.join(f'''          <article class="proj-card">
            <button class="fw-media" type="button" data-full="assets/{img}" aria-label="View photo: {t}"><img src="assets/{img}" alt="{alt}" loading="lazy"></button>
            <h2 class="proj-title">{t}</h2>
            <p class="proj-meta">{m}</p>
          </article>''' for img, t, m, alt in PROJECTS)
build('projects.html', 'Projects',
      'Recent lawn, mulch, planting and lighting jobs by Breen’s Landscaping & Gardening in Bucks County and Philadelphia.',
      page_hero('Projects', 'Recent yards from around Bucks County and Philadelphia. Every photo is the crew’s own work.')
      + f'''    <section class="page-section">
      <div class="wrap">
        <div class="proj-grid">
{cards}
        </div>
      </div>
    </section>
''', extra_dialogs=LIGHTBOX + '\n\n')

# ---------------- Our approach ----------------
STEPS = [
    ('Reach out', 'Call, text or send the estimate form with what your yard needs. Photos help if you have them.'),
    ('Estimate', 'We look at the property and give you a price for the work.'),
    ('The work', 'The crew comes out and does the job you agreed on: mowing, mulch, edging, planting or lighting.'),
    ('Upkeep', 'If you want it kept that way, book weekly or seasonal visits.'),
]
steps = '\n'.join(f'''          <li class="approach-step">
            <span class="approach-step__num">{i}</span>
            <div>
              <h2 class="approach-step__title">{t}</h2>
              <p class="approach-step__text">{p}</p>
            </div>
          </li>''' for i, (t, p) in enumerate(STEPS, 1))
build('approach.html', 'Our approach',
      'How a job with Breen’s Landscaping & Gardening goes: reach out, get an estimate, the work, and upkeep.',
      page_hero('Our approach', None, 'crew-trim.jpg', 'A Breen’s crew member string-trimming the grass along a fence line')
      + f'''    <section class="page-section">
      <div class="wrap approach-layout">
        <ol class="approach-list">
{steps}
        </ol>
        <div class="approach-photo"><img src="assets/crew-mulch.jpg" alt="A Breen’s crew member raking fresh mulch around a round shrub" loading="lazy"></div>
      </div>
    </section>
''')

# ---------------- About ----------------
build('about.html', 'About',
      'Breen’s Landscaping & Gardening is a lawn and landscaping crew based in Bensalem, PA, working across Bucks County and Philadelphia.',
      page_hero('About Breen’s', 'A lawn and landscaping crew based in Bensalem, PA.')
      + f'''    <section class="page-section page-section--paper">
      <div class="wrap about-page">
        <div class="about-page__photo"><img src="assets/owner.jpg" alt="The owner of Breen’s Landscaping &amp; Gardening in a lime BLG work shirt, arms crossed, smiling" loading="lazy"></div>
        <div class="prose">
          <p>Breen’s Landscaping &amp; Gardening mows, mulches, edges beds, plants and puts in lighting for homes across Bucks County and Philadelphia.</p>
          <p>You’ll know the crew by the lime BLG shirts. Call or text <a href="tel:+12154357010">(215) 435-7010</a>, or send the estimate form, and we’ll talk through what your yard needs.</p>
          <h2 class="about-page__title about-page__title--next">Where we work</h2>
          <p>{TOWNS_LINE}.</p>
        </div>
      </div>
    </section>
''')

# ---------------- Contact ----------------
talk = between(INDEX, '    <!-- Contact: one large card', '    </section>')
talk = talk.replace(' id="contact"', '').replace('        <h2 class="talk__title">Let’s talk about your yard</h2>\n', '')
talk = talk.replace('<section class="section section--paper talk">', '<section class="page-section page-section--paper talk">')
build('contact.html', 'Contact',
      'Call, text or email Breen’s Landscaping & Gardening in Bensalem, PA, or request an estimate: (215) 435-7010.',
      page_hero('Contact', f'Working in {TOWNS_LINE}.')
      + talk + '\n', cta=False)

# ---------------- Before & after ----------------
if BEFORE_AFTER:
    pairs = NL.join(f'''          <figure class="ba">
            <div class="ba__frame">
              <img class="ba__img" src="assets/{b}" alt="Before: {what}" loading="lazy">
              <img class="ba__img ba__after" src="assets/{a}" alt="After: {what}" loading="lazy">
              <span class="ba__label ba__label--before">Before</span>
              <span class="ba__label ba__label--after">After</span>
              <input class="ba__range" type="range" min="0" max="100" value="50" aria-label="Compare before and after: {t}">
              <span class="ba__handle" aria-hidden="true"></span>
            </div>
            <figcaption><h2 class="proj-title">{t}</h2><p class="proj-meta">{m}</p></figcaption>
          </figure>''' for b, a, t, m, what in BEFORE_AFTER)
    body = f'''        <div class="ba-grid">
{pairs}
        </div>'''
else:
    body = '''        <div class="empty-state">
          <h2 class="empty-state__title">Before-and-after photos are on the way</h2>
          <p class="empty-state__text">Until then, the projects page shows the crew’s finished work.</p>
          <a class="blg-btn blg-btn--dark" href="projects.html">See all projects</a>
        </div>'''
build('before-after.html', 'Before & after',
      'Before-and-after photos of yards worked on by Breen’s Landscaping & Gardening in Bucks County and Philadelphia.',
      page_hero('Before &amp; after', 'The same yards, before and after the crew’s visit. Drag across each photo to compare.')
      + f'''    <section class="page-section">
      <div class="wrap">
{body}
      </div>
    </section>
''')

# keep the homepage menu identical to the inner pages
home = open('index.html', encoding='utf-8').read()
home_cased = heading_case(home)
home2 = re.sub(r'(<nav class="blg-nav" id="site-nav" aria-label="Main">\n).*?(\n      </nav>)',
               lambda m: m.group(1) + nav_html('index.html') + m.group(2), home_cased, flags=re.S)
home2 = heading_case(home2)
if home2 != home:
    open('index.html', 'w', encoding='utf-8').write(home2)
    print('updated index.html menu and headings')
