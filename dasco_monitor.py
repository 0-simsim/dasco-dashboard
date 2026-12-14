import json
import time
import requests
from datetime import datetime
from bs4 import BeautifulSoup
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# 1. 다스코(주) 우리 공종 키워드
TRADE_KEYWORDS = [
    "방음벽", "방음판", "방음터널", "방음시설", "방음",
    "PC기초", "개폐식방음판", "개폐식"
]

# 2. 공법심의 직접 키워드
SIMUI_KEYWORDS = [
    "공법심의", "특정공법", "공법선정", "심의공고", "심의대상", "심의 대상", "공법 심의", "공법 선정"
]

# 3. 제외 키워드
EXCLUDE_KEYWORDS = [
    "기술설명서", "홍보", "신기술목록", "신기술현황", "보호망", "차광망",
    "흙막이", "비점처리", "유수지", "가로등", "보안등", "상수도", "하수도",
    "맨홀", "교량점검", "화재감지", "채용", "인사발령", "개인정보", "로그인", "회원가입"
]

# 주요 6대 기관 (각 기관별 최신 공법심의 3~4건 미리보기용)
MAJOR_6_AGENCIES = [
    {
        "id": "cals",
        "name": "건설신기술·특허플랫폼 (CALS)",
        "url": "https://www.calspia.go.kr/portal/cnpp/viewCnppRgsTnSts.do",
        "filter_simui": False
    },
    {
        "id": "lh",
        "name": "LH 공법심의 (한국토지주택공사)",
        "url": "https://ebid.lh.or.kr/",
        "filter_simui": True
    },
    {
        "id": "sh",
        "name": "SH 공법심의 (서울주택도시공사)",
        "url": "https://www.i-sh.co.kr/main/lay2/program/S1T294C295/www/brd/m_241/list.do",
        "filter_simui": True
    },
    {
        "id": "kwater",
        "name": "한국수자원공사 (K-water)",
        "url": "https://ebid.kwater.or.kr/wq/index.do?w2xPath=/ui/index.xml",
        "filter_simui": True
    },
    {
        "id": "krc",
        "name": "한국농어촌공사 (KRC)",
        "url": "https://www.ekr.or.kr/Kkrpub/index.krc",
        "filter_simui": True
    },
    {
        "id": "ex",
        "name": "한국도로공사 (EX)",
        "url": "https://ebid.ex.co.kr/default.do",
        "filter_simui": True
    }
]

# 전체 감시 대상 게시판 (상단 공종매칭 공법심의 탐지용)
TARGET_SITES = [
    {"name": "건설신기술·특허플랫폼(CALS)", "url": "https://www.calspia.go.kr/portal/cnpp/viewCnppRgsTnSts.do"},
    {"name": "LH 공법심의(한국토지주택공사)", "url": "https://ebid.lh.or.kr/"},
    {"name": "SH 공법심의(서울주택도시공사)", "url": "https://www.i-sh.co.kr/main/lay2/program/S1T294C295/www/brd/m_241/list.do"},
    {"name": "한국수자원공사(전자조달)", "url": "https://ebid.kwater.or.kr/wq/index.do?w2xPath=/ui/index.xml"},
    {"name": "한국수자원공사(WIS)", "url": "https://www.kwater.or.kr/wis/wq/index.do?w2xPath=/wis/ui/index.xml"},
    {"name": "한국농어촌공사(KRC)", "url": "https://www.ekr.or.kr/Kkrpub/index.krc"},
    {"name": "한국도로공사(전자조달)", "url": "https://ebid.ex.co.kr/default.do"},
    {"name": "한국도로공사(도공마켓)", "url": "https://market.ex.co.kr:5004/websquare/websquare.jsp?w2xPath=/w2/index.xml&lChk=Y&uId=20"},
    {"name": "경기도청 고시공고", "url": "https://www.gg.go.kr/bbs/board.do?bsIdx=469&menuId=1547#page=1"},
    {"name": "고양시청", "url": "https://www.goyang.go.kr/www/link/BD_notice.do"},
    {"name": "과천시청", "url": "https://www.gccity.go.kr/portal/saeol/gosi/list.do?mId=0301040000"},
    {"name": "광주시청", "url": "https://www.gjcity.go.kr/portal/saeol/gosi/list.do?mId=0202010000"},
    {"name": "구리시청", "url": "https://www.guri.go.kr/www/selectGosiNttList.do?key=387&searchGosiSe=01%2C04%2C06&searchDeptNm=&searchCnd=ALL&searchKrwd="},
    {"name": "군포시청", "url": "https://www.gunpo.go.kr/www/selectEminwonNoticeList.do?notAncmtSeCd=01&key=3907&searchCnd=all&searchKrwd="},
    {"name": "김포시청", "url": "https://www.gimpo.go.kr/portal/ntfcPblancList.do?key=1004&cate_cd=1&searchCnd=40900000000"},
    {"name": "남양주시청", "url": "https://www.nyj.go.kr/www/selectEminwonWebList.do?key=2492"},
    {"name": "동두천시청", "url": "https://www.ddc.go.kr/ddc/selectGosiList.do?key=340&not_ancmt_se_code=04&searchCnd=SJ&searchKrwd="},
    {"name": "부천시청", "url": "https://bucheon.go.kr/site/homepage/menu/viewMenu?menuid=148002003001"},
    {"name": "수원시청", "url": "https://www.suwon.go.kr/web/saeallOfr/BD_ofrList.do"},
    {"name": "시흥시청", "url": "https://www.siheung.go.kr/main/saeol/gosi/list.do?mId=0401040100"},
    {"name": "오산시청", "url": "https://www.osan.go.kr/portal/saeol/gosi/list.do?mId=0302010000"},
    {"name": "의왕시청", "url": "https://www.uiwang.go.kr/UWKORINFO0701"},
    {"name": "용인시청", "url": "https://www.yongin.go.kr/home/yiNw/yiNwStable/yiNwStable02/yiNwStable02_01.jsp"},
    {"name": "안성시청", "url": "https://www.anseong.go.kr/portal/saeol/gosiList.do?mId=0501040000"},
    {"name": "안양시청", "url": "https://www.anyang.go.kr/main/emwsWebList.do?key=4101&searchCnd=SJ&searchKrwd="},
    {"name": "의정부시청", "url": "https://www.ui4u.go.kr/portal/saeol/gosiList.do?seCode=01&mId=0301040000"},
    {"name": "안산시청", "url": "https://www.ansan.go.kr/www/common/bbs/selectPageListBbs.do?key=271&bbs_code=WWW13&currentPage=1"},
    {"name": "양주시청", "url": "https://www.yangju.go.kr/www/contents.do?key=211"},
    {"name": "여주시청", "url": "https://www.yeoju.go.kr/www/selectEminwonList.do?pageUnit=10&key=413&searchCnd=B_Subject&searchKrwd="},
    {"name": "성남시청", "url": "https://www.seongnam.go.kr/notice/publicNotice.do?menuIdx=1000499"},
    {"name": "파주시청", "url": "https://www.paju.go.kr/user/board/BD_board.list.do?bbsCd=1022&q_ctgCd=4063"},
    {"name": "포천시청", "url": "https://www.pocheon.go.kr/www/selectEminwonList.do?key=12563&notAncmtSeCode=01&searchCnd=notAncmtSj&searchKrwd="},
    {"name": "평택시청", "url": "https://www.pyeongtaek.go.kr/pyeongtaek/saeol/gosiList.do?seCode=01&mId=0401020000"},
    {"name": "하남시청", "url": "https://www.hanam.go.kr/www/selectGosiList.do?key=171&not_ancmt_se_code=01%2C04&searchCnd=SJ&searchKrwd="},
    {"name": "화성시청", "url": "https://www.hscity.go.kr/www/link/BD_notice.do"},
    {"name": "한국도로교통협회(KODIPA)", "url": "http://www.kodipa.or.kr/HyAdmin/list.php?bbs_id=bo02"}
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
}

