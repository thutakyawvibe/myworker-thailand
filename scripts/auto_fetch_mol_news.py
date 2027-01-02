"""Automated Thai Ministry of Labour / DOE / PRD Migrant Worker News Fetcher for myworkerthailand.com."""
import datetime
import hashlib
import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

NEWS_PATH = Path(__file__).resolve().parent.parent / "official_news.json"

RSS_FEEDS = [
    ("Thai MOL / DOE News", "https://news.google.com/rss/search?q=%E0%B8%81%E0%B8%A3%E0%B8%A1%E0%B8%81%E0%B8%B2%E0%B8%A3%E0%B8%88%E0%B8%B1%E0%B8%94%E0%B8%AB%E0%B8%B2%E0%B8%87%E0%B8%B2%E0%B8%99+%E0%B9%81%E0%B8%A3%E0%B8%87%E0%B8%87%E0%B8%B2%E0%B8%99%E0%B8%95%E0%B9%88%E0%B8%B2%E0%B8%87%E0%B8%94%E0%B9%89%E0%B8%B2%E0%B8%A7&hl=th&gl=TH&ceid=TH:th"),
    ("Thailand Labour English", "https://news.google.com/rss/search?q=Thailand+Ministry+of+Labour+Myanmar+migrant+workers+work+permit&hl=en-US&gl=TH&ceid=TH:en"),
]

KEYWORDS = re.compile(
    r"แรงงานต่างด้าว|ใบอนุญาตทำงาน|กรมการจัดหางาน|เมียนมา|ต่ออายุ|work permit|myanmar.*worker|migrant.*thailand|ministry of labour",
    re.I,
)


def main():
    if not NEWS_PATH.exists():
        return
    data = json.loads(NEWS_PATH.read_text(encoding="utf-8"))
    items = data.get("items", [])
    existing_ids = {x.get("id") for x in items}
    existing_urls = {x.get("sourceUrl") for x in items}
    added = 0
    today = datetime.date.today().isoformat()

    for source_name, feed_url in RSS_FEEDS:
        try:
            req = urllib.request.Request(feed_url, headers={"User-Agent": "Mozilla/5.0"})
            xml_bytes = urllib.request.urlopen(req, timeout=20).read()
            root = ET.fromstring(xml_bytes)
            for item in root.findall(".//item")[:15]:
                title = (item.findtext("title") or "").strip()
                link = (item.findtext("link") or "").strip()
                if not title or not link or link in existing_urls:
                    continue
                if not KEYWORDS.search(title):
                    continue
                nid = "auto-" + hashlib.sha1(title.encode("utf-8")).hexdigest()[:12]
                if nid in existing_ids:
                    continue
                items.insert(0, {
                    "id": nid,
                    "date": today,
                    "category": "official_update",
                    "sourceName": source_name,
                    "sourceUrl": link,
                    "titleMy": f"📰 ထိုင်းအလုပ်သမားသတင်း — {title}",
                    "summaryMy": "ထိုင်းအလုပ်သမားဝန်ကြီးဌာန / တရားဝင်သတင်းရင်းမြစ်မှ အလိုအလျောက်စုစည်းထားသော သတင်းအသစ်ဖြစ်ပါသည်။ အသေးစိတ်ကို မူရင်းလင့်ခ်တွင် ဖတ်ရှုပြီး eworkpermit.doe.go.th တွင် စစ်ဆေးပါ။",
                    "titleEn": title,
                    "summaryEn": "Automatically aggregated official Thailand migrant labour update. Verify details via the source link and eworkpermit.doe.go.th.",
                    "titleTh": title,
                    "summaryTh": "อัปเดตข่าวแรงงานต่างด้าวอัตโนมัติ กรุณาตรวจสอบรายละเอียดจากลิงก์ต้นทางและระบบ eworkpermit.doe.go.th",
                })
                existing_ids.add(nid)
                existing_urls.add(link)
                added += 1
                if added >= 3:
                    break
        except Exception as e:
            print("FEED_WARN:", source_name, e)

    if added > 0:
        data["updatedAt"] = today
        data["items"] = items[:25]
        NEWS_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"ADDED {added} new official labour items.")
        # Auto-broadcast newest item(s) to @MyWorkerThailand Telegram Channel with Forward-Ready Viral Footer
        for new_item in items[:added]:
            try:
                msg = (
                    f"🇹🇭🇲🇲 <b>MyWorker Thailand — တရားဝင် အလုပ်သမားသတင်းအသစ် ({today})</b>\n\n"
                    f"📰 {new_item['titleEn']}\n\n"
                    f"📌 {new_item['summaryMy']}\n\n"
                    f"🌐 ဝဘ်ဆိုက်တွင် ဖတ်ရန်: https://myworkerthailand.com/#news\n"
                    f"🤖 24/7 မေးမြန်းရန်: @MyWorkerThailandBot\n\n"
                    f"📢 ထိုင်းရောက်မိတ်ဆွေများသိအောင် Forward မျှဝေပေးပါ 👉 @MyWorkerThailand"
                )
                payload = json.dumps({"key": "ttk2027", "text": msg}).encode("utf-8")
                req = urllib.request.Request(
                    "https://ttkdhamma.com/api/broadcast-myworker-news",
                    data=payload,
                    headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"},
                    method="POST",
                )
                urllib.request.urlopen(req, timeout=15).read()
                print("TG_BROADCAST_OK:", new_item["id"])
            except Exception as e:
                print("TG_BROADCAST_WARN:", e)
    else:
        print("No new items to add.")


if __name__ == "__main__":
    main()
