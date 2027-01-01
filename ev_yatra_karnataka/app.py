
import os
import streamlit as st
from dotenv import load_dotenv
from streamlit.components.v1 import html

from services.maps_service import (
    get_route,
    find_chargers_near_route,
    map_html
)
from services.vehicle_service import find_vehicle
from services.battery_calculator import remaining_range
from services.groq_service import summarize, answer_question


# ==========================================
# CONFIGURATION
# ==========================================

load_dotenv()

st.set_page_config(
    page_title="EV Yatra | Karnataka EV Planner",
    page_icon="🔋",
    layout="wide"
)


# ==========================================
# LOAD EXTERNAL CSS
# ==========================================

def load_css():
    css_path = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "style.css"
    )

    with open(css_path, "r", encoding="utf-8") as f:
        css = f.read()

    st.markdown(
        f"<style>{css}</style>",
        unsafe_allow_html=True
    )


load_css()


# ==========================================
# SESSION STATE
# ==========================================

if "trip_result" not in st.session_state:
    st.session_state.trip_result = None

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []


# ==========================================
# API KEYS
# ==========================================

maps_key = os.getenv("GOOGLE_MAPS_API_KEY", "")
groq_key = os.getenv("GROQ_API_KEY", "")


# ==========================================
# HERO SECTION
# ==========================================

st.html("""
<div style="padding:15px 0 25px 0;">

    <div style="
        color:#20D9E8;
        font-size:13px;
        font-weight:700;
        letter-spacing:3px;
    ">
        SMART MOBILITY • KARNATAKA
    </div>

    <h1 style="
        font-size:44px;
        margin:12px 0 5px 0;
        color:#F5F8FF;
        font-weight:800;
    ">
        ⚡ EV YATRA
    </h1>

    <p style="
        color:#AABBD2;
        font-size:16px;
        margin-top:5px;
    ">
        Your journey, intelligently powered.
        Plan routes, discover charging stations
        and travel with confidence.
    </p>

</div>
""")


# ==========================================
# SIDEBAR - TRIP CONFIGURATION
# ==========================================

with st.sidebar:

    st.html("""
    <div style="padding:10px 0 20px 0;">

        <h2 style="
            color:#20D9E8;
            font-size:23px;
        ">
            ⚡ Trip Configuration
        </h2>

        <p style="
            color:#AABBD2;
            font-size:13px;
        ">
            Enter your vehicle and journey details.
        </p>

    </div>
    """)

    st.markdown("### 🚗 Vehicle Details")

    brand = st.text_input("Car brand", "Tata")

    model = st.text_input(
        "Car model / variant",
        "Nexon EV"
    )

    connector = st.selectbox(
        "Charger connector",
        [
            "CCS2",
            "Type 2",
            "CHAdeMO",
            "GB/T",
            "Other",
            "Not sure"
        ]
    )

    st.markdown("---")

    st.markdown("### 🔋 Battery Information")

    battery = st.slider(
        "Current battery (%)",
        0,
        100,
        65
    )

    st.markdown("---")

    st.markdown("### 📍 Journey Details")

    origin = st.text_input(
        "Starting location",
        "Bengaluru"
    )

    destination = st.text_input(
        "Destination",
        "Mysuru"
    )

    plan_clicked = st.button(
        "⚡ Plan My Journey",
        type="primary",
        use_container_width=True
    )

    st.html("""
    <div style="
        margin-top:25px;
        padding:13px;
        background:#202F46;
        border-radius:12px;
        border:1px solid #405779;
    ">

        <p style="
            color:#20D9E8;
            font-size:12px;
            font-weight:700;
        ">
            POWERED BY AI
        </p>

        <p style="
            color:#AABBD2;
            font-size:12px;
        ">
            Intelligent route planning and
            EV travel assistance.
        </p>

    </div>
    """)


# ==========================================
# PLAN JOURNEY
# ==========================================

