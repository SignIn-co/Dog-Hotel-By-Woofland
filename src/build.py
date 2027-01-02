import re
import hashlib, html, json, os, subprocess
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Two builds from one source. Normal: the Cloudflare preview, written into this folder and hidden from Google.
# WOOFLAND_TARGET=wix (run by src/build_wix.py): the pages for the Wix website, with canonical addresses, Wix booking and forms.
WIX = os.environ.get("WOOFLAND_TARGET") == "wix"
OUT = os.environ.get("WOOFLAND_OUT") or ROOT
PRODUCTION = WIX
LIVE = "https://www.woofland.co.nz"
SITE = LIVE if PRODUCTION else "https://site.woofland.app"
# Every booking button goes straight to the assessment calendar.
BOOK_PATH = "/booking-calendar/dog-assessment-trial-session"
BOOK = BOOK_PATH if WIX else LIVE + BOOK_PATH
REGISTER = "/new-dog-registration"
LOGIN = "/client-login"
GMAPS = "https://www.google.com/maps/search/?api=1&query=Woofland+Dog+Daycare+%26+Hotel&query_place_id=ChIJA3HbypQ_DW0RkW0YpzXgdvQ"
STAR = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 1.8l3.1 6.6 7.2.9-5.3 5 1.4 7.1L12 17.9l-6.4 3.5 1.4-7.1-5.3-5 7.2-.9z"/></svg>'
S5 = STAR * 5
M = lambda k: "/media/" + k

# NZD per session or night. Derive pack totals from the session rates.
CASUAL_DAY = 55
PACK_5, PACK_10, PACK_20 = 52, 47, 45
VAN_5, VAN_10, VAN_20 = 63, 58, 53
FARM_PRICE = 30
LOUNGE, LOUNGE_REGULAR = 90, 80
POD, POD_REGULAR = 70, 63
SUITE, SUITE_REGULAR = 180, 160
SUITE_THIRD, SUITE_THIRD_REGULAR = 90, 80
DAYCARE_ONE_WAY = 25
HOTEL_ONE_WAY, HOTEL_RETURN = 50, 80
DAYCARE_LATE, HOTEL_LATE, TRANSPORT_SURCHARGE = 20, 20, 20

# Last known Google figures. The page replaces them with the stored reading in /google-rating.json.
GOOGLE_RATING, GOOGLE_COUNT = "5.0", 131

PHONE = '<a href="tel:0800147369">0800 147 369</a>'
EMAIL = '<a href="mailto:info@woofland.co.nz">info@woofland.co.nz</a>'
DIRECTIONS = "https://www.google.com/maps/dir/?api=1&amp;destination=137+Wairau+Road%2C+Wairau+Valley%2C+Auckland+0627"
TRIAL = "The free assessment takes 15 to 30 minutes. If your dog is comfortable and ready to join the group, they’ll stay for a free trial of around two hours that day."
HOURS = "Monday to Friday, 7 am to 7 pm"
WEEKEND = "Weekends 8 am to 5 pm and public holidays, by appointment only"
CHECKIN = "Check-in is by 12 noon. To keep our dogs’ routines settled, we ask all boarders to arrive by then. If you may be delayed, please call us as early as possible and we’ll let you know what we can do."
BEFORE = "Dogs need to be at least 12 weeks old, with vaccinations up to date, including kennel cough. Puppies need to be at least two weeks past their final booster, or cleared by their vet. Please avoid a full meal in the 30 minutes before you arrive. An assessment doesn’t guarantee a place, and it isn’t a facility tour: tours run on weekends by arrangement."
TRANSPORT_FEE = f"A ${TRANSPORT_SURCHARGE} surcharge applies to weekend and public holiday transport."
POD_NIGHT = "There is always someone in the building overnight, and a team member may also sleep in the room."
# What "regular" means. Shown beside every mention, because callers ask whether one visit counts.
REGULAR_SHORT = "daycare at least once a fortnight, for 3 months in a row"
REGULAR_FULL = "A regular daycare dog has come to Woofland daycare at least once every fortnight, for at least three months in a row. One visit, or a visit now and then, doesn’t count."
# 10 am is the end of free pick-up, not a deadline: owners can still collect later that day for a fee.
PICKUP = f"Hotel pick-up is free until 10 am. Pick-up after 10 am and up to 5 pm costs ${HOTEL_LATE}. After 5 pm, an extra night’s charge applies."

NAV = [("/dog-daycare", "Dog Daycare"), ("/dog-boarding", "Dog Hotel"), ("/booking-pricing", "Pricing"), ("/dog-farm-adventure-auckland", "Farm Adventure"), ("/about-woofland", "Our Story")]
OSTEO_MAIL = "mailto:info@woofland.co.nz?subject=Osteopathy%20appointment"

def btn(label, href=BOOK, cls=""):
    return f'<a class="btn mag {cls}" href="{href}">{label} <i></i></a>'

def schema(path, title, desc, faqs):
    graph = [{"@type": ["LocalBusiness", "PetService"], "@id": LIVE + "/#business", "name": "Woofland Dog Daycare & Hotel", "url": LIVE + "/",
        "description": "Vet-founded, cage-free dog daycare and home-like dog hotel on Auckland's North Shore. Weekends and public holidays are by appointment.",
        "telephone": "+64 800 147 369", "email": "info@woofland.co.nz", "priceRange": f"${PACK_20}-${SUITE}", "image": SITE + "/img/share.jpg", "logo": SITE + "/img/logo2.webp",
        "address": {"@type": "PostalAddress", "streetAddress": "137 Wairau Road", "addressLocality": "Wairau Valley", "addressRegion": "Auckland", "postalCode": "0627", "addressCountry": "NZ"},
        "geo": {"@type": "GeoCoordinates", "latitude": -36.7747, "longitude": 174.7381},
        "openingHoursSpecification": [{"@type": "OpeningHoursSpecification", "dayOfWeek": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"], "opens": "07:00", "closes": "19:00"},
            {"@type": "OpeningHoursSpecification", "dayOfWeek": ["Saturday", "Sunday"], "opens": "08:00", "closes": "17:00"}],
        "areaServed": ["North Shore", "Dairy Flat", "Riverhead", "Kumeu", "Coatesville", "Hobsonville", "Westgate"],
        "sameAs": ["https://www.facebook.com/profile.php?id=61555391795050", "https://www.instagram.com/wooflandnz/", "https://www.tiktok.com/@wooflandnz"]},
        {"@type": "WebPage", "@id": LIVE + path + "#webpage", "url": LIVE + path, "name": title, "description": desc, "about": {"@id": LIVE + "/#business"}, "inLanguage": "en-NZ"}]
    if path in SERVICES:
        graph.append({"@type": "Service", "name": SERVICES[path], "provider": {"@id": LIVE + "/#business"}, "areaServed": "Auckland", "url": LIVE + path})
    if faqs:
        clean = lambda t: html.unescape(re.sub(r"<[^>]+>", "", t))
        graph.append({"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": clean(q), "acceptedAnswer": {"@type": "Answer", "text": clean(a)}} for _, q, a in faqs]})
    return '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False).replace("</", "<\\/") + "</script>"

SERVICES = {"/dog-daycare": "Dog Daycare", "/dog-boarding": "Dog Hotel and Boarding", "/dog-farm-adventure-auckland": "Farm Adventure Dog Daycare", "/dog-osteopathy-mobility-support": "Animal Osteopathy and Mobility Support"}

# The styles address changes with their content, so visitors never keep an old copy.
# Wix's servers keep a copy of each file by its address, so every file gets a new address (?v=) when its content changes.
def asset(name):
    return f"/assets/{name}?v=" + hashlib.sha256(open(os.path.join(ROOT, "assets", name), "rb").read()).hexdigest()[:12]
# The two forms are written in src/forms/ and packed here, each into ONE file with everything it needs to talk to Wix inside.
# (On 29 December 2026 a release went out without the shared wix.js, and nobody could book a trial for a day.)
for name, kind in (("booking.js", "esm"), ("contact.js", "esm"), ("voucher.js", "esm"), ("registration.js", "iife")):
    subprocess.run([os.path.join(ROOT, "wix", "node_modules", ".bin", "esbuild"), os.path.join(ROOT, "src", "forms", name), "--bundle", "--format=" + kind, "--charset=utf8",
                    "--target=es2020", "--log-level=error", "--outfile=" + os.path.join(ROOT, "assets", name)], check=True)
STYLES, SITE_JS = asset("site.css"), asset("site.js")

