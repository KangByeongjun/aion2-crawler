"""
Aion2 캐릭터 데이터 크롤러
aion2tool.com API를 통해 캐릭터 정보를 가져온다.
"""
from __future__ import annotations

import requests
import json

SERVERS = {
    1001: "지켈", 1002: "이스라펠", 1003: "카이시넬", 1004: "루미엘",
    1005: "시엘", 1006: "네자칸", 1007: "트리니엘", 1008: "마르쿠탄",
    1009: "유스티엘", 1010: "바이젤", 1011: "아스칼론", 1012: "크로메데",
    1013: "두르바티", 1014: "타하바타", 1015: "브리트라", 1016: "메스람타에다",
    1017: "챈가룽", 1018: "누아쿰",
}

API_URL = "https://aion2tool.com/api/character/search"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Content-Type": "application/json",
    "Accept": "application/json",
    "Referer": "https://aion2tool.com/",
    "Origin": "https://aion2tool.com",
}

# 장비 슬롯 순서 (시트 포맷)
EQUIP_SLOT_ORDER = [
    "장검", "대검", "마도서", "활", "지팡이", "법구", "단검",  # 무기류
    "가더", "방패", "보주",  # 보조무기류
    "투구", "견갑", "상의", "허리띠", "하의", "장갑", "망토", "신발",  # 방어구
]

ACCESSORY_SLOT_ORDER = [
    "귀걸이", "귀걸이",  # 왼/오
    "목걸이",
    "아뮬렛",
    "반지", "반지",  # 왼/오
    "팔찌", "팔찌",  # 왼/오
    "룬", "룬",  # 왼/오
]

HOLY_SLOT_ORDER = ["성배", "양피지", "나침반", "종", "거울", "천칭"]


def search_character(server_id: int, nickname: str) -> dict | None:
    """캐릭터를 검색한다. 천족 -> 마족 순서로 시도."""
    for race in [1, 2]:
        try:
            resp = requests.post(
                API_URL,
                headers=HEADERS,
                json={"race": race, "server_id": server_id, "keyword": nickname},
                timeout=15,
            )
            if resp.status_code == 200:
                data = resp.json()
                if data.get("success") and data.get("data", {}).get("nickname"):
                    return data["data"]
        except requests.RequestException:
            continue
    return None


def parse_basic_info(data: dict) -> dict:
    """기본 정보를 파싱한다."""
    return {
        "닉네임": data.get("nickname", ""),
        "서버": data.get("server", SERVERS.get(data.get("server_id", 0), "")),
        "서버ID": data.get("server_id", ""),
        "종족": data.get("race", ""),
        "직업": data.get("job", ""),
        "레벨": data.get("level", ""),
        "군단": data.get("guild", ""),
        "전투점수": data.get("combat_score", 0),
        "전투력": data.get("combat_power", 0),
        "서버랭킹": data.get("server_rank", ""),
        "서버랭킹%": data.get("server_rank_percent", ""),
        "아바타": data.get("avatar_url", ""),
        "직업아이콘": data.get("job_image_url", ""),
    }


def parse_stats(data: dict) -> list[dict]:
    """스탯 정보를 파싱한다."""
    stat_data = data.get("stat", {})
    stat_list = stat_data.get("statList", [])
    results = []
    for s in stat_list:
        results.append({
            "이름": s.get("name", ""),
            "타입": s.get("type", ""),
            "수치": s.get("value", 0),
            "세부효과": s.get("statSecondList", []),
        })
    return results


def _extract_item_short_name(item: dict) -> str:
    """장비 아이템에서 짧은 이름을 추출한다 (예: 크로메데, 두르바티 등)."""
    # divine_stone name이나 god_stone 등에서 이름을 추출할 수도 있지만,
    # API에는 item_name이 직접 없으므로 등급+레벨+강화로 표현
    grade_map = {"Epic": "에픽", "Unique": "유닉", "Legend": "레전드", "Rare": "레어", "Special": "스페셜"}
    grade = grade_map.get(item.get("grade", ""), item.get("grade", ""))
    lv = item.get("level", "")
    enhance = item.get("enhance_level", 0)
    exceed = item.get("exceed_level", 0)
    text = f"[{grade}] Lv.{lv} +{enhance}"
    if exceed > 0:
        text += f" 초월+{exceed}"
    return text


