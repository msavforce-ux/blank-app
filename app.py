import streamlit as st
import asyncio

# 1. SPECIALUS PATAISYMAS VERSIJŲ KONFLIKTUI
async def fix_and_install():
    import micropip
    try:
        # Priverstinai įdiegiame tinkamą versiją
        await micropip.install("protobuf==5.28.2", reinstall=True)
        await micropip.install("google-generativeai")
    except Exception as e:
        pass

if 'installed' not in st.session_state:
    with st.spinner("Ruošiamos AI smegenys (tai gali užtrukti iki 30s)..."):
        asyncio.run(fix_and_install())
        st.session_state.installed = True

import pandas as pd
from PIL import Image
try:
    import google.generativeai as genai
except:
    st.error("Nepavyko įkrauti AI modulio. Bandykite perkrauti puslapį (F5).")

# --- TOLIAU PAGRINDINIS PROGRAMOS KODAS ---
st.title("🏗️ Išmanioji Sąmata: Gemini AI versija")

# Duomenų bazė
if 'df' not in st.session_state:
    st.session_state.df = pd.DataFrame({
        "Pavadinimas": ["Civilinis draudimas", "Grunto perstūmimas", "Grunto kasimas", "Mūro darbai"],
        "Kiekis": [1.0, 600.0, 4400.0, 185.0],
        "Bazinė €": [2100.0, 3.0, 5.5, 85.0],
        "Tikra €": [2100.0, 3.2, 5.1, 82.5],
        "Subrangovas": ["-", "-", "-", "-"]
    })

with st.sidebar:
    st.header("🔑 AI Nustatymai")
    api_key = st.text_input("Įveskite Gemini API raktą:", type="password")
    img_file = st.file_uploader("Įkelti snippet'ą", type=['png', 'jpg', 'jpeg'])

if img_file and api_key:
    try:
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel('gemini-1.5-flash')
        img = Image.open(img_file)
        
        if st.sidebar.button("🤖 ANALIZUOTI"):
            with st.spinner('Skaitau...'):
                prompt = "Ištrauk tik vieneto kainą skaičiumi ir subrangovą. Formatas: KAINA: [skaičius], SUBRANGOVAS: [pavadinimas]"
                response = model.generate_content([prompt, img])
                res_text = response.text
                st.sidebar.write(f"AI rado: {res_text}")
                
                # Paprastas ištraukimas
                import re
                prices = re.findall(r"[-+]?\d*\.\d+|\d+", res_text)
                if prices:
                    st.session_state['last_ai_price'] = float(prices[0])
                    st.session_state['last_ai_vendor'] = res_text.split("SUBRANGOVAS:")[1] if "SUBRANGOVAS:" in res_text else "Nežinomas"
    except Exception as e:
        st.error(f"AI klaida: {e}")

# Patvirtinimas ir lentelė (kaip anksčiau)
if 'last_ai_price' in st.session_state:
    st.success(f"Atpažinta kaina: {st.session_state['last_ai_price']} €")
    target = st.selectbox("Kam priskirti?", st.session_state.df["Pavadinimas"])
    if st.button("✅ Patvirtinti"):
        idx = st.session_state.df[st.session_state.df['Pavadinimas'] == target].index
        st.session_state.df.at[idx[0], 'Tikra €'] = st.session_state['last_ai_price']
        st.session_state.df.at[idx[0], 'Subrangovas'] = st.session_state.get('last_ai_vendor', '-')
        del st.session_state['last_ai_price']
        st.rerun()

st.dataframe(st.session_state.df, use_container_width=True)