def head(title, desc, path, faqs=()):
    title, desc = html.escape(title, quote=True), html.escape(desc, quote=True)
    robots = f'<link rel="canonical" href="{LIVE}{path}">' if PRODUCTION and path not in ("/404", "/thanks-gads", "/thanks-for-submitting-assesment", "/daycare-voucher") else '<meta name="robots" content="noindex,nofollow">'
    return f'''<!doctype html>
<html lang="en-NZ">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{title}</title>
<meta name="description" content="{desc}">
{robots}
<meta name="color-scheme" content="dark">
<meta name="theme-color" content="#0a0a0a">
<script>try{{var t=localStorage.getItem("wf-theme");if(t==="light"){{document.documentElement.dataset.theme="light";document.querySelector('meta[name="color-scheme"]').content="light";document.querySelector('meta[name="theme-color"]').content="#fdf5e8"}}}}catch(e){{}}</script>
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:type" content="website">
<meta property="og:url" content="{SITE}{path}">
<meta property="og:image" content="{SITE}/img/share.jpg">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{title}">
<meta name="twitter:description" content="{desc}">
<meta name="twitter:image" content="{SITE}/img/share.jpg">
<link rel="icon" type="image/webp" href="/img/logo2.webp">
<link rel="preload" as="font" type="font/woff2" href="/assets/fonts/bebas-neue.woff2" crossorigin>
<link rel="preload" as="font" type="font/woff2" href="/assets/fonts/dm-sans.woff2" crossorigin>
<link rel="stylesheet" href="{STYLES}">
{schema(path, html.unescape(title), html.unescape(desc), faqs)}
</head>
<body>
'''

def main_action(path):
    return ("Ask about an appointment", OSTEO_MAIL) if path == "/dog-osteopathy-mobility-support" else ("Book Free Trial", BOOK)

def chrome(path):
    links = "".join(f'<a href="{h}"{" class=\"cur-page\"" if h == path else ""}>{t}</a>' for h, t in NAV)
    return f'''<header class="nav" id="nav">
  <a class="brand" href="/" aria-label="Woofland home"><img src="/img/logo3-dark.webp" alt="" width="48" height="38"><span>Woofland</span></a>
  <nav class="navpill" aria-label="Main"><span class="blob"></span>{links}<a href="/contact-woofland">Contact</a></nav>
  <div class="right"><button class="tgl" id="tgl" aria-label="Switch between dark and light" title="Dark / light"><i></i></button><a class="login" href="{LOGIN}">Client Login</a>{btn("Book Free Trial")}
    <button class="burger" id="burger" aria-label="Menu" aria-expanded="false"><i></i><i></i></button></div>
</header>
<div class="menu" id="menu" role="dialog" aria-modal="true" aria-label="Site menu">
  <nav aria-label="Menu">
    <a href="/"><small>01</small>Home</a>
    <a href="/dog-daycare"><small>02</small>Dog Daycare</a>
    <a href="/dog-boarding"><small>03</small>Dog Hotel</a>
    <a href="/booking-pricing"><small>04</small>Pricing</a>
    <a href="/dog-farm-adventure-auckland"><small>05</small>Farm Adventure</a>
    <a href="/dog-osteopathy-mobility-support"><small>06</small>Osteopathy &amp; Mobility</a>
    <a href="/about-woofland"><small>07</small>Our Story</a>
    <a href="/contact-woofland"><small>08</small>Contact</a>
  </nav>
  <div class="mfoot"><div class="row">{btn("Book Free Trial")}<a class="btn line" href="{LOGIN}">Client Login <i></i></a></div>
  <p>{PHONE} &middot; {EMAIL}<br><a href="{DIRECTIONS}">137 Wairau Road, Wairau Valley, Auckland</a></p></div>
</div>
<div class="runner" id="runner" aria-hidden="true"><div class="trk"><i id="rfill"></i></div>
  <div class="dg" id="rdog"><div class="rspr" id="rspr"></div><img data-p="sleep" id="rslp" src="/img/d6.webp" alt="" style="opacity:0"></div></div>
<div class="bookbar" id="bookbar">{btn(*main_action(path))}<a class="btn line" href="tel:0800147369" aria-label="Call Woofland on 0800 147 369">Call <i></i></a></div>
'''

def cta(h='Start with a <span class="it">free assessment.</span>', p=TRIAL, action=("Book Free Trial", BOOK)):
    return f'''<section class="cta" aria-label="Book">
  <div class="word display" id="ctaWord" aria-hidden="true">Woofland Woofland</div>
  <div class="wrap"><div class="grid">
    <div><h2 class="display">{h}</h2><p>{p}</p>
      <div class="row">{btn(*action, "dark")}<a class="btn line mag" href="{LOGIN}">Client Login <i></i></a></div></div>
    <div class="jump"><img src="/img/d7.webp" alt="" loading="lazy"></div>
  </div></div>
</section>'''

FOOT = f'''<footer class="foot">
  <div class="wrap">
    <section class="contact" id="contact" aria-labelledby="contact-title" tabindex="-1">
      <div>
        <h2 id="contact-title">Contact Woofland</h2>
        <p>{PHONE}<br>{EMAIL}</p>
      </div>
      <div>
        <h3>Visit us</h3>
        <p>137 Wairau Road, Wairau Valley<br>Auckland 0627</p>
        <a href="{DIRECTIONS}">Get directions</a>
      </div>
      <div>
        <h3>Opening hours</h3>
        <p>{HOURS}<br>{WEEKEND}<br>Hotel check-in by 12 noon</p><p>{PICKUP}</p>
      </div>
    </section>
    <div class="top">
      <div class="brandf"><img src="/img/logo3-dark.webp" alt="Woofland"><p>Where dogs are dogs.</p>
        <ul><li>Dog Daycare &amp; Hotel</li><li>North Shore, Auckland</li></ul></div>
      <div><h3 class="fh">Services</h3><ul><li><a href="/dog-daycare">Dog Daycare</a></li><li><a href="/dog-boarding">Dog Hotel</a></li><li><a href="/dog-farm-adventure-auckland">Farm Adventure</a></li><li><a href="/dog-osteopathy-mobility-support">Osteopathy &amp; Mobility</a></li><li><a href="/dog-daycare#transport">Woof Van transport</a></li></ul></div>
      <div><h3 class="fh">Woofland</h3><ul><li><a href="/about-woofland">Our story</a></li><li><a href="/booking-pricing">Pricing</a></li><li><a href="/booking-pricing#quote">Hotel quote</a></li><li><a href="/blog">Blog</a></li><li><a href="/careers">Careers</a></li><li><a href="{LOGIN}">Client login</a></li><li><a href="{GMAPS}">Google reviews</a></li><li><a href="https://www.instagram.com/wooflandnz/">Instagram</a></li><li><a href="https://www.facebook.com/profile.php?id=61555391795050">Facebook</a></li><li><a href="https://www.tiktok.com/@wooflandnz">TikTok</a></li><li><a href="https://www.youtube.com/@Woofland-dogdaycare">YouTube</a></li><li><a href="https://nz.linkedin.com/company/woofland">LinkedIn</a></li></ul></div>
      <div><h3 class="fh">Local guides</h3><ul><li><a href="/dog-daycare-north-shore">Dog daycare North Shore</a></li><li><a href="/dog-daycare-takapuna">Dog daycare Takapuna</a></li><li><a href="/dog-daycare-albany">Dog daycare Albany</a></li><li><a href="/dog-daycare-wairau-valley">Dog daycare Wairau Valley</a></li><li><a href="/dog-daycare-auckland-city">Dog daycare Auckland city</a></li><li><a href="/dog-hotel-auckland">Dog hotel Auckland</a></li><li><a href="/dog-boarding-auckland">Dog boarding Auckland</a></li><li><a href="/dog-transport-auckland">Dog transport Auckland</a></li></ul></div>
    </div>
    <div class="areas"><b>Woof Van pick-up areas</b><span>North Shore</span><span>Dairy Flat</span><span>Riverhead</span><span>Kumeu</span><span>Coatesville</span><span>Hobsonville</span><span>Westgate</span><span>Massey</span><span>Ponsonby</span><span>Grey Lynn</span></div>
    <p class="areasnote">Silverdale, Auckland CBD or any surrounding suburb? <a href="#contact">Contact us</a>, we might be able to help.</p>
  </div>
  <div class="gw"><img class="fdog" src="/img/d3.webp" alt="" loading="lazy"><div class="giant" aria-hidden="true">Woofland</div></div>
  <div class="legal"><div class="wrap" style="display:flex;flex-wrap:wrap;justify-content:space-between;gap:.6rem 2rem;width:100%">
    <span>&copy; 2027 Woofland Dog Daycare &amp; Hotel. PackPro member 2026.</span>
    <strong>We keep tails wagging. <a class="signin-credit" href="https://signin.co.nz/">Signin <span aria-hidden="true">↗</span></a> keeps our website running.</strong>
    <span><a href="/terms-conditions">Terms &amp; Conditions</a> &nbsp;&middot;&nbsp; <a href="/privacy-policy">Privacy Policy</a></span></div></div>
</footer>
<script src="{SITE_JS}"></script>
</body></html>'''

