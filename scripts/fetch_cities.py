"""
지도용 데이터: 브랜드 본사 도시(위키데이터 P159) -> 도시 이름(한/영)·좌표(P625)

  브랜드 -> P159(본사 소재지) 도시 ID -> 도시 이름, 위도·경도
  본사 정보가 없는 브랜드는 지도에서 '국가' 단위로만 보여 준다.

출력: data/brand_cities.json  {"cities": {QID: {name_ko, name_en, lat, lon, country}}, "brand_city": {브랜드QID: 도시QID}}
실행:  py -3.12 scripts/fetch_cities.py
"""

import json
import time
from pathlib import Path

from fetch_brands import api_get

DATA = Path(__file__).resolve().parent.parent / "data"


def first_id(entity, prop):
    for cl in entity.get("claims", {}).get(prop, []):
        v = cl["mainsnak"].get("datavalue", {}).get("value", {})
        if isinstance(v, dict) and v.get("id"):
            return v["id"]
    return None


def main():
    wd = json.loads((DATA / "cache_wikidata.json").read_text(encoding="utf-8"))
    brands = [b for b in json.loads((DATA / "brands_clean.json").read_text(encoding="utf-8"))
              if b["doc_type"] == "브랜드" and b["wikidata"]]
    brand_city = {}
    for b in brands:
        c = first_id(wd.get(b["wikidata"], {}), "P159")
        if c:
            brand_city[b["wikidata"]] = c
    qids = sorted(set(brand_city.values()))
    print(f"본사 도시가 있는 브랜드 {len(brand_city)}개, 도시 {len(qids)}개")

    cities = {}
    for i in range(0, len(qids), 50):
        data = api_get("www.wikidata.org", {"action": "wbgetentities", "ids": "|".join(qids[i:i + 50]),
                                            "props": "labels|claims", "languages": "ko|en"})
        for q, e in data.get("entities", {}).items():
            coord = None
            for cl in e.get("claims", {}).get("P625", []):
                v = cl["mainsnak"].get("datavalue", {}).get("value")
                if v:
                    coord = (v["latitude"], v["longitude"])
                    break
            labels = e.get("labels", {})
            cities[q] = {"name_ko": labels.get("ko", {}).get("value", ""),
                         "name_en": labels.get("en", {}).get("value", ""),
                         "lat": coord[0] if coord else None, "lon": coord[1] if coord else None,
                         "country_qid": first_id(e, "P17")}
        print(f"  {min(i + 50, len(qids))}/{len(qids)}", flush=True)
        time.sleep(1)
    ok = sum(1 for c in cities.values() if c["lat"] is not None)
    (DATA / "brand_cities.json").write_text(
        json.dumps({"cities": cities, "brand_city": brand_city}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"완료: 좌표 있는 도시 {ok}/{len(cities)} -> brand_cities.json")


if __name__ == "__main__":
    main()
