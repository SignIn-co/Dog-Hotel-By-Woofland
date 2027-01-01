"""Pages carried over from the live Wix site into the new design: local pages, pricing, blog, legal, contact, careers.
Run by build.py, which passes in its own helpers and prices (single source of truth for every price and policy)."""
import datetime, html, json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
def load(n):
    with open(os.path.join(HERE, "content", n)) as f:
        t = f.read()
    for old, new in WORDING.get(n, []):
        assert t.count(old) == 1, (n, t.count(old), old[:60])
        t = t.replace(old, new)
    return json.loads(t)

# Wording changed since the text was read from the live site (Orhan, 23 December 2026: a caregiver always sleeps in the
# Pack Lounge; for Paw Pods someone is always in the building and may also sleep in the room).
WORDING = {
    "pages.json": [
        ("A dedicated caregiver sleeps on-site in the room overnight, so your dog is never left alone.", "In our Pack Lounge a caregiver sleeps in the room with the dogs, and there is always someone in the building overnight."),
        ("busy families, working owners, and regular daycare clients who want", "busy families, working owners, and daycare clients who want"),
        ("In all our boarding and hotel options, a human sleeps in the room with the dogs. This helps dogs feel calmer, safer, and less alone during their overnight stay.", "There is always someone in the building overnight. In the Pack Lounge, a caregiver sleeps in the room with the dogs. For Paw Pods, a team member may also sleep in the room. This helps dogs feel calmer, safer, and less alone during their stay."),
        ("A human sleeps in the room with them overnight, and the room is air-conditioned with air quality checks in place.", "There is always someone in the building overnight, and a team member may also sleep in the room. The room is air-conditioned with air quality checks in place."),
        ("Yes. In all our boarding and hotel options, a human sleeps in the room with the dogs. There is also always someone with them in the building.", "Yes. There is always someone in the building with them. In the Pack Lounge, a caregiver sleeps in the room with the dogs. For Paw Pods, a team member may also sleep in the room."),
    ],
    "posts.json": [
        ("In all Woofland hotel and boarding options, a human sleeps in the room with the dogs overnight. This is a major part", "In the Pack Lounge, a caregiver sleeps in the room with the dogs overnight. For Paw Pods, a team member may also sleep in the room. This is a major part"),
    ],
    "seo.json": [
        ("dog boarding from $63/night. Session packs", "dog boarding from $70/night. Session packs"),   # $63 is only for regular daycare dogs
        ("Cage-free overnight stays with a caregiver in the room, plus", "Cage-free overnight stays with someone in the building all night, plus"),
        ("Cage-free care, with a caregiver in the room overnight.", "Cage-free care, with someone in the building all night."),
    ],
}
FORM_ERR = '<p class="ferr" id="{0}-err"></p>'
def field(name, label, attrs="", hint="", wide=False, area=False, required=True):
    """One labelled box. The error text sits under it and is read out with it."""
    fid = "f-" + name
    opt = "" if required else ' <small>(optional)</small>'
    desc = f'{fid}-err' + (f' {fid}-hint' if hint else "")
    tag = f'<textarea id="{fid}" name="{name}" rows="4" aria-describedby="{desc}"{" required" if required else ""} {attrs}></textarea>' if area else f'<input id="{fid}" name="{name}" aria-describedby="{desc}"{" required" if required else ""} {attrs}>'
    return f'<div class="fld{" wide" if wide else ""}"><label for="{fid}">{label}{opt}</label>{tag}' + (f'<p class="qhelp" id="{fid}-hint">{hint}</p>' if hint else "") + FORM_ERR.format(fid) + "</div>"

def birthday(name, label="Birthday", hint="An estimate is fine."):
    """Day, month and year lists (filled by src/forms/dob.js), so only a real date up to today can be chosen."""
    fid = "f-" + name
    lists = "".join(f'<select aria-label="{label}: {part.lower()}" aria-describedby="{fid}-err"><option value="">{part}</option></select>' for part in ("Day", "Month", "Year"))
    return f'<div class="fld" role="group" aria-labelledby="{fid}-label"><span class="flabel" id="{fid}-label">{label}</span><div class="dob" data-dob>{lists}<input type="hidden" id="{fid}" name="{name}"></div><p class="qhelp">{hint}</p>' + FORM_ERR.format(fid) + "</div>"

def pills(name, legend, options, required=True, hint=""):
    fid = "f-" + name
    opt = "" if required else ' <small>(optional)</small>'
    items = "".join(f'<label><input type="radio" name="{name}" value="{html.escape(v)}"{" required" if required else ""}><span>{t}</span></label>' for v, t in options)
    return f'<fieldset class="fld wide" id="{fid}" aria-describedby="{fid}-err"><legend>{legend}{opt}</legend><div class="qpills wrapped">{items}</div>' + (f'<p class="qhelp">{hint}</p>' if hint else "") + FORM_ERR.format(fid) + "</fieldset>"

CONTACT_FORM = f'''
<section class="gsec" id="message"><div class="wrap"><div class="ghead"><div><h2 class="display" id="contact-title">Send us a <span class="it">message.</span></h2></div>
  <div><form class="fform" id="contactForm" method="post" aria-labelledby="contact-title" novalidate><div class="fgrid">
    {field("your_name", "Your name", 'type="text" autocomplete="name" maxlength="100"')}
    {field("email", "Email", 'type="email" autocomplete="email" autocapitalize="none" spellcheck="false" maxlength="250"')}
    {field("phone", "Phone", 'type="tel" autocomplete="tel" maxlength="30"', required=False)}
    {field("your_dog", "Your dog’s name, breed and age", 'type="text" maxlength="200"', required=False)}
    {field("message", "How can we help?", 'maxlength="3000"', wide=True, area=True)}
  </div><div class="row"><button class="btn" type="submit">Send message <i></i></button></div><p class="fstatus" role="status"></p>
  <noscript><p>Please email <a href="mailto:info@woofland.co.nz">info@woofland.co.nz</a> or call <a href="tel:0800147369">0800 147 369</a>.</p></noscript></form></div></div></div></section>'''