def faq(items, cats=None):
    chips = ""
    if cats:
        chips = '<div class="chips">' + "".join(f'<button data-cat="{c[0]}"{" class=\"on\"" if i == 0 else ""}>{c[1]}</button>' for i, c in enumerate(cats)) + "</div>"
    qs = "".join(f'<div class="qa{" open" if i == 0 else ""}" data-cat="{c}"><button aria-expanded="{"true" if i == 0 else "false"}"><small>{i+1:02d}</small><span>{q}</span><i></i></button><div class="a"><div><p>{a}</p></div></div></div>' for i, (c, q, a) in enumerate(items))
    return f'''<section class="sec faq" aria-label="Questions"><div class="wrap grid">
  <div class="left"><div class="eyebrow">Good to know</div><h2 class="display h2" style="margin-top:1rem">Questions, <span class="it">answered.</span></h2>{chips}</div>
  <div>{qs}</div></div></section>'''

def phero(crumb, eyebrow, h1, lead, img, alt, word, extra="", action=("Book Free Trial", BOOK), whole=False):   # whole: a square frame that shows all of the photo
    return f'''<section class="phero" data-in>
  <div class="bgw display" aria-hidden="true">{word} {word}</div>
  <div class="wrap"><div class="grid">
    <div><div class="crumb"><a href="/">Woofland</a> / {crumb}</div>
      <h1 class="display"><span class="eyebrow">{eyebrow}</span> {h1}</h1><p class="lead" data-fade data-d="1">{lead}</p>
      <div class="row" data-fade data-d="2">{btn(*action)}{extra}</div></div>
    {f'<figure class="frame clip whole" style="margin:0"><img src="{img}" alt="{html.escape(alt)}"></figure>' if whole else f'<figure class="frame clip" data-parbox style="margin:0">{img_tag(img, alt, eager=True)}</figure>'}
  </div></div></section>'''

def img_tag(key, alt, eager=False):
    src = key if key.startswith("/") else M(key)
    return f'<img data-par="14" src="{src}" alt="{html.escape(alt)}"{"" if eager else " loading=\"lazy\""}>'

_DIM = {}
def _dims(src):
    if src in _DIM: return _DIM[src]
    d = {"farm": (856, 1285), "founders": (1800, 1200), "ryan": (853, 973)}.get(src[7:]) if src.startswith("/media/") else None
    if d:
        _DIM[src] = d
        return d
    try:
        from PIL import Image
        if src.startswith("/img/"):
            d = Image.open(os.path.join(ROOT, src[1:])).size
        elif src.startswith("/media/") and src[7:] not in ("couch", "walk"):
            d = Image.open(os.path.join(ROOT, "media", src[7:])).size
    except Exception:
        d = None
    _DIM[src] = d
    return d

def enhance(doc):
    """Image loading per Chrome guidance: intrinsic sizes, phone-size variants, lazy below the first section, high priority for the first photo."""
    first_end = doc.find("</section>")
    out, pos, hero_done = [], 0, False
    for m in re.finditer(r"<img\b[^>]*>", doc):
        tag = m.group(0)
        src = re.search(r'src="([^"]+)"', tag)
        src = src.group(1) if src else ""
        new = tag
        d = _dims(src)
        if d and d[0] >= 800 and not src.split("/")[-1].startswith(("d", "logo")) and " width=" not in tag:
            new = new.replace("<img", f'<img width="{d[0]}" height="{d[1]}"', 1)
        if src.startswith("/img/") and os.path.exists(os.path.join(ROOT, src[1:-5] + "-m.webp")) and "srcset" not in tag:
            new = new.replace("<img", f'<img srcset="{src[:-5]}-m.webp 1080w, {src} {d[0]}w" sizes="(max-width:900px) 100vw, 60vw"', 1)
        before = m.start() < first_end
        is_photo = d and d[0] >= 800 and src.startswith(("/img/", "/media/")) and "d" not in src.rsplit("/", 1)[-1][:1]
        if before and is_photo and not hero_done:
            hero_done = True
            new = new.replace(' loading="lazy"', "")
            if "fetchpriority" not in new: new = new.replace("<img", '<img fetchpriority="high"', 1)
        elif not before and "loading=" not in new and "fetchpriority" not in new:
            new = new.replace("<img", '<img loading="lazy"', 1)
        if "decoding=" not in new: new = new.replace("<img", '<img decoding="async"', 1)
        out.append(doc[pos:m.start()]); out.append(new); pos = m.end()
    out.append(doc[pos:])
    return "".join(out)

STORY_VISIT = """<script>
/* Decide before layout so a return visit never flashes the story loader. */
function wooflandReturningVisit() {
  // People who ask their device for less movement get the photo; the story is still one tap away.
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) return true;
  try {
    const key = 'wf-story-first-visit';
    const now = Date.now();
    const firstVisit = Number(localStorage.getItem(key));
    const period = 30 * 24 * 60 * 60 * 1000;
    if (firstVisit > 0 && now >= firstVisit && now - firstVisit < period) return true;
    localStorage.setItem(key, String(now));
  } catch (error) {
    // Visitors who block storage can still watch or skip the story.
  }
  return false;
}
(function () {
  const quick = wooflandReturningVisit(), small = matchMedia('(max-width:900px)').matches;
  if (quick) document.documentElement.classList.add('quick-landing');
  const first = document.createElement('link');
  first.rel = 'preload'; first.as = 'image'; first.fetchPriority = 'high';
  first.href = quick ? (small ? '/img/golden-m.webp' : '/img/golden.webp') : (small ? '/img/humspr-m.webp' : '/img/humspr.webp');
  document.head.append(first);
})();
</script>"""

# If a form's script can't be loaded, say so and give the phone number, instead of leaving people waiting.
CALL = "<a href=&quot;tel:0800147369&quot;>0800 147 369</a>"
FORM_DOWN = {
    "booking": f"document.getElementById('bDays').innerHTML='<p class=&quot;bload&quot;>Online booking isn’t loading right now. Please refresh the page, or call {CALL} and we’ll book your free trial for you.</p>'",
    "voucher": f"document.getElementById('vDays').innerHTML='<p class=&quot;bload&quot;>Online booking isn’t loading right now. Please refresh the page, or call {CALL} and we’ll book your voucher day for you.</p>'",
    "contact": f"document.querySelector('#contactForm .fstatus').innerHTML='This form isn’t loading right now. Please refresh the page, or call {CALL}.'",
}

def page(name, title, desc, body, faqs=()):
    path = "/" if name == "index" else "/" + name
    doc = head(title, desc, path, faqs) + chrome(path) + "<main>" + body + "</main>" + FOOT
    if name == "index":
        doc = doc.replace(f'<link rel="stylesheet" href="{STYLES}">', STORY_VISIT + f'\n<link rel="stylesheet" href="{STYLES}">', 1)
    if 'id="quoteForm"' in doc:
        doc = doc.replace(f'<script src="{SITE_JS}"></script>', f'<script src="{SITE_JS}"></script>\n<script src="{asset("quote.js")}"></script>', 1)
    for form, script in (("bookForm", "booking"), ("contactForm", "contact"), ("voucherForm", "voucher")):
        if f'id="{form}"' in doc:
            doc = doc.replace(f'<script src="{SITE_JS}"></script>', f'<script src="{SITE_JS}"></script>\n<script type="module" src="{asset(script + ".js")}" onerror="{FORM_DOWN[script]}"></script>', 1)
    if 'id="reg-form"' in doc:
        doc = doc.replace("<main>", '<main class="wf-registration">', 1).replace("</head>", f'<link rel="stylesheet" href="{asset("registration.css")}">\n</head>', 1)
        doc = doc.replace(f'<script src="{SITE_JS}"></script>', f'<script src="{SITE_JS}"></script>\n<script src="{asset("registration.js")}" defer></script>', 1)
    os.makedirs(os.path.dirname(os.path.join(OUT, name)), exist_ok=True)
    with open(os.path.join(OUT, name + ".html"), "w") as f:
        f.write(enhance(doc))

