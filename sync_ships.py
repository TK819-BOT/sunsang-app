import json
import re
import requests
from bs4 import BeautifulSoup

def fetch_all_ships():
    headers = {"User-Agent": "Mozilla/5.0"}
    url = "https://www.sunsang24.com/"
    res = requests.get(url, headers=headers, timeout=20)
    soup = BeautifulSoup(res.text, "html.parser")

    port_map = {}

    # 선상24 페이지 내 모든 선사 서브도메인 링크(*.sunsang24.com) 탐색
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        m = re.match(r"https?://([a-zA-Z0-9_-]+)\.sunsang24\.com/?", href)
        if not m:
            continue
        sub = m.group(1).lower()
        if sub in ("www", "m", "admin", "api"):
            continue

        clean_url = f"https://{sub}.sunsang24.com/"
        text = " ".join(a.get_text(" ", strip=True).split())
        parent_text = " ".join(a.parent.get_text(" ", strip=True).split()) if a.parent else text

        # 항구명 추출 (예: '태안 영목항', '보령 오천항', '고성 대진항' 등 '~항' 또는 '~포구')
        port_match = re.search(r"([가-힣]{2,4}\s?[가-힣]{2,6}(?:항|포구|부두))", parent_text)
        port_name = port_match.group(1) if port_match else "기타 항구"

        # 배 이름 추출
        ship_name = text if (text and len(text) <= 25) else sub

        port_map.setdefault(port_name, [])
        if not any(s["url"] == clean_url for s in port_map[port_name]):
            port_map[port_name].append({"name": ship_name, "url": clean_url})

    # 항구별 가나다순 정렬
    sorted_map = {k: sorted(port_map[k], key=lambda x: x["name"]) for k in sorted(port_map.keys())}

    with open("ships.json", "w", encoding="utf-8") as f:
        json.dump(sorted_map, f, ensure_ascii=False, indent=2)

    print(f"총 {len(sorted_map)}개 항구, {sum(len(v) for v in sorted_map.values())}척 수집 완료!")

if __name__ == "__main__":
    fetch_all_ships()