if plan_clicked:

    if not all([
        brand.strip(),
        model.strip(),
        origin.strip(),
        destination.strip()
    ]):

        st.error(
            "Please enter the car brand, model, origin and destination."
        )

    elif not maps_key:

        st.error(
            "Add GOOGLE_MAPS_API_KEY to your .env file and restart Streamlit."
        )

    else:

        try:

            with st.spinner(
                "⚡ Calculating your journey and finding charging stations..."
            ):

                vehicle = find_vehicle(brand, model)

                full_range = (
                    vehicle["range_km"] if vehicle else None
                )

                range_now = (
                    remaining_range(full_range, battery)
                    if full_range is not None else None
                )

                route = get_route(
                    origin + ", Karnataka, India",
                    destination + ", Karnataka, India",
                    maps_key
                )

                stations = find_chargers_near_route(
                    route["path"],
                    maps_key
                )

                context = {
                    "brand": brand,
                    "model": model,
                    "connector": connector,
                    "battery": battery,
                    "origin": origin,
                    "destination": destination,
                    "distance_km": route["distance_km"],
                    "range_now_km": range_now,
                    "full_range_km": full_range,
                    "vehicle_found": bool(vehicle),
                    "vehicle_name": (
                        vehicle["name"] if vehicle else None
                    ),
                    "stations": stations
                }

                st.session_state.trip_result = {
                    "route": route,
                    "context": context
                }

                st.session_state.chat_history = []

                if groq_key:

                    intro = summarize(
                        groq_key,
                        brand,
                        model,
                        connector,
                        battery,
                        origin,
                        destination,
                        route["distance_km"],
                        range_now,
                        stations
                    )

                    st.session_state.chat_history = [
                        {
                            "role": "assistant",
                            "content": intro
                        }
                    ]

        except Exception as e:

            st.error(f"Trip planning failed: {e}")


# ==========================================
# DISPLAY TRIP RESULTS
# ==========================================

trip_result = st.session_state.trip_result


