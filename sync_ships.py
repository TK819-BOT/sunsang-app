import json
import re
import requests
from bs4 import BeautifulSoup

def fetch_all_ships():
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Referer": "https://www.sunsang24.com/"
    }

    port_map = {}

    # 1. 선상24 전체 선사/조황/예약 메인 및 리스트 페이지들 순회 탐색
    target_urls = [
        "https://www.sunsang24.com/",
        "https://www.sunsang24.com/ship/list/",
        "https://www.sunsang24.com/reservation/",
        "https://www.sunsang24.com/fishing_report/"
    ]

    for url in target_urls:
        try:
            res = requests.get(url, headers=headers, timeout=20)
            html = res.text
            soup = BeautifulSoup(html, "html.parser")

            # HTML 태그 내 링크 및 텍스트에서 *.sunsang24.com 패턴 전부 추출
            for a in soup.find_all("a", href=True):
                href = a["href"].strip()
                m = re.search(r"https?://([a-zA-Z0-9_-]+)\.sunsang24\.com", href)
                if not m:
                    continue
                sub = m.group(1).lower()
                if sub in ("www", "m", "admin", "api", "img", "static", "cdn"):
                    continue

                clean_url = f"https://{sub}.sunsang24.com/"
                text = " ".join(a.get_text(" ", strip=True).split())
                parent_text = " ".join(a.parent.get_text(" ", strip=True).split()) if a.parent else text

                # 항구명 추출 (예: '영목항', '오천항', '대진항', '신진도항' 등)
                port_match = re.search(r"([가-힣]{2,5}(?:항|포구|부두))", parent_text)
                port_name = port_match.group(1) if port_match else "전체/기타 항구"

                # 배 이름 정리
                ship_name = text if (text and len(text) <= 25 and "예약" not in text) else sub

                port_map.setdefault(port_name, [])
                if not any(s["url"] == clean_url for s in port_map[port_name]):
                    port_map[port_name].append({"name": ship_name, "url": clean_url})

            # 자바스크립트 문자열 안에 숨어있는 서브도메인까지 추가 추출
            for sub in set(re.findall(r"https?://([a-zA-Z0-9_-]+)\.sunsang24\.com", html)):
                sub_l = sub.lower()
                if sub_l in ("www", "m", "admin", "api", "img", "static", "cdn"):
                    continue
                clean_url = f"https://{sub_l}.sunsang24.com/"
                already_exists = any(
                    any(s["url"] == clean_url for s in ships)
                    for ships in port_map.values()
                )
                if not already_exists:
                    port_map.setdefault("전체/기타 항구", []).append({
                        "name": sub_l,
                        "url": clean_url
                    })

        except Exception as e:
            print(f"페이지 조회 실패 ({url}): {e}")

    # 항구별 가나다순 정렬 ('전체/기타 항구'는 맨 뒤로)
    sorted_keys = sorted([k for k in port_map.keys() if k != "전체/기타 항구"])
    if "전체/기타 항구" in port_map:
        sorted_keys.append("전체/기타 항구")

    sorted_map = {k: sorted(port_map[k], key=lambda x: x["name"]) for k in sorted_keys}

    with open("ships.json", "w", encoding="utf-8") as f:
        json.dump(sorted_map, f, ensure_ascii=False, indent=2)

    print(f"수집 완료: {len(sorted_map)}개 항구, {sum(len(v) for v in sorted_map.values())}척")

if __name__ == "__main__":
    fetch_all_ships()