# ---------------- HOME ----------------
# The overnight words, shared by the home page and the dog hotel page so they always match.
NIGHT = '''  <div class="wrap c" data-in><div class="eyebrow" data-fade>The Woofland difference</div>
    <div class="jlh" data-fade>Just like home.</div>
    <h2>While you’re away, someone sleeps <em class="it" style="font-style:italic">beside them.</em></h2>
    <div class="cols"><p class="lead" data-fade data-d="1">Most kennels go dark at closing time. At Woofland Dog Hotel a team member stays the night in the home-like lounge, so it feels just like home, with a familiar human always within reach.</p>
      </div></div>
'''
HOME_FAQ = [
 ("general", "Are all dog breeds welcome at Woofland?", "Absolutely. We welcome all breeds, as long as they are friendly, social and up to date with their vaccinations. Each dog is assessed before joining group play."),
 ("general", "What are your opening hours?", "Our standard hours are 7 am to 7 pm, Monday to Friday. Weekends (8 am to 5 pm) and public holidays are by appointment only, so please book before you come."),
 ("general", "How do you handle dogs with different personalities?", "We group dogs by energy level and temperament, so everyone enjoys a safe and positive experience."),
 ("hotel", "Do you provide overnight care?", "Yes. We offer both home-like stays and private pods. In our home-like lounge, a caregiver stays and sleeps with the dogs overnight. For private pods, there is always someone in the building, and a team member may also sleep in the room."),
 ("hotel", "What should I bring for my dog's stay?", "Please bring your dog’s usual food and any medication they need. If your dog is attached to their bed or a favourite toy, you’re welcome to bring it along."),
 ("farm", "Can my dog join the Farm Adventure from Wairau?", "Yes. Your dog will need to attend a few daycare sessions at Wairau first. This gives our team time to get to know them and see whether Farm Adventure is a good fit. Once we give you the go-ahead, you can book their farm visit in advance. We’ll take them from Wairau to the farm in the Woof Van."),
 ("general", "What do I need before the free assessment?", BEFORE),
 ("hotel", "What time is hotel check-in and pick-up?", CHECKIN + " " + PICKUP),
 ("health", "Which vaccinations does my dog need?", "To attend Woofland, your dog must be up to date with their core vaccinations against distemper, infectious canine hepatitis and parvovirus (parvo). We also require an up-to-date canine cough (kennel cough) vaccination."),
 ("health", "Is Woofland fully supervised?", "Yes. Trained team members are always on hand to monitor play, keep everyone safe and offer comfort."),
 ("general", "What happens at the free assessment, and how long does it take?", "Allow 15 to 30 minutes for the assessment. Our team meets your dog and watches how they settle in and respond to other dogs. If they’re comfortable and ready for group play, they can stay for a free trial of around two hours that day. We’ll call you if they need to go home sooner."),
 ("general", "Can I tour Woofland before booking?", 'Yes. We run pre-scheduled weekend tours at 137 Wairau Road, Wairau Valley. <a href="/contact-woofland">Contact us</a> to find out the available tour times and book your place. You’ll meet the team, see the facility and have time to ask questions. Please book your tour separately from your dog’s assessment.'),
]
G_REVIEWS = [
 ("Woofland is the first daycare I've ever put my dog into and hands down the best one out there.", "My dog Honey hears the word daycare and is immediately at the front door itching to go."),
 ("We had a smooth transition for our big pup who has never been to daycare.", "Now, he gets so excited to go and doesn't even look back."),
 ("We instantly felt at ease and knew our dogs would be in good hands.", "The staff are lovely and genuinely take great care of the dogs."),
 ("Every time Piki comes home he is exhausted (in the best way).", "He's started to socialise with other dogs which makes us so happy. I cannot recommend Woofland enough."),
 ("It's clear how much they genuinely care about the dogs.", "We always feel that Kai is loved and well looked after."),
]
C_REVIEWS = [
 ("Dan", "Mylo's owner", "Outstanding service for our precious little dog Mylo. Loved the regular photos on social media and Mylo had such a wonderful time getting to know the people and other dogs."),
 ("Alicia", "Meela's owner", "Our doggies are always so excited to get picked up for daycare! The staff are so caring and communicative, and I love seeing the videos of their adventures each day."),
 ("Nic", "Beau's owner", "Awesome all day care, our boy comes home happily exhausted after a full day of play. Great reliable pickup and drop off service and really good communication."),
]
def g_card(a, b, hl):
    return f'<article class="rv{" hl" if hl else ""}"><div class="st">{S5}</div><q>{a}{"" if hl else " " + b}</q><div class="by"><i>G</i><span>Google review</span></div></article>'
def c_card(n, o, t):
    return f'<article class="rv"><div class="st">{S5}</div><q>{t}</q><div class="by"><i>{n[0]}</i><span><b style="color:var(--cream)">{n}</b> &middot; {o}</span></div></article>'
cols = [  # each review appears once
  g_card(*G_REVIEWS[0], False) + c_card(*C_REVIEWS[0]) + g_card(*G_REVIEWS[3], False),
  g_card(*G_REVIEWS[4], True) + c_card(*C_REVIEWS[1]) + g_card(*G_REVIEWS[1], False),
  c_card(*C_REVIEWS[2]) + g_card(*G_REVIEWS[2], False),
]
WALL = "".join(f'<div class="col">{c}</div>' for c in cols)
STRIP = "".join(f'<figure><img src="{M(k)}" alt="A Woofland dog at daycare" loading="lazy"></figure>' for k in ["ig5", "ig2", "ig11", "ig0", "ig12", "ig6", "ig3", "ig10", "ig8"])