def parse_equipment(data: dict) -> list[dict]:
    """장비 정보를 파싱한다."""
    results = []
    for item in data.get("equipment", []):
        magic_stones = []
        for ms in item.get("magic_stone_stat", []) or []:
            magic_stones.append(f"[{ms.get('grade','')}] {ms.get('name','')} {ms.get('value','')}")

        god_stones = []
        for gs in item.get("god_stone_stat", []) or []:
            if isinstance(gs, dict):
                god_stones.append(f"[{gs.get('grade','')}] {gs.get('name','')}")

        divine = item.get("divine_stone", {}) or {}
        divine_info = ""
        if divine.get("name"):
            divine_info = f"[{divine.get('grade','')}] {divine.get('name','')}"

        results.append({
            "부위": item.get("category_name", ""),
            "등급": item.get("grade", ""),
            "레벨": item.get("level", ""),
            "강화": item.get("enhance_level", 0),
            "초월": item.get("exceed_level", 0),
            "레벨값": item.get("level_value", 0),
            "마석": magic_stones,
            "신석": god_stones,
            "신성석": divine_info,
            "요약": _extract_item_short_name(item),
        })
    return results


def parse_accessories(data: dict) -> list[dict]:
    """악세서리 정보를 파싱한다."""
    results = []
    for item in data.get("accessories", []):
        magic_stones = []
        for ms in item.get("magic_stone_stat", []) or []:
            magic_stones.append(f"[{ms.get('grade','')}] {ms.get('name','')} {ms.get('value','')}")

        divine = item.get("divine_stone", {}) or {}
        divine_info = ""
        if divine.get("name"):
            divine_info = f"[{divine.get('grade','')}] {divine.get('name','')}"

        results.append({
            "부위": item.get("category_name", ""),
            "등급": item.get("grade", ""),
            "레벨": item.get("level", ""),
            "강화": item.get("enhance_level", 0),
            "초월": item.get("exceed_level", 0),
            "레벨값": item.get("level_value", 0),
            "마석": magic_stones,
            "신성석": divine_info,
            "요약": _extract_item_short_name(item),
        })
    return results


def parse_stigmas(data: dict) -> list[dict]:
    """낙인 정보를 파싱한다."""
    results = []
    for s in data.get("stigmas", []):
        results.append({
            "이름": s.get("name", ""),
            "레벨": s.get("level", 0),
        })
    return results


def parse_skills(data: dict) -> list[dict]:
    """스킬 정보를 파싱한다."""
    results = []
    for s in data.get("skills", []):
        results.append({
            "이름": s.get("name", ""),
            "레벨": s.get("level", 0),
        })
    return results


def parse_content_rankings(data: dict) -> list[dict]:
    """콘텐츠 랭킹을 파싱한다."""
    results = []
    for key, val in data.get("content_rankings", {}).items():
        if isinstance(val, dict):
            results.append({
                "콘텐츠": val.get("name", key),
                "등급": val.get("gradeName", ""),
                "포인트": val.get("point", 0),
                "랭킹": val.get("rank", 0),
            })
    return results


def parse_wing(data: dict) -> dict:
    """날개 정보를 파싱한다."""
    wing = data.get("wing", {})
    return {
        "이름": wing.get("name", ""),
        "등급": wing.get("grade", ""),
    }


def parse_pet(data: dict) -> dict:
    """펫 정보를 파싱한다."""
    pet = data.get("pet", {})
    return {
        "이름": pet.get("name", ""),
    }


def parse_titles(data: dict) -> dict:
    """칭호 정보를 파싱한다."""
    summary = data.get("title_summary", {})
    titles = []
    for t in data.get("titles", []):
        if isinstance(t, dict):
            titles.append(f"{t.get('name','')} [{t.get('grade','')}]")
        else:
            titles.append(str(t))
    return {
        "보유": summary.get("owned_count", 0),
        "전체": summary.get("total_count", 0),
        "대표칭호": titles,
    }


