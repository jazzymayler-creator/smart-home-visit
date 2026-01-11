import streamlit as st
import pandas as pd
import folium
from streamlit_folium import st_folium
import math
import networkx as nx
from networkx.algorithms.approximation import traveling_salesman_problem

# =========================
# ฟังก์ชัน Haversine
# =========================
def haversine(lat1, lon1, lat2, lon2):
    R = 6371  # รัศมีโลก (กม.)
    lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = math.sin(dlat/2)**2 + math.cos(lat1)*math.cos(lat2)*math.sin(dlon/2)**2
    c = 2 * math.asin(math.sqrt(a))
    return R * c

# =========================
# Session state
# =========================
if "calculated" not in st.session_state:
    st.session_state.calculated = False

# =========================
# UI
# =========================
st.title("🏡 Smart Home Visit Planner")
st.write("ระบบวางแผนการเยี่ยมบ้านนักเรียนอย่างมีประสิทธิภาพ")

uploaded_file = st.file_uploader(
    "📤 อัปโหลดไฟล์ Excel (ต้องมีคอลัมน์: name, Lat, Long)",
    type=["xlsx"]
)

st.subheader("⚙️ กำหนดเงื่อนไข")
speed = st.number_input("🚗 ความเร็วเฉลี่ย (กม./ชม.)", value=60.0)
visit_min = st.number_input("🏠 เวลาเยี่ยมบ้านต่อหลัง (นาที)", value=15.0)
oil_price = st.number_input("⛽ ค่าน้ำมันต่อลิตร (บาท)", value=35.0)
km_per_liter = st.number_input("📏 รถวิ่งได้กี่กม./ลิตร", value=12.0)

# =========================
# ปุ่มคำนวณ
# =========================
if st.button("🧮 คำนวณเส้นทางที่เหมาะสม") and uploaded_file:
    data = pd.read_excel(uploaded_file)

    # สร้างกราฟ
    G = nx.Graph()
    for i in range(len(data)):
        G.add_node(i)

    for i in range(len(data)):
        for j in range(i+1, len(data)):
            d = haversine(
                data.loc[i, "Lat"], data.loc[i, "Long"],
                data.loc[j, "Lat"], data.loc[j, "Long"]
            )
            G.add_edge(i, j, weight=d)

    # TSP
    tsp_idx = traveling_salesman_problem(G, cycle=False)
    st.session_state.tsp_idx = tsp_idx

    # ระยะทางรวม
    total_distance = sum(
        G[tsp_idx[i]][tsp_idx[i+1]]["weight"]
        for i in range(len(tsp_idx)-1)
    )

    travel_time = total_distance / speed
    visit_time = (visit_min / 60) * len(tsp_idx)
    total_time = travel_time + visit_time
    total_cost = (total_distance / km_per_liter) * oil_price

    # เก็บผลลัพธ์
    st.session_state.total_distance = total_distance
    st.session_state.travel_time = travel_time
    st.session_state.total_time = total_time
    st.session_state.total_cost = total_cost
    st.session_state.data = data
    st.session_state.calculated = True

# =========================
# แสดงผลลัพธ์
# =========================
if st.session_state.calculated:
    data = st.session_state.data
    tsp_idx = st.session_state.tsp_idx

    st.subheader("📊 สรุปผลการคำนวณ")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("📏 ระยะทางรวม (กม.)", f"{st.session_state.total_distance:.2f}")
    col2.metric("🚗 เวลาขับรถ (ชม.)", f"{st.session_state.travel_time:.2f}")
    col3.metric("⏱ เวลารวมทั้งหมด (ชม.)", f"{st.session_state.total_time:.2f}")
    col4.metric("💰 ค่าใช้จ่าย (บาท)", f"{st.session_state.total_cost:.2f}")

    # ตารางลำดับ
    st.subheader("📋 ลำดับการเยี่ยมบ้าน")
    order_df = pd.DataFrame({
        "ลำดับ": range(1, len(tsp_idx)+1),
        "ชื่อบ้าน": [data.loc[i, "name"] for i in tsp_idx]
    })
    st.dataframe(order_df)

    # =========================
    # แผนที่
    # =========================
    st.subheader("🗺 แผนที่เส้นทาง")
    m = folium.Map(
        location=[data["Lat"].mean(), data["Long"].mean()],
        zoom_start=12
    )

    route_coords = []
    for order, idx in enumerate(tsp_idx, 1):
        lat, lon, name = data.loc[idx, ["Lat", "Long", "name"]]
        folium.Marker(
            [lat, lon],
            popup=f"{order}. {name}",
            icon=folium.DivIcon(
                html=f"<div style='font-size:10pt;color:black'>{order}</div>"
            )
        ).add_to(m)
        route_coords.append([lat, lon])

    folium.PolyLine(
        locations=route_coords,
        color="blue",
        weight=3
    ).add_to(m)

    st_folium(m, width=750, height=500)