HOME_CTA = cta('Ready to treat your dog to a place <span class="it">they\'ll love?</span>', "Book now and let the fun begin at Woofland, where dogs are dogs.")
home = f'''
<div class="loader" id="loader"><div class="in2"><img src="/img/logo3-dark.webp" alt=""><b id="lcount">0</b><div class="lbar"><i id="lbar"></i></div></div></div>
<section class="hero" id="hero" aria-label="Woofland" data-src="/img/golden.webp,/img/golden.webp,/img/hero3-4.webp" data-src-m="/img/golden-p.webp,/img/golden-p.webp,/img/hero3-p-4.webp" data-land-m="/img/golden-m.webp" data-fy="0.5,0.5,0.5">
  <div class="hstage">
    <div class="hframe" id="hframe"><div class="hfall" id="hfall"></div><canvas id="gl" aria-hidden="true"></canvas><div class="hshade"></div></div>
    <div class="hill" id="hill" aria-hidden="true"><div class="hsun"></div><div class="hring"></div></div>
    <div class="hstory" id="hstory" aria-hidden="true"><div class="hground"></div>
      <div class="htrack" id="htrack">
        <div class="hsc" id="hE"><span class="hp hm"><i class="hms" style="background-position-y:0%"></i></span><p>They followed us.</p></div>
        <div class="hsc" id="hM"><span class="hp hm"><i class="hms" style="background-position-y:50%"></i></span><p>They walked with us.</p></div>
        <div class="hsc" id="hT"><span class="hp hm"><i class="hms" style="background-position-y:100%"></i></span><p>They played with us.</p></div>
        <div class="hsc" id="hC"><span class="hcouch"><img data-src="/img/couch.webp" width="1204" height="900" alt=""></span><p>Now they are family.</p></div>
        <svg class="hbone" id="hbone" viewBox="0 0 40 16" aria-hidden="true"><path d="M8 5h24a4 4 0 1 1 3 3 4 4 0 1 1-3 3H8a4 4 0 1 1-3-3 4 4 0 1 1 3-3z" fill="#fbeedd"/></svg>
        <i class="hball" id="hball"></i>
        <svg class="hleash" aria-hidden="true"><g id="hleashg"><path id="hleashp" fill="none" stroke="currentColor" stroke-width="4" stroke-linecap="round"/><circle id="hclip" r="5" fill="#fbeedd"/></g></svg>
        <div class="hgrass"></div><div class="hdog" id="hdog"><div class="hspr" id="hspr"></div><img class="hslp" id="hslp" src="/img/d6.webp" alt=""></div>
      </div>
    </div>
    <button class="skip" id="skip" type="button" aria-label="Skip ahead, past the intro story"><span class="sk-ic"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2.5l2 7.5 7.5 2-7.5 2-2 7.5-2-7.5-7.5-2 7.5-2z" fill="none" stroke="#0a0a0a" stroke-width="1.5" stroke-linejoin="round"/><circle cx="12" cy="12" r="1.6" fill="#0a0a0a"/></svg></span><span class="sk-tx skip-label"><small>In a hurry?</small>Skip Ahead</span><span class="sk-tx replay-label">Experience the Story</span><span class="sk-ar"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 17L17 7M9 7h8v8" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></span></button>
    <div class="hslide" data-s="0"><div class="wrap">
      <h1 class="display"><span class="eyebrow" data-fade>Dog Daycare &amp; Dog Hotel &middot; North Shore, Auckland</span> <span class="ln"><span>Where dogs</span></span><span class="ln"><span>are <span class="it">dogs.</span></span></span></h1>
      <p class="lead" data-fade data-d="1">Real play by day, a real person here all night.</p>
      <p class="proof" data-fade data-d="1"><span>From <b>${PACK_20}</b> a day with a pack</span><i></i><span>Free assessment and trial</span></p>
      <div class="row" data-fade data-d="2">{btn("Book Free Trial")}<a class="gbadge" href="{GMAPS}" aria-label="Rated {GOOGLE_RATING} on Google from {GOOGLE_COUNT} reviews. Read them on Google"><span class="pst" aria-hidden="true">&#9733;</span><b data-gr="rating">{GOOGLE_RATING}</b><span>on Google<small><span data-gr="count">{GOOGLE_COUNT}</span> reviews</small></span></a></div>
    </div></div>
    <div class="hslide" data-s="1"><div class="wrap">
      <div class="eyebrow" data-fade>Dog Daycare</div>
      <h2 class="display"><span class="ln"><span>Play</span></span><span class="ln"><span><span class="it">hard.</span></span></span></h2>
      <p class="lead" data-fade data-d="1">Structured activities, positive social play and small playgroups, matched by energy level and temperament.</p>
    </div></div>
    <div class="hslide" data-s="2"><div class="wrap">
      <div class="eyebrow" data-fade>Rest time, every day</div>
      <h2 class="display"><span class="ln"><span>Rest</span></span><span class="ln"><span><span class="it">harder.</span></span></span></h2>
      <p class="lead" data-fade data-d="1">Dogs come home happily exhausted. Rest is built into every day, with a caring team always close by.</p>
    </div></div>
    <div class="hmeta" aria-hidden="true"><span class="hint">Scroll<i></i></span></div>
  </div>
</section>

<section class="mq" aria-label="Our services"><div class="rowm" id="mq1" aria-hidden="true"></div>
  <div class="wrap"><div class="also"><b>Also at Woofland</b><span>Farm Adventure</span><span>Osteopathy &amp; Mobility</span><span>Woof Van Pick-up &amp; Drop-off</span></div></div></section>

<section class="mani" aria-label="About Woofland"><div class="wrap">
  <div class="grid">
    <div class="side"><div class="eyebrow">Our philosophy</div><img id="maniDog" src="/img/d1.webp" alt=""></div>
    <p class="big2" id="storyq">Care for dogs who need more than a backyard. A purpose-built facility with clean, secure and fully supervised spaces designed for comfort, play and socialisation, where every dog feels relaxed, safe and happy.</p>
  </div>
  <div class="foot2"><span></span><div><p>At Woofland Wairau we bring the same trusted care and philosophy of "where dogs are dogs" to a modern urban setting, with dedicated indoor and outdoor areas, small playgroups and a caring team.</p><a class="tlink" href="/about-woofland">Our story</a></div></div>
</div></section>

<section class="reel" id="reel" aria-label="Services"><span id="services" style="position:absolute;top:0"></span>
  <div class="rstage">
    <div class="rhead"><div class="wrap"><h2 class="display">Purpose-built care</h2><div class="rtabs" aria-label="Jump to a service"><button type="button" class="on" aria-current="true">Daycare</button><button type="button">Hotel</button><button type="button">Extras</button></div></div><span class="swipehint">Scroll or swipe <i>&rarr;</i></span></div>
    <div class="rtrack" id="rtrack">
      <article class="panel">
        <button class="ph flip" type="button" aria-pressed="false" aria-label="Dog Daycare. Flip the card to see the real daycare floor"><span class="fin">
          <span class="ff front"><span class="fsun"></span><img class="fart" src="/img/d7.webp" alt=""><span class="fhint"><i></i>Tap to see the real thing</span></span>
          <span class="ff back"><img class="pic" src="/img/space.webp" alt="A Woofland team member with dogs on the daycare floor"><span class="fhint"><i></i>Tap to flip back</span></span></span></button>
        <div class="txt"><h3 class="display">Dog <span class="it">Daycare</span></h3><p class="sub">Days designed around your dog.</p>
          <p>Designed for movement, balance and positive social play. Structured activities, rest time and supervised interaction in a safe, calm, cage-free environment.</p>
          <div class="tags"><span>From ${PACK_20}/day with a pack</span><span>7am to 7pm, Mon to Fri</span><span>Small playgroups</span></div>
          <div>{btn("Explore Daycare", "/dog-daycare")}</div></div>
      </article>
      <article class="panel">
        <button class="ph flip" type="button" aria-pressed="false" aria-label="Dog Hotel. Flip the card to see the home-like lounge"><span class="fin">
          <span class="ff front night2"><span class="fsun"></span><img class="fart wide" src="/img/d6.webp" alt=""><span class="fhint"><i></i>Tap to see the real thing</span></span>
          <span class="ff back"><img class="pic" src="/img/lounge2.webp" alt="The home-like lounge at the Woofland Dog Hotel"><span class="fhint"><i></i>Tap to flip back</span></span></span></button>
        <div class="txt"><h3 class="display">Dog <span class="it">Hotel</span></h3><p class="sub">Someone is here with them, every night.</p>
          <p>Home-like overnight stays with plenty of human interaction. In our home-like lounge a caregiver stays and sleeps with the dogs, with private pods for dogs who enjoy their own space.</p>
          <div class="tags"><span>From ${POD}/night</span><span>Staff on site day and night</span><span>Cage-free</span></div>
          <div>{btn("Explore the Hotel", "/dog-boarding")}</div></div>
      </article>
      <article class="panel alsop">
        <div class="eyebrow">Also at Woofland</div>
        <h3 class="display">A little <span class="it">extra</span></h3>
        <div class="g">
          <a class="mini" href="/dog-farm-adventure-auckland"><img src="/img/d3.webp" alt="" loading="lazy"><div><h4>Farm Adventure</h4><p>Add a farm visit to daycare for ${FARM_PRICE} per eligible dog.</p></div></a>
          <a class="mini" href="/dog-osteopathy-mobility-support"><img src="/img/d4.webp" alt="" loading="lazy"><div><h4>Osteopathy &amp; Mobility</h4><p>Gentle support for movement and comfort with a visiting practitioner.</p></div></a>
          <a class="mini" href="/dog-daycare#transport"><img src="/img/d8.webp" alt="" loading="lazy"><div><h4>Woof Van</h4><p>Pick-up and drop-off across the North Shore and beyond.</p></div></a>
        </div>
      </article>
    </div>
  </div>
</section>

<section class="night" aria-label="Overnight care" data-parbox>
  <div class="bg" data-par="10"><img src="/img/suite-4.webp" alt="Dogs resting in a Woofland hotel room" loading="lazy"></div><div class="stars"></div>
{NIGHT}</section>

<section class="sec" id="hotel" aria-label="Dog Hotel rooms"><div class="wrap">
  <div class="svc-head" data-in><div><div class="eyebrow">Dog Hotel by Woofland</div><h2 class="display h2" style="margin-top:1rem"><span class="ln"><span>Three ways</span></span><span class="ln"><span>to <span class="it">stay.</span></span></span></h2></div>
    <p data-fade>The lower price is for regular daycare dogs. {REGULAR_FULL} <a class="tlink" href="/dog-boarding#quote">Get an instant quote</a></p></div>
  <a class="room" data-room="0" href="/dog-boarding"><span class="n">01</span><h3 class="display">Home-like Lounge <span class="prem">Premium</span></h3><p><b class="rn">Pack Lounge</b> &middot; a caregiver sleeps in the room</p><span class="pr">${LOUNGE_REGULAR}&ndash;${LOUNGE}<small>per night</small></span><span class="inl"><img src="/img/lounge2.webp" alt="Home-like lounge" loading="lazy"></span></a>
  <a class="room" data-room="1" href="/dog-boarding"><span class="n">02</span><h3 class="display">Private Pod</h3><p><b class="rn">Paw Pod</b> &middot; for dogs who rest best alone, with someone in the building all night</p><span class="pr">${POD_REGULAR}&ndash;${POD}<small>per night</small></span><span class="inl"><img src="/img/pod.webp" alt="Private pod" loading="lazy"></span></a>
  <a class="room" data-room="2" href="/dog-boarding"><span class="n">03</span><h3 class="display">Family Suite</h3><p><b class="rn">Alpha Suite</b> &middot; dogs from one family, or dogs who need more space</p><span class="pr">${SUITE_REGULAR}&ndash;${SUITE}<small>per night</small></span><span class="inl"><img src="/img/suite-4.webp" alt="Family suite" loading="lazy"></span></a>
</div></section>
<div class="rfloat" id="rfloat" aria-hidden="true"><img src="/img/lounge2.webp" alt=""><img src="/img/pod.webp" alt=""><img src="/img/suite-4.webp" alt=""></div>

<section class="sec" aria-label="Why Woofland" style="padding-top:0"><div class="wrap">
  <div class="svc-head"><div><div class="eyebrow">Why owners trust us</div><h2 class="display h2" style="margin-top:1rem">Trusted by <span class="it">dog owners.</span></h2></div>
    <a class="tlink" href="{GMAPS}">Read our Google reviews</a></div>
  <div class="bento">
    <div class="cell c-rate" data-in><div><div class="k">Google rating</div></div>
      <div><div class="n"><span data-count="{GOOGLE_RATING}" data-dec="1" data-gr="rating">{GOOGLE_RATING}</span></div><div class="stars5" style="margin:1.2rem 0 .8rem">{S5}</div>
      <p style="font-size:1.05rem;color:var(--cream)">From <b><span data-count="{GOOGLE_COUNT}" data-gr="count">{GOOGLE_COUNT}</span> Google reviews</b> by local dog owners.</p></div></div>
    <div class="cell c-a"><div class="k">Vet-founded</div><div><h3>Care led by experience.</h3><p>Founder Ryan holds a veterinary degree and has years of experience in New Zealand's animal health industry.</p></div></div>
    <div class="cell c-b"><div class="k">No cages</div><div><h3>Cage-free. Crate-free.</h3><p>Purpose-built spaces, never confinement.</p></div><img class="dogi" src="/img/d10.webp" alt="" loading="lazy"></div>
    <div class="cell c-c"><div class="k">Assessed first</div><div><h3>Every dog has a free assessment before joining group play.</h3><p>A free trial before any dog joins group play.</p></div></div>
    <div class="cell c-d" style="flex-direction:row;align-items:center;justify-content:flex-start"><img class="badge" src="/img/packpro26.webp" alt="PackPro member 2026" loading="lazy"><div><div class="k">PackPro member 2026</div><h3 style="margin-top:.5rem">Part of the dog daycare professionals network.</h3></div></div>
  </div>
</div></section>

<section class="sec rev" id="reviews" aria-label="Reviews"><div class="ghost5" aria-hidden="true" data-gr="rating">{GOOGLE_RATING}</div><div class="wrap">
  <div class="head"><div><div class="eyebrow">In their words</div><h2 class="display h2" style="margin-top:1rem">Loved by dogs. <span class="it">Reviewed by humans.</span></h2></div>
    <div class="revact"><a class="btn line mag" href="{GMAPS}"><span>All <span data-gr="count">{GOOGLE_COUNT}</span> Google reviews</span> <i></i></a><button class="wpause" id="wpause" type="button" aria-pressed="false"><i></i><span>Pause reviews</span></button></div></div>
  <div class="wall">{WALL}</div>
</div></section>

<section class="sec" id="start" aria-label="How to join"><div class="wrap">
  <h2 class="display h2">Three steps to join <span class="it">the pack.</span></h2>
  <p class="lead" style="margin-top:1.2rem">Every dog starts the same way, so every dog here is safe and settled.</p>
  <ol class="steps3">
    <li class="st3"><img src="/img/d0.webp" alt="" loading="lazy"><b>1</b><h3>Come for a free assessment</h3><p>{TRIAL}</p>{btn("Book Free Trial")}</li>
    <li class="st3"><img src="/img/d1.webp" alt="" loading="lazy"><b>2</b><h3>Register your dog</h3><p>Once your dog has passed the trial, fill in one short form with your dog's details. It takes a few minutes.</p><a class="btn line mag" href="{REGISTER}">Register your dog <i></i></a></li>
    <li class="st3"><img src="/img/d3.webp" alt="" loading="lazy"><b>3</b><h3>Book daycare or a hotel stay</h3><p>Once registered, book the days and nights you need online, any time.</p><a class="btn line mag" href="{LOGIN}">Book a day or a stay <i></i></a></li>
  </ol>
  <div class="note"><b>Before your assessment.</b> {BEFORE}</div>
</div></section>
{faq(HOME_FAQ, [("all","All"),("general","General"),("hotel","Hotel"),("farm","Farm"),("health","Health")])}
{HOME_CTA}
'''
page("index", "Dog Daycare & Dog Hotel Auckland | Woofland", "Cage-free dog daycare, dog boarding and a boutique dog hotel on Auckland's North Shore. Fully supervised, vet-founded. Book a free assessment and trial.", home, HOME_FAQ)

