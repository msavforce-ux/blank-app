import streamlit as st
import pandas as pd
import google.generativeai as genai
from PIL import Image

# 1. KONFIGŪRACIJA
st.set_page_config(page_title="Gargždų Sąmata AI", layout="wide")

st.title("🏗️ Išmanioji Sąmata: Gargždų Sandėlys")
st.write("Profesionali versija su Gemini AI nuotraukų atpažinimu")

# Duomenų bazė (Session State)
if 'df' not in st.session_state:
    st.session_state.df = pd.DataFrame({
        "Pavadinimas": ["Civilinis draudimas", "Grunto perstūmimas", "Grunto kasimas", "Mūro darbai"],
        "Kiekis": [1.0, 600.0, 4400.0, 185.0],
        "Bazinė €": [2100.0, 3.0, 5.5, 85.0],
        "Tikra €": [2100.0, 3.2, 5.1, 82.5],
        "Subrangovas": ["-", "-", "-", "-"]
    })

# 2. ŠONINIS MENIU
with st.sidebar:
    st.header("🔑 AI Nustatymai")
    api_key = st.text_input("Įveskite Gemini API raktą:", type="password")
    
    st.divider()
    st.header("📸 Snippet analizė")
    img_file = st.file_uploader("Įkelti pasiūlymo nuotrauką", type=['png', 'jpg', 'jpeg'])

# 3. AI LOGIKA
if img_file and api_key:
    try:
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel('gemini-1.5-flash')
        
        img = Image.open(img_file)
        st.sidebar.image(img, caption="Analizuojama...")

        if st.sidebar.button("🤖 ANALIZUOTI SU AI"):
            with st.spinner('AI skaito nuotrauką...'):
                prompt = """
                Iš šios statybos darbų sąmatos nuotraukos ištrauk tik vieną skaičių - vieneto kainą (įkainį). 
                Atsakymą pateik TIK tokiu formatu: KAINA: [skaičius], SUBRANGOVAS: [pavadinimas].
                """
                response = model.generate_content([prompt, img])
                text = response.text
                
                if "KAINA:" in text:
                    import re
                    kaina_match = re.search(r"KAINA:\s*([\d.]+)", text)
                    if kaina_match:
                        st.session_state['last_ai_price'] = float(kaina_match.group(1))
                    if "SUBRANGOVAS:" in text:
                        st.session_state['last_ai_vendor'] = text.split("SUBRANGOVAS:")[1].strip()
                
                st.sidebar.success(f"Atpažinta: {st.session_state.get('last_ai_price')} €")

    except Exception as e:
        st.sidebar.error(f"Klaida: {e}")

# 4. PATVIRTINIMAS
if 'last_ai_price' in st.session_state:
    st.info(f"🤖 AI nuskaityta kaina: **{st.session_state['last_ai_price']} €**")
    target_work = st.selectbox("Kuriam darbui priskirti?", st.session_state.df["Pavadinimas"])
    if st.button("✅ PATVIRTINTI"):
        idx = st.session_state.df[st.session_state.df['Pavadinimas'] == target_work].index
        st.session_state.df.at[idx[0], 'Tikra €'] = st.session_state['last_ai_price']
        st.session_state.df.at[idx[0], 'Subrangovas'] = st.session_state.get('last_ai_vendor', 'Atpažinta AI')
        del st.session_state['last_ai_price']
        st.rerun()

# 5. LENTELĖ
df = st.session_state.df.copy()
df["Pelnas/Nuostolis (€)"] = (df["Bazinė €"] - df["Tikra €"]) * df["Kiekis"]

def color_rows(val):
    if val < 0: return 'background-color: #ffcccc' # Raudona (nuostolis)
    if val > 0: return 'background-color: #ccffcc' # Žalia (pelnas)
    return ''

st.subheader("Gargždų objekto pelno kontrolė")
st.dataframe(df.style.applymap(color_rows, subset=['Pelnas/Nuostolis (€)']), use_container_width=True)