def check_simui_and_trade(text):
    if any(ex in text for ex in EXCLUDE_KEYWORDS):
        return None
    if not any(sk in text for sk in SIMUI_KEYWORDS):
        return None
    matched_trades = [tk for tk in TRADE_KEYWORDS if tk in text]
    if not matched_trades:
        return None
    return matched_trades

def crawl_major_previews():
    previews = []
    for agency in MAJOR_6_AGENCIES:
        items = []
        try:
            resp = requests.get(agency["url"], headers=HEADERS, timeout=15, verify=False)
            resp.encoding = resp.apparent_encoding
            soup = BeautifulSoup(resp.text, "html.parser")

            for tag in soup.find_all(["a", "td"]):
                text = " ".join(tag.get_text().split())
                if len(text) < 10 or len(text) > 120:
                    continue
                if any(ex in text for ex in EXCLUDE_KEYWORDS):
                    continue

                # 공법심의 전용 필터 또는 공고성 제목 추출
                if agency["filter_simui"]:
                    if not any(sk in text for sk in SIMUI_KEYWORDS):
                        continue
                else:
                    if not any(k in text for k in ["공법", "심의", "신기술", "선정", "공고", "도로", "교량", "터널", "방음"]):
                        continue

                if text not in [i["title"] for i in items]:
                    items.append({
                        "title": text,
                        "url": agency["url"]
                    })
                if len(items) >= 4:
                    break
        except Exception:
            pass

        previews.append({
            "id": agency["id"],
            "name": agency["name"],
            "url": agency["url"],
            "items": items[:4]
        })
        time.sleep(0.4)
    return previews

def crawl_sites():
    matched_simui = []
    for site in TARGET_SITES:
        try:
            resp = requests.get(site["url"], headers=HEADERS, timeout=15, verify=False)
            resp.encoding = resp.apparent_encoding
            soup = BeautifulSoup(resp.text, "html.parser")

            for tag in soup.find_all(["a", "td", "span"]):
                text = " ".join(tag.get_text().split())
                if len(text) < 8 or len(text) > 160:
                    continue

                trades = check_simui_and_trade(text)
                if trades and not any(n["title"] == text for n in matched_simui):
                    matched_simui.append({
                        "agency": site["name"],
                        "title": text,
                        "keywords": trades,
                        "url": site["url"],
                        "detected_at": datetime.now().strftime("%Y-%m-%d %H:%M")
                    })
        except Exception:
            pass
        time.sleep(0.4)
    return matched_simui

if __name__ == "__main__":
    simui_list = crawl_sites()
    major_previews = crawl_major_previews()

    output = {
        "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "matched_count": len(simui_list),
        "matched_notices": simui_list,
        "major_previews": major_previews
    }

    with open("dashboard_data.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