def booking_page(dhead, g):
    yes_no = [("Yes", "Yes"), ("No", "No")]
    policy = '''<p>This booking confirms your dog’s assessment time only. It does not guarantee acceptance into Woofland Daycare or Dog Hotel, or progression to the trial session.</p>
<p>The assessment normally takes 15 to 30 minutes. Our team will meet your dog, observe their behaviour and temperament, and see how comfortable they are here.</p>
<p>If your dog is suitable, they will normally continue straight into a trial session on the same day. The trial usually lasts around 2 hours, so we can introduce your dog gradually to the pack and see how they settle.</p>
<p>During the first 30 minutes of the trial, we may contact you and ask you to return if your dog is extremely anxious, unsettled or not coping well. The assessment or trial may be stopped at any time if your dog shows aggressive or unsafe behaviour, extreme anxiety, or any behaviour that may put your dog, other dogs or our team at risk.</p>
<p>This booking is for an assessment and trial only and is not a facility tour. Tours are available on weekends by arrangement.</p>
<p>By booking, you confirm that the information about your dog is accurate and complete, and you understand that Woofland makes the final decision on whether your dog is suitable to continue to a trial and attend daycare or boarding.</p>'''
    # One more dog on the same booking. booking.js copies this for the second and third dog ("dogN" becomes dog2, dog3).
    more_dog = f'''<fieldset class="bstep moredog" id="dogN"><legend tabindex="-1">Your WORD dog</legend><div class="fgrid">
        {field("dogN_name", "Name", 'type="text" autocomplete="off" maxlength="100"')}
        {field("dogN_breed", "Breed", 'type="text" autocomplete="off" maxlength="100"')}
        {birthday("dogN_your_dogs_birthday")}
        {field("dogN_your_dogs_weight", "Weight in kg", 'type="number" inputmode="decimal" min="0.5" max="120" step="0.1"')}
        {pills("dogN_gender", "Gender", [("Male", "Male"), ("Male, neutered", "Male, neutered"), ("Female", "Female"), ("Female, spayed", "Female, spayed")])}
        {pills("dogN_vaccinated", "Fully vaccinated?", yes_no)}
        {field("dogN_health", "Any allergies or health conditions?", 'maxlength="500"', wide=True, area=True, required=False)}
      </div><button class="tlink rmdog" type="button">Remove this dog</button></fieldset>'''
    return dhead("Free trial", 'Book your <span class="it">free trial.</span>', g["TRIAL"], cls="dphoto",
                 photo=("/img/space.webp", "A Woofland team member meeting dogs on the daycare floor")) + f'''
<section class="gsec gtop" id="book"><div class="wrap">
  <form class="qgrid bform" id="bookForm" method="post" aria-label="Book a free assessment and trial" novalidate>
    <div class="qleft">
      <fieldset class="bstep" id="f-day" aria-describedby="f-day-err"><legend>Choose a day</legend><div class="bdays" id="bDays"><p class="bload" role="status">Loading available times&hellip;</p></div><button class="tlink bmore" type="button" id="bMore" hidden>Show more dates</button>{FORM_ERR.format("f-day")}</fieldset>
      <fieldset class="bstep" id="f-time" aria-describedby="f-time-err" hidden><legend>Choose a time</legend><div class="qpills wrapped" id="bTimes"></div>{FORM_ERR.format("f-time")}</fieldset>
      <fieldset class="bstep"><legend>About you</legend><div class="fgrid">
        {field("first_name", "First name", 'type="text" autocomplete="given-name" maxlength="100"')}
        {field("last_name", "Last name", 'type="text" autocomplete="family-name" maxlength="100"')}
        {field("email", "Email", 'type="email" autocomplete="email" autocapitalize="none" spellcheck="false" maxlength="250"')}
        {field("phone", "Phone", 'type="tel" autocomplete="tel" maxlength="30"')}
      </div></fieldset>
      <fieldset class="bstep"><legend>About your dog</legend><div class="fgrid">
        {field("short_answe_your_dogs_name", "Your dog’s name", 'type="text" autocomplete="off" maxlength="100"')}
        {field("your_dogs_breed", "Breed", 'type="text" autocomplete="off" maxlength="100"')}
        {birthday("your_dogs_birthday")}
        {field("your_dogs_weight", "Weight in kg", 'type="number" inputmode="decimal" min="0.5" max="120" step="0.1"')}
        {pills("your_dogs_gender", "Gender", [("Male", "Male"), ("Male(Neutered)", "Male, neutered"), ("Female", "Female"), ("Femal(Spayed)", "Female, spayed")])}
        {pills("is_your_dog_fully_vaccinated", "Is your dog fully vaccinated?", yes_no)}
        {field("does_your_dog_have_any_allergies_or_health_conditions_1", "Any allergies or health conditions?", 'maxlength="1000"', wide=True, area=True, required=False)}
        {pills("do_you_need_an_assessment_for_more_than_one_dog_if_yes_please_su", "Do you need an assessment for more than one dog?", yes_no, False, "Choose Yes to add your other dogs here. They’ll share this booking and the same slot.")}
      </div></fieldset>
      <div id="moreDogs" hidden></div><div class="adddog" id="addDogRow" hidden><button class="tlink" type="button" id="addDog">Add a third dog</button><p class="qhelp" id="dogLimit" hidden>Bringing more than three dogs? Please call <a href="tel:0800147369">0800 147 369</a>.</p></div>
      <template id="dogTpl">{more_dog}</template>
      <details class="bpolicy"><summary>Assessment and trial policy</summary><div>{policy}</div></details>
    </div>
    <div class="qcard bcardbook" id="bCard"><p class="qk">Your free assessment</p>
      <p class="qtotal bdate" id="bDate">Pick a day</p><p class="qroomname"><b id="bTime">and a time that suits you</b><span>137 Wairau Road, Wairau Valley, Auckland</span></p>
      <ul><li id="bDogsRow" hidden><span>Dogs</span><b id="bDogs"></b></li><li><span>Assessment</span><b>15 to 30 minutes</b></li><li><span>Trial, if your dog is ready</span><b>around 2 hours</b></li><li><span>Price</span><b>Free</b></li></ul>
      <div class="qrow"><button class="btn dark" type="submit">Confirm booking <i></i></button></div>
      <p class="fstatus" id="bStatus" role="alert"></p>
      <p class="qnote">Prefer to talk? Call <a href="tel:0800147369">0800 147 369</a>.</p>
      <noscript><p class="qnote">Online booking needs JavaScript. Please call <a href="tel:0800147369">0800 147 369</a> to book.</p></noscript></div>
  </form>
  <div class="bdone" id="bDone" hidden><h2 class="display" tabindex="-1" id="bDoneTitle">You’re <span class="it">booked in.</span></h2><p class="lead" id="bDoneText"></p>
    <div class="row"><a class="btn" href="{g["DIRECTIONS"]}">Get directions <i></i></a><a class="btn line" href="/typical-day-at-dog-daycare">See a typical day <i></i></a></div></div>
</div></section>
<section class="gsec"><div class="wrap"><div class="ghead"><div><h2 class="display">Before you <span class="it">come.</span></h2></div>
  <div class="gpanel"><ul class="one"><li>Dogs must be at least 12 weeks old.</li><li>Puppies must be at least two weeks past their final vaccination booster, or cleared by their vet.</li><li>Please make sure your dog’s vaccinations are up to date.</li><li>No kibble or full meal within 30 minutes before you arrive.</li><li>Give your dog the chance to pee and poo before you get here.</li><li>Please arrive on time. If you’re running late or need to change the time, call us as early as you can.</li></ul></div></div></div></section>'''

# The voucher page: one page, used again for each promotion. The rules (days, amount, daily limit) live in the ops app under
# Settings > Vouchers; change the words and "offer" here to match.
VOUCHER = {"offer": "january", "off": 20, "until": "Friday 29 January"}

