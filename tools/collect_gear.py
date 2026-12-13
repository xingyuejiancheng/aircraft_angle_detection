"""Collect NASA reference previews with source metadata for manual review only."""

import concurrent.futures
import json
from pathlib import Path
import urllib.request

root = Path("data/nasa")
root.mkdir(parents=True, exist_ok=True)


def get(url):
    with urllib.request.urlopen(url, timeout=18) as response:
        return response.read()


def fetch(item):
    key = item["data"][0]["nasa_id"]
    if Path(key).name != key:
        raise ValueError(key)
    try:
        url = next(link["href"] for link in item["links"] if link["rel"] == "preview")
        image = get(url)
        if image.startswith(b"\xff\xd8"):
            (root / (key + ".jpg")).write_bytes(image)
            (root / (key + ".json")).write_text(json.dumps(item, indent=2))
    except (OSError, StopIteration, KeyError) as err:
        print(key, err)


if __name__ == "__main__":
    for term in ("nose%20landing%20gear", "aircraft%20tire"):
        items = json.loads(
            get("https://images-api.nasa.gov/search?q=" + term + "&media_type=image")
        )["collection"]["items"]
        with concurrent.futures.ThreadPoolExecutor(5) as pool:
            list(pool.map(fetch, items[:24]))
    print(len(list(root.glob("*.jpg"))), "previews")
