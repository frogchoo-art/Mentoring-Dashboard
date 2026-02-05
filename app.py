import streamlit as st
import pandas as pd
import plotly.express as px
import datetime
from datetime import timedelta

# --- [웹사이트 설정] ---
st.set_page_config(page_title="HRD 멘토링 현황판", layout="wide")

# 제목 표시 (오늘 날짜 기준)
today = datetime.datetime.now()
today_str = today.strftime('%Y-%m-%d')
st.title(f"📊 팀별 멘토링 현황판 ({today_str} 기준)")

# 새로고침 버튼
if st.button('데이터 새로고침 🔄'):
    st.rerun()

# 1. 구글 시트 데이터 가져오기
sheet_url = 'https://docs.google.com/spreadsheets/d/16lmNzRko6coA3qI9SLUp9gVO5N9T6FNZ1lZBQjYd6c4/export?format=csv'

# 캐시 설정: 60초 동안은 데이터를 기억함 (속도 향상)
@st.cache_data(ttl=60)
def load_data():
    df = pd.read_csv(sheet_url)
    df.columns = df.columns.str.strip()
    return df

try:
    df_raw = load_data()
    
    # 날짜 컬럼 변환
    df_raw['OT 및 시작일'] = pd.to_datetime(df_raw['OT 및 시작일'], errors='coerce')
    df_raw['중간리뷰일'] = pd.to_datetime(df_raw['중간리뷰일'], errors='coerce')
    df_raw['종료리뷰일'] = pd.to_datetime(df_raw['종료리뷰일'], errors='coerce')

    # 2. 데이터 가공
    expanded_data = []

    for _, row in df_raw.iterrows():
        # Y축 이름표
        if pd.notna(row['성명']):
            y_label = f"{row['부서']} ({row['성명']})"
        else:
            y_label = row['부서']

        # 말뚝 날짜
        date_start = row['OT 및 시작일']
        date_mid = row['중간리뷰일']
        date_end = row['종료리뷰일']
        
        if pd.isnull(date_start) or pd.isnull(date_mid) or pd.isnull(date_end):
            continue

        for i in range(1, 13):
            # 날짜 계산
            if i == 1: session_date = date_start
            elif i == 6: session_date = date_mid
            elif i == 12: session_date = date_end
            elif 1 < i < 6:
                total_days = (date_mid - date_start).days
                step = total_days / 5
                session_date = date_start + timedelta(days=step * (i - 1))
            elif 6 < i < 12:
                total_days = (date_end - date_mid).days
                step = total_days / 6
                session_date = date_mid + timedelta(days=step * (i - 6))
            
            session_date = session_date.replace(hour=0, minute=0, second=0, microsecond=0)
            today_compare = today.replace(hour=0, minute=0, second=0, microsecond=0)
            days_diff = (session_date - today_compare).days
            
            # [색상 로직]
            if days_diff < 0: 
                status = "완료"
                color_code = "#E0E0E0" 
                text_color = "#A0A0A0" 
            elif 0 <= days_diff <= 6:
                status = "이번 주 진행"
                color_code = "#FF4B4B" 
                text_color = "white"
            else:
                status = "예정"
                text_color = "white"
                if i == 6 or i == 12:
                    color_code = "#00C7FF" 
                else:
                    color_code = "#9E9E9E" 

            expanded_data.append({
                'Y_Label': y_label,
                '날짜': session_date,
                '회차': i,
                '라벨': str(i),
                '상태': status,
                '색상': color_code,
                '글자색': text_color,
                '모양': 'square'
            })

    df_expanded = pd.DataFrame(expanded_data)

    # 3. 시각화 그리기
    fig = px.scatter(df_expanded, 
                     x='날짜', 
                     y='Y_Label', 
                     text='라벨',
                     title="", 
                     hover_data=['날짜', '상태'])

    # 4. 디자인 디테일
    fig.update_traces(
        marker=dict(
            size=26, 
            color=df_expanded['색상'], 
            symbol=df_expanded['모양'],
            line=dict(width=1, color='#D3D3D3')
        ),
        textfont=dict(
            color=df_expanded['글자색'], 
            size=11, 
            family="Arial", 
            weight="bold"
        ),
        textposition='middle center'
    )
    
    fig.update_xaxes(
        tickformat="%y년 %m월", 
        dtick="M1", 
        title_text="",
        tickangle=0,
        showgrid=True,
        gridcolor='#F0F0F0',
        minor=dict(
            dtick=7 * 24 * 60 * 60 * 1000, 
            tick0="2025-10-27", 
            showgrid=True,
            gridcolor='#F0F0F0',
            griddash='dot', 
            ticklen=0 
        )
    )
    
    fig.update_yaxes(
        title_text="", 
        autorange="reversed", 
        tickfont=dict(size=12)
    )
    
    fig.add_vline(x=today.timestamp() * 1000, line_width=2, line_dash="dot", line_color="#333333", annotation_text="오늘")

    # Streamlit 전용 차트 출력
    st.plotly_chart(fig, use_container_width=True)

except Exception as e:
    st.error(f"오류가 발생했습니다: {e}")
