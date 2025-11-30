import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
import pydeck as pdk
import altair as alt
import datetime

# --------------------------------------------------------------------------------
# 0. 공통 로직: 환경 시뮬레이션 & LCC 계산 (Scenario Step 1 & 3 Logic)
# --------------------------------------------------------------------------------

def get_environment_data(month, city):
    """[Step 1] 날짜와 위치 기반 환경 변수 자동 생성 (Digital Twin Data Generator)"""
    # 1. 계절별 기온/습도/자외선(UV) 정의
    if 3 <= month <= 5:
        season, temp, humidity, uv = "봄 (Spring)", 15, 50, 5
    elif 6 <= month <= 8:
        season, temp, humidity, uv = "여름 (Summer)", 30, 85, 9
    elif 9 <= month <= 11:
        season, temp, humidity, uv = "가을 (Autumn)", 18, 60, 4
    else:
        season, temp, humidity, uv = "겨울 (Winter)", -5, 30, 2

    # 2. 지역별 염분 농도 정의
    if city == "부산 (해안가)":
        salinity = 25.0
        location_desc = "Coastal Area (High Salinity)"
    elif city == "제주 (섬)":
        salinity = 35.0
        location_desc = "Island Area (Very High Salinity)"
    else:
        salinity = 3.0
        location_desc = "Inland Urban Area"
    
    return season, temp, humidity, uv, salinity, location_desc

def compute_lcc(t, rul, part, labor, dt, pen, risk):
    """[Step 3] LCC 최적화 비용 계산 함수"""
    if t <= rul: 
        # 예방 정비: 잔여 수명 손실 발생
        return part + labor + (2*dt) + ((rul-t)*pen), abs(t-rul)
    else: 
        # 사후 정비: 고장 리스크 비용 발생
        return part + labor + (12*dt) + ((t-rul)*risk), abs(t-rul)

# --------------------------------------------------------------------------------
# 1. 페이지 설정
# --------------------------------------------------------------------------------
st.set_page_config(page_title="IoT-BIM PdM Platform", page_icon="🏗️", layout="wide")

if 'selected_material' not in st.session_state:
    st.session_state.selected_material = None

# --------------------------------------------------------------------------------
# 2. 인트로 화면 (Intro Slide)
# --------------------------------------------------------------------------------
if st.session_state.selected_material is None:
    st.title("🏗️ IoT-BIM 디지털 트윈 기반 예지보전(PdM) 플랫폼")
    st.markdown("### Digital Twin for Material Lifecycle Management")
    st.info("본 플랫폼은 **재료 과학적 데이터 시뮬레이션**과 **AI 예측 모델**을 결합하여 최적의 유지보수 의사결정을 지원합니다.")
    
    st.markdown("---")
    st.markdown("#### 🎯 분석 대상 재료 선택 (Target Material)")

    col_a, col_b = st.columns(2)
    with col_a:
        with st.container():
            st.subheader("🔩 구조 재료 (Structural)")
            st.markdown("- **대상:** 강철 H빔, 교량 트러스\n- **열화 메커니즘:** 부식 (Corrosion)")
            if st.button("강철 구조물 분석 시작", use_container_width=True):
                st.session_state.selected_material = "Steel"
                st.experimental_rerun()

    with col_b:
        with st.container():
            st.subheader("🎨 비구조 재료 (Non-Structural)")
            st.markdown("- **대상:** 건물 외벽 페인트\n- **열화 메커니즘:** 변색 (Discoloration)")
            if st.button("외부 도장 분석 시작", use_container_width=True):
                st.session_state.selected_material = "Paint"
                st.experimental_rerun()
            
    st.markdown("---")
    st.image("https://images.unsplash.com/photo-1503387762-592deb58ef4e", caption="Smart Construction Management System", use_column_width=True)


