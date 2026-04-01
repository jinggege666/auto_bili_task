import requests
from typing import List, Dict

class BiliBiliFavListFetcher:
    def __init__(self, cookie: str):
        self.cookie = cookie
        self.base_url = "https://api.bilibili.com/x/v3/fav/resource/list"
        self.headers = {
            "Cookie": self.cookie,
            "User-Agent": "Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:136.0) Gecko/20100101 Firefox/136.0"
        }

    def fetch_bvlist(self, media_id: str, ps: int = 40, pn: int = 1) -> List[Dict[str, str]]:
        url = f"{self.base_url}?media_id={media_id}&ps={ps}&pn={pn}"
        html = requests.get(url=url, headers=self.headers)
        html.raise_for_status()
        html_json = html.json()
        bvlist = []
        if (
            "data" in html_json and
            "medias" in html_json["data"] and
            html_json["data"].get("info") is not None
        ):
            medias = html_json["data"]["medias"]
            for media in medias:
                bvid = media.get("bvid")
                aid = media.get("id")
                if bvid and aid:
                    bvlist.append({"bvid": bvid, "aid": aid})
        return bvlist

# 用法示例：
if __name__ == "__main__":
    cookie = ""
    media_id = ""  # 替换为你的media_id
    fetcher = BiliBiliFavListFetcher(cookie)
    bvlist = fetcher.fetch_bvlist(media_id)
    print(f"bvlist = {bvlist}")