if trip_result:

    route = trip_result["route"]
    ctx = trip_result["context"]
    stations = ctx["stations"]


    # ======================================
    # TRIP OVERVIEW
    # ======================================

    st.html("""
    <div style="margin-top:10px;">

        <h2 style="color:#F1F5FC;">
            📊 Trip Overview
        </h2>

        <p style="color:#AABBD2;">
            Your estimated journey information.
        </p>

    </div>
    """)

    a, b, c = st.columns(3)

    with a:

        st.metric(
            "📍 Route Distance",
            f'{ctx["distance_km"]:.1f} km'
        )

    with b:

        if ctx["range_now_km"] is not None:

            st.metric(
                "🔋 Estimated Range",
                f'{ctx["range_now_km"]:.1f} km'
            )

        else:

            st.metric(
                "🔋 Estimated Range",
                "Unavailable"
            )

    with c:

        st.metric(
            "⚡ Current Battery",
            f'{ctx["battery"]}%'
        )


    # ======================================
    # RANGE STATUS
    # ======================================

    if ctx["range_now_km"] is not None:

        if ctx["range_now_km"] >= ctx["distance_km"]:

            st.success(
                "Estimated range covers this route, "
                "but keep a safety reserve."
            )

        else:

            st.warning(
                "Estimated range is shorter than the route. "
                "Consider a charging stop."
            )

    else:

        st.warning(
            "We don't yet have a verified range for this exact "
            "vehicle variant. The route and charging station search "
            "are available, but range-based advice is unavailable."
        )


    # ======================================
    # VEHICLE INFORMATION
    # ======================================

    st.markdown("---")

    st.markdown("### 🚗 Vehicle Information")

    vehicle_col1, vehicle_col2 = st.columns(2)

    with vehicle_col1:

        st.info(
            f"Vehicle: {ctx['brand']} {ctx['model']}"
        )

    with vehicle_col2:

        st.info(
            f"Connector: {ctx['connector']}"
        )


    # ======================================
    # CHARGING STATIONS
    # ======================================

    st.markdown("---")

    st.html("""
    <h2 style="color:#F1F5FC;">
        ⚡ Charging Stations
    </h2>

    <p style="color:#AABBD2;">
        Charging locations discovered near your route.
    </p>
    """)

    if stations:

        for i, station in enumerate(stations, 1):

            with st.container(border=True):

                col1, col2 = st.columns([4, 1])

                with col1:

                    st.markdown(
                        f"### 🔌 {i}. {station['name']}"
                    )

                    st.caption(
                        station.get(
                            "address",
                            "Address not provided"
                        )
                    )

                with col2:

                    if station.get("uri"):

                        st.link_button(
                            "Directions ↗",
                            station["uri"],
                            use_container_width=True
                        )

    else:

        st.info(
            "No charging stations were returned. "
            "This does not prove that none exist."
        )


    # ======================================
    # ROUTE MAP
    # ======================================

    st.markdown("---")

    st.html("""
    <h2 style="color:#F1F5FC;">
        🗺️ Your Route Map
    </h2>

    <p style="color:#AABBD2;">
        Explore your journey and nearby charging locations.
    </p>
    """)

    html(
        map_html(maps_key, route, stations),
        height=540,
        scrolling=False
    )


    # ======================================
    # AI CHATBOT
    # ======================================

    st.markdown("---")

    st.html("""
    <div style="
        padding:18px;
        background:linear-gradient(120deg,#1B2A40,#263B5B);
        border:1px solid #405779;
        border-radius:15px;
        margin-bottom:20px;
    ">

        <h2 style="
            color:#20D9E8;
            margin-bottom:5px;
        ">
            🤖 EV Yatra AI Assistant
        </h2>

        <p style="
            color:#C7D2E3;
            font-size:14px;
        ">
            Ask anything about your route, charging stops,
            battery range or electric vehicles.
        </p>

    </div>
    """)

    if not groq_key:

        st.warning(
            "Add GROQ_API_KEY to your .env file to enable the AI assistant."
        )

    else:

        for message in st.session_state.chat_history:

            with st.chat_message(message["role"]):

                st.markdown(message["content"])

        prompt = st.chat_input(
            "Ask EV Yatra anything..."
        )

        if prompt:

            st.session_state.chat_history.append(
                {
                    "role": "user",
                    "content": prompt
                }
            )

            with st.chat_message("user"):

                st.markdown(prompt)

            with st.chat_message("assistant"):

                with st.spinner("EV Yatra is thinking..."):

                    reply = answer_question(
                        groq_key,
                        st.session_state.chat_history,
                        ctx
                    )

                    st.markdown(reply)

            st.session_state.chat_history.append(
                {
                    "role": "assistant",
                    "content": reply
                }
            )

        if st.button(
            "🗑️ Clear Chat",
            key="clear_chat"
        ):

            st.session_state.chat_history = []
            st.rerun()


# ==========================================
# EMPTY STATE
# ==========================================

else:

    st.html("""
    <div style="
        margin-top:25px;
        padding:45px 25px;
        background:linear-gradient(135deg,#1B2A40,#243A58);
        border:1px solid #405779;
        border-radius:18px;
        text-align:center;
    ">

        <div style="font-size:55px;">
            ⚡
        </div>

        <h2 style="
            color:#20D9E8;
            margin-top:15px;
        ">
            Ready for your next EV journey?
        </h2>

        <p style="
            color:#C7D2E3;
            font-size:15px;
        ">
            Enter your vehicle and destination details
            in the sidebar to start planning.
        </p>

        <p style="
            color:#91A3BD;
            font-size:12px;
        ">
            PLAN • CHARGE • EXPLORE
        </p>

    </div>
    """)


# ==========================================
# FOOTER
# ==========================================

st.markdown("---")

st.html("""
<div style="
    text-align:center;
    padding:20px 10px;
">

    <p style="
        color:#20D9E8;
        font-weight:700;
        font-size:14px;
    ">
        ⚡ EV YATRA
    </p>

    <p style="
        color:#91A3BD;
        font-size:12px;
    ">
        Smart EV Trip Planner | Karnataka, India
    </p>

    <p style="
        color:#71839D;
        font-size:11px;
    ">
        Range estimates are approximate. Google Places results
        may omit stations. Connector compatibility and live
        charging availability are not verified.
    </p>

</div>
""")
