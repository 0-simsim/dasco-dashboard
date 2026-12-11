import json
import time
import requests
from datetime import datetime
from bs4 import BeautifulSoup
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# 다스코(주) 핵심 공종 키워드
CORE_KEYWORDS = [
    "방음벽", "방음판", "방음터널", "방음시설",
    "PC기초", "개폐식방음판", "개폐식"
]

CONTEXT_KEYWORDS = ["지주", "골조", "방재", "배연", "흡음", "차음"]
NOISE_CONTEXT = ["방음", "터널", "소음", "방음터널", "방음벽"]

# 공법심의·공고 맥락 단어
BID_REVIEW_HINTS = [
    "공법", "심의", "선정", "제안", "공고", "고시", "입찰", "신기술", "특허", "기술평가"
]

# 제외할 무관한 공종/항목 단어
EXCLUDE_KEYWORDS = [
    "보호망", "차광망", "흙막이", "비점처리", "유수지",
    "가로등", "보안등", "상수도", "하수도", "맨홀", "교량점검",
    "화재감지시스템", "개인정보", "채용", "인사발령"
]

TARGET_SITES = [
    {"name": "한국수자원공사(전자조달)", "url": "https://ebid.kwater.or.kr/wq/index.do?w2xPath=/ui/index.xml"},
    {"name": "한국수자원공사(WIS)", "url": "https://www.kwater.or.kr/wis/wq/index.do?w2xPath=/wis/ui/index.xml"},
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
    {"name": "건설사업정보시스템(CALS)", "url": "https://www.calspia.go.kr/portal/cnpp/viewCnppRgsTnSts.do"},
    {"name": "국토교통과학기술진흥원(KAIA)", "url": "https://www.kaia.re.kr/portal/newtec/comparelist.do?menuNo=200076"},
    {"name": "기술마켓(SOC)", "url": "https://www.techmarket.kr/techList.do"},
    {"name": "LH 동반성장(신기술목록)", "url": "https://partner.lh.or.kr/technology/tech_list.asp"},
    {"name": "LH 동반성장(신기술현황)", "url": "https://partner.lh.or.kr/technology/state01.asp"},
    {"name": "LH 동반성장(홍보검색)", "url": "https://partner.lh.or.kr/promote/search.asp"},
    {"name": "한국도로교통협회(KODIPA)", "url": "http://www.kodipa.or.kr/HyAdmin/list.php?bbs_id=bo02"}
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
}

def evaluate_item(text):
    if any(ex in text for ex in EXCLUDE_KEYWORDS):
        return None

    matched_kws = [kw for kw in CORE_KEYWORDS if kw in text]
    if not matched_kws and any(nc in text for nc in NOISE_CONTEXT):
        matched_kws = [ck for ck in CONTEXT_KEYWORDS if ck in text]

    if not matched_kws:
        return None

    is_review_or_notice = any(hint in text for hint in BID_REVIEW_HINTS)
    return {
        "keywords": matched_kws,
        "is_review_or_notice": is_review_or_notice
    }

def crawl_sites():
    matched_notices = []
    scan_logs = []

    for site in TARGET_SITES:
        try:
            resp = requests.get(site["url"], headers=HEADERS, timeout=15, verify=False)
            resp.encoding = resp.apparent_encoding
            soup = BeautifulSoup(resp.text, "html.parser")

            found_in_site = False
            for tag in soup.find_all(["a", "td", "span"]):
                text = " ".join(tag.get_text().split())
                if len(text) < 8 or len(text) > 160:
                    continue

                evaluated = evaluate_item(text)
                if evaluated:
                    if not any(n["title"] == text for n in matched_notices):
                        matched_notices.append({
                            "agency": site["name"],
                            "title": text,
                            "keywords": evaluated["keywords"],
                            "is_review_or_notice": evaluated["is_review_or_notice"],
                            "url": site["url"],
                            "detected_at": datetime.now().strftime("%Y-%m-%d %H:%M")
                        })
                        found_in_site = True

            # 공법심의·공고 관련 항목을 상단에 우선 배치
            matched_notices.sort(key=lambda x: (not x["is_review_or_notice"], x["agency"]))
            scan_logs.append({"agency": site["name"], "status": "정상", "matched": found_in_site})
        except Exception:
            scan_logs.append({"agency": site["name"], "status": "직접확인필요", "matched": False})

        time.sleep(0.5)

    return matched_notices, scan_logs

if __name__ == "__main__":
    notices, logs = crawl_sites()

    output = {
        "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "matched_count": len(notices),
        "matched_notices": notices,
        "site_status": logs
    }

    with open("dashboard_data.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
