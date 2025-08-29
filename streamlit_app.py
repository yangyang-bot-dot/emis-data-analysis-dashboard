#######################
# Import libraries
import streamlit as st
import pandas as pd
import altair as alt
import plotly.express as px

#######################
# Page configuration
st.set_page_config(
    page_title="UCAPSS Dashboard",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="expanded"
)

alt.themes.enable("default")

#######################
# CSS styling
st.markdown("""
<style>
[data-testid="block-container"] {
    padding-left: 2rem;
    padding-right: 2rem;
    padding-top: 1rem;
    padding-bottom: 0rem;
    margin-bottom: -7rem;
}
[data-testid="stVerticalBlock"] {
    padding-left: 0rem;
    padding-right: 0rem;
}
/* KPI 카드 흰색 */
[data-testid="stMetric"] {
    background-color: #ffffff;
    border: 1px solid #e0e0e0;
    border-radius: 10px;
    text-align: center;
    padding: 15px 0;
    box-shadow: 0px 2px 4px rgba(0,0,0,0.1);
}
[data-testid="stMetricLabel"] {
  display: flex;
  justify-content: center;
  align-items: center;
}
</style>
""", unsafe_allow_html=True)

#######################
# Load data
try:
    df = pd.read_csv("emis.csv", encoding="cp949")
except UnicodeDecodeError:
    df = pd.read_csv("emis.csv", encoding="utf-8-sig")

# 숫자형 변환
for col in ["CO", "NOx", "SOx", "TSP", "PM-10", "PM-2.5", "VOC", "NH3", "BC"]:
    df[col] = pd.to_numeric(df[col], errors="coerce")

# 합계 필드
df["합계배출량"] = df[["CO","NOx","SOx","TSP","PM-10","PM-2.5","VOC","NH3","BC"]].sum(axis=1)

#######################
# 시도별 중심 좌표 매핑 (대표 위도/경도)
sido_coords = {
    "서울특별시": [37.5665, 126.9780],
    "부산광역시": [35.1796, 129.0756],
    "대구광역시": [35.8714, 128.6014],
    "인천광역시": [37.4563, 126.7052],
    "광주광역시": [35.1595, 126.8526],
    "대전광역시": [36.3504, 127.3845],
    "울산광역시": [35.5384, 129.3114],
    "세종특별자치시": [36.4800, 127.2890],
    "경기도": [37.4138, 127.5183],
    "강원도": [37.8228, 128.1555],
    "충청북도": [36.6358, 127.4914],
    "충청남도": [36.5184, 126.8000],
    "전라북도": [35.7167, 127.1440],
    "전라남도": [34.8161, 126.4630],
    "경상북도": [36.4919, 128.8889],
    "경상남도": [35.4606, 128.2132],
    "제주특별자치도": [33.4996, 126.5312]
}
df_sido = df.groupby("시도")["합계배출량"].sum().reset_index()
df_sido["lat"] = df_sido["시도"].map(lambda x: sido_coords.get(x, [0,0])[0])
df_sido["lon"] = df_sido["시도"].map(lambda x: sido_coords.get(x, [0,0])[1])

#######################
# Dashboard Main Panel
col = st.columns((1.5, 4.5, 2), gap='medium')

# ---------------------------
# col[0] - 요약 지표
# ---------------------------
with col[0]:
    st.subheader("요약 지표")

    total_all = df["합계배출량"].sum()
    st.metric("전국 총배출량 (모든 오염물질)", f"{total_all:,.0f} ton")

    # Top 시도
    top_sido = df_sido.sort_values("합계배출량", ascending=False).head(1)
    if not top_sido.empty:
        st.metric("최대 배출 시도", f"{top_sido.iloc[0]['시도']} : {top_sido.iloc[0]['합계배출량']:,.0f} ton")

    # Top 배출원
    if "배출원중분류" in df.columns:
        top_source = (
            df.groupby("배출원중분류")["합계배출량"].sum()
            .sort_values(ascending=False).head(1)
        )
        st.metric("최대 배출원(중분류)", f"{top_source.index[0]} : {top_source.values[0]:,.0f} ton")

    # Top 연료
    if "연료대분류" in df.columns:
        top_fuel = (
            df.groupby("연료대분류")["합계배출량"].sum()
            .sort_values(ascending=False).head(1)
        )
        st.metric("최대 연료대분류", f"{top_fuel.index[0]} : {top_fuel.values[0]:,.0f} ton")

# ---------------------------
# col[1] - 지도/히트맵
# ---------------------------
with col[1]:
    st.subheader("시도별 배출량 지도 (Bubble Map)")

    fig = px.scatter_geo(
        df_sido,
        lat="lat",
        lon="lon",
        size="합계배출량",
        text="시도",
        projection="mercator",
        title="시도별 배출량 (ton)"
    )

    # 대한민국 남한 영역 + 경계선 표시
    fig.update_geos(
        center={"lat": 36.5, "lon": 127.8},
        lataxis_range=[33, 39],
        lonaxis_range=[124, 131],
        visible=True,
        showland=True,
        landcolor="lightgray",
        showocean=True,
        oceancolor="aliceblue",
        showcountries=True,
        countrycolor="black",
        showcoastlines=True,
        coastlinecolor="black"
    )

    st.plotly_chart(fig, use_container_width=True)

    st.markdown("#### 배출원 × 시도 히트맵")
    if "배출원중분류" in df.columns:
        heatmap_data = (
            df.groupby(["배출원중분류", "시도"])["합계배출량"].sum()
            .reset_index()
            .pivot(index="배출원중분류", columns="시도", values="합계배출량")
            .fillna(0)
        )
        fig2 = px.imshow(
            heatmap_data,
            labels=dict(x="시도", y="배출원중분류", color="배출량"),
            color_continuous_scale="Reds",
            aspect="auto"
        )
        st.plotly_chart(fig2, use_container_width=True)
    else:
        st.info("배출원중분류 컬럼이 없어 히트맵 표시 불가")

# ---------------------------
# col[2] - 랭킹/세부정보
# ---------------------------
with col[2]:
    st.subheader("Top 랭킹")

    st.markdown("#### Top 5 시도")
    st.table(df_sido.sort_values("합계배출량", ascending=False).head(5))

    if "배출원중분류" in df.columns:
        st.markdown("#### Top 5 배출원(중분류)")
        top_source5 = (
            df.groupby("배출원중분류")["합계배출량"].sum()
            .sort_values(ascending=False).head(5)
        )
        st.table(top_source5)

    if "연료대분류" in df.columns:
        st.markdown("#### Top 5 연료대분류")
        top_fuel5 = (
            df.groupby("연료대분류")["합계배출량"].sum()
            .sort_values(ascending=False).head(5)
        )
        st.table(top_fuel5)

    st.markdown("---")
    with st.expander("ℹ️ About"):
        st.write("""
        - 데이터: 국가 대기오염물질 배출량 (emis.csv)
        - 분석 범위: 모든 오염물질, 배출원, 연료 포함
        - 지도: GeoJSON 없이 시도 중심 좌표 기반 버블 맵
        - 경계: 국가 경계선 + 해안선 표시
        """)
