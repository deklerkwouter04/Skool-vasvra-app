import streamlit as st
import sqlite3
import random
import time
import streamlit.components.v1 as components

# ==========================================
# ⚙️ KONFIGURASIE
# ==========================================
VLAK_ANIMASIE_TYD = 3.0  # Hoeveel sekondes die Matrix-effek moet wys
TYD_PER_VRAAG_BASIS = 20.0 

# --- DATABASIS ---
def init_db():
    conn = sqlite3.connect('skool_kompetisie.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS ranglys 
                 (naam TEXT, punte INTEGER, vak TEXT, level INTEGER)''')
    c.execute("PRAGMA table_info(ranglys)")
    kolomme = [info[1] for info in c.fetchall()]
    if 'level' not in kolomme:
        c.execute("ALTER TABLE ranglys ADD COLUMN level INTEGER DEFAULT 1")
    conn.commit()
    return conn

def stoor_punte(naam, punte, vak, level):
    conn = sqlite3.connect('skool_kompetisie.db')
    c = conn.cursor()
    c.execute("INSERT INTO ranglys (naam, punte, vak, level) VALUES (?, ?, ?, ?)", 
              (naam, punte, vak, level))
    conn.commit()
    conn.close()

# --- MATRIX ANIMASIE (VERBETER) ---
def wys_matrix_skerm():
    matrix_code = """
    <div style="background-color: black; margin: -10px; height: 100vh; width: 100vw; overflow: hidden; position: relative;">
        <canvas id="canvas"></canvas>
        <div style="position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%); color: #00FF41; font-family: 'Courier New', monospace; text-align: center; z-index: 10;">
            <h1 style="font-size: 60px; text-shadow: 0 0 20px #00FF41;">VLAK OP!</h1>
            <p style="font-size: 24px; letter-spacing: 5px;">STELSEL OPGRADEER...</p>
        </div>
    </div>
    <script>
        const canvas = document.getElementById('canvas');
        const ctx = canvas.getContext('2d');
        canvas.height = window.innerHeight;
        canvas.width = window.innerWidth;
        const characters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789$+-*/=%";
        const fontSize = 16;
        const columns = canvas.width / fontSize;
        const drops = [];
        for (let x = 0; x < columns; x++) drops[x] = 1;

        function draw() {
            ctx.fillStyle = "rgba(0, 0, 0, 0.05)";
            ctx.fillRect(0, 0, canvas.width, canvas.height);
            ctx.fillStyle = "#00FF41";
            ctx.font = fontSize + "px monospace";
            for (let i = 0; i < drops.length; i++) {
                const text = characters.charAt(Math.floor(Math.random() * characters.length));
                ctx.fillText(text, i * fontSize, drops[i] * fontSize);
                if (drops[i] * fontSize > canvas.height && Math.random() > 0.975) drops[i] = 0;
                drops[i]++;
            }
        }
        setInterval(draw, 35);
    </script>
    <style>
        body { margin: 0; padding: 0; }
    </style>
    """
    components.html(matrix_code, height=600)

# --- VRAE ---
WISKUNDE_VRAE = {
    1: [("5 + 5", "10"), ("10 - 3", "7"), ("2 x 4", "8")],
    2: [("12 + 15", "27"), ("50 - 25", "25"), ("5 x 5", "25"), ("50 * 10 ", "500"), ("5 x 9", "45")],
    3: [("100 / 4", "25"), ("12 x 12", "144"), ("9 x 8", "72"), ("12 x 12", "144"), ("9 x 8", "72"), ("12 x 12", "144"), ("9 x 8", "72")],
    4: [("100 / 4 x 5", "125"), ("12 x 12", "144"), ("9 x 8", "72"), ("12 x 12", "144"), ("9 x 8", "72"), ("12 x 12", "144"), ("9 x 8", "72")]

}
AFRIKAANS_VRAE = {
    1: [("Sinoniem: vinnig", "gou"), ("Antoniem: koud", "warm")],
    2: [("Meervoud: kind", "kinders"), ("Verkleining: kat", "katjie")]
}

# --- STYLYNG ---
st.set_page_config(page_title="Flash-Learn Meester", layout="centered")

def pasgemaakte_styl():
    st.markdown("""
    <style>
    .hoof-houer { background-color: #ffffff; border-radius: 25px; padding: 30px; box-shadow: 0px 15px 35px rgba(0,0,0,0.1); border: 2px solid #e0e0e0; text-align: center; }
    .stat-ry { display: flex; justify-content: space-around; background-color: #f1f8e9; border-radius: 15px; padding: 10px; margin-bottom: 20px; border: 1px solid #c5e1a5; }
    .stat-waarde { font-size: 22px; color: #33691e; font-weight: bold; margin: 0; }
    .stat-label { font-size: 11px; color: #558b2f; font-weight: bold; text-transform: uppercase; }
    .flits-kaart { font-size: 50px; font-weight: bold; color: #2E7D32; margin: 30px 0; min-height: 100px; display: flex; align-items: center; justify-content: center; }
    .stTextInput input { font-size: 28px !important; text-align: center !important; height: 60px !important; }
    </style>
    """, unsafe_allow_html=True)

# --- INITIALISERING ---
VAKKE = ["Wiskunde", "Afrikaans", "English", "Natuurwetenskap"]

if 'punte' not in st.session_state: st.session_state.punte = 0
if 'levels' not in st.session_state:
    st.session_state.levels = {v: {"lvl": 1, "vrae_klaar": 0} for v in VAKKE}
if 'huidige_vraag' not in st.session_state: st.session_state.huidige_vraag = None
if 'start_tyd' not in st.session_state: st.session_state.start_tyd = None
if 'vlak_styg' not in st.session_state: st.session_state.vlak_styg = False

def genereer_vraag(vak):
    lvl = st.session_state.levels[vak]["lvl"]
    if vak == "Wiskunde" and lvl in WISKUNDE_VRAE: return random.choice(WISKUNDE_VRAE[lvl])
    if vak == "Afrikaans" and lvl in AFRIKAANS_VRAE: return random.choice(AFRIKAANS_VRAE[lvl])
    return ("1 + 1", "2")

def main():
    init_db()
    
    # KONTROLEER VIR MATRIX SKERM
    if st.session_state.vlak_styg:
        wys_matrix_skerm()
        time.sleep(VLAK_ANIMASIE_TYD)
        st.session_state.vlak_styg = False
        st.rerun()

    pasgemaakte_styl()
    
    with st.sidebar:
        st.header("⚙️ Beheer")
        naam = st.text_input("Naam:", "Student")
        vak_keuse = st.selectbox("Kies Vak:", VAKKE)
        
        c1, c2 = st.columns(2)
        if c1.button("💾 Stoor"):
            stoor_punte(naam, st.session_state.punte, vak_keuse, st.session_state.levels[vak_keuse]["lvl"])
            st.toast("Gestoor!")
        if c2.button("🛑 Stop"):
            st.session_state.punte = 0
            st.session_state.huidige_vraag = None
            for v in VAKKE: st.session_state.levels[v] = {"lvl": 1, "vrae_klaar": 0}
            st.rerun()

    huidige_lvl_data = st.session_state.levels[vak_keuse]
    tyd_limiet = TYD_PER_VRAAG_BASIS * (0.95 ** (huidige_lvl_data["lvl"] - 1))

    if st.session_state.huidige_vraag is None:
        v, a = genereer_vraag(vak_keuse)
        st.session_state.huidige_vraag = {"v": v, "a": a}
        st.session_state.start_tyd = time.time()
        st.rerun()

    st.markdown('<div class="hoof-houer">', unsafe_allow_html=True)
    
    verloop = time.time() - st.session_state.start_tyd
    tyd_oor = max(0, tyd_limiet - verloop)
    
    st.markdown(f"""
    <div class="stat-ry">
        <div class="stat-item"><p class="stat-label">Vlak</p><p class="stat-waarde">{huidige_lvl_data['lvl']}</p></div>
        <div class="stat-item"><p class="stat-label">Tyd Oor</p><p class="stat-waarde">{tyd_oor:.1f}s</p></div>
        <div class="stat-item"><p class="stat-label">Punte</p><p class="stat-waarde">{st.session_state.punte}</p></div>
    </div>
    """, unsafe_allow_html=True)

    if tyd_oor > 0:
        st.markdown(f'<div class="flits-kaart">{st.session_state.huidige_vraag["v"]}</div>', unsafe_allow_html=True)
        
        with st.form(key='spel_form', clear_on_submit=True):
            ans = st.text_input("Antwoord:", label_visibility="collapsed", placeholder="Tik hier...")
            if st.form_submit_button("STUUR ANTWOORD", use_container_width=True):
                invoer = str(ans).strip().lower()
                korrek = str(st.session_state.huidige_vraag["a"]).strip().lower()
                
                if invoer == korrek:
                    st.success("✅ KORREK!")
                    st.session_state.punte += 10
                    st.session_state.levels[vak_keuse]["vrae_klaar"] += 1
                    
                    if st.session_state.levels[vak_keuse]["vrae_klaar"] >= 3:
                        st.session_state.levels[vak_keuse]["lvl"] += 1
                        st.session_state.levels[vak_keuse]["vrae_klaar"] = 0
                        st.session_state.vlak_styg = True 
                    
                    time.sleep(0.5)
                    st.session_state.huidige_vraag = None
                    st.rerun()
                else:
                    st.error(f"❌ Verkeerd! Dit was: {korrek}")
                    time.sleep(1.0)
                    st.session_state.huidige_vraag = None
                    st.rerun()
        time.sleep(0.1)
        st.rerun()
    else:
        st.error(f"⌛ TYD IS OM! Dit was: {st.session_state.huidige_vraag['a']}")
        time.sleep(2.0)
        st.session_state.huidige_vraag = None
        st.rerun()

    st.markdown('</div>', unsafe_allow_html=True)

if __name__ == "__main__":
    main()