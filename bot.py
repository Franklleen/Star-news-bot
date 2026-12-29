import html, json, os, re, time, urllib.parse, urllib.request
import xml.etree.ElementTree as ET

TOKEN, CHANNEL = os.environ["BOT_TOKEN"], os.environ["CHANNEL"]
FEEDS = ["https://feeds.bbci.co.uk/news/world/rss.xml",
         "https://feeds.bbci.co.uk/sport/rss.xml",
         "https://feeds.bbci.co.uk/news/business/rss.xml",
         "https://feeds.bbci.co.uk/news/technology/rss.xml",
         "https://www.tmz.com/rss.xml",
         "https://variety.com/feed/"]
def get(url, data=None):
    req = urllib.request.Request(url, data, {"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.read()

def api(method, **p):
    get(f"https://api.telegram.org/bot{TOKEN}/{method}", urllib.parse.urlencode(p).encode())

def uk(text):
    try:
        q = urllib.parse.urlencode({"client": "gtx", "sl": "auto", "tl": "uk", "dt": "t", "q": text})
        data = json.loads(get("https://translate.googleapis.com/translate_a/single?" + q))
        return "".join(x[0] for x in data[0])
    except Exception:
        return text

def image(link):
    try:
        page = get(link).decode("utf-8", "ignore")
        m = re.search(r'<meta[^>]+og:image"[^>]+content="([^"]+)"', page)
        return html.unescape(m.group(1)) if m else ""
    except Exception:
        return ""

first = not os.path.exists("seen.json")
seen = [] if first else json.load(open("seen.json"))
new = []
for url in FEEDS:
    try:
        for i in ET.fromstring(get(url).strip()).findall("./channel/item")[:5]:
            link = i.findtext("link")
            if link not in seen:
                desc = html.unescape(re.sub("<[^>]+>", "", i.findtext("description") or ""))
                new.append((i.findtext("title"), link, desc.strip()[:350]))
    except Exception as e:
        print("Не читається:", url, e)

if first:
    seen += [x[1] for x in new[2:]]
    new = new[:2]

for title, link, desc in new[:5]:
    text = (f"<b>{html.escape(uk(title)[:200].upper())}</b>\n\n"
            f"{html.escape(uk(desc)[:600])}\n\n"
            f'<a href="{html.escape(link)}">Читати повністю</a>')
    try:
        try:
            api("sendPhoto", chat_id=CHANNEL, photo=image(link), caption=text, parse_mode="HTML")
        except Exception:
            api("sendMessage", chat_id=CHANNEL, text=text, parse_mode="HTML")
        seen.append(link)
        time.sleep(3)
    except Exception as e:
        print("Не надіслано:", e)

json.dump(seen[-500:], open("seen.json", "w"))