def voucher_page(dhead):
    v = VOUCHER
    dog = field("dogN", "Another dog’s name", 'type="text" autocomplete="off" maxlength="80" data-dog')
    return dhead("Daycare voucher", f'${v["off"]} daycare <span class="it">gift.</span>',
                 f'Happy 2027 from us all at Woofland. To wish your pup a happy new year, we are gifting ${v["off"]} towards a daycare booking by the end of January. Don’t miss out, make your booking now.', cls="dphoto",
                 photo=("/img/play3.webp", "Dogs playing with a Woofland team member at daycare")) + f'''
<section class="gsec gtop" id="voucher"><div class="wrap">
  <form class="qgrid bform" id="voucherForm" method="post" aria-label="Book a daycare day with your voucher" data-offer="{v["offer"]}" data-off="{v["off"]}" novalidate>
    <div class="qleft">
      <fieldset class="bstep" id="f-day" aria-describedby="f-day-err"><legend>Choose a day</legend><div class="bdays vshort" id="vDays"><p class="bload" role="status">Loading the days&hellip;</p></div><button class="tlink bmore vrest" type="button" id="vRest" hidden>Show later days</button>{FORM_ERR.format("f-day")}</fieldset>
      <fieldset class="bstep"><legend>About you</legend><div class="fgrid">
        {field("your_name", "Your name", 'type="text" autocomplete="name" maxlength="100"')}
        {field("dog1", "Your dog’s name", 'type="text" autocomplete="off" maxlength="80" data-dog')}
        {field("email", "Email", 'type="email" autocomplete="email" autocapitalize="none" spellcheck="false" maxlength="250"', hint="The one you use with Woofland.")}
        {field("phone", "Phone", 'type="tel" autocomplete="tel" maxlength="30"')}
      </div><div class="fgrid vmore" id="vMoreDogs"></div>
      <div class="adddog"><button class="tlink" type="button" id="vAddDog">Add another dog</button></div>
      <p class="hp" aria-hidden="true"><label>Leave this empty<input name="website" tabindex="-1" autocomplete="off"></label></p></fieldset>
      <template id="vDogTpl"><div class="vdog">{dog}<button class="tlink rmdog" type="button">Remove this dog</button></div></template>
    </div>
    <div class="qcard bcardbook"><p class="qk">Your voucher</p>
      <p class="qtotal bdate" id="vDate">Pick a day</p><p class="qroomname"><b>Dog daycare, 7 am to 7 pm</b><span>137 Wairau Road, Wairau Valley, Auckland</span></p>
      <ul><li><span>Dogs</span><b id="vDogs">1</b></li><li><span>Off your invoice</span><b id="vOff">${v["off"]}</b></li><li><span>Last day to use it</span><b>{v["until"]}</b></li></ul>
      <div class="qrow"><button class="btn dark" type="submit">Book this day <i></i></button></div>
      <p class="fstatus" id="vStatus" role="alert"></p>
      <p class="qnote">Need a hand? Call <a href="tel:0800147369">0800 147 369</a>.</p>
      <noscript><p class="qnote">Online booking needs JavaScript. Please call <a href="tel:0800147369">0800 147 369</a> to book.</p></noscript></div>
  </form>
  <div class="bdone" id="vDone" hidden><h2 class="display" tabindex="-1" id="vDoneTitle"></h2><div class="lead" id="vDoneText"></div></div>
</div></section>
<section class="gsec"><div class="wrap"><div class="ghead"><div><h2 class="display">How it <span class="it">works.</span></h2></div>
  <div class="gpanel"><ul class="one"><li>Every dog can use the voucher once. If you have two dogs, both get ${v["off"]} off.</li><li>It’s for daycare, Monday to Friday, until {v["until"]}.</li><li>If you have a concession card, this booking is invoiced on its own, so your concession card won’t be charged.</li><li>Your confirmation comes by email. The invoice follows as usual, with the voucher taken off.</li><li>The voucher can’t be used for the dog hotel or exchanged for cash.</li><li>First come, first served.</li></ul></div></div></div></section>'''