# ---------------- DAYCARE ----------------
DAY_FAQ = [("x","Are all breeds welcome?","Yes, as long as they are friendly, social and up to date with their vaccinations. Each dog is assessed before joining group play."),
 ("x","What are your hours?","7 am to 7 pm, Monday to Friday. Weekends (8 am to 5 pm) and public holidays are by appointment only, so please book before you come."),
 ("x","What do I need before the free assessment?",BEFORE),
 ("x","How do you group the dogs?","By energy level and temperament, so every dog has a safe and positive day."),
 ("x","Which vaccinations are required?","To attend Woofland, your dog must be up to date with their core vaccinations against distemper, infectious canine hepatitis and parvovirus (parvo). We also require an up-to-date canine cough (kennel cough) vaccination.")]
daycare = phero("Dog Daycare", "Dog Daycare &middot; North Shore, Auckland", '<span class="ln"><span>Days designed</span></span><span class="ln"><span>around <span class="it">your dog.</span></span></span>',
  "Calm, supervised, cage-free daycare designed for comfort and wellbeing. Every day balances play, enrichment and proper rest.", "/img/play3.webp", "A Woofland team member with happy dogs on the daycare floor", "Daycare",
  '<a class="btn line mag" href="#pricing">See pricing <i></i></a>') + f'''
<section class="sec"><div class="wrap">
  <div class="eyebrow">What sets us apart</div><h2 class="display h2" style="margin-top:1rem">Guided by behaviour, <span class="it">not a timetable.</span></h2>
  <div class="feat">
    <div class="cell"><div class="k">01</div><div><h3>Care led by experience</h3><p>Every decision is guided by dog behaviour, wellbeing and hands-on experience, from group dynamics to rest times and supervision.</p></div></div>
    <div class="cell"><div class="k">02</div><div><h3>Tailored enjoyment</h3><p>From spirited play to relaxed lounging, each day is shaped around your dog's preferences and needs.</p></div></div>
    <div class="cell"><div class="k">03</div><div><h3>Dedicated spaces</h3><p>Spaces matched to behaviour and energy levels, with no cages or crates, and experienced handlers supervising throughout.</p></div><img class="dogi" src="/img/d7.webp" alt="" loading="lazy" style="width:96px"></div>
  </div>
</div></section>
<section class="sec" id="pricing" style="padding-top:0"><div class="wrap">
  <div class="eyebrow">Daycare options</div><h2 class="display h2" style="margin-top:1rem">Simple, <span class="it">flexible</span> pricing.</h2>
  <p class="lead" style="margin:1rem 0 0">Looking for overnight stays? <a class="tlink" href="/dog-boarding#rooms">See hotel prices</a></p>
  <div class="prices">
    <div class="price"><div class="k">One-off</div><h3>Single day</h3><div class="amt">${CASUAL_DAY}<small>per day</small></div><p>A full day of supervised play, socialising and rest.</p></div>
    <div class="price"><div class="k">5 sessions</div><h3>5-session pack</h3><div class="amt">${PACK_5}<small>per day</small></div><p>${5 * PACK_5} in total. Use within 3 months. ${5 * VAN_5} including transport (${VAN_5} per day).</p></div>
    <div class="price top"><div class="k">Most popular</div><h3>10-session pack</h3><div class="amt">${PACK_10}<small>per day</small></div><p>${10 * PACK_10} in total. Use within 6 months. ${10 * VAN_10} including transport (${VAN_10} per day).</p></div>
    <div class="price"><div class="k">Best value</div><h3>20-session pack</h3><div class="amt">${PACK_20}<small>per day</small></div><p>${20 * PACK_20} in total, or ${20 * VAN_20:,} including pick-up and drop-off (${VAN_20} per day). Use within 6 months. Our lowest pack rate.</p></div>
  </div>
  <div class="note" id="transport"><b>Woof Van pick-up and drop-off.</b> North Shore, Dairy Flat, Riverhead, Kumeu, Coatesville, Hobsonville and Westgate: ${DAYCARE_ONE_WAY} each way, or included in a session pack with transport. Huapai, Massey, Ponsonby and Grey Lynn: please contact us for fees. Silverdale, Auckland CBD or any surrounding suburb: <a href="#contact">contact us</a> for a quote. {TRANSPORT_FEE}</div>
  <div class="note"><b>Farm Adventure.</b> Add a Thursday farm visit for ${FARM_PRICE} per eligible dog, on top of daycare. <a href="/dog-farm-adventure-auckland">See how it works</a>.</div>
  <div class="note"><b>Daycare late pick-up.</b> Pick-up between 7 pm and 7:30 pm costs ${DAYCARE_LATE}. After 7:30 pm, we charge one night at our dog hotel.</div>
  <div class="note"><b>Before your assessment.</b> {BEFORE}</div>
</div></section>
<section class="sec" style="padding-top:0"><div class="wrap split">
  <figure class="frame clip" data-parbox style="margin:0">{img_tag("/img/space.webp", "A Woofland team member with dogs")}</figure>
  <div><div class="eyebrow">A day at Woofland</div><h2 class="display h2">Play hard. <span class="it">Rest harder.</span></h2>
    <p>Our daycare is designed for movement, balance and positive social play. Dogs enjoy structured activities, rest time and supervised interaction in a safe, calm environment.</p>
    <p>They build confidence, burn energy and spend their day surrounded by care, routine and familiar faces.</p>
    <a class="tlink" href="/dog-farm-adventure-auckland">Add a Farm Adventure</a></div>
</div></section>
''' + faq(DAY_FAQ) + cta()
page("dog-daycare", "Dog Daycare Auckland | Cage-Free Daycare | Woofland", f"Cage-free dog daycare in Auckland. Fully supervised play from ${CASUAL_DAY}/day, or ${PACK_10}/day on a 10-session pack. Founded by a vet. Book a free trial.", daycare, DAY_FAQ)

