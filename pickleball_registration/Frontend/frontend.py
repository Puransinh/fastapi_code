import  streamlit as st
import  requests
from streamlit_cookies_manager import EncryptedCookieManager
from streamlit_autorefresh import st_autorefresh
from qr_code import generate_upi_qr

LOGIN_API = "http://127.0.0.1:8000/login"
SIGN_API = "http://127.0.0.1:8000/singup"
GET_ALL_COURTS="http://127.0.0.1:8000/api/get_all_courts"
UPDATE_COURT_STATUS="http://127.0.0.1:8000/api/update_court_status"


st.set_page_config(page_title="Court Booking", layout="wide")
st_autorefresh(interval=60 * 1000, key="court_refresh")
def load_css(file_name):
    with open(file_name) as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

load_css("styles.css")
cookies=EncryptedCookieManager(
    prefix='pickle-world',
    password='super-secret-key'
)

if not cookies.ready():
    st.stop()


if 'user_already_created' not in st.session_state:
    st.session_state.user_already_created=True


# ---------- session init ----------
if "page" not in st.session_state:
    st.session_state.page = "courts"

if "selected_court" not in st.session_state:
    st.session_state.selected_court = None

if "qr_court" not in st.session_state:
    st.session_state.qr_court = None

table_placeholder = st.empty()
token = cookies.get("token")
user_login=cookies.get("user_login",False)
if not token:
    token = 'abc'
headers = {
        "Authorization": f"Bearer {token}"
    }
if st.session_state.user_already_created and not user_login:
        st.title("Login Page")
        name=st.text_input('Enter Username')
        pwd=st.text_input('Enter Password',type='password')
        confirm=st.button('Login')
        if confirm:
            res=requests.post(LOGIN_API,params={"user_name":name,"password":pwd})
            if res.status_code==200:
                st.session_state.token=res.json()['access_token']
                cookies['token'] = res.json()['access_token']
                cookies['user_id']=str(res.json()['user_id'])
                cookies['user_login'] = str(True)
                cookies.save()
                st.rerun()
            elif res.status_code==404 or res.status_code==401:
                st.session_state.user_already_created=False
                st.rerun()

elif user_login:
        @st.cache_data(ttl=55)
        def get_courts_data():
            response = requests.get(GET_ALL_COURTS,headers=headers)
            return response

        # ================= QR PAGE =================
        if st.session_state.page == "qr":

            st.markdown("## 💳 Scan & Pay")

            court = st.session_state.qr_court

            if court:
                qr_bytes = generate_upi_qr(
                    upi_id="yourupi@bank",
                    name="Court Booking",
                    amount=100,
                )

                st.image(qr_bytes, width=250)
                st.markdown(f"### 🏟️ {court['name']}")

            # ✅ Back button (FIXED)
            if st.button("⬅️ Back to Courts", use_container_width=True):
                st.session_state.page = "courts"
                st.session_state.qr_court = None
                st.rerun()

            st.stop()
        ## Court Page
        if st.session_state.page == "courts":

            with table_placeholder.container():
                courts = get_courts_data()
                if courts.status_code==200:
                    courts=courts.json()
                elif courts.status_code>=500:
                    st.write("Error in getting Courts data")
                else:
                    cookies['user_login']=str(False)
                    st.rerun()


            # ---------- header ----------
            st.markdown("""
            <div class="app-header">
                <div class="app-title">🏟️ Court Booking</div>
                <div class="app-subtitle">Select a court to continue booking</div>
            </div>
            """, unsafe_allow_html=True)

            colors = ["#eef4ff", "#eefaf0", "#fff6ee", "#f7eff"]
            cols = st.columns(4)

            for i, court in enumerate(courts):

                selected_class = ""
                if (
                        st.session_state.selected_court
                        and st.session_state.selected_court["name"] == court["name"]
                ):
                    selected_class = "selected-card"

                status_class = "available" if court["status"] == "Available" else "booked"
                disabled_class = "disabled" if court["status"] != "Available" else ""

                with cols[i % 4]:

                    minutes_text = ""
                    if court.get("available_in") is not None:
                        minutes_text = f"<p>⏱ Court Available in: <b>{court['available_in']} min</b></p>"

                    # 🎨 Court Card
                    st.markdown(
                        f"""
                        <div class="court-wrapper">
                            <div class="court-card {selected_class} {disabled_class}" 
                                 style="background:{colors[i % 4]}">
                                <div>
                                    <h3>{court['name']}</h3>
                                    <p>👥 Capacity: <b>{court['max_people']}</b></p>
                                    <p class="{status_class}">{court['status']}</p>
                                    {minutes_text}
                                </div>
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

                    # 🔘 Buttons
                    is_available = court["status"] == "Available"
                    btn_cols = st.columns(2)

                    # ===== SELECT =====
                    with btn_cols[0]:
                        select_clicked = st.button(
                            "Select",
                            key=f"select_{i}_{court['name']}",
                            disabled=not is_available,
                            use_container_width=True,
                        )

                    # ===== SHOW QR =====
                    with btn_cols[1]:
                        qr_clicked = st.button(
                            "Show QR",
                            key=f"qr_{i}_{court['name']}",
                            use_container_width=True,
                        )

                    # ✅ Handle Select
                    if select_clicked and is_available:
                        st.session_state.selected_court = court

                        res = requests.post(
                            UPDATE_COURT_STATUS,
                            json={
                                "court_name": court["name"],
                                "status": 3,
                                "user_id": cookies.get("user_id"),
                            },
                            headers=headers
                        )

                        if res.status_code == 200:
                            st.success(f"✅ Selected: {court['name']}")
                            st.cache_data.clear()
                            st.rerun()
                        else:
                            st.error("Error in Booking Court")

                    # ✅ Navigate to QR page
                    if qr_clicked:
                        st.session_state.qr_court = court
                        st.session_state.page = "qr"
                        st.rerun()
else:
    st.title("SignUp Page")
    name = st.text_input('Enter Username')
    pwd = st.text_input('Enter Password', type='password')
    gender=st.text_input('Enter Gender')

    col1,col2=st.columns(2)
    with col1:
        sing_up_confirm = st.button('SignUp')
    with col2:
        login_confirm=st.button("Login")
    if sing_up_confirm:
        res = requests.post(SIGN_API, json={"name": name,"gender":gender, "password": pwd})
        if res.status_code==200:
            st.session_state.user_already_created=True
            st.rerun()
        if res.status_code==400:
            st.write(f"Hi, {name} Your Account Is Already Exist. Please Click on Login")
    if login_confirm:
        st.session_state.user_already_created=True
        st.rerun()



