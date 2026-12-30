"""Builds the Wix website project in wix/ from the same source as the preview.

    python3 src/build_wix.py        writes the pages, photos and styles into wix/ (public/, src/generated/, src/pages/)
    cd wix && npm ci && npx astro build        makes the release that is uploaded to Wix

Pages keep the web addresses of the old website. Blog posts are read from the Wix blog when a page is opened (wix/src/lib/blog.ts).
"""
import json, os, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); WIX = os.path.join(ROOT, "wix")
GEN, PAGES = os.path.join(WIX, "src", "generated"), os.path.join(WIX, "src", "pages")
KEEP = {"google-rating.json.ts", "index.html"}

tmp = tempfile.mkdtemp()
subprocess.run([sys.executable, os.path.join(HERE, "build.py")], check=True, env={**os.environ, "WOOFLAND_TARGET": "wix", "WOOFLAND_OUT": tmp})
shutil.rmtree(GEN, ignore_errors=True); shutil.rmtree(os.path.join(WIX, "public"), ignore_errors=True)
os.makedirs(os.path.join(GEN, "html"))

listing = os.path.join(PAGES, "_generated.txt")          # remove the page files of the previous build, never the hand-written ones
if os.path.exists(listing):
    for f in open(listing).read().split("\n"):
        if f and os.path.exists(os.path.join(PAGES, f)): os.remove(os.path.join(PAGES, f))

MEDIA = {"farm": "farm.jpg", "founders": "founders.jpg", "ryan": "ryan.jpg"}
made = []
for d, _, files in os.walk(tmp):
    for f in files:
        if not f.endswith(".html"): continue
        name = os.path.relpath(os.path.join(d, f), tmp)[:-5]
        doc = open(os.path.join(d, f)).read()
        for a, b in MEDIA.items(): doc = doc.replace(f'"/media/{a}"', f'"/media/{b}"')
        out = os.path.join(GEN, "html", name + ".html"); os.makedirs(os.path.dirname(out), exist_ok=True); open(out, "w").write(doc)
        if name.startswith(("post/", "blog/", "_")) or name == "blog": continue          # served by the live blog pages
        up = "../" * name.count("/")
        page = os.path.join(PAGES, name + ".astro"); os.makedirs(os.path.dirname(page), exist_ok=True)
        open(page, "w").write(f"---\nimport Doc from '{up or './'}{'../' if not up else '../'}layouts/Doc.astro';\nimport doc from '{up or './'}../generated/html/{name}.html?raw';\n---\n<Doc doc={{doc}} />\n".replace("'./../", "'../"))
        made.append(name + ".astro")
open(listing, "w").write("\n".join(sorted(made)))
shutil.copy(os.path.join(tmp, "blog.json"), GEN)
routes = json.load(open(os.path.join(tmp, "routes.json")))
json.dump(routes, open(os.path.join(GEN, "routes.json"), "w"), indent=1)

pub = os.path.join(WIX, "public")
for d in ("img", "assets"): shutil.copytree(os.path.join(ROOT, d), os.path.join(pub, d))
for f in ("corridor", "d5", "d8nb", "daycare2", "hero1", "hero1-m", "lounge"): os.remove(os.path.join(pub, "img", f + ".webp"))      # no page uses these; check-release.mjs would stop the build if one did
os.makedirs(os.path.join(pub, "media"))
for a, b in MEDIA.items(): shutil.copy(os.path.join(ROOT, "media", a), os.path.join(pub, "media", b))
with open(os.path.join(pub, "_headers"), "w") as f:          # photos and fonts rarely change, so browsers may keep them
    f.write("".join(f"{path}\n  Cache-Control: public, max-age={age}\n" for path, age in (("/img/*", 604800), ("/media/*", 604800), ("/assets/fonts/*", 31536000))))
shutil.rmtree(tmp)
print("wix pages:", len(made), "| old addresses:", len(routes["moved"]))