# ---------------- HOTEL ----------------
RATES = {
 "lounge": {"name": "Home-like Lounge", "standard": LOUNGE, "regular": LOUNGE_REGULAR},
 "pod": {"name": "Private Pod", "standard": POD, "regular": POD_REGULAR},
 "suite": {"name": "Family Suite", "standard": SUITE, "regular": SUITE_REGULAR, "third": SUITE_THIRD, "thirdRegular": SUITE_THIRD_REGULAR},
}
def q_room(key, img, own, text, checked=""):
    v = RATES[key]
    return f'''<label class="qroom"><input type="radio" name="room" value="{key}"{checked}><img src="/img/{img}.webp" alt="" loading="lazy"><span><b>{v["name"]}</b><small>{own} &middot; {text}</small></span><em>${v["regular"]}&ndash;${v["standard"]}<small>a night</small></em></label>'''
def q_pills(name, items, on):
    return "".join(f'<label><input type="radio" name="{name}" value="{v}"{" checked" if v == on else ""}><span{x}>{t}</span></label>' for v, t, x in items)
QUOTE = f'''
<section class="sec quote" id="quote" aria-labelledby="quote-title"><div class="wrap">
  <div class="eyebrow">Instant quote</div><h2 class="display h2" id="quote-title" style="margin-top:1rem">What will the stay <span class="it">cost?</span></h2>
  <form class="qgrid" id="quoteForm" aria-labelledby="quote-title" data-rates="{html.escape(json.dumps(RATES))}" novalidate>
    <div class="qleft">
      <div class="qdates"><div><label for="qIn">Check-in</label><input type="date" id="qIn" name="checkin" required aria-describedby="qError"></div>
        <div><label for="qOut">Check-out</label><input type="date" id="qOut" name="checkout" required aria-describedby="qError"></div></div>
      <p class="qerr" id="qError" role="alert"></p>
      <fieldset><legend>Room</legend>{q_room("lounge", "lounge2", "Pack Lounge", "a caregiver sleeps in the room", " checked")}{q_room("pod", "pod", "Paw Pod", "their own quiet space")}{q_room("suite", "suite-4", "Alpha Suite", "for dogs from one family")}</fieldset>
      <div class="qtwo"><fieldset><legend>Dogs</legend><div class="qpills">{q_pills("dogs", [("1","1",""),("2","2",""),("3","3","")], "1")}</div></fieldset>
      <fieldset aria-describedby="qRegularHelp"><legend id="qRegularLegend">Is your dog a regular daycare dog?</legend><div class="qpills">{q_pills("regular", [("0","No"," data-none"),("1","Yes"," data-one"),("2","2",""),("3","3","")], "0")}</div></fieldset></div>
      <p class="qhelp" id="qRegularHelp">{REGULAR_FULL} Regular daycare dogs get the lower price shown for each room.</p>
    </div>
    <div class="qcard" id="qCard"><div role="status"><p class="qk">Estimated total</p><p class="qtotal" id="qTotal">&ndash;</p><p class="qroomname"><b id="qRoom">Home-like Lounge</b><span id="qStay"></span></p></div>
      <ul id="qRows"></ul>
      <p class="qnote" id="qRegNote" hidden>Regular rate: {REGULAR_SHORT}.</p>
      <div class="qrow"><a class="btn dark" href="{BOOK}">New here? Book Free Trial <i></i></a><a class="btn line" href="{LOGIN}">Client? Book online <i></i></a></div>
      <p class="qnote">This is a guide price from our standard rates, not a booking. Transport and extras are separate. We confirm the final price with you.</p>
      <noscript>Please call {PHONE} for a price.</noscript></div>
  </form>
</div></section>'''
HOTEL_FAQ = [("x","My dog has been to daycare once. Do I get the regular daycare price?",f"Not yet. {REGULAR_FULL} Until then, the standard hotel price applies."),
 ("x","Does someone really stay overnight?","Yes. In the home-like lounge a caregiver stays and sleeps in the room with the dogs. For private pods, a team member may also sleep in the room. Whichever room you choose, there is always someone in the building."),
 ("x","What should I bring?","Please bring your dog’s usual food and any medication they need. If your dog is attached to their bed or a favourite toy, you’re welcome to bring it along."),
 ("x","Do new dogs need an assessment?","Yes. " + TRIAL + " We confirm stays after a successful trial."),
 ("x","What time is check-in?",CHECKIN),
 ("x","What time is hotel pick-up?",PICKUP)]
hotel = phero("Dog Hotel", "Dog Hotel &middot; Overnight stays in Auckland", '<span class="ln"><span>Someone is</span></span><span class="ln"><span>always <span class="it">home.</span></span></span>',
  "A home-like dog hotel where a caregiver sleeps beside the dogs in the lounge, and someone is in the building all night. Clean, secure, fully supervised, and designed for calm sleep and happy days.", "/img/lounge2.webp", "Dogs asleep in the home-like lounge at the Woofland Dog Hotel", "Hotel",
  '<a class="btn line mag" href="#quote">Get a quote <i></i></a>') + f'''
<section class="night" aria-label="Overnight care" data-parbox style="min-height:76svh">
  <div class="bg" data-par="10"><img src="/img/suite-4.webp" alt="Dogs resting in a Woofland hotel room" loading="lazy"></div><div class="stars"></div>
{NIGHT}</section>
<section class="sec" id="rooms"><div class="wrap">
  <div class="svc-head"><div><div class="eyebrow">Stay your way</div><h2 class="display h2" style="margin-top:1rem">Three ways to <span class="it">stay.</span></h2></div><p>Different dogs rest differently. We match the room and routine to temperament, social comfort and wellbeing.</p></div>
  <div class="note regbox"><b>What is a regular daycare dog?</b> {REGULAR_FULL} Regular daycare dogs pay the lower hotel price.</div>
  <div class="room" data-room="0"><span class="n">01</span><h3 class="display">Home-like Lounge <span class="prem">Premium</span><small>Pack Lounge &middot; a caregiver sleeps in the room</small></h3>
    <p>A shared, home-style space with couches and soft bedding for dogs who enjoy company. Overnight, a team member sleeps in the lounge with them.</p>
    <span class="pr">${LOUNGE}<small>per night. ${LOUNGE_REGULAR} for regular daycare dogs ({REGULAR_SHORT}).</small></span><span class="inl"><img src="/img/lounge2.webp" alt="Home-like lounge" loading="lazy"></span></div>
  <div class="room" data-room="1"><span class="n">02</span><h3 class="display">Private Pod<small>Paw Pod &middot; for dogs who rest best alone, with someone in the building all night</small></h3>
    <p>A cosy private pod for dogs who rest best alone. Climate controlled with monitored airflow, comfortable bedding and gentle lighting. {POD_NIGHT}</p>
    <span class="pr">${POD}<small>per night. ${POD_REGULAR} for regular daycare dogs ({REGULAR_SHORT}).</small></span><span class="inl"><img src="/img/pod.webp" alt="Private pod" loading="lazy"></span></div>
  <div class="room" data-room="2"><span class="n">03</span><h3 class="display">Family Suite<small>Alpha Suite &middot; dogs from one family, or dogs who need more space</small></h3>
    <p>Our most spacious and private option, with natural daylight and room for dogs from the same family to stay together. Well suited to longer stays.</p>
    <span class="pr">${SUITE}<small>per night. ${SUITE_REGULAR} for regular daycare dogs ({REGULAR_SHORT}).</small></span><span class="inl"><img src="/img/suite-4.webp" alt="Family suite" loading="lazy"></span></div>
</div></section>
{QUOTE}
<section class="sec" style="padding-top:0" aria-label="Rates and times"><div class="wrap">
  <div class="note"><b>Regular daycare dogs.</b> {REGULAR_FULL}</div>
  <div class="note"><b>Pack Lounge and Paw Pod discounts.</b> The second dog gets 10% off and each additional dog gets 5% off. For longer stays, the first dog gets 5% off from 16 nights or 10% off from 31 nights.</div>
  <div class="note"><b>Alpha Suite.</b> The nightly rate covers one or two dogs from the same family. A third dog costs an extra ${SUITE_THIRD} per night, or ${SUITE_THIRD_REGULAR} for a regular daycare dog ({REGULAR_SHORT}). The suite is excluded from multi-dog and long-stay discounts.</div>
  <div class="note" id="times"><b>Check-in.</b> {CHECKIN}</div>
  <div class="note"><b>Hotel pick-up.</b> {PICKUP}</div>
  <div class="note"><b>Hotel transport.</b> North Shore, Dairy Flat, Riverhead, Kumeu, Coatesville, Hobsonville and Westgate: ${HOTEL_ONE_WAY} one way, ${HOTEL_RETURN} return. Huapai, Massey, Silverdale, Ponsonby, Grey Lynn and Auckland CBD: price on request, please <a href="#contact">contact us</a>. {TRANSPORT_FEE}</div>
</div></section>
<div class="rfloat" id="rfloat" aria-hidden="true"><img src="/img/lounge2.webp" alt=""><img src="/img/pod.webp" alt=""><img src="/img/suite-4.webp" alt=""></div>
''' + faq(HOTEL_FAQ) + cta("Planning a trip? <span class=\"it\">Start here.</span>", "Book a free trial and assessment, and we will help you choose the right room for your dog.")
page("dog-boarding", "Dog Boarding Auckland | Cage-Free, Overnight Carer | Woofland", f"Cage-free dog boarding in Auckland from ${POD}/night. In the home-style lounge a caregiver sleeps in the room, and someone is in the building all night. Book today.", hotel, HOTEL_FAQ)