def build(g):
    OUT, LIVE, SITE, PRODUCTION, WIX = g["OUT"], g["LIVE"], g["SITE"], g["PRODUCTION"], g["WIX"]
    BOOK, REGISTER, LOGIN = g["BOOK"], g["REGISTER"], g["LOGIN"]
    btn, faq, cta, phero, img_tag, page = g["btn"], g["faq"], g["cta"], g["phero"], g["img_tag"], g["page"]
    PAGES, SEO, BLOG = load("pages.json"), load("seo.json"), load("posts.json")
    fill = lambda t: t.replace("{BOOK}", BOOK)
    plain = lambda t: html.unescape(re.sub(r"<[^>]+>", "", t))
    arrow = lambda t: t.replace("→", "").strip()
    built = []

    def out(name, title, desc, body, faqs=()):
        page(name, title, desc, body, faqs)
        built.append("/" + name)

    def it(h):
        """Mango on the last word or two, as in the rest of the design."""
        w = html.escape(h, quote=False).split(" ")
        n = 1 if len(w) < 4 or len(w[-1]) > 7 else 2
        return " ".join(w[:-n]) + ' <span class="it">' + " ".join(w[-n:]) + "</span>" if len(w) > 1 else w[0]

    def dhead(crumb, h1, lead="", note="", cls="", photo=None):
        text = f'''<div class="crumb"><a href="/">Woofland</a> / {crumb}</div>
  <h1 class="display">{h1}</h1>{f'<p class="lead">{lead}</p>' if lead else ""}{f'<p class="dmeta">{note}</p>' if note else ""}'''
        if photo:   # on computers, a photo fills the space beside the words
            text = f'<div>{text}</div><figure><img src="{photo[0]}" alt="{photo[1]}" loading="lazy" decoding="async"></figure>'
        return f'<section class="dhead {cls}"><div class="wrap">{text}</div></section>'

    def cards(cs):
        cell = lambda c: f'''<div class="cell"><div class="k">{html.escape(c[1])}</div><div><h3>{html.escape(arrow(c[2]))}</h3><p>{fill(c[3])}</p></div></div>'''
        n = len(cs)
        return f'<div class="feat g{2 if n in (2, 4) else 3}">' + "".join(map(cell, cs)) + "</div>"

    def render(tokens):
        """Turns the converted content into sections of the new design. Returns (sections html, faqs, closing call to action)."""
        close = None
        if len(tokens) > 3 and tokens[-1][0] == "btn" and tokens[-2][0] == "p":
            if tokens[-3][0] in ("p", "h2", "h3"):
                close, tokens = (plain(tokens[-3][1]), plain(tokens[-2][1])), tokens[:-3]
            else:
                tokens = tokens[:-1]
        secs, cur, eyebrow = [], None, ""
        for t in tokens:
            if t[0] == "eyebrow": eyebrow = t[1]; continue
            if t[0] == "h2":
                cur = {"h": t[1], "e": eyebrow or (t[2] if len(t) > 2 else ""), "b": []}; secs.append(cur); eyebrow = ""; continue
            if cur is not None: cur["b"].append(t)
        html_out, faqs = [], []
        for s in secs:
            if s["h"] == "Find Woofland": continue          # the footer carries these details on every page
            qs = [("x", t[1], fill(t[2])) for t in s["b"] if t[0] == "faq"]
            if qs:
                faqs += qs; html_out.append(faq(qs)); continue
            intro, body, links, box, blocks = [], [], [], [], []
            for t in s["b"]:
                k = t[0]
                if k == "p" and not blocks: (intro if not body and not box else body).append(f"<p>{fill(t[1])}</p>")
                elif k == "p": blocks[-1][1].append(f"<p>{fill(t[1])}</p>")
                elif k == "h3": blocks.append([t[1], []])
                elif k == "card" and t[4] and not t[2]: links.append((arrow(plain(t[3])), fill(t[4])))
                elif k == "card" and t[4] and not t[3]: links.append((arrow(t[2]), fill(t[4])))
                elif k == "card" and t[2] and not t[3] and not t[4]: blocks.append([t[2], []])
                elif k == "card": box.append(t)
                elif k in ("ul", "ol"):
                    x = f"<{k}>" + "".join(f"<li>{fill(i)}</li>" for i in t[1]) + f"</{k}>"
                    (blocks[-1][1] if blocks else body).append(x)
                elif k == "table":
                    r = t[1]
                    body.append('<div class="gtable"><table><thead><tr>' + "".join(f"<th>{c}</th>" for c in r[0]) + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in x) + "</tr>" for x in r[1:]) + "</tbody></table></div>")
                elif k == "tags":
                    tag = lambda x: f'<a href="{x[1]}">{html.escape(x[0])}</a>' if x[1] else f"<span>{html.escape(x[0])}</span>"
                    y = '<div class="gtags">' + "".join(map(tag, t[1])) + "</div>"
                    if blocks and not blocks[-1][1]: blocks.pop()
                    body.append(y)
                elif k == "review":
                    body.append(f'<blockquote class="grev"><p>{html.escape(t[1])}</p><cite>{html.escape(t[2])}, Google review</cite></blockquote>')
                elif k == "note": body.append(f'<div class="note">{fill(t[1])}</div>')
            revs = [b for b in body if b.startswith("<blockquote")]
            body = [b for b in body if not b.startswith("<blockquote")] + ([f'<div class="grevs">{"".join(revs)}</div>'] if revs else [])
            e = f'<div class="eyebrow">{html.escape(s["e"])}</div>' if s["e"] else ""
            x = f'<div class="ghead"><div>{e}<h2 class="display">{it(s["h"])}</h2></div><div class="gintro">{"".join(intro)}</div></div>'
            if box: x += cards(box)
            if blocks: x += '<div class="gblocks">' + "".join(f"<div><h3>{html.escape(arrow(h))}</h3>{''.join(b)}</div>" for h, b in blocks) + "</div>"
            x += "".join(body)
            if links: x += f'<nav class="glinks" aria-label="{html.escape(s["h"])}">' + "".join(f'<a href="{h}">{html.escape(t)}</a>' for t, h in links) + "</nav>"
            html_out.append(f'<section class="gsec"><div class="wrap">{x}</div></section>')
        return "".join(html_out), faqs, close

    # ---------------- LOCAL AND SERVICE PAGES ----------------
    LOCAL = {
        "dog-daycare-north-shore": ("Daycare", "play2", "A Woofland team member playing with dogs on the daycare floor"),
        "dog-daycare-takapuna": ("Takapuna", "space", "Dogs with a Woofland team member in the daycare space"),
        "dog-daycare-albany": ("Albany", "play3", "Happy dogs around a Woofland team member"),
        "dog-daycare-wairau-valley": ("Wairau", "storefront", "The Woofland building on Wairau Road"),
        "dog-daycare-auckland-city": ("City", "play2", "Dogs playing on the Woofland daycare floor"),
        "dog-daycare-and-boarding-auckland": ("Woofland", "space", "Dogs with a Woofland team member in the daycare space"),
        "dog-care-north-shore": ("Care", "play3", "Happy dogs around a Woofland team member"),
        "dog-boarding-auckland": ("Boarding", "lounge2", "Dogs asleep in the home-like lounge"),
        "dog-hotel-auckland": ("Hotel", "suite-4", "Three dogs relaxing in the Alpha Suite"),
        "dog-transport-auckland": ("Woof Van", "arrive", "A dog arriving at Woofland with their owner"),
        "dog-pick-up-and-drop-off-north-shore": ("Woof Van", "arrive", "A dog arriving at Woofland with their owner"),
        "typical-day-at-dog-daycare": ("Daycare", "play3", "Happy dogs around a Woofland team member"),
        "why-woofland-hotel-boarding-is-the-bes": ("Hotel", "lounge2", "Dogs asleep in the home-like lounge"),
    }
    names = {k: next(t[1] for t in PAGES[k] if t[0] == "h1") for k in LOCAL}
    for name, (word, img, alt) in LOCAL.items():
        tk = PAGES[name]
        first = next(i for i, t in enumerate(tk) if t[0] == "h2")
        top, rest = tk[:first], tk[first:]
        if top and top[-1][0] == "eyebrow": rest = [top.pop()] + rest
        get = lambda k: next((t for t in top if t[0] == k), None)
        lead = get("lead") or get("p")
        eb = (get("eyebrow") or ["", "Woofland"])[1]
        second = '<a class="btn line mag" href="/booking-pricing">See pricing <i></i></a>'
        body = phero(html.escape(names[name], quote=False), html.escape(eb), it(names[name]), fill(lead[1]), f"/img/{img}.webp", alt, word, second).replace('class="phero"', 'class="phero guide"', 1)
        trust = get("trust")
        if trust: body += '<div class="gtrust"><div class="wrap">' + "".join(f"<span>{html.escape(x)}</span>" for x in trust[1]) + "</div></div>"
        panel = get("panel")
        extra = ""
        if panel: extra += f'<div class="gpanel"><h2>{html.escape(panel[1])}</h2><ul>' + "".join(f"<li>{html.escape(x)}</li>" for x in panel[2]) + "</ul></div>"
        for t in top:
            if t[0] == "note": extra += f'<div class="note">{fill(t[1]).replace("Simple answer ", "<b>Simple answer.</b> ")}</div>'
            if t[0] == "p" and t is not lead: extra += f'<div class="note">{fill(t[1])}</div>'
        if extra: body += f'<section class="gsec gtop"><div class="wrap">{extra}</div></section>'
        secs, faqs, close = render(rest)
        body += secs + (cta(it(close[0]), close[1]) if close else cta())
        out(name, *SEO["/" + name], body, faqs)

    # ---------------- PRICING ----------------
    day, hotel = g["daycare"], g["hotel"]
    day_prices = day[day.index('<section class="sec" id="pricing"'):]
    day_prices = day_prices[:day_prices.index("</div></section>") + 16].replace('<p class="lead" style="margin:1rem 0 0">Looking for overnight stays? <a class="tlink" href="/dog-boarding#rooms">See hotel prices</a></p>', "").replace("Daycare options", "Dog daycare")
    notes = hotel[hotel.index('<section class="sec" style="padding-top:0" aria-label="Rates and times">'):]
    notes = notes[:notes.index("</div></section>") + 16]
    row = lambda r, own, text: f'''<tr><th scope="row">{r["name"]}<small>{own} &middot; {text}</small></th><td>${r["standard"]}</td><td>${r["regular"]}</td></tr>'''
    R = g["RATES"]
    hotel_prices = f'''<section class="sec" id="hotel-pricing" style="padding-top:0"><div class="wrap">
  <div class="eyebrow">Dog hotel</div><h2 class="display h2" style="margin-top:1rem">Per night, <span class="it">per room.</span></h2>
  <div class="gtable rates"><table><thead><tr><th scope="col">Room</th><th scope="col">Per night</th><th scope="col">Regular daycare dogs<small>{g["REGULAR_SHORT"]}</small></th></tr></thead><tbody>
  {row(R["lounge"], "Pack Lounge", "a caregiver sleeps in the room")}{row(R["pod"], "Paw Pod", "their own quiet space")}{row(R["suite"], "Alpha Suite", "one price for one or two dogs from the same family")}
  <tr><th scope="row">Third dog in the Family Suite<small>on top of the suite price</small></th><td>${R["suite"]["third"]}</td><td>${R["suite"]["thirdRegular"]}</td></tr></tbody></table></div>
  <div class="note"><b>What is a regular daycare dog?</b> {g["REGULAR_FULL"]}</div>
</div></section>'''
    pricing = dhead("Pricing", 'Prices, <span class="it">plain and simple.</span>', "Every daycare and dog hotel price in one place. New dogs start with a free assessment and trial.",
        cls="pr").replace("</div></section>", f'<div class="row">{btn("Book Free Trial")}<a class="btn line mag" href="#quote">Get a hotel quote <i></i></a></div></div></section>') + day_prices + hotel_prices + g["QUOTE"] + notes + cta()
    out("booking-pricing", *SEO["/booking-pricing"], pricing.replace('id="pricing" style="padding-top:0"', 'id="pricing"'))

    # ---------------- LONG WEEKENDS ----------------
    rooms = hotel[hotel.index('<section class="sec" id="rooms">'):]
    rooms = rooms[:rooms.index("</div></section>") + 16]
    def holiday(name, title, lead, when, expect, notes_):
        li = lambda xs: "<ul>" + "".join(f"<li>{x}</li>" for x in xs) + "</ul>"
        body = phero(title, "Long weekend dog hotel", it(title), lead, "/img/suite-4.webp", "Three dogs relaxing in the Alpha Suite", "Holiday", '<a class="btn line mag" href="/dog-boarding#quote">Get a hotel quote <i></i></a>').replace('class="phero"', 'class="phero guide"', 1)
        body += f'''<section class="gsec"><div class="wrap"><div class="gblocks three"><div><h2>Key details</h2>{li(when)}</div><div><h2>What to expect</h2>{"".join(f"<p>{x}</p>" for x in expect)}</div><div><h2>Booking notes</h2>{li(notes_)}</div></div>
  <div class="note"><b>Holiday transport.</b> {g["TRANSPORT_FEE"]} <a href="/dog-boarding#times">See check-in, pick-up and transport details</a>.</div></div></section>'''
        out(name, *SEO["/" + name], body + rooms.replace('id="rooms"', 'id="rooms" style="padding-top:0"') + cta("Going away? <span class=\"it\">Book early.</span>", "New to Woofland? Start with a free assessment and trial, so your dog knows us before the long weekend."))
    holiday("waitangi-dog-hotel-auckland", "Waitangi Weekend Dog Hotel", "If you’re away over the Waitangi Day long weekend and need care for your dog, Woofland offers dog hotel stays with a structured routine, supervised time and clean rest areas.",
        ["Dates covered: Waitangi Day long weekend", "Suitable for dogs comfortable around other dogs", "Supervised during the day", "Structured daily routine", "Clear drop-off and pick-up times"],
        ["Dogs are managed with consistency and structure across the day.", "Numbers are kept controlled so dogs can settle properly, especially over short holiday stays. This is a steady environment designed to reduce unnecessary stress.", "This option suits dogs that do well with routine and group management. Each enquiry is reviewed to make sure the fit is right for the dog and the group."],
        ["Limited spaces for the long weekend", "Availability is confirmed after reviewing your dog’s details and dates", "Bookings are confirmed on a first-in, first-confirmed basis"])
    holiday("easter-dog-hotel-auckland", "Easter Weekend Dog Hotel", "If you need care for your dog over the Easter long weekend, Woofland offers dog hotel stays with a structured daily routine, supervised time and clean rest areas. Spaces are limited for long weekends, and bookings close once capacity is reached.",
        ["Dates covered: Easter weekend", "Suitable for dogs that are comfortable around other dogs", "Supervised during the day", "Set rest periods and consistent routine", "Clear drop-off and pick-up times"],
        ["Dogs stay in a steady, predictable environment.", "No overcrowding, no rotating chaos, no guesswork.", "The focus is on routine, supervision, and dogs settling properly over the stay."],
        ["Spaces are limited", "Bookings are confirmed on a first-in, first-confirmed basis", "Availability depends on dog size, temperament and dates"])

    # ---------------- TERMS, PRIVACY, QUICK READ ----------------
    def legal(name, lead_note):
        tk = PAGES[name]; h1 = next(t[1] for t in tk if t[0] == "h1"); b, li, head = [], [], []
        def flush():
            if li: b.append("<ul>" + "".join(f"<li>{x}</li>" for x in li) + "</ul>"); li.clear()
        started = False
        for t in tk:
            k = t[0]
            if k != "li": flush()
            if k in ("eyebrow", "h1"): continue
            if k == "lead" and not head: head.append(t[1]); continue
            if k == "note": b.append(f'<div class="note">{t[1]}</div>')
            elif k == "lead": b.append(f"<p>{t[1]}</p>")
            elif k == "h2": b.append(f'<h2 class="display">{html.escape(t[1], quote=False)}{f" <small>{html.escape(t[2])}</small>" if len(t) > 2 and t[2] else ""}</h2>')
            elif k == "h3": b.append(f"<h2>{html.escape(t[1], quote=False)}</h2>" if name.startswith("quick") else f"<h3>{html.escape(t[1], quote=False)}</h3>")
            elif k == "p": b.append(f"<p>{t[1]}</p>")
            elif k == "li": li.append(t[1])
            elif k in ("ul", "ol"): b.append(f"<{k}>" + "".join(f"<li>{x}</li>" for x in t[1]) + f"</{k}>")
            elif k == "table": b.append('<div class="gtable"><table>' + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in t[1]) + "</table></div>")
            elif k == "card": b.append(f"<p><strong>{html.escape(t[2])}.</strong> {t[3]}</p>")
            elif k == "faq":
                if not any("dfaq" in x for x in b[-1:]): pass
                b.append(f'<details class="dfaq"><summary>{html.escape(t[1], quote=False)}</summary><div><p>{t[2]}</p></div></details>')
            elif k == "clause":
                sub, ul = [], []
                for s in t[3]:
                    if s[0] == "li": ul.append(s[1]); continue
                    if ul: sub.append("<ul>" + "".join(f"<li>{x}</li>" for x in ul) + "</ul>"); ul = []
                    if s[0] == "h3": sub.append(f"<h3>{html.escape(s[1], quote=False)}</h3>")
                    elif s[0] == "h2": sub.append(f"<h3>{html.escape(s[1], quote=False)}</h3>")
                    elif s[0] in ("p", "note", "lead"): sub.append(f"<p>{s[1]}</p>")
                    elif s[0] in ("ul", "ol"): sub.append(f"<{s[0]}>" + "".join(f"<li>{x}</li>" for x in s[1]) + f"</{s[0]}>")
                    elif s[0] == "table": sub.append('<div class="gtable"><table>' + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in s[1]) + "</table></div>")
                    elif s[0] == "card": sub.append(f"<p><strong>{html.escape(s[2])}</strong> {s[3]}</p>")
                    else: raise ValueError(s)
                if ul: sub.append("<ul>" + "".join(f"<li>{x}</li>" for x in ul) + "</ul>")
                b.append(f'<details><summary><b>{html.escape(t[1])}</b> {html.escape(t[2], quote=False)}</summary><div>{"".join(sub)}</div></details>')
            else: raise ValueError(t)
        flush()
        out(name, *SEO["/" + name], dhead(html.escape(h1, quote=False), it(h1), fill(head[0]) if head else "", lead_note) + f'<section class="doc"><div class="wrap">{"".join(b)}</div></section>')
    legal("terms-conditions", '<a href="/quick-read-terms-conditions">Read the short version</a>')
    legal("privacy-policy", "")
    legal("quick-read-terms-conditions", '<a href="/terms-conditions">Read the full Terms &amp; Conditions</a>')

    # ---------------- CONTACT, LOGIN, REGISTRATION, CAREERS, THANK YOU ----------------
    cell = lambda k, h, p: f'<div class="cell"><div class="k">{k}</div><div><h2>{h}</h2><p>{p}</p></div></div>'
    contact = dhead("Contact", 'Talk to <span class="it">us.</span>', "Questions about daycare, a hotel stay or your dog’s first visit? Call, email or come and see us by appointment.") + f'''
<section class="gsec gtop"><div class="wrap"><div class="feat g2 contact-details">
  {cell("Call", g["PHONE"], "Monday to Friday, 7 am to 7 pm.")}{cell("Email", g["EMAIL"], "Tell us your dog’s name, breed and age, and what you need. It helps us give you a proper answer.")}
  {cell("Visit", f'<a href="{g["DIRECTIONS"]}">137 Wairau Road, Wairau Valley</a>', "Auckland 0627. Weekend tours are pre-scheduled. Please contact us to check available tour times and book your place.")}{cell("Opening hours", "Daycare: 7 am to 7 pm", f'{g["HOURS"]}. {g["WEEKEND"]}.')}
</div><div class="row">{btn("Book Free Trial")}<a class="btn line mag" href="{g["GMAPS"]}">See us on Google <i></i></a></div></div></section>'''
    if WIX: contact += CONTACT_FORM
    out("contact-woofland", *SEO["/contact-woofland"], contact + cta())
    portal = "https://portal.junglechief.com/Account/Login?ReturnUrl=%2F"
    login = dhead("Client login", 'Woofland <span class="it">client portal.</span>', "Book daycare and hotel stays, and keep your dog’s details up to date.") + f'''
<section class="gsec gtop"><div class="wrap"><div class="feat g2 gdoors">
  <div class="cell"><div class="k">Registered clients</div><div><h2>Already part of the family?</h2><p>Log in to manage bookings and update your details.</p><a class="btn" href="{portal}">Go to portal <i></i></a></div></div>
  <div class="cell"><div class="k">New clients</div><div><h2>New to Woofland?</h2><p>Start with a free assessment and trial. Once your dog has passed, register and you can book online.</p><div class="row">{btn("Book Free Trial")}<a class="btn line" href="/new-dog-registration">Register your dog <i></i></a></div></div></div>
</div></div></section>'''
    out("client-login", *SEO["/client-login"], login)
    form = "https://forms.wix.com/r/7184385906244059142"
    reg = dhead("Registration", 'Register <span class="it">your dog.</span>', "For dogs who have passed their free assessment and trial. It takes a few minutes.") + f'''
<section class="gsec gtop"><div class="wrap"><div class="row gformbtn"><a class="btn" href="{form}">Open the registration form <i></i></a></div>
  <iframe class="gform" src="{form}" title="Woofland client registration form" loading="lazy"></iframe></div></section>'''
    if WIX:                                  # the form itself needs Wix behind it (wix/src/pages/api/dog-registration.ts); the preview copy keeps the plain Wix form
        with open(os.path.join(HERE, "content", "registration.html"), encoding="utf-8") as f: reg = f.read()
    out("new-dog-registration", *SEO["/new-dog-registration"], reg)
    mail = "mailto:careers@woofland.co.nz?subject=Working%20at%20Woofland"
    jobs = "".join(f'<li><h3>{t}</h3><span>Position filled</span></li>' for t in ("Dog Handler", "In-House Dog Handler", "In-House Dog Daycare Manager", "Canine Transport Specialist"))
    careers = phero("Careers", "Careers", 'Join the <span class="it">Woofland team.</span>', "At Woofland, we know that working with dogs is more than just a job. If you’re dedicated to exceptional care and want to be part of a team that truly makes a difference to dogs and their owners, we’d like to hear from you.", "/img/play3.webp", "A Woofland team member with happy dogs", "Careers", "", ("Send us your CV", mail)).replace('class="phero"', 'class="phero guide"', 1) + f'''
<section class="gsec"><div class="wrap"><div class="ghead"><div><h2 class="display">Our <span class="it">positions.</span></h2></div><div class="gintro"><p>These roles are filled at the moment. If you think you’re a good fit for Woofland, we’d still like to hear from you.</p></div></div>
  <ul class="jobs">{jobs}<li class="open"><div><h3>Think you’re a good fit?</h3><p>Please contact us. Tell us a little about yourself and your experience with dogs, and attach your CV if you have one.</p></div><a class="btn dark" href="{mail}">Contact us <i></i></a></li></ul></div></section>
<section class="gsec"><div class="wrap"><div class="ghead"><div><h2 class="display">What we <span class="it">look for.</span></h2></div><div class="gintro"><p>Email your CV and a short cover letter to <a href="{mail}">careers@woofland.co.nz</a>. Tell us about your experience and why you’d be a great fit.</p></div></div>
  <div class="feat g3 career-qualities">{cell("Care", "A genuine love for dogs", "And a real commitment to their care and wellbeing, with dogs of every size.")}{cell("Attention", "Calm, watchful handling", "You notice behaviour and comfort, and act early.")}{cell("Teamwork", "Reliable and positive", "Clear communication with the team and with dog owners. Previous dog care experience helps, but it isn’t essential.")}</div>
  <div class="note"><b>You’ll need</b> the right to work in New Zealand. Roles that involve transport also need a full driver’s licence and a clean driving record.</div></div></section>'''
    out("careers", "Careers | Woofland Dog Daycare & Hotel", "Looking for a career in dog care? Our current roles are filled, but if you think you're a good fit for our North Shore team, we'd like to hear from you.", careers)
    thanks = dhead("Thank you", 'Thank you for <span class="it">reaching out!</span>', "We’ve received your request and one of our team members will get back to you shortly.") + f'<section class="gsec gtop"><div class="wrap"><div class="row"><a class="btn" href="/">Back to the home page <i></i></a><a class="btn line" href="https://www.instagram.com/wooflandnz/">See the pack on Instagram <i></i></a></div></div></section>'
    for n in ("thanks-gads", "thanks-for-submitting-assesment"):
        out(n, "Thank you | Woofland Dog Daycare & Hotel", "Thanks for your submission. We'll be in touch soon.", thanks)

    if WIX:   # pages that only exist on the Wix website
        out("booking-calendar/dog-assessment-trial-session", "Book a Free Dog Assessment & Trial | Woofland Auckland",
            "Choose a time for your dog’s free assessment and trial at Woofland, 137 Wairau Road, Wairau Valley, Auckland. Book online in a few minutes.", booking_page(dhead, g))
        out("daycare-voucher", "Your Daycare Voucher | Woofland", "Choose a daycare day at Woofland and use your voucher.", voucher_page(dhead))   # for clients, from our email: not in the menu or on Google
        page("404", "Page not found | Woofland Dog Daycare & Hotel", "This page has moved or no longer exists.", dhead("Page not found", 'This page has <span class="it">wandered off.</span>', "It may have moved or no longer exists. These are the pages people look for most.") +
            '<section class="gsec gtop"><div class="wrap"><nav class="glinks" aria-label="Popular pages"><a href="/dog-daycare">Dog daycare</a><a href="/dog-boarding">Dog hotel</a><a href="/booking-pricing">Prices</a><a href="' + BOOK + '">Book a free trial</a><a href="/client-login">Client login</a><a href="/contact-woofland">Contact us</a></nav></div></section>' + cta())

    # ---------------- BLOG ----------------
    media = lambda i: i.split("/media/")[-1]
    def wix(i, w, h=None, fit=False):
        i = media(i)
        return f"https://static.wixstatic.com/media/{i}/v1/{'fit' if fit else 'fill'}/w_{w},h_{h or w},al_c,q_82,enc_avif,quality_auto/{i}"
    posts, cats = BLOG["posts"], {c[0]: (c[1], c[2]) for c in BLOG["categories"] if c[3]}
    nice = lambda s: (lambda d: f"{d.day} {d:%B %Y}")(datetime.datetime.fromisoformat(s.replace("Z", "+00:00")) + datetime.timedelta(hours=12))
    LINKS = {"/assesment-free-trial-booking": BOOK, "/free-trial-doggy-daycare-session": BOOK, "/book-online": BOOK, "/dog-boarding-registration": BOOK}
    def url(h):
        h = html.unescape(h).strip()
        m = re.match(r"(?:https?://)?(?:www\.)?woofland\.co\.nz(/.*)?$", h)
        if m: h = m.group(1) or "/"
        return html.escape(LINKS.get(h.split("?")[0].rstrip("/"), h))
    def body_of(p):
        h, first = p["html"], []
        def fig(m):
            a = dict(re.findall(r'data-(\w+)="([^"]*)"', m.group(1))); cap = m.group(2)
            if "video" in a:
                v = re.search(r"(?:v=|shorts/|youtu\.be/)([\w-]{11})", a["video"])
                tall = " tall" if "shorts" in a["video"] else ""
                t = plain(cap) or p["title"]
                return f'<figure class="gvid{tall}"><iframe src="https://www.youtube-nocookie.com/embed/{v.group(1)}" title="{html.escape(t)}" loading="lazy" allow="encrypted-media; picture-in-picture" allowfullscreen></iframe>{cap}</figure>' if v else ""
            i = media(a["img"])
            if not first and p.get("cover") and i == media(p["cover"]): first.append(1); return ""   # already shown as the cover
            first.append(1)
            w, hh = int(a.get("w") or 1200), int(a.get("h") or 900); s = min(1, 1200 / max(w, hh)); w, hh = round(w * s), round(hh * s)
            im = f'<img src="{wix(i, w, hh, True)}" width="{w}" height="{hh}" alt="{a.get("alt") or html.escape(plain(cap))}" loading="lazy">'
            if a.get("link"): im = f'<a href="{url(a["link"])}">{im}</a>'
            return f'<figure{" class=\"tall\"" if hh > w else ""}>{im}{cap}</figure>'
        h = re.sub(r"<figure ([^>]*)>(.*?)</figure>", fig, h, flags=re.S)
        h = re.sub(r'href="([^"]*)"', lambda m: f'href="{url(m.group(1))}"', h)
        h = h.replace("<table>", '<div class="gtable"><table>').replace("</table>", "</table></div>")
        lv = [1]                                            # headings step down one level at a time
        def hd(m):
            if m.group(1): return f"</h{lv[-1]}>"
            lv.append(min(int(m.group(2)), lv[-1] + 1)); return f"<h{lv[-1]}>"
        h = re.sub(r"<(/?)h([2-4])>", hd, h)
        h = re.sub("[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D]+ ?", "", h)
        return re.sub(r'(<a class="btn"[^>]*>)(.*?)</a>', r"\1\2 <i></i></a>", h)
    def card(slug, eager=False):
        p = posts[slug]; c = next((cats[i][0] for i in p["cats"] or [] if i in cats), "Woofland")
        return f'''<article class="bcard"><a href="/post/{slug}"><img src="{wix(p["cover"], 720, 405)}" width="720" height="405" alt=""{"" if eager else ' loading="lazy"'}><span class="k">{html.escape(c)}</span><h2>{html.escape(p["title"], quote=False)}</h2><p>{html.escape(p["excerpt"] or "", quote=False)}</p><time datetime="{p["first"][:10]}">{nice(p["first"])}</time></a></article>'''
    order = sorted(posts, key=lambda s: posts[s]["first"], reverse=True)
    chips = lambda on: '<nav class="glinks bcats" aria-label="Blog topics">' + "".join(f'<a href="{h}"{" aria-current=\"page\"" if h == on else ""}>{html.escape(t)}</a>' for h, t in [("/blog", "All posts")] + [("/blog/categories/" + s, l) for l, s in cats.values()]) + "</nav>"
    def index(name, h1, lead, slugs, title, desc):
        out(name, title, desc, dhead("Blog", h1, lead) + f'<section class="gsec gtop"><div class="wrap">{chips("/" + name)}<div class="bgrid">{"".join(card(s, i < 3) for i, s in enumerate(slugs))}</div></div></section>' + cta())
    index("blog", 'The Woofland <span class="it">blog.</span>', "Practical dog care tips, health notes and stories from our daycare and dog hotel.", order, *SEO["/blog"])
    for cid, (label, slug) in cats.items():
        ss = [s for s in order if cid in (posts[s]["cats"] or [])]
        index("blog/categories/" + slug, it(label), "", ss, f"{label} | Woofland Blog", f"Woofland blog posts about {label.lower()}, from our dog daycare and hotel in Auckland.")
    for i, slug in enumerate(order):
        p = posts[slug]; title, desc = SEO["/post/" + slug]; desc = desc or p["excerpt"]
        near = [s for s in order if s != slug and set(posts[s]["cats"] or []) & set(p["cats"] or [])]
        near = (near + [s for s in order if s != slug and s not in near])[:3]
        c = next((cats[x] for x in p["cats"] or [] if x in cats), None)
        cw, ch = p["cw"] or 1200, p["ch"] or 800
        meta = {"@context": "https://schema.org", "@type": "BlogPosting", "headline": p["title"], "description": desc, "image": wix(p["cover"], 1200, 630), "datePublished": p["first"], "dateModified": p["last"], "mainEntityOfPage": LIVE + "/post/" + slug,
                "author": {"@type": "Organization", "name": "Woofland Dog Daycare & Hotel", "url": LIVE + "/"}, "publisher": {"@id": LIVE + "/#business"}}
        body = f'''<article class="post"><header class="dhead"><div class="wrap"><div class="crumb"><a href="/">Woofland</a> / <a href="/blog">Blog</a>{f' / <a href="/blog/categories/{c[1]}">{html.escape(c[0])}</a>' if c else ""}</div>
  <h1 class="display">{html.escape(p["title"], quote=False)}</h1><p class="dmeta"><time datetime="{p["first"][:10]}">{nice(p["first"])}</time> &middot; {p["min"] or 1} min read</p></div></header>
  <div class="wrap"><img class="cover" src="{wix(p["cover"], 1280, 720)}" width="1280" height="720" alt="{html.escape(p["calt"] or "")}" fetchpriority="high"></div>
  <div class="wrap pbody">{body_of(p)}</div></article>
<script type="application/ld+json">{json.dumps(meta, ensure_ascii=False).replace("</", "<\\/")}</script>
<section class="gsec"><div class="wrap"><div class="ghead"><div><h2 class="display">Keep <span class="it">reading.</span></h2></div></div><div class="bgrid">{"".join(map(card, near))}</div></div></section>''' + cta()
        out("post/" + slug, title, desc, body)
        f = os.path.join(OUT, "post", slug + ".html"); d = open(f).read()
        d = d.replace(f'content="{SITE}/img/share.jpg"', f'content="{html.escape(wix(p["cover"], 1200, 630))}"').replace('<meta property="og:type" content="website">', '<meta property="og:type" content="article">', 1)
        open(f, "w").write(d)

    if WIX:   # the Wix website shows posts straight from the Wix blog: these are the frames and the ready-made cards
        frame = f'''<article class="post"><header class="dhead"><div class="wrap"><div class="crumb"><a href="/">Woofland</a> / <a href="/blog">Blog</a>%%CAT%%</div>
  <h1 class="display">%%TITLE%%</h1><p class="dmeta"><time datetime="%%ISO%%">%%DATE%%</time> &middot; %%MIN%% min read</p></div></header>
  <div class="wrap">%%COVER%%</div>
  <div class="wrap pbody">%%BODY%%</div></article>
<section class="gsec"><div class="wrap"><div class="ghead"><div><h2 class="display">Keep <span class="it">reading.</span></h2></div></div><div class="bgrid">%%NEAR%%</div></div></section>''' + cta()
        page("_post", "%%TITLE%%", "%%DESC%%", frame)
        page("_category", "%%LABEL%% | Woofland Blog", "Woofland blog posts about %%LOWER%%, from our dog daycare and hotel in Auckland.", dhead("Blog", '<span class="it">%%LABEL%%</span>') + f'<section class="gsec gtop"><div class="wrap">{chips("")}<div class="bgrid"></div></div></section>' + cta())
        json.dump({"posts": {s: {"last": posts[s]["last"], "first": posts[s]["first"], "card": card(s)} for s in order}, "categories": {cid: {"label": l, "slug": sl} for cid, (l, sl) in cats.items()}}, open(os.path.join(OUT, "blog.json"), "w"), ensure_ascii=False)

    # ---------------- OLD ADDRESSES ----------------
    HOME = {"/free-trial-doggy-daycare-session": BOOK, "/book-online": BOOK, "/assesment-free-trial-booking": BOOK, "/dog-boarding-registration": "/new-dog-registration", "/service-page/dog-assessment-trial-session": BOOK,
        "/dog-boarding-farm-stay": "/dog-boarding", "/dog-daycare-auckland": "/dog-daycare",
        # offers that have ended
        "/takapuna-dog-day-out": "/dog-daycare-takapuna", "/brownsbay-dog-day-out-daycare": "/dog-daycare-north-shore", "/valentines-day-dog-daycare-offer": "/booking-pricing", "/international-dog-day-spca": "/booking-pricing", "/exclusive-offer-for-current-clients": "/booking-pricing", "/woofland-gold-ticket": "/booking-pricing", "/tc-freenewyeargiftdaycaresession": "/terms-conditions", "/newyearpresentform": "/booking-pricing",
        # job adverts written for the old Riverhead site
        "/caninetransportspecialist": "/careers", "/in-housedogdaycaremanager": "/careers", "/in-housedoghandler": "/careers", "/regulardoghandler": "/careers", "/jobapplication": "/careers",
        "/event-list": "/", "/events": "/", "/event-details/halloween-at-woofland-dog-costume-competition-2026": "/", "/event-details/meet-woofland-at-barking-mad-takapuna-2026": "/", "/file-share": "/", "/members": "/client-login", "/my-account": "/client-login", "/my-bookings": "/client-login", "/blog/categories/daycare": "/blog/categories/dog-daycare",
        # first preview of the new design
        "/dog-hotel": "/dog-boarding", "/farm-adventure": "/dog-farm-adventure-auckland", "/dog-osteopathy": "/dog-osteopathy-mobility-support", "/about": "/about-woofland"}
    all_pages = ["/", "/dog-daycare", "/dog-boarding", "/dog-farm-adventure-auckland", "/dog-osteopathy-mobility-support", "/about-woofland"] + built
    json.dump({"pages": all_pages, "moved": HOME}, open(os.path.join(OUT, "routes.json"), "w"), indent=1)
    hidden = {"/thanks-gads", "/thanks-for-submitting-assesment"}
    with open(os.path.join(OUT, "sitemap.xml"), "w") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(f"<url><loc>{LIVE}{p}</loc></url>\n" for p in all_pages if p not in hidden) + "</urlset>\n")
    print("more pages:", len(built))
