"""Read ticket stock from TME's public product page and save it to count.json.

The goal is 8 tickets in total, of any type. TME lists a stock of 8 on each type
(virtual, GA, VIP). If all three numbers match, they are treated as one shared
pool of 8; if they differ, each type is selling separately and sales are added
up. On any problem the last good count is kept.
"""
import datetime, json, re, sys, urllib.request

URL = "https://themodelexperience.com/products/la-fashion-week-festival-gracious-chia-3-13-27"
VARIANTS = {"virtual": 50490484654235, "ga": 50490484687003, "vip": 50490484719771}
START, GOAL, RECHECK_HOURS = 8, 8, 6


def parse(html):
    stock = {}
    for name, vid in VARIANTS.items():
        # Stay inside this ticket type: stop before the next variant's "id".
        m = re.search(r'"id":%d,(?:(?!"id":\d).)*?"inventory_quantity":(-?\d+)' % vid, html, re.S)
        if not m:
            raise ValueError(f"no stock number found for {name}")
        stock[name] = int(m.group(1))
    return stock


def count(stock):
    left = list(stock.values())
    if len(set(left)) == 1:
        sold = START - left[0]
    else:
        sold = sum(START - n for n in left)
    sold = max(0, sold)
    return {"sold": sold, "left": max(0, GOAL - sold), "stock": stock}


def main():
    req = urllib.request.Request(URL, headers={"User-Agent": "ticket-count-bot/1.0 (automated stock check)"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            new = count(parse(r.read().decode("utf-8", "replace")))
    except Exception as e:
        sys.exit(f"Check failed, keeping the last count: {e}")
    now = datetime.datetime.now(datetime.timezone.utc)
    print("Read from TME:", new)
    try:
        old = json.load(open("count.json"))
        age = now - datetime.datetime.fromisoformat(old["checked"].replace("Z", "+00:00"))
        if old["stock"] == new["stock"] and age < datetime.timedelta(hours=RECHECK_HOURS):
            return print("No change.")
    except (OSError, KeyError, ValueError):
        pass
    new["checked"] = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    with open("count.json", "w") as f:
        json.dump(new, f)


if __name__ == "__main__":
    main()