# ---------------- FARM ----------------
FARM_FAQ = [("x","Is Farm Adventure included in daycare?",f"No. The Thursday farm visit costs ${FARM_PRICE} per eligible dog in addition to the usual daycare fee."),
 ("x","How long do dogs spend at the farm?","At least two hours, depending on the day's routine, weather, safety and operational conditions."),
 ("x","Do dogs go home dirty?","If your dog gets muddy at the farm, we give them a basic wash as needed to get them reasonably clean. A full grooming wash and blow-dry are not included."),
 ("x","Can my dog do Farm Adventure without daycare?","No. Farm Adventure is linked to a normal daycare booking."),
 ("x","Is it suitable for every dog?","No. It depends on the dog's temperament, behaviour, confidence, health and suitability for a supervised farm environment.")]
farm = phero("Farm Adventure", f"Farm Adventure dog daycare, Auckland &middot; ${FARM_PRICE} per dog on top of daycare", '<span class="ln"><span>A real farm.</span></span><span class="ln"><span>Not just <span class="it">a walk.</span></span></span>',
  "For suitable daycare dogs: at least two hours with paws on the farm, with supervised outdoor play, movement, enrichment and exploration.", "farm", "A Woofland team member with a dog at the farm", "Farm") + f'''
<section class="sec"><div class="wrap">
  <div class="eyebrow">How it works</div><h2 class="display h2" style="margin-top:1rem">Morning routine, then <span class="it">open fields.</span></h2>
  <div class="steps3">
    <div class="st3"><b>1</b><h3>Start at daycare</h3><p>Book a normal daycare day, then add Farm Adventure before submitting your booking. Dogs follow their usual morning routine at our indoor branch.</p></div>
    <div class="st3"><b>2</b><h3>Two hours on the ground</h3><p>Eligible dogs travel in the Woof Van and spend at least two hours at the farm. Travel time is not included.</p></div>
    <div class="st3"><b>3</b><h3>Clean-up and rest</h3><p>We give muddy dogs a basic wash as needed to get them reasonably clean. A full grooming wash and blow-dry are not included. Back at Wairau, dogs have time to rest and enjoy quieter activities before heading home.</p></div>
  </div>
  <div class="note"><b>Who is it for?</b> Daycare dogs who enjoy outdoor environments, sniffing, exploring, running and supervised social play. Suitability depends on temperament, age, confidence, health and behaviour.</div>
</div></section>
''' + faq(FARM_FAQ) + cta()
page("dog-farm-adventure-auckland", "Farm Adventure Dog Daycare Auckland | Woofland", "Woofland Farm Adventure is an add-on to normal daycare, giving suitable dogs at least 2 hours of supervised farm time, outdoor enrichment and time to rest afterwards.", farm, FARM_FAQ)

# ---------------- OSTEO ----------------
osteo = phero("Osteopathy &amp; Mobility", "Animal osteopathy, Auckland", '<span class="ln"><span>Gentle support</span></span><span class="ln"><span>for <span class="it">movement.</span></span></span>',
  "Selected animal osteopathy consultations hosted at Woofland with visiting practitioner Julie Garreau, for dogs who may benefit from extra support with stiffness, mobility, posture and comfort.", "/img/osteo.webp", "A practitioner gently moving a dog’s front leg during a hands-on session", "Mobility", action=("Ask about an appointment", OSTEO_MAIL), whole=True) + f'''
<section class="sec"><div class="wrap split">
  <div><div class="eyebrow">Meet Julie Garreau</div><h2 class="display h2">Trained in <span class="it">France.</span></h2>
    <p>Julie holds a degree in animal osteopathy from France, validated by the National Council of the Order of Veterinarians in France. She may use animal osteopathy, dry needling and cold laser therapy within her training and professional scope.</p>
    <p>Owners may consider it for dogs showing stiffness, reduced flexibility, slower rising, sensitivity after activity or ageing-related mobility changes.</p></div>
  <div class="cell" style="min-height:22rem;background:radial-gradient(90% 80% at 30% 20%,rgba(255,184,28,.18),transparent 70%),var(--char)"><div class="k">Easy to combine</div><div><h3>Booked alongside daycare or a hotel stay.</h3><p>Contact Woofland to check upcoming consultation availability.</p></div><img class="dogi" src="/img/d4.webp" alt="" loading="lazy" style="width:200px;top:1.6rem;right:1.4rem;bottom:auto"></div>
</div>
<div class="wrap"><div class="note"><b>Important note.</b> Julie Garreau is not registered as an osteopath in New Zealand. Animal osteopathy consultations at Woofland do not replace veterinary diagnosis, veterinary treatment or emergency veterinary care. If your dog is unwell, injured or in pain, please contact your veterinarian first.</div></div></section>
''' + cta("Ask about an <span class=\"it\">appointment.</span>", f"Call {PHONE} or email {EMAIL} to check upcoming consultation dates.", ("Ask about an appointment", OSTEO_MAIL))
page("dog-osteopathy-mobility-support", "Dog Osteopathy & Mobility Support | Woofland Dog Daycare & Hotel", "Woofland hosts animal osteopathy consultations in Auckland with visiting practitioner Julie Garreau. Gentle support for dogs with movement, mobility, comfort, and wellbeing.", osteo)

# ---------------- ABOUT ----------------
about = phero("Our Story", "About Woofland", '<span class="ln"><span>Built for</span></span><span class="ln"><span><span class="it">Hapu.</span></span></span>',
  "At the heart of Woofland is a couple, their dog Hapu, and a simple question: why does good dog care have to feel so restrictive?", "founders", "Ryan, Faezeh and Hapu", "Story") + f'''
<section class="sec"><div class="wrap split rev2">
  <figure class="frame clip" data-parbox style="margin:0">{img_tag("/img/storefront.webp", "The Woofland building on Wairau Road")}</figure>
  <div><div class="eyebrow">The gap we saw</div><h2 class="display h2">The warmth of a home. The standards of a <span class="it">facility.</span></h2>
    <p>When planning an overseas trip, Ryan and Faezeh struggled to find a place that truly suited Hapu. Most kennels and dog hotels followed the same model: long hours alone, confined to cages or small suites, with limited human interaction.</p>
    <p>Home-based care felt warmer, but often lacked consistency, structure and long-term commitment. There was no place that combined the presence of a home with the professionalism and purpose-built design of a dedicated facility.</p>
    <p>So Woofland was created to offer dogs space, routine, supervision and meaningful human interaction. Purpose-built environments replaced cages, and calm routines replaced isolation.</p></div>
</div></section>
<section class="sec" style="padding-top:0"><div class="wrap split">
  <div><div class="eyebrow">Meet Ryan</div><h2 class="display h2">Our founder and animal health <span class="it">expert.</span></h2>
    <p>Orhan, known to many as Ryan, holds a veterinary degree and has over five years of experience in New Zealand's animal health industry. While he is not a registered veterinarian in New Zealand, his approach is shaped by professional training, practical experience and a deep respect for dogs' physical and emotional needs.</p>
    <p>He has shared his life with dogs since childhood, grew up on lifestyle farms and brings more than two decades of business experience to Woofland.</p></div>
  <figure class="frame clip" data-parbox style="margin:0">{img_tag("ryan", "Ryan, founder of Woofland, with a dog")}</figure>
</div></section>
''' + cta("Come and <span class=\"it\">meet us.</span>", "Book a free trial and assessment, and see why dogs love spending their days with us.")
page("about-woofland", "About Dog Daycare & Hotel | Woofland | Auckland", "Meet the team behind Auckland's premium dog daycare & dog hotel. Learn how Woofland became North Shore's trusted cage-free dog care facility.", about)
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import more_pages
more_pages.build(globals())
print("built")