def format_sheet_row(data: dict) -> dict:
    """Google Sheets 포맷에 맞는 1행 데이터를 생성한다."""
    basic = parse_basic_info(data)
    equipment = parse_equipment(data)
    accessories = parse_accessories(data)

    # 장비를 부위별로 매핑
    equip_map = {}
    for e in equipment:
        part = e["부위"]
        if part not in equip_map:
            equip_map[part] = e
        else:
            # 같은 부위가 여러 개면 리스트로
            if part + "-2" not in equip_map:
                equip_map[part + "-2"] = e

    # 악세서리를 부위별로 매핑 (왼/오 구분)
    acc_counts = {}
    acc_map = {}
    for a in accessories:
        part = a["부위"]
        acc_counts[part] = acc_counts.get(part, 0) + 1
        count = acc_counts[part]
        if count == 1:
            acc_map[part + "-왼"] = a
        else:
            acc_map[part + "-오"] = a

    row = {
        "캐릭터": f"{basic['직업']} {basic['닉네임']}",
        "서버": basic["서버"],
        "종족": basic["종족"],
        "직업": basic["직업"],
        "레벨": basic["레벨"],
        "군단": basic["군단"],
        "전투점수": basic["전투점수"],
        "전투력": basic["전투력"],
        "서버랭킹": f"{basic['서버랭킹']}위 (상위 {basic['서버랭킹%']}%)",
    }

    # 장비 슬롯
    weapon_parts = ["장검", "대검", "마도서", "활", "지팡이", "법구", "단검"]
    sub_weapon_parts = ["가더", "방패", "보주"]
    armor_parts = ["투구", "견갑", "상의", "허리띠", "하의", "장갑", "망토", "신발"]
    holy_parts = ["성배", "양피지", "나침반", "종", "거울", "천칭"]

    # 무기
    for p in weapon_parts:
        if p in equip_map:
            row["무기"] = equip_map[p]["요약"]
            break

    # 보조무기
    for p in sub_weapon_parts:
        if p in equip_map:
            row["가더"] = equip_map[p]["요약"]
            break

    # 방어구
    for p in armor_parts:
        if p in equip_map:
            row[p] = equip_map[p]["요약"]

    # 성물
    for p in holy_parts:
        if p in equip_map:
            row[p] = equip_map[p]["요약"]

    # 악세서리
    acc_display = ["귀걸이", "목걸이", "아뮬렛", "반지", "팔찌", "룬"]
    for p in acc_display:
        left_key = p + "-왼"
        right_key = p + "-오"
        if p in ["목걸이", "아뮬렛"]:
            # 1개짜리
            if left_key in acc_map:
                row[p] = acc_map[left_key]["요약"]
        else:
            if left_key in acc_map:
                row[p + "-왼"] = acc_map[left_key]["요약"]
            if right_key in acc_map:
                row[p + "-오"] = acc_map[right_key]["요약"]

    return row


def get_full_character_data(server_id: int, nickname: str) -> dict | None:
    """전체 캐릭터 데이터를 가져와서 파싱된 결과를 반환한다."""
    raw = search_character(server_id, nickname)
    if not raw:
        return None

    return {
        "raw": raw,
        "basic": parse_basic_info(raw),
        "stats": parse_stats(raw),
        "equipment": parse_equipment(raw),
        "accessories": parse_accessories(raw),
        "stigmas": parse_stigmas(raw),
        "skills": parse_skills(raw),
        "content_rankings": parse_content_rankings(raw),
        "wing": parse_wing(raw),
        "pet": parse_pet(raw),
        "titles": parse_titles(raw),
        "sheet_row": format_sheet_row(raw),
    }


if __name__ == "__main__":
    import sys
    sid = int(sys.argv[1]) if len(sys.argv) > 1 else 1017
    name = sys.argv[2] if len(sys.argv) > 2 else "매콤하다요"
    result = get_full_character_data(sid, name)
    if result:
        print(json.dumps(result["sheet_row"], ensure_ascii=False, indent=2))
    else:
        print("캐릭터를 찾을 수 없습니다.")
