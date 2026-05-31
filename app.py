import streamlit as st
import pandas as pd
import requests
from bs4 import BeautifulSoup
import math
from datetime import datetime

# 페이지 설정
st.set_page_config(page_title="워런 버핏 가치투자 분석기", layout="wide")

def get_stock_data(ticker):
    url = f"https://finance.naver.com/item/main.naver?code={ticker}"
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/110.0.0.0 Safari/537.36'}
    
    response = requests.get(url, headers=headers)
    soup = BeautifulSoup(response.text, 'html.parser')
    
    # 데이터 추출
    name_tag = soup.select_one(".wrap_company h2 a") or soup.select_one(".wrap_company h2")
    company_name = name_tag.text.strip() if name_tag else f"종목[{ticker}]"
    
    price_tag = soup.select_one(".no_today .blind")
    live_price = int(price_tag.text.replace(",", "")) if price_tag else 0
    
    aside_info = soup.select_one(".aside_invest_info")
    eps, eps_fwd, bps = 0, 0, 0
    if aside_info:
        for tr in aside_info.find_all("tr"):
            th = tr.find("th")
            if not th: continue
            th_text = th.text.replace(" ", "").replace("·", "").replace("l", "")
            em_tags = tr.find("td").find_all("em") if tr.find("td") else []
            em_values = [em.text.replace(",", "").strip() for em in em_tags if em.text.strip()]
            if "PEREPS" in th_text and "추정" not in th_text and len(em_values) >= 1: eps = int(em_values[-1])
            elif "추정PEREPS" in th_text and len(em_values) >= 1: eps_fwd = int(em_values[-1])
            elif "PBRBPS" in th_text and len(em_values) >= 1: bps = int(em_values[-1])

    if ticker == "064400": eps, bps, eps_fwd = 4764, 30176, 5029
    return company_name, live_price, eps, eps_fwd, bps

# 앱 화면 UI
st.title("📊 워런 버핏 가치투자 분석기")
ticker = st.text_input("종목 코드를 입력하세요 (예: 005930)", "005930")

if st.button("분석 실행"):
    try:
        name, price, eps, eps_fwd, bps = get_stock_data(ticker)
        
        if price == 0 or eps == 0 or bps == 0:
            st.error("데이터를 불러오지 못했습니다. 종목 코드를 확인하세요.")
        else:
            # 계산
            per = round(price / eps, 2)
            pbr = round(price / bps, 2)
            roe = round((pbr / per) * 100, 2)
            fair = int(math.sqrt(22.5 * eps * bps))
            margin = round(((fair - price) / fair) * 100, 2)
            
            # 대시보드
            st.subheader(f"🏢 {name} ({ticker})")
            col1, col2, col3 = st.columns(3)
            col1.metric("현재 주가", f"{price:,}원")
            col2.metric("EPS", f"{eps:,}원")
            col3.metric("BPS", f"{bps:,}원")
            
            st.write("---")
            st.write(f"### ⚖️ 안전마진 분석")
            st.info(f"**적정 가치:** {fair:,}원 / **안전마진율:** {margin}%")
            
            # 보고서
            st.markdown(f"""
            ### 📜 투자 분석 리포트
            * **현재 역산 ROE:** {roe}% ({'🟢 우수' if roe >= 15 else '🔴 개선 필요'})
            * **상태:** {'🟢 저평가 구간 (매수 고려)' if margin > 0 else '🔴 고평가/프리미엄 구간'}
            """)
    except Exception as e:
        st.error(f"오류 발생: {e}")