# --------------------------------------------------------------------------------
# 3. 메인 대시보드 (Scenario Demonstration)
# --------------------------------------------------------------------------------
else:
    material = st.session_state.selected_material
    
    # ================= [사이드바] Step 1: 데이터 설계 & 환경 변수 =================
    with st.sidebar:
        if st.button("⬅️ 인트로 화면으로 복귀"):
            st.session_state.selected_material = None
            st.experimental_rerun()
        
        st.markdown("---")
        st.header("Step 1. 데이터 & 환경 설정")
        st.caption("GIS 위치 정보와 날짜를 기반으로 환경 변수(ALT 인자)를 자동 생성합니다.")
        
        # 위치 & 날짜 선택
        selected_city = st.selectbox("📍 건물 위치", ["서울 (도심)", "부산 (해안가)", "제주 (섬)"])
        selected_date = st.date_input("📅 점검 날짜", datetime.date(2025, 7, 15))
        
        # 데이터 자동 로딩
        season, temp, humidity, uv, salinity, loc_desc = get_environment_data(selected_date.month, selected_city)
        
        st.success(f"**환경 데이터 로드 완료**")
        st.markdown(f"- **계절:** {season}\n- **위치 특성:** {loc_desc}")
        
        # 환경 변수 표시
        c1, c2 = st.columns(2)
        c1.metric("🌡️ 기온", f"{temp} °C")
        c2.metric("💧 습도", f"{humidity} %")
        c3, c4 = st.columns(2)
        c3.metric("☀️ 자외선", f"{uv}")
        c4.metric("🧂 염분", f"{salinity}")
        
        if humidity >= 80: st.warning("☔ [장마철] 부식 가속 위험")
        if uv >= 8: st.warning("☀️ [폭염] 변색 가속 위험")

    # ================= [로직 분기] 재료별 시뮬레이션 (Step 1 Logic) =================
    decay_rate = 0.0
    
    if material == "Steel":
        # 강철: 온도, 염분, 습도의 복합 영향
        decay_rate = 0.0005 * (1 + (temp/50)) + (salinity/800)
        if humidity >= 80: decay_rate *= 3.0
        
        page_title = "🔩 강철 구조물 부식 모니터링"
        y_label = "잔존 단면적 (%)"
        chart_color = "firebrick"
        factor_msg = f"현재 **염분농도({salinity}mg/L)**와 **습도({humidity}%)**가 부식의 주요 원인입니다."

    elif material == "Paint":
        # 페인트: 자외선, 온도 영향 (안정화된 공식)
        decay_rate = 0.0002 * (1 + uv/8) * (1 + abs(temp)/30)
        if uv >= 8: decay_rate *= 1.5
        
        page_title = "🎨 외부 도장 변색 모니터링"
        y_label = "광택 유지율 (%)"
        chart_color = "deeppink"
        factor_msg = f"현재 **자외선 지수({uv})**와 **기온({temp}°C)**이 변색의 주요 원인입니다."

    # RUL 계산
    predicted_rul = int(np.log(70/100) / -decay_rate) if decay_rate > 0 else 3650
    
    # ================= [메인 화면] =================
    st.title(f"{page_title}")
    st.info(f"💡 **AI 분석 결과:** {factor_msg}")
    
    # 2단 구성 (Step 4 디지털 트윈 + Step 2 AI 예측)
    col1, col2 = st.columns([3, 2])

    # --- [왼쪽] Step 4: 디지털 트윈 시각화 ---
    with col1:
        st.subheader("Step 4. Digital Twin (3D Map)")
        st.caption("실제 지도 위에서 재료 상태를 직관적으로 모니터링합니다.")
        
        if "서울" in selected_city: lat, lon = 37.5665, 126.9780
        elif "부산" in selected_city: lat, lon = 35.1796, 129.0756
        else: lat, lon = 33.4996, 126.5312
        
        num_sensors = 200
        prob_crit = min(decay_rate * 600, 0.7)
        status_list = np.random.choice(['Normal', 'Warning', 'Critical'], num_sensors, p=[max(0,1-prob_crit-0.2), 0.2, prob_crit])
        colors = [{'Normal':[0,255,128,180], 'Warning':[255,200,0,200], 'Critical':[255,0,0,255]}[s] for s in status_list]
        
        df_map = pd.DataFrame({
            'lat': lat + np.random.uniform(-0.0004, 0.0004, num_sensors),
            'lon': lon + np.random.uniform(-0.0006, 0.0006, num_sensors),
            'height': np.random.uniform(0, 24, num_sensors),
            'color': colors
        })
        
        view = pdk.ViewState(latitude=lat, longitude=lon, zoom=16.5, pitch=60, bearing=30)
        layer = pdk.Layer("ScatterplotLayer", df_map, get_position='[lon, lat, height]', get_color='color', get_radius=1.5, pickable=True)
        st.pydeck_chart(pdk.Deck(layers=[layer], initial_view_state=view, map_style='mapbox://styles/mapbox/dark-v10'))

    # --- [오른쪽] Step 2: AI 열화 예측 ---
    with col2:
        st.subheader(f"Step 2. AI 열화 예측 ({y_label})")
        st.caption("LSTM 모델 개념을 적용하여 RUL과 신뢰구간을 예측합니다.")
        
        days = np.arange(0, 365*10, 30)
        perf = 100 * np.exp(-decay_rate * days)
        
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=days, y=perf, mode='lines', line=dict(color=chart_color, width=3), name='성능 곡선'))
        
        # 신뢰구간 (Probabilistic RUL)
        upper = perf + 5
        lower = perf - 5
        fig.add_trace(go.Scatter(x=days, y=upper, line=dict(width=0), showlegend=False))
        fig.add_trace(go.Scatter(x=days, y=lower, fill='tonexty', fillcolor='rgba(0,100,80,0.2)', line=dict(width=0), name='95% 신뢰구간'))
        
        fig.add_hline(y=70, line_dash="dash", annotation_text="교체 임계점 (70%)")
        fig.update_layout(height=400, margin=dict(t=30, b=0, l=0, r=0), yaxis_range=[0, 110], xaxis_title="경과 시간 (일)", yaxis_title=y_label)
        st.plotly_chart(fig, use_container_width=True)
        
        st.metric("AI 예측 잔존 수명 (RUL)", f"{predicted_rul} 일", delta="-가속 중" if prob_crit > 0.3 else "안정적")

    st.markdown("---")
    
    # ================= [Step 3: LCC 최적화 섹션] =================
    st.subheader("Step 3. 유지보수 최적화 (Optimization)")
    st.markdown("다목적 최적화 알고리즘을 통해 **비용(LCC)**과 **안전(Risk)** 사이의 최적 교체 시점을 도출합니다.")
    
    # 자동 계산 로직
    t_vals = np.arange(1, 3000, 30)
    res = [compute_lcc(t, predicted_rul, 1500000, 500000, 200000, 5000, 50000) for t in t_vals]
    df_res = pd.DataFrame(res, columns=['lcc', 'err'])
    df_res['t'] = t_vals
    
    best = df_res.loc[df_res['lcc'].idxmin()]
    
    rc1, rc2 = st.columns([1, 2])
    with rc1:
        st.success(f"**💰 AI 추천 최적 교체 시기**")
        st.write(f"- 추천 D-Day: **{int(best['t'])}일 후**")
        st.write(f"- 예상 총비용: **{int(best['lcc']):,} 원**")
        
        if predicted_rul < 365: 
            st.error("⚠️ RUL이 임계치에 도달했습니다. 즉시 교체 계획을 수립하세요.")
        else:
            st.info("✅ 현재 상태는 안정적입니다. 예정된 시기에 교체하십시오.")
    
    with rc2:
        base = alt.Chart(df_res).encode(x=alt.X('t', title='교체 시점 (일)'))
        line = base.mark_line(color='blue').encode(y=alt.Y('lcc', title='생애주기비용 (원)'), tooltip=['t', 'lcc'])
        st.altair_chart(line, use_container_width=True)
        
