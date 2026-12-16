# =====================================================================
#  DATA CORRIDOR: DASHBOARD BELANJA RITEL  (VERSI 2 · GAYA APLIKASI)
#  Dataset : 2.393 rumah tangga, transaksi Januari–Juni 2017
#  Sumber  : notebook Analisis_Ritel_revisi.ipynb (bagian 13, folder dashboard_data/)
#
#  Konsep cerita: pembaca "berjalan" di dalam supermarket.
#    Pintu Masuk (ringkasan) -> Lorong 1–6 (analisis) -> Kasir (rekomendasi).
#
#  Versi 2: tanpa sidebar. Navigasi lewat dok menu melayang di bawah layar,
#  app bar di atas, filter di tombol "Saring", dan ubin lorong di Pintu Masuk.
#
#  Jalankan di komputer/Colab :  streamlit run app.py
#  Deploy                     :  upload ke GitHub, lalu share.streamlit.io
# =====================================================================

import math
import os

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components


# =====================================================================
# 1. PENGATURAN HALAMAN
# =====================================================================
st.set_page_config(
    page_title="Data Corridor · Dashboard Belanja Ritel",
    page_icon="🛒",
    layout="wide",
    initial_sidebar_state="collapsed",
)


# =====================================================================
# 2. PALET WARNA (SATU TEMPAT)
#    Ganti kode warna di sini, semua grafik, label rak, dan struk ikut berubah.
# =====================================================================
WARNA = {
    "kertas": "#EEF5EF",     # latar halaman (hijau sangat muda)
    "putih": "#FFFDF8",      # panel / struk
    "tinta": "#17352A",      # teks utama (hijau tua kehitaman)
    "hijau": "#1F5C46",      # papan lorong, sidebar, garis utama grafik
    "hijau_muda": "#D5E8DA", # latar lembut
    "hijau_terang": "#2E8B57",  # hijau segar: tombol, kupon, label rak
    "sorot": "#D9472B",      # merah tomat: HANYA 1 hal terpenting per grafik
    "abu": "#C5D1C8",        # data pendukung (abu kehijauan)
    "sage": "#9DB8A8",       # data pendukung kedua
    "kraft": "#A8C9B0",      # papan rak (hijau pastel)
    "kuning": "#F4C542",     # stiker promo
    "redup": "#6E7368",      # teks keterangan
}

FOLDER_DATA = "dashboard_data/"

# Tim penyusun (ubah di sini, otomatis ikut di app bar, Pintu Masuk, struk Kasir, dan catatan kaki)
KELOMPOK = "Kelompok 8"
ANGGOTA = [
    ("Fricilia", "5003241024"),
    ("Alifia", "5003241042"),
    ("Harles", "5003241058"),
]


# =====================================================================
# 3. GAYA TAMPILAN (CSS) + ANIMASI
#    Font: Barlow (teks), Barlow Condensed (judul, label harga, angka: gaya papan
#    petunjuk & label rak supermarket) dan IBM Plex Mono (hanya struk & pita LED)
#    (angka, gaya struk kasir). Semua animasi ada di bagian @keyframes.
# =====================================================================
st.markdown(
    f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@500;600;700;800&family=Barlow:wght@400;500;600;700&family=IBM+Plex+Mono:wght@400;500;600&display=swap');

    /* ---------- teks umum ---------- */
    html, body, .stApp, p, li, label, td, th, .stMarkdown {{
        font-family: 'Barlow', sans-serif;
        color: {WARNA["tinta"]};
    }}
    .stApp p, .stApp li {{ font-size: 15px; line-height: 1.55; }}
    h1, h2, h3, h4 {{ font-family: 'Barlow Condensed', sans-serif !important; color: {WARNA["tinta"]}; }}
    /* font eksplisit untuk semua elemen buatan sendiri (supaya tidak jatuh ke font serif) */
    .penjelasan, .label-catatan, .subjudul, .slogan-teks {{ font-family: 'Barlow', sans-serif; }}
    .judul-halaman, .judul-grafik, .label-atas, .stiker, .kupon h4, .papan-judul, .nama-toko,
    .sidebar-judul, .label-angka, .angka-besar {{ font-family: 'Barlow Condensed', sans-serif; }}
    .block-container {{ padding-top: 3.2rem; max-width: 1250px; }}
    header[data-testid="stHeader"] {{ background: transparent; }}

    /* ---------- etalase atas: tenda bergaris + ban berjalan kasir ---------- */
    .tenda {{
        height: 34px; border-radius: 6px 6px 0 0;
        background: repeating-linear-gradient(90deg, {WARNA["hijau"]} 0 46px, {WARNA["putih"]} 46px 92px);
        position: relative;
    }}
    .tenda::after {{          /* pinggiran tenda bergelombang */
        content: ""; position: absolute; left: 0; right: 0; bottom: -14px; height: 14px;
        background: radial-gradient(circle at 23px 0, {WARNA["hijau"]} 22px, transparent 23px) 0 0 / 92px 14px repeat-x,
                    radial-gradient(circle at 69px 0, {WARNA["putih"]} 22px, transparent 23px) 0 0 / 92px 14px repeat-x;
    }}
    .etalase {{
        background: {WARNA["putih"]}; border: 2px solid {WARNA["tinta"]}; border-top: none;
        border-radius: 0 0 6px 6px; padding: 26px 26px 0 26px; margin-bottom: 0;
    }}
    .nama-toko {{ font-weight: 800; font-size: 38px; letter-spacing: 1.5px;
                  text-transform: uppercase; color: {WARNA["hijau"]}; line-height: 1; }}
    .nama-toko span {{ color: {WARNA["hijau_terang"]}; }}
    .slogan {{ font-family: 'Barlow Condensed', sans-serif; font-weight: 600; letter-spacing: 1.5px; font-size: 15px; color: {WARNA["redup"]}; margin: 6px 0 14px 0; }}

    .ban {{ overflow: hidden; position: relative; height: 54px; margin: 0 -26px; }}
    .ban-jalan {{ display: flex; gap: 46px; width: max-content; font-size: 28px;
                  padding-left: 20px; animation: geser 26s linear infinite; }}
    .ban-karet {{ height: 12px; margin: 0 -26px;
                  background: repeating-linear-gradient(90deg, #2b2b2b 0 18px, #4a4a4a 18px 36px);
                  animation: karet 1.2s linear infinite; }}
    @keyframes geser {{ from {{ transform: translateX(0); }} to {{ transform: translateX(-50%); }} }}
    @keyframes karet {{ from {{ background-position: 0 0; }} to {{ background-position: 36px 0; }} }}

    /* ---------- pita promo berjalan (seperti papan LED) ---------- */
    .pita {{ background: {WARNA["hijau"]}; overflow: hidden; border-radius: 0 0 6px 6px; margin-bottom: 26px; }}
    .pita-isi {{ display: inline-block; white-space: nowrap; padding: 9px 0;
                 font-family: 'IBM Plex Mono', monospace; font-size: 14px; color: {WARNA["kuning"]};
                 animation: geser 55s linear infinite; }}
    .pita-isi b {{ color: #fff; font-weight: 600; }}

    /* ---------- papan lorong (judul halaman) yang bergoyang pelan ---------- */
    .papan-lorong {{ display: inline-block; background: {WARNA["hijau"]}; color: #fff; padding: 8px 18px 9px 18px;
                     border-radius: 4px; transform-origin: top center; animation: goyang 5s ease-in-out infinite;
                     box-shadow: 0 6px 0 rgba(0,0,0,0.12); margin-bottom: 14px; position: relative; }}
    .papan-lorong::before, .papan-lorong::after {{   /* tali gantungan */
        content: ""; position: absolute; top: -16px; width: 2px; height: 16px; background: {WARNA["redup"]}; }}
    .papan-lorong::before {{ left: 22px; }}
    .papan-lorong::after {{ right: 22px; }}
    .papan-nomor {{ font-family: 'Barlow Condensed', sans-serif; font-weight: 600; font-size: 14px; letter-spacing: 2px; opacity: .85; }}
    .papan-judul {{ font-weight: 700; font-size: 18px; letter-spacing: 1.8px; text-transform: uppercase; }}
    @keyframes goyang {{ 0%,100% {{ transform: rotate(-1.2deg); }} 50% {{ transform: rotate(1.2deg); }} }}

    .judul-halaman {{ font-weight: 700; font-size: 38px; line-height: 1.1; margin: 4px 0 6px 0; }}
    .subjudul {{ font-size: 17px; color: {WARNA["redup"]}; margin-bottom: 20px; }}

    /* ---------- label harga di rak (kartu KPI) ---------- */
    .label-rak {{ background: {WARNA["putih"]}; border: 2px solid {WARNA["tinta"]}; border-radius: 4px;
                  padding: 0; overflow: hidden; animation: jatuh .7s cubic-bezier(.3,1.5,.6,1) both; }}
    .label-atas {{ background: {WARNA["hijau_terang"]}; color: #fff; padding: 6px 14px; font-weight: 700; font-size: 15px;
                   letter-spacing: 1.4px; text-transform: uppercase; border-bottom: 2px solid {WARNA["tinta"]}; }}
    .label-angka {{ font-weight: 700; font-size: 36px; line-height: 1.1; padding: 10px 14px 2px 14px;
                    white-space: nowrap; color: {WARNA["tinta"]}; }}
    .label-bawah {{ display: flex; align-items: center; justify-content: space-between; gap: 10px; padding: 4px 14px 12px 14px; }}
    .label-catatan {{ font-size: 14px; color: {WARNA["redup"]}; line-height: 1.3; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
    .barcode {{ width: 52px; min-width: 52px; height: 20px;
                background: repeating-linear-gradient(90deg, {WARNA["tinta"]} 0 2px, transparent 2px 4px,
                            {WARNA["tinta"]} 4px 5px, transparent 5px 8px, {WARNA["tinta"]} 8px 11px, transparent 11px 12px); }}
    @keyframes jatuh {{ from {{ opacity: 0; transform: translateY(-18px) rotate(-3deg); }}
                       to {{ opacity: 1; transform: translateY(0) rotate(0); }} }}

    /* ---------- rak: panel konten dengan papan kayu di bawahnya ---------- */
    div[class*="st-key-rak"] {{
        background: {WARNA["putih"]};
        border: 1.5px solid {WARNA["hijau"]};
        border-radius: 4px;
        padding: 16px 20px 20px 20px;
        box-shadow: 0 10px 0 -2px {WARNA["kraft"]}, 0 12px 0 -2px {WARNA["hijau"]};
        margin-bottom: 22px;
        animation: muncul .6s ease-out both;
    }}
    div[class*="st-key-rak"], div[class*="st-key-rak"] div[data-testid="stVerticalBlock"] {{ gap: 0.55rem; }}
    div[class*="st-key-rak"] .penjelasan:last-child {{ margin-bottom: 0; }}
    @keyframes muncul {{ from {{ opacity: 0; transform: translateY(14px); }} to {{ opacity: 1; transform: none; }} }}

    .judul-grafik {{ font-weight: 700; font-size: 23px; line-height: 1.2; margin: 0 0 2px 0; text-align: left; }}
    .penjelasan {{ font-size: 15.5px; line-height: 1.5; margin: 2px 0 4px 0; }}
    .stiker {{ display: inline-block; background: {WARNA["kuning"]}; font-weight: 700; font-size: 14px;
               letter-spacing: 1.2px; padding: 1px 9px; border-radius: 3px; transform: rotate(-2deg);
               text-transform: uppercase; margin-bottom: 4px; }}
    .angka-besar {{ font-weight: 700; font-size: 40px; letter-spacing: .5px; color: {WARNA["sorot"]};
                    white-space: nowrap; line-height: 1.05; margin: 2px 0 4px 0; }}

    /* ---------- struk kasir (dicetak pelan dari atas) ---------- */
    .struk {{ background: #fff; font-family: 'IBM Plex Mono', monospace; font-size: 14px; color: {WARNA["tinta"]};
              padding: 22px 24px 26px 24px; position: relative; margin-bottom: 30px;
              box-shadow: 0 2px 0 rgba(0,0,0,.06); animation: cetak 1.8s steps(18) both; }}
    .struk::after {{ content: ""; position: absolute; left: 0; right: 0; bottom: -12px; height: 12px;
                     background: linear-gradient(135deg, #fff 6px, transparent 0) 0 0 / 12px 12px repeat-x,
                                 linear-gradient(-135deg, #fff 6px, transparent 0) 0 0 / 12px 12px repeat-x; }}
    .struk-kepala {{ text-align: center; border-bottom: 1.5px dashed {WARNA["tinta"]}; padding-bottom: 10px; margin-bottom: 10px; }}
    .struk-kepala b {{ font-size: 17px; letter-spacing: 2px; }}
    .struk-baris {{ display: flex; gap: 10px; padding: 7px 0; border-bottom: 1px dotted {WARNA["abu"]}; }}
    .struk-baris .no {{ min-width: 26px; color: {WARNA["redup"]}; }}
    .struk-baris .isi {{ flex: 1; }}
    .struk-baris .isi small {{ color: {WARNA["redup"]}; font-size: 12.5px; }}
    .struk-baris .kanan {{ white-space: nowrap; font-weight: 600; }}
    .struk-total {{ display: flex; justify-content: space-between; font-weight: 600; font-size: 16px;
                    border-top: 1.5px dashed {WARNA["tinta"]}; margin-top: 10px; padding-top: 10px; }}
    .struk-kaki {{ text-align: center; font-size: 12.5px; color: {WARNA["redup"]}; margin-top: 12px; }}
    .struk em {{ font-style: normal; background: {WARNA["kuning"]}; padding: 0 3px; }}
    @keyframes cetak {{ from {{ clip-path: inset(0 0 100% 0); }} to {{ clip-path: inset(0 0 -20px 0); }} }}

    /* ---------- kupon aksi (penutup tiap halaman) ---------- */
    .kupon {{ border: 2.5px dashed {WARNA["hijau_terang"]}; border-radius: 6px; background: #F3FAF4;
              padding: 16px 22px 12px 22px; position: relative; margin-top: 6px; transition: transform .25s; }}
    .kupon:hover {{ transform: rotate(-0.6deg) scale(1.005); }}
    .kupon-gunting {{ position: absolute; top: -15px; left: 18px; background: {WARNA["kertas"]}; padding: 0 6px;
                      font-size: 18px; animation: gunting 3s ease-in-out infinite; }}
    @keyframes gunting {{ 0%,100% {{ left: 18px; }} 50% {{ left: 70px; }} }}
    .kupon h4 {{ margin: 0 0 6px 0; font-weight: 700; font-size: 21px; color: {WARNA["hijau"]}; text-transform: uppercase; letter-spacing: .8px; }}
    .kupon li {{ font-size: 15px; }}

    /* ---------- papan pengumuman (pesan utama) ---------- */
    .pengumuman {{ background: {WARNA["hijau"]}; color: #fff; border-radius: 6px; padding: 22px 26px;
                   border: 2px solid {WARNA["tinta"]}; margin-bottom: 26px; }}
    .pengumuman p {{ color: #fff; font-size: 17px; line-height: 1.6; margin: 0 0 8px 0; }}
    .pengumuman b {{ color: {WARNA["kuning"]}; }}
    .pengumuman .kecil {{ font-family: 'Barlow Condensed', sans-serif; font-weight: 600; font-size: 15px; letter-spacing: 2px; color: {WARNA["kuning"]}; }}

    /* ---------- expander detail statistik ---------- */
    div[data-testid="stExpander"] details {{ border: 1px dashed {WARNA["abu"]}; border-radius: 4px; background: transparent; }}
    div[data-testid="stExpander"] summary p {{ font-family: 'Barlow Condensed', sans-serif; font-weight: 600; font-size: 16px; letter-spacing: .4px; }}

    /* ---------- sidebar: papan petunjuk lorong ---------- */
    section[data-testid="stSidebar"] {{ background-color: {WARNA["hijau"]}; }}
    section[data-testid="stSidebar"] p,
    section[data-testid="stSidebar"] label,
    section[data-testid="stSidebar"] h1, section[data-testid="stSidebar"] h2,
    section[data-testid="stSidebar"] h3, section[data-testid="stSidebar"] li,
    section[data-testid="stSidebar"] [data-testid="stTickBarMin"],
    section[data-testid="stSidebar"] [data-testid="stTickBarMax"] {{ color: #fff !important; }}
    section[data-testid="stSidebar"] button p {{ color: {WARNA["tinta"]} !important; font-weight: 600; }}
    section[data-testid="stSidebar"] button {{ background: {WARNA["kuning"]}; border: none; }}
    section[data-testid="stSidebar"] hr {{ border-color: rgba(255,255,255,0.25); }}
    section[data-testid="stSidebar"] [role="radiogroup"] label {{
        padding: 6px 8px; border-radius: 4px; transition: background .2s, transform .2s; }}
    section[data-testid="stSidebar"] [role="radiogroup"] label:hover {{ background: rgba(255,255,255,0.10); transform: translateX(4px); }}
    .sidebar-judul {{ font-weight: 800; font-size: 26px; letter-spacing: 1.5px;
                      text-transform: uppercase; color: #fff; }}
    .sidebar-kecil {{ font-family: 'Barlow Condensed', sans-serif; font-weight: 600; font-size: 14px; color: {WARNA["kuning"]}; letter-spacing: 1.5px; }}


    /* ================= VERSI 2: GAYA APLIKASI ================= */
    section[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"],
    [data-testid="collapsedControl"] {{ display: none !important; }}
    .block-container {{ padding-top: 2.4rem; padding-bottom: 140px !important; }}

    /* app bar di atas, dengan garis tenda tipis di tepi atas */
    .appbar {{ display: flex; align-items: center; justify-content: space-between; gap: 14px; flex-wrap: wrap;
               background: {WARNA["putih"]}; border: 2px solid {WARNA["tinta"]}; border-radius: 16px;
               padding: 16px 18px 12px 18px; margin-bottom: 12px; position: relative; overflow: hidden;
               box-shadow: 0 6px 0 {WARNA["kraft"]}; animation: muncul .6s ease-out both; }}
    .appbar::before {{ content: ""; position: absolute; top: 0; left: 0; right: 0; height: 7px;
                       background: repeating-linear-gradient(90deg, {WARNA["hijau"]} 0 26px, {WARNA["putih"]} 26px 52px); }}
    .appbar-kiri {{ display: flex; align-items: center; gap: 12px; }}
    .appbar-logo {{ width: 50px; height: 50px; border-radius: 14px; background: {WARNA["hijau_muda"]};
                    display: flex; align-items: center; justify-content: center; font-size: 28px; }}
    .appbar-logo span {{ display: inline-block; animation: dorong 3s ease-in-out infinite; }}
    @keyframes dorong {{ 0%,100% {{ transform: translateX(-4px) rotate(-5deg); }} 50% {{ transform: translateX(4px) rotate(3deg); }} }}
    .appbar-nama {{ font-family: 'Barlow Condensed', sans-serif; font-weight: 800; font-size: 26px; letter-spacing: 1.5px;
                    text-transform: uppercase; color: {WARNA["hijau"]}; line-height: 1; }}
    .appbar-nama span {{ color: {WARNA["hijau_terang"]}; }}
    .appbar-sub {{ font-size: 13px; color: {WARNA["redup"]}; margin-top: 3px; }}
    .appbar-kanan {{ display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }}
    .pil {{ display: inline-flex; align-items: center; gap: 6px; border-radius: 999px; padding: 6px 13px;
            font-family: 'Barlow Condensed', sans-serif; font-weight: 600; font-size: 14px; letter-spacing: .6px; }}
    .pita {{ border-radius: 12px; margin-bottom: 12px; }}

    /* baris alat: Saring, Kamus, Unduh */
    div.st-key-alat {{ margin-bottom: 14px; }}
    div.st-key-alat button {{ background: {WARNA["putih"]} !important; border: 1.5px solid {WARNA["hijau"]} !important;
                              border-radius: 12px !important; transition: all .2s ease !important; }}
    div.st-key-alat button p {{ font-family: 'Barlow Condensed', sans-serif; font-weight: 700; font-size: 16px;
                                letter-spacing: .6px; color: {WARNA["hijau"]} !important; }}
    div.st-key-alat button:hover {{ background: {WARNA["hijau_muda"]} !important; transform: translateY(-2px); }}
    .info-saring {{ display: flex; align-items: center; gap: 8px; flex-wrap: wrap; min-height: 42px; }}
    .info-saring .pil {{ background: {WARNA["hijau_muda"]}; color: {WARNA["hijau"]}; }}
    .info-saring .pil.aktif {{ background: {WARNA["kuning"]}; color: {WARNA["tinta"]}; }}

    /* dok menu melayang di bawah layar */
    div.st-key-dok {{
        position: fixed; left: 50%; bottom: 14px; transform: translateX(-50%); z-index: 1000;
        width: min(1120px, 96vw); background: rgba(255,253,248,.95); backdrop-filter: blur(12px);
        border: 2px solid {WARNA["tinta"]}; border-radius: 22px; padding: 7px 9px;
        box-shadow: 0 6px 0 {WARNA["kraft"]}, 0 18px 36px rgba(23,53,42,.18);
        animation: naikDok .7s cubic-bezier(.2,.8,.2,1) both;
    }}
    @keyframes naikDok {{ from {{ opacity: 0; transform: translate(-50%, 40px); }} to {{ opacity: 1; transform: translate(-50%, 0); }} }}
    div.st-key-dok [data-testid="stHorizontalBlock"] {{ flex-wrap: nowrap !important; gap: 5px !important; }}
    div.st-key-dok [data-testid="stColumn"], div.st-key-dok [data-testid="column"] {{ min-width: 0 !important; flex: 1 1 0 !important; width: auto !important; }}
    div.st-key-dok button {{
        background: transparent !important; border: none !important; border-radius: 16px !important;
        padding: 8px 4px !important; box-shadow: none !important; transition: all .25s ease !important; min-height: 0 !important;
    }}
    div.st-key-dok button p {{ font-family: 'Barlow Condensed', sans-serif; font-weight: 700; font-size: 15px !important;
                               letter-spacing: .5px; color: {WARNA["redup"]} !important;
                               white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
    div.st-key-dok button span {{ color: {WARNA["redup"]}; }}
    div.st-key-dok button:hover {{ background: {WARNA["hijau_muda"]} !important; transform: translateY(-3px) !important; }}
    div[class*="st-key-nav_"][class*="_on"] button {{ background: {WARNA["hijau"]} !important; box-shadow: 0 6px 14px rgba(31,92,70,.30) !important; }}
    div[class*="st-key-nav_"][class*="_on"] button p, div[class*="st-key-nav_"][class*="_on"] button span {{ color: #fff !important; }}
    @media (max-width: 820px) {{ div.st-key-dok button p {{ display: none; }} }}

    /* ubin lorong di Pintu Masuk */
    div[class*="st-key-ubin"] {{
        background: {WARNA["putih"]}; border: 1.5px solid {WARNA["hijau"]}; border-radius: 8px;
        padding: 14px 16px 16px 16px; margin-bottom: 18px;
        box-shadow: 0 8px 0 -2px {WARNA["kraft"]}, 0 10px 0 -2px {WARNA["hijau"]};
        transition: transform .25s ease; animation: jatuh .7s cubic-bezier(.3,1.5,.6,1) both;
    }}
    div[class*="st-key-ubin"]:hover {{ transform: translateY(-5px); }}
    div[class*="st-key-ubin"] button {{ background: {WARNA["hijau_terang"]} !important; border: none !important; border-radius: 10px !important; }}
    div[class*="st-key-ubin"] button p, div[class*="st-key-ubin"] button span {{ color: #fff !important; font-family: 'Barlow Condensed', sans-serif;
                                                                              font-weight: 700; letter-spacing: 1px; }}
    div[class*="st-key-ubin"] button:hover {{ background: {WARNA["hijau"]} !important; }}
    .ubin-atas {{ display: flex; justify-content: space-between; align-items: flex-start; }}
    .ubin-emoji {{ font-size: 42px; line-height: 1; display: inline-block; animation: lompat 2.8s ease-in-out infinite; }}
    @keyframes lompat {{ 0%,100% {{ transform: translateY(0); }} 50% {{ transform: translateY(-7px) rotate(-6deg); }} }}
    .ubin-judul {{ font-family: 'Barlow Condensed', sans-serif; font-weight: 700; font-size: 21px; line-height: 1.15; margin-top: 8px; }}
    .ubin-isi {{ font-size: 14px; color: {WARNA["redup"]}; line-height: 1.4; min-height: 40px; margin-bottom: 4px; }}
    .judul-bagian {{ font-family: 'Barlow Condensed', sans-serif; font-weight: 700; font-size: 25px; margin: 6px 0 10px 2px; }}

    /* kartu tim penyusun */
    .tim-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 12px; margin-top: 6px; }}
    .anggota {{ display: flex; align-items: center; gap: 12px; background: {WARNA["kertas"]}; border: 1.5px dashed {WARNA["hijau"]};
                border-radius: 10px; padding: 10px 12px; animation: jatuh .7s cubic-bezier(.3,1.5,.6,1) both; transition: transform .25s; }}
    .anggota:hover {{ transform: translateY(-4px) rotate(-1deg); }}
    .avatar {{ width: 46px; height: 46px; min-width: 46px; border-radius: 50%; background: {WARNA["hijau"]}; color: #fff;
               display: flex; align-items: center; justify-content: center; font-family: 'Barlow Condensed', sans-serif;
               font-weight: 800; font-size: 22px; box-shadow: 0 0 0 4px {WARNA["hijau_muda"]}; animation: denyut 2.6s ease-in-out infinite; }}
    @keyframes denyut {{ 0%,100% {{ box-shadow: 0 0 0 4px {WARNA["hijau_muda"]}; }} 50% {{ box-shadow: 0 0 0 8px rgba(213,232,218,.45); }} }}
    .anggota-nama {{ font-family: 'Barlow Condensed', sans-serif; font-weight: 700; font-size: 20px; line-height: 1.1; }}
    .anggota-nrp {{ font-family: 'IBM Plex Mono', monospace; font-size: 13px; color: {WARNA["redup"]}; }}

    /* ---------- hormati pengguna yang mematikan animasi ---------- */
    @media (prefers-reduced-motion: reduce) {{
        *, *::before, *::after {{ animation: none !important; transition: none !important; }}
    }}
    </style>
    """,
    unsafe_allow_html=True,
)


# =====================================================================
# 4. FORMAT ANGKA INDONESIA
#    2251408 -> "$2,25 jt" | 12345 -> "12.345" | 0,0001 -> "< 0,001"
# =====================================================================
def angka(x, desimal=0):
    teks = f"{x:,.{desimal}f}"
    return teks.replace(",", "#").replace(".", ",").replace("#", ".")


def dolar(x):
    if abs(x) >= 1_000_000:
        return "$" + angka(x / 1_000_000, 2) + " juta"
    if abs(x) >= 1_000:
        return "$" + angka(x / 1_000, 1) + " rb"
    return "$" + angka(x, 2)


def teks_p(p):
    if p < 0.001:
        return "< 0,001"
    return angka(p, 3)


# =====================================================================
# 5. FUNGSI KECIL UNTUK TAMPILAN (dipakai berulang)
# =====================================================================
def rak(nama):
    """Panel konten bergaya rak toko. 'nama' harus unik dalam satu halaman."""
    return st.container(key="rak_" + nama)


def judul_grafik(teks, stiker=None):
    """Lapis 1: judul = kesimpulan. Stiker kuning opsional di atasnya."""
    label = f'<span class="stiker">{stiker}</span><br>' if stiker else ""
    st.markdown(f'{label}<div class="judul-grafik">{teks}</div>', unsafe_allow_html=True)


def penjelasan(teks):
    """Lapis 2: penjelasan untuk orang awam."""
    st.markdown(f'<div class="penjelasan">{teks}</div>', unsafe_allow_html=True)


def detail_statistik(teks_markdown):
    """Lapis 3: rincian untuk pembaca statistik (tertutup secara default)."""
    with st.expander("📐 Detail statistik"):
        st.markdown(teks_markdown)


def kupon_aksi(daftar_aksi):
    """Penutup setiap halaman: kupon berisi 1–2 aksi konkret."""
    isi = "".join(f"<li>{a}</li>" for a in daftar_aksi)
    st.markdown(
        f'<div class="kupon"><span class="kupon-gunting">✂</span>'
        f'<h4>Jadi, apa yang harus dilakukan toko?</h4><ul>{isi}</ul></div>',
        unsafe_allow_html=True,
    )


def rapikan(fig, tinggi=330):
    """Gaya grafik: tanpa grid, tanpa bingkai, angka bergaya struk."""
    fig.update_layout(
        height=tinggi,
        margin=dict(l=8, r=36, t=8, b=8),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Barlow, sans-serif", size=14, color=WARNA["tinta"]),
        separators=",.",
        showlegend=False,
        hoverlabel=dict(font_family="Barlow, sans-serif", bgcolor=WARNA["putih"], bordercolor=WARNA["tinta"]),
        bargap=0.38,
    )
    fig.update_xaxes(showgrid=False, zeroline=False, showline=False, ticks="",
                     tickfont=dict(family="Barlow Condensed, sans-serif", size=14, color=WARNA["redup"]))
    fig.update_yaxes(showgrid=False, zeroline=False, showline=False, ticks="",
                     tickfont=dict(family="Barlow", size=13, color=WARNA["tinta"]))
    return fig


def tampilkan(fig):
    st.plotly_chart(fig, config={"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d"]})


TEKS_LABEL = dict(family="Barlow Condensed, sans-serif", size=15, color=WARNA["tinta"])


# =====================================================================
# 5b. GRAFIK BERGERAK
#     tampilkan_animasi(fig): batang tumbuh dari nol, garis tergambar dari kiri,
#     otomatis saat halaman dibuka + tombol "▶ putar ulang".
#     Caranya: membuat beberapa "bingkai" (frame) Plotly dari 0% sampai 100%.
# =====================================================================
JUMLAH_BINGKAI = 22
OPSI_ANIMASI = {"frame": {"duration": 45, "redraw": True}, "transition": {"duration": 0},
                "fromcurrent": False, "mode": "immediate"}


def _rentang(nilai, ruang=0.22):
    """Rentang sumbu tetap supaya sumbu tidak ikut bergeser selama animasi."""
    nilai = [v for v in nilai if v is not None and not (isinstance(v, float) and math.isnan(v))]
    if not nilai:
        return None
    bawah, atas = min(0, min(nilai)), max(0, max(nilai))
    jarak = (atas - bawah) or 1
    return [bawah - (jarak * ruang if bawah < 0 else 0), atas + jarak * ruang]


def buat_bingkai(fig):
    """Membuat daftar bingkai animasi dari grafik yang sudah jadi."""
    akhir = [t.to_plotly_json() for t in fig.data]
    bingkai = []
    for i in range(JUMLAH_BINGKAI + 1):
        p = 1 - (1 - i / JUMLAH_BINGKAI) ** 3          # gerak cepat lalu melambat (ease-out)
        terakhir = i == JUMLAH_BINGKAI
        data = []
        for tr in akhir:
            tipe = tr.get("type", "scatter")
            d = {"type": tipe}
            if tipe == "bar":
                sumbu = "x" if tr.get("orientation") == "h" else "y"
                nilai = list(tr.get(sumbu, []))
                d[sumbu] = [v * p if v is not None else None for v in nilai]
                if tr.get("text") is not None and not isinstance(tr.get("text"), str):
                    d["text"] = list(tr["text"]) if terakhir else [""] * len(nilai)
                if "error_x" in tr:
                    d["error_x"] = {"visible": terakhir}
                if "error_y" in tr:
                    d["error_y"] = {"visible": terakhir}
            elif tipe == "scatter" and "lines" in (tr.get("mode") or "lines"):
                x, y = list(tr.get("x", [])), list(tr.get("y", []))
                k = max(1, math.ceil(len(x) * p))
                d["x"], d["y"] = x[:k], y[:k]
                if isinstance(tr.get("text"), (list, tuple)):
                    d["text"] = list(tr["text"])[:k]
            elif tipe == "scatter":
                d["visible"] = True if terakhir else False   # titik/label muncul di akhir
            data.append(d)
        bingkai.append(go.Frame(data=data, name=str(i)))
    return bingkai


def tampilkan_animasi(fig):
    """Menampilkan grafik Plotly yang bergerak (di dalam iframe kecil)."""
    fig = go.Figure(fig)
    # kunci rentang sumbu sesuai data akhir
    for tr in fig.data:
        if tr.type == "bar":
            # ikutkan ujung garis galat (error bar) supaya tidak terpotong
            ujung = list(tr.x if tr.orientation == "h" else tr.y)
            galat = tr.error_x if tr.orientation == "h" else tr.error_y
            if galat is not None and galat.array is not None:
                ujung = ujung + [v + e for v, e in zip(ujung, galat.array) if v is not None and e is not None]
            if tr.orientation == "h" and fig.layout.xaxis.range is None:
                fig.update_xaxes(range=_rentang(ujung))
            elif tr.orientation != "h" and fig.layout.yaxis.range is None:
                fig.update_yaxes(range=_rentang(ujung, 0.18))
        elif tr.type == "scatter" and tr.x is not None and len(tr.x) and isinstance(tr.x[0], (int, float, np.integer, np.floating)):
            if fig.layout.xaxis.range is None:
                fig.update_xaxes(range=[min(tr.x), max(tr.x)])
            if fig.layout.yaxis.range is None and tr.y is not None and len(tr.y):
                fig.update_yaxes(range=_rentang(list(tr.y), 0.12))
    bingkai = buat_bingkai(fig)
    for tr, awal in zip(fig.data, bingkai[0].data):     # mulai dari bingkai 0 (kosong)
        tr.update({k: v for k, v in awal.to_plotly_json().items() if k != "type"})
    fig.frames = bingkai
    tinggi = int(fig.layout.height or 330)
    fig.update_layout(
        margin=dict(t=max(36, fig.layout.margin.t or 0)),
        updatemenus=[dict(type="buttons", showactive=False, x=1, y=1.0, xanchor="right", yanchor="bottom",
                          pad=dict(t=0, r=0), bgcolor=WARNA["putih"], bordercolor=WARNA["hijau"], borderwidth=1,
                          font=dict(family="Barlow Condensed, sans-serif", size=11, color=WARNA["hijau"]),
                          buttons=[dict(label="▶ putar ulang", method="animate", args=[None, OPSI_ANIMASI])])],
    )
    isi = fig.to_html(full_html=False, include_plotlyjs="cdn", auto_play=True, animation_opts=OPSI_ANIMASI,
                      default_height=f"{tinggi}px", default_width="100%",
                      config={"displaylogo": False, "displayModeBar": False, "responsive": True})
    components.html(
        '<link href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@500;600;700&family=Barlow:wght@400;500;600&display=swap" rel="stylesheet">'
        '<style>body{margin:0;background:transparent;overflow:hidden}</style>' + isi,
        height=tinggi + 8,
    )


def grafik_klik(fig, kunci):
    """Grafik yang bisa diklik. Mengembalikan daftar titik yang dipilih (kosong jika belum diklik)."""
    fig.update_layout(clickmode="event+select")
    hasil = st.plotly_chart(fig, key=kunci, on_select="rerun", selection_mode="points",
                            config={"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d"]})
    try:
        return list(hasil["selection"]["points"])
    except (TypeError, KeyError, AttributeError):
        return []


# =====================================================================
# 6. MEMBACA DATA (cache supaya cepat)
# =====================================================================
@st.cache_data
def baca(nama_file, **opsi):
    return pd.read_csv(FOLDER_DATA + nama_file, **opsi)


def baca_jika_ada(nama_file):
    if os.path.exists(FOLDER_DATA + nama_file):
        return baca(nama_file)
    return None


rt_asli = baca("rumah_tangga.csv")
rt_departemen = baca("rt_departemen.csv")
rt_mingguan = baca("rt_mingguan.csv")
rt_hari_jam = baca("rt_hari_jam.csv")
kategori_populer = baca("kategori_populer.csv")
pemilihan_k = baca("pemilihan_k.csv")
kampanye8 = baca("kampanye8_perubahan.csv")
tukar_tipe = baca("tukar_per_tipe.csv")
kampanye_aktif = baca("kampanye_aktif.csv", parse_dates=["start_date", "end_date"])
kruskal = baca("kruskal_wallis.csv")
chi_segmen = baca("chi_square_segmen.csv")
normalitas = baca("normalitas.csv")
odds_ratio = baca("odds_ratio.csv")
regresi = baca("regresi_linear.csv")
korelasi = baca("korelasi_spearman.csv", index_col=0)
aturan = baca("aturan_keranjang.csv")
masalah = baca("masalah_data.csv")

# file tambahan dari revisi notebook
ketahanan = baca_jika_ada("kampanye8_ketahanan.csv")
lilliefors = baca_jika_ada("normalitas_lilliefors.csv")
kruskal_holm = baca_jika_ada("kruskal_wallis_holm.csv")
tukar_cluster = baca_jika_ada("tukar_tipe_cluster.csv")
auc_cv = baca_jika_ada("auc_validasi_silang.csv")
regresi_hc3 = baca_jika_ada("regresi_linear_hc3.csv")
uji_dunn = baca_jika_ada("uji_dunn.csv")


# =====================================================================
# 7. MERAPIKAN DATA UNTUK TAMPILAN
# =====================================================================
NAMA_SEGMEN = {
    "1. Juara": "Juara",
    "2. Setia": "Setia",
    "3. Sesekali": "Sesekali",
    "4. Hampir Hilang": "Hampir Hilang",
}
IKON_SEGMEN = {"Juara": "🏆", "Setia": "💚", "Sesekali": "🛍️", "Hampir Hilang": "💤"}
URUTAN_SEGMEN = list(NAMA_SEGMEN.values())

rt = rt_asli.copy()
rt["segmen"] = rt["segmen"].map(NAMA_SEGMEN)
for kolom in ["umur_grup", "pendapatan_grup", "punya_anak"]:
    rt[kolom] = rt[kolom].fillna("Tidak diketahui")
rt["penerima_kampanye"] = np.where(rt["jml_kampanye"] > 0, "Ya", "Tidak")

NAMA_DEPT = {
    "GROCERY": "Bahan makanan kemasan", "DRUG GM": "Obat & kebutuhan rumah",
    "PRODUCE": "Sayur & buah", "FUEL": "BBM", "MEAT": "Daging segar",
    "MEAT-PCKGD": "Daging kemasan", "DELI": "Deli (siap saji)",
    "MISCELLANEOUS": "Lain-lain", "PASTRY": "Kue & roti manis",
    "NUTRITION": "Produk nutrisi", "SEAFOOD-PCKGD": "Seafood kemasan",
    "FLORAL": "Bunga", "SALAD BAR": "Salad bar", "COSMETICS": "Kosmetik",
    "SEAFOOD": "Seafood segar", "SPIRITS": "Minuman beralkohol",
    "GARDEN CENTER": "Perlengkapan kebun",
}


def nama_dept(d):
    return NAMA_DEPT.get(d, d.title())


NAMA_KATEGORI = {
    "SOFT DRINKS": "Minuman ringan", "FLUID MILK PRODUCTS": "Susu cair",
    "BAKED BREAD/BUNS/ROLLS": "Roti", "CHEESE": "Keju", "BAG SNACKS": "Keripik kemasan",
    "BEEF": "Daging sapi", "TROPICAL FRUIT": "Buah tropis", "EGGS": "Telur",
    "REFRGRATD JUICES/DRNKS": "Jus & minuman dingin", "COLD CEREAL": "Sereal",
    "CANDY - CHECKLANE": "Permen dekat kasir", "LUNCHMEAT": "Daging olahan",
    "FRZN MEAT/MEAT DINNERS": "Daging & lauk beku", "FROZEN PIZZA": "Pizza beku", "SOUP": "Sup",
    "ONIONS": "Bawang", "POTATOES": "Kentang", "DRY NOODLES/PASTA": "Mi & pasta kering",
    "VEGETABLES - SHELF STABLE": "Sayur kaleng", "VEGETABLES - ALL OTHERS": "Sayur segar lain",
    "DRY BN/VEG/POTATO/RICE": "Beras & kacang kering", "TOMATOES": "Tomat",
    "SALAD MIX": "Salad siap saji", "SALD DRSNG/SNDWCH SPRD": "Saus salad & olesan",
    "CONVENIENT BRKFST/WHLSM SNACKS": "Snack sarapan", "CONDIMENTS/SAUCES": "Bumbu & saus",
    "MEAT - SHELF STABLE": "Daging kaleng",
}


def nama_kategori(k):
    return NAMA_KATEGORI.get(k, k.title())


EMOJI_KATEGORI = {
    "ONIONS": "🧅", "POTATOES": "🥔", "DRY NOODLES/PASTA": "🍝", "VEGETABLES - SHELF STABLE": "🥫",
    "VEGETABLES - ALL OTHERS": "🥦", "DRY BN/VEG/POTATO/RICE": "🫘", "TOMATOES": "🍅", "SALAD MIX": "🥗",
    "SALD DRSNG/SNDWCH SPRD": "🫙", "COLD CEREAL": "🥣", "CONVENIENT BRKFST/WHLSM SNACKS": "🥞",
    "CONDIMENTS/SAUCES": "🧂", "MEAT - SHELF STABLE": "🥫", "SOUP": "🍜",
}


URUTAN_HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]

KAMUS = {
    "RFM": "Menilai pelanggan dari kapan terakhir belanja (Recency), seberapa sering (Frequency), dan berapa banyak uangnya (Monetary).",
    "Segmen": "Kelompok pelanggan yang cara belanjanya mirip.",
    "K-Means": "Cara komputer mengelompokkan pelanggan secara otomatis berdasarkan kemiripan.",
    "p-value": "Peluang hasil ini muncul hanya karena kebetulan. Di bawah 0,05 dianggap nyata.",
    "Ukuran efek": "Seberapa besar perbedaannya dalam praktik, bukan hanya nyata atau tidak.",
    "Odds ratio": "Berapa kali lebih mungkin sesuatu terjadi dibanding kelompok pembanding.",
    "AUC": "Nilai 0,5–1 untuk ketepatan menebak. 0,5 = menebak asal, 1 = sempurna.",
    "Lift": "Berapa kali dua produk lebih sering dibeli bersama dibanding kebetulan.",
    "Uji plasebo": "Mengulang uji di waktu SEBELUM promosi. Kalau sudah ada selisih, selisih itu bukan karena promosi.",
}


# =====================================================================
# 8. NAVIGASI GAYA APLIKASI: app bar + baris alat (Saring, Kamus, Unduh) + dok menu
# =====================================================================
HALAMAN = [
    "Pintu Masuk · Ringkasan",
    "Lorong 1 · Masalah Data",
    "Lorong 2 · Pola Belanja",
    "Lorong 3 · Segmen Pelanggan",
    "Lorong 4 · Kampanye & Kupon",
    "Lorong 5 · Siapa Pelanggannya",
    "Lorong 6 · Produk Dibeli Bersama",
    "Kasir · Rekomendasi",
]
# (ikon Material, nama pendek di dok) untuk tiap halaman, urutannya sama dengan HALAMAN
MENU_DOK = [
    (":material/storefront:", "Beranda"),
    (":material/inventory_2:", "Data"),
    (":material/schedule:", "Pola"),
    (":material/groups:", "Segmen"),
    (":material/sell:", "Promo"),
    (":material/family_restroom:", "Pembeli"),
    (":material/shopping_basket:", "Keranjang"),
    (":material/receipt_long:", "Kasir"),
]

FILTER_AWAL = {
    "f_segmen": [], "f_umur": [], "f_pendapatan": [], "f_anak": [],
    "f_dept": [], "f_minggu": (2, 26), "f_kampanye": "Semua",
}
for kunci, nilai in FILTER_AWAL.items():
    if kunci not in st.session_state:
        st.session_state[kunci] = nilai
if "halaman" not in st.session_state:
    st.session_state["halaman"] = HALAMAN[0]


def reset_filter():
    for kunci, nilai in FILTER_AWAL.items():
        st.session_state[kunci] = nilai


def pindah(tujuan):
    """Dipanggil saat tombol dok / ubin diklik."""
    st.session_state["halaman"] = tujuan


halaman = st.session_state["halaman"]

# --- app bar ---
st.markdown(
    f"""
    <div class="appbar">
      <div class="appbar-kiri">
        <div class="appbar-logo"><span>🛒</span></div>
        <div><div class="appbar-nama">Data <span>Corridor</span></div>
             <div class="appbar-sub">Dashboard belanja ritel · 2.393 rumah tangga</div></div>
      </div>
      <div class="appbar-kanan">
        <span class="pil" style="background:{WARNA["hijau_muda"]};color:{WARNA["hijau"]}">📍 {halaman.split(" · ")[0]}</span>
        <span class="pil" style="background:{WARNA["kuning"]};color:{WARNA["tinta"]}">👥 {KELOMPOK}</span>
        <span class="pil" style="background:{WARNA["hijau"]};color:#fff">🗓️ Jan–Jun 2017</span>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# --- pita promo berjalan (tampil di semua halaman) ---
pesan_pita = (
    "PROMO INFO ✦ <b>28% pelanggan</b> menyumbang <b>58% penjualan</b> ✦ "
    "kampanye terbesar: tambahan bersih hanya <b>+2,9%</b> (tidak nyata) ✦ "
    "paling ramai: <b>akhir pekan, 15.00–19.00</b> ✦ "
    "pembeli bawang <b>3,9×</b> lebih mungkin beli kentang ✦ "
    "data keluarga hanya menjelaskan <b>6 dari 100</b> perbedaan belanja ✦ "
)
st.markdown(f'<div class="pita"><span class="pita-isi">{pesan_pita * 4}</span></div>', unsafe_allow_html=True)

# --- dok menu melayang (posisinya diatur CSS: menempel di bawah layar) ---
with st.container(key="dok"):
    kolom_dok = st.columns(len(HALAMAN))
    for i, (k, nama, (ikon_menu, pendek)) in enumerate(zip(kolom_dok, HALAMAN, MENU_DOK)):
        with k:
            st.button(pendek, icon=ikon_menu, key=f"nav_{i}_{'on' if nama == halaman else 'off'}",
                      on_click=pindah, args=(nama,), help=nama, use_container_width=True)

# --- baris alat: Saring belanjaan, Kamus, Unduh, dan ringkasan filter ---
jumlah_filter = sum(1 for kunci, nilai in FILTER_AWAL.items() if st.session_state[kunci] != nilai)
with st.container(key="alat"):
    k_saring, k_kamus, k_unduh, k_info = st.columns([1.25, 1.05, 1.25, 3.4], vertical_alignment="center")
    with k_saring:
        label_saring = f"Saring belanjaan · {jumlah_filter}" if jumlah_filter else "Saring belanjaan"
        with st.popover("🧺 " + label_saring, use_container_width=True):
            st.markdown('<div class="judul-grafik">🧺 Saring belanjaan</div>', unsafe_allow_html=True)
            st.caption("Kosong = semua pelanggan. Pilihan berlaku di semua lorong.")
            st.multiselect("Segmen pelanggan", URUTAN_SEGMEN, key="f_segmen", placeholder="Semua")
            st.multiselect("Kelompok umur", sorted(rt["umur_grup"].unique()), key="f_umur", placeholder="Semua")
            st.multiselect("Kelompok pendapatan", sorted(rt["pendapatan_grup"].unique()), key="f_pendapatan", placeholder="Semua")
            st.multiselect("Punya anak", sorted(rt["punya_anak"].unique()), key="f_anak", placeholder="Semua")
            daftar_dept = (rt_departemen.groupby("department")["penjualan"].sum()
                           .sort_values(ascending=False).index.tolist())
            st.multiselect("Departemen produk", daftar_dept, key="f_dept", placeholder="Semua", format_func=nama_dept)
            st.slider("Rentang minggu", 2, 26, key="f_minggu",
                      help="Minggu 1 dan 27 tidak lengkap, jadi tidak ditampilkan.")
            st.radio("Penerima kampanye", ["Semua", "Ya", "Tidak"], key="f_kampanye", horizontal=True)
            st.button("↺ Kosongkan keranjang filter", on_click=reset_filter, use_container_width=True)
    with k_kamus:
        with st.popover("📖 Kamus istilah", use_container_width=True):
            for istilah, arti in KAMUS.items():
                st.markdown(f"**{istilah}**: {arti}")


# =====================================================================
# 9. MENERAPKAN FILTER
# =====================================================================
rt_f = rt.copy()
if st.session_state.f_segmen:
    rt_f = rt_f[rt_f["segmen"].isin(st.session_state.f_segmen)]
if st.session_state.f_umur:
    rt_f = rt_f[rt_f["umur_grup"].isin(st.session_state.f_umur)]
if st.session_state.f_pendapatan:
    rt_f = rt_f[rt_f["pendapatan_grup"].isin(st.session_state.f_pendapatan)]
if st.session_state.f_anak:
    rt_f = rt_f[rt_f["punya_anak"].isin(st.session_state.f_anak)]
if st.session_state.f_kampanye != "Semua":
    rt_f = rt_f[rt_f["penerima_kampanye"] == st.session_state.f_kampanye]

id_terpilih = rt_f["household_id"]
minggu_awal, minggu_akhir = st.session_state.f_minggu
minggu_penuh = (minggu_awal, minggu_akhir) == (2, 26)
ada_filter_dept = len(st.session_state.f_dept) > 0

mingguan_f = rt_mingguan[rt_mingguan["household_id"].isin(id_terpilih)
                         & rt_mingguan["week"].between(minggu_awal, minggu_akhir)]
dept_f = rt_departemen[rt_departemen["household_id"].isin(id_terpilih)]
if ada_filter_dept:
    dept_f = dept_f[dept_f["department"].isin(st.session_state.f_dept)]
hari_jam_f = rt_hari_jam[rt_hari_jam["household_id"].isin(id_terpilih)]
kampanye8_f = kampanye8[kampanye8["household_id"].isin(id_terpilih)]

with k_unduh:
    st.download_button(
        "⬇ Unduh data (CSV)",
        data=rt_f.to_csv(index=False).encode("utf-8"),
        file_name="rumah_tangga_terfilter.csv",
        mime="text/csv",
        use_container_width=True,
    )
with k_info:
    teks_info = f'<span class="pil">🏠 {angka(len(rt_f))} dari {angka(len(rt))} rumah tangga</span>'
    if jumlah_filter:
        teks_info += f'<span class="pil aktif">🏷️ {jumlah_filter} filter aktif</span>'
    else:
        teks_info += '<span class="pil">✓ semua pelanggan</span>'
    st.markdown(f'<div class="info-saring">{teks_info}</div>', unsafe_allow_html=True)


# =====================================================================
# 10. ETALASE ATAS (tenda, ban berjalan kasir, pita promo)
#     Tampil di semua halaman. Bagian yang bergerak ada di CSS @keyframes.
# =====================================================================
barang = "🥕 🍞 🥛 🧀 🍎 🥚 🧅 🥔 🍅 🥫 🍝 🥬 🍌 🥩 🧃 🍕"
barang_dua_kali = "".join(f"<span>{b}</span>" for b in (barang.split() * 2))


def etalase_sambutan():
    """Tenda bergaris + ban berjalan kasir. Hanya tampil di Pintu Masuk."""
    st.markdown(
        f"""
        <div class="tenda"></div>
        <div class="etalase">
            <div class="nama-toko">Selamat datang di <span>Data Corridor</span> 👋</div>
            <div class="slogan">LAPORAN BELANJA · 2.393 RUMAH TANGGA · JAN–JUN 2017 · PILIH LORONG LEWAT MENU DI BAWAH</div>
            <div class="ban"><div class="ban-jalan">{barang_dua_kali}</div></div>
            <div class="ban-karet"></div>
        </div>
        <div style="height:22px"></div>
        """,
        unsafe_allow_html=True,
    )


if len(rt_f) == 0:
    st.warning("Tidak ada rumah tangga yang cocok dengan filter ini. Buka **Saring belanjaan** di atas, lalu tekan **Kosongkan keranjang filter**.")
    st.stop()


# =====================================================================
# 11. LABEL RAK (KPI) + KEPALA HALAMAN
# =====================================================================
if ada_filter_dept:
    total_penjualan = dept_f["penjualan"].sum()
    catatan_penjualan = "departemen terpilih"
elif not minggu_penuh:
    total_penjualan = mingguan_f["penjualan"].sum()
    catatan_penjualan = f"minggu {minggu_awal}–{minggu_akhir}"
else:
    total_penjualan = rt_f["monetary"].sum()
    catatan_penjualan = "Jan–Jun 2017"

if not minggu_penuh:
    total_kunjungan = mingguan_f["kunjungan"].sum()
    catatan_kunjungan = f"minggu {minggu_awal}–{minggu_akhir}"
else:
    total_kunjungan = rt_f["frequency"].sum()
    catatan_kunjungan = "Jan–Jun 2017"

jumlah_rt = len(rt_f)
rt_tukar = int(rt_f["tukar_kupon"].sum())


def label_rak():
    isi = [
        ("🛒 Kunjungan", angka(total_kunjungan), catatan_kunjungan),
        ("💰 Penjualan", dolar(total_penjualan), catatan_penjualan),
        ("🏠 Rumah tangga", angka(jumlah_rt), f"dari {angka(len(rt))}"),
        ("🎟️ Tukar kupon", angka(rt_tukar), f"{angka(rt_tukar / jumlah_rt * 100, 1)}% rumah tangga"),
    ]
    kolom = st.columns(4)
    for urutan, (k, (label, nilai, catatan)) in enumerate(zip(kolom, isi)):
        k.markdown(
            f'<div class="label-rak" style="animation-delay:{urutan * 0.12:.2f}s">'
            f'<div class="label-atas">{label}</div>'
            f'<div class="label-angka">{nilai}</div>'
            f'<div class="label-bawah"><span class="label-catatan">{catatan}</span><span class="barcode"></span></div>'
            f'</div>',
            unsafe_allow_html=True,
        )
    st.write("")


def kepala_halaman(nomor, nama_lorong, judul, subjudul):
    st.markdown(
        f'<div class="papan-lorong"><div class="papan-nomor">{nomor}</div><div class="papan-judul">{nama_lorong}</div></div>'
        f'<div class="judul-halaman">{judul}</div><div class="subjudul">{subjudul}</div>',
        unsafe_allow_html=True,
    )
    label_rak()


CATATAN_UJI = "ℹ️ Hasil uji statistik di lorong ini dihitung dari **seluruh data** notebook, jadi tidak ikut berubah saat filter dipakai."


# =====================================================================
# Hitungan bersama: profil segmen dan kurva Pareto (ikut filter)
# =====================================================================
profil = (rt_f.groupby("segmen")
          .agg(jumlah_rt=("household_id", "count"),
               hari_sejak=("recency", "median"),
               kunjungan=("frequency", "median"),
               belanja=("monetary", "median"),
               penjualan=("monetary", "sum"),
               tukar_kupon=("tukar_kupon", "mean"))
          .reindex(URUTAN_SEGMEN).dropna(subset=["jumlah_rt"]))
profil["persen_rt"] = profil["jumlah_rt"] / profil["jumlah_rt"].sum() * 100
profil["persen_penjualan"] = profil["penjualan"] / profil["penjualan"].sum() * 100
profil["tukar_kupon"] = profil["tukar_kupon"] * 100

belanja_urut = rt_f["monetary"].sort_values(ascending=False).reset_index(drop=True)
pareto = pd.DataFrame({
    "persen_rt": np.arange(1, len(belanja_urut) + 1) / len(belanja_urut) * 100,
    "persen_penjualan": belanja_urut.cumsum() / belanja_urut.sum() * 100,
})
porsi_20 = pareto.loc[pareto["persen_rt"] <= 20, "persen_penjualan"].max()
if pd.isna(porsi_20):
    porsi_20 = pareto["persen_penjualan"].iloc[0]


def grafik_porsi_segmen(tinggi=290):
    """Batang berpasangan: % rumah tangga (abu) vs % penjualan (tomat)."""
    data = profil.reset_index()
    data["label"] = [f"{IKON_SEGMEN[s]} {s}" for s in data["segmen"]]
    fig = go.Figure()
    fig.add_bar(y=data["label"], x=data["persen_rt"], orientation="h", name="% rumah tangga",
                marker_color=WARNA["abu"], text=[angka(v) + "%" for v in data["persen_rt"]],
                textposition="outside", textfont=TEKS_LABEL,
                hovertemplate="%{y}: %{x:.1f}% rumah tangga<extra></extra>")
    fig.add_bar(y=data["label"], x=data["persen_penjualan"], orientation="h", name="% penjualan",
                marker_color=WARNA["sorot"], text=[angka(v) + "%" for v in data["persen_penjualan"]],
                textposition="outside", textfont=TEKS_LABEL,
                hovertemplate="%{y}: %{x:.1f}% penjualan<extra></extra>")
    fig.update_layout(barmode="group")
    rapikan(fig, tinggi)
    fig.update_layout(bargap=0.3, showlegend=True,
                      legend=dict(orientation="h", y=1.14, x=0, font=dict(size=13)))
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(showticklabels=False)
    return fig


# =====================================================================
# ===== PINTU MASUK: RINGKASAN =====
# =====================================================================
if halaman == HALAMAN[0]:
    etalase_sambutan()
    kepala_halaman("PINTU MASUK", "Selamat datang",
                   "Siapa pelanggan kita, dan apakah promosi berhasil?",
                   "Ringkasan analisis belanja di sebuah supermarket, Januari–Juni 2017")

    st.markdown('<div class="judul-bagian">Mau ke lorong mana hari ini?</div>', unsafe_allow_html=True)
    UBIN = [
        ("🧹", "LORONG 1", "Masalah Data", "10 masalah data dan cara menyortirnya."),
        ("⏰", "LORONG 2", "Pola Belanja", "Kapan toko ramai dan apa yang dibeli."),
        ("👥", "LORONG 3", "Segmen Pelanggan", "Empat kelompok pelanggan dari RFM."),
        ("🎟️", "LORONG 4", "Kampanye & Kupon", "Apakah promosi benar-benar menambah belanja?"),
        ("👨‍👩‍👧", "LORONG 5", "Siapa Pelanggannya", "Peran umur, pendapatan, dan keluarga."),
        ("🧺", "LORONG 6", "Produk Dibeli Bersama", "Pasangan produk yang sering satu keranjang."),
        ("🧾", "KASIR", "Struk Rekomendasi", "Delapan langkah yang bisa langsung dijalankan."),
        ("🔄", "ALAT", "Mulai dari Awal", "Hapus semua filter dan lihat seluruh pelanggan."),
    ]
    for awal in range(0, len(UBIN), 4):
        for urutan, (k, (emoji, nomor, judul, isi)) in enumerate(zip(st.columns(4, gap="medium"), UBIN[awal:awal + 4])):
            i = awal + urutan
            with k:
                with st.container(key=f"ubin_{i}"):
                    st.markdown(
                        f'<div class="ubin-atas"><span class="ubin-emoji" style="animation-delay:{i * 0.25:.2f}s">{emoji}</span>'
                        f'<span class="stiker">{nomor}</span></div>'
                        f'<div class="ubin-judul">{judul}</div><div class="ubin-isi">{isi}</div>',
                        unsafe_allow_html=True,
                    )
                    if i + 1 < len(HALAMAN):
                        st.button("Masuk lorong", key=f"buka_{i}", icon=":material/arrow_forward:",
                                  on_click=pindah, args=(HALAMAN[i + 1],), use_container_width=True)
                    else:
                        st.button("Kosongkan filter", key=f"buka_{i}", icon=":material/restart_alt:",
                                  on_click=reset_filter, use_container_width=True)

    with rak("tim"):
        judul_grafik(f"Disusun oleh {KELOMPOK}", stiker="Tim penyusun")
        kartu_anggota = "".join(
            f'<div class="anggota" style="animation-delay:{i * 0.15:.2f}s"><div class="avatar">{nama[0]}</div>'
            f'<div><div class="anggota-nama">{nama}</div><div class="anggota-nrp">NRP {nrp}</div></div></div>'
            for i, (nama, nrp) in enumerate(ANGGOTA)
        )
        st.markdown(f'<div class="tim-grid">{kartu_anggota}</div>', unsafe_allow_html=True)

    st.markdown(
        """
        <div class="pengumuman">
        <div class="kecil">PENGUMUMAN UNTUK MANAJER TOKO</div><br>
        <p>1. Penjualan sangat bergantung pada <b>sekelompok kecil pelanggan setia</b>: 28% rumah tangga menyumbang 58% penjualan.</p>
        <p>2. Promosi terbesar periode ini <b>tidak terbukti menambah belanja</b>. Penerimanya memang sudah rajin belanja sebelum promosi.</p>
        <p>3. Pilih target promosi dari <b>cara orang berbelanja</b>, bukan umur atau pendapatan, dan uji setiap promosi dengan kelompok pembanding acak.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    k1, k2, k3 = st.columns(3)
    with k1:
        with rak("t1"):
            judul_grafik("Pelanggan Juara", stiker="Temuan 1")
            st.markdown('<div class="angka-besar">28% → 58%</div>', unsafe_allow_html=True)
            penjelasan("28 dari 100 rumah tangga menghasilkan 58 dari setiap 100 dolar penjualan.")
    with k2:
        with rak("t2"):
            judul_grafik("Kampanye terbesar (no. 8)", stiker="Temuan 2")
            st.markdown('<div class="angka-besar">+2,9%</div>', unsafe_allow_html=True)
            penjelasan("Tambahan belanja yang benar-benar karena promosi hanya ±3%, dan masih bisa kebetulan.")
    with k3:
        with rak("t3"):
            judul_grafik("Latar belakang keluarga", stiker="Temuan 3")
            st.markdown('<div class="angka-besar">6 dari 100</div>', unsafe_allow_html=True)
            penjelasan("Umur, pendapatan, dan anak hanya menjelaskan 6% perbedaan belanja.")

    kiri, kanan = st.columns([3, 2])
    with kiri:
        with rak("segmen"):
            if "Juara" in profil.index:
                j = profil.loc["Juara"]
                judul_grafik(f"Juara hanya {angka(j.persen_rt)}% rumah tangga, tapi menyumbang {angka(j.persen_penjualan)}% penjualan")
            else:
                judul_grafik("Porsi rumah tangga dan porsi penjualan tiap segmen")
            tampilkan_animasi(grafik_porsi_segmen())
            penjelasan("Abu-abu = berapa persen pelanggan. Merah = berapa persen uang yang mereka belanjakan.")
    with kanan:
        with rak("peta"):
            judul_grafik("Denah toko ini")
            st.markdown(
                """
                Dashboard ini disusun seperti **berjalan di supermarket**. Pindah lorong lewat **menu di bawah layar**:

                - **Lorong 1–2**: kondisi data dan pola belanja
                - **Lorong 3–5**: siapa pelanggannya dan apakah promosi berhasil
                - **Lorong 6**: produk yang sering dibeli bersama
                - **Kasir**: struk rekomendasi

                Setiap rak berisi **judul = kesimpulan**, penjelasan singkat, dan kotak **📐 Detail statistik**.
                Warna **merah** menandai hal terpenting di tiap grafik.
                """
            )

    kupon_aksi([
        "Jaga pelanggan <b>Juara</b> dengan program loyalitas; lebih dari separuh penjualan datang dari mereka.",
        "Sebelum menambah anggaran promosi, <b>uji dengan kelompok pembanding acak</b>.",
    ])


# =====================================================================
# ===== LORONG 1: MASALAH DATA =====
# =====================================================================
elif halaman == HALAMAN[1]:
    kepala_halaman("LORONG 1", "Gudang & sortir",
                   "Sebelum dipajang, data disortir dulu",
                   "Masalah yang ditemukan di data dan cara menanganinya")

    with rak("tabel"):
        judul_grafik("Ada 10 masalah data, dan semuanya ditangani sebelum analisis")
        dampak = [
            "Deskripsi bilang 1 tahun, padahal transaksi hanya 6 bulan. Analisis kupon semester 2 bisa salah.",
            "Bukan pembelian sungguhan (retur, barang gratis, atau salah catat).",
            "Jumlah barang BBM tercatat sampai puluhan ribu, membuat rata-rata menyesatkan.",
            "Departemen produk tidak diketahui.",
            "Analisis umur/pendapatan hanya bisa memakai ±800 rumah tangga.",
            "Status rumah tidak lengkap.",
            "Status menikah tidak lengkap.",
            "Toko memilih sendiri penerima promosi, jadi perbandingan langsung bisa bias.",
            "Sebagian penerima kampanye 8 juga dapat promosi lain sebelumnya.",
            "Satu rumah tangga terhitung beberapa kali, jadi datanya tidak saling lepas.",
        ]
        tabel = masalah.copy()
        tabel.insert(1, "Dampak", dampak[: len(tabel)])
        tabel["Jumlah"] = tabel["Jumlah"].apply(lambda v: "–" if pd.isna(v) else angka(v))
        tabel.loc[0, "Jumlah"] = "6 bulan"
        tabel = tabel.rename(columns={"Jumlah": "Jumlah baris / RT"})
        st.dataframe(tabel, hide_index=True, use_container_width=True)
        penjelasan("Tiga masalah terbesar: transaksi hanya Jan–Jun, data keluarga hanya untuk sepertiga pelanggan, dan promosi tidak dibagikan acak.")

    kiri, kanan = st.columns(2)
    with kiri:
        with rak("demo"):
            ada = int((rt_f["punya_demografi"] == "Ya").sum())
            tidak = len(rt_f) - ada
            judul_grafik(f"Hanya {angka(ada / len(rt_f) * 100)}% rumah tangga punya data latar belakang keluarga")
            fig = go.Figure(go.Pie(
                labels=["Punya data keluarga", "Tidak punya"], values=[ada, tidak], hole=0.62,
                marker=dict(colors=[WARNA["sorot"], WARNA["abu"]], line=dict(color=WARNA["putih"], width=3)),
                sort=False, direction="clockwise", textinfo="percent", textfont=dict(family="Barlow Condensed, sans-serif", size=14),
                hovertemplate="%{label}: %{value:,.0f} rumah tangga<extra></extra>",
            ))
            rapikan(fig, 280)
            fig.update_layout(showlegend=True, legend=dict(orientation="h", y=-0.05, x=0))
            tampilkan(fig)
            penjelasan("Kesimpulan tentang umur, pendapatan, dan anak hanya berlaku untuk rumah tangga yang datanya ada.")
    with kanan:
        with rak("langkah"):
            judul_grafik("Langkah menyortir data")
            st.markdown(
                """
                1. **Batasi periode** ke Januari–Juni 2017 (transaksi, kampanye, kupon).
                2. **Buang 5.247 baris** bernilai belanja 0 (kurang dari 1% data).
                3. **Gabungkan** transaksi dengan info produk; yang tak dikenal diberi label *TIDAK DIKETAHUI*.
                4. **Ubah teks jadi angka** ("5+" → 5) dan ringkas 12 kelompok pendapatan menjadi 4.
                5. **Ringkas** 723.724 baris transaksi jadi **1 baris per rumah tangga** (kapan terakhir, berapa kali, berapa banyak).
                """
            )

    with rak("hist"):
        judul_grafik("Kebanyakan rumah tangga belanja sedikit, hanya segelintir yang belanja sangat banyak")
        median_belanja = rt_f["monetary"].median()
        fig = px.histogram(rt_f, x="monetary", nbins=50, color_discrete_sequence=[WARNA["abu"]])
        fig.add_vline(x=median_belanja, line_color=WARNA["sorot"], line_width=3)
        fig.add_annotation(x=median_belanja, y=1, yref="paper", text=f"median {dolar(median_belanja)}",
                           showarrow=False, xanchor="left", xshift=8,
                           font=dict(family="Barlow Condensed, sans-serif", color=WARNA["sorot"], size=13))
        fig.update_traces(hovertemplate="Belanja $%{x:,.0f}: %{y} rumah tangga<extra></extra>")
        rapikan(fig, 290)
        fig.update_layout(bargap=0.05)
        fig.update_xaxes(title="Total belanja per rumah tangga, Jan–Jun ($)", tickprefix="$")
        fig.update_yaxes(title="Jumlah rumah tangga")
        tampilkan(fig)
        penjelasan("Bentuknya miring ke kanan. Karena itu kami memakai <b>median</b> (nilai tengah) dan uji yang tidak mensyaratkan data berbentuk lonceng.")
        teks = "**Uji normalitas Kolmogorov–Smirnov.** H₀: data normal; H₁: tidak normal; α = 0,05.\n\n| Variabel | Bentuk | KS | p-value | Skewness | Kesimpulan |\n|---|---|---|---|---|---|\n"
        for _, b in normalitas.iterrows():
            teks += f"| {b['Variabel']} | {b['Bentuk']} | {angka(b['Statistik KS'], 3)} | {teks_p(b['p-value'])} | {angka(b['Skewness'], 2)} | {b['Kesimpulan']} |\n"
        if lilliefors is not None:
            teks += "\n**Lilliefors** (KS yang dikoreksi karena mean dan simpangan baku diambil dari data):\n\n| Variabel | Bentuk | D | p-value | Kesimpulan |\n|---|---|---|---|---|\n"
            for _, b in lilliefors.iterrows():
                teks += f"| {b['Variabel']} | {b['Bentuk']} | {angka(b['Statistik Lilliefors'], 3)} | {teks_p(b['p-value'])} | {b['Kesimpulan']} |\n"
        teks += "\nSemua variabel tidak normal, jadi dipakai uji **non-parametrik**: Wilcoxon, Mann-Whitney U, Kruskal-Wallis, Spearman."
        detail_statistik(teks)

    kupon_aksi([
        "Simpan transaksi <b>setahun penuh</b> dan lengkapi data pelanggan lewat pendaftaran kartu member.",
        "Saat membagikan promosi, <b>sisihkan kelompok pembanding acak</b> agar hasilnya bisa diukur adil.",
    ])


# =====================================================================
# ===== LORONG 2: POLA BELANJA =====
# =====================================================================
elif halaman == HALAMAN[2]:
    kepala_halaman("LORONG 2", "Arus pengunjung",
                   "Kapan toko ramai, dan apa yang dibeli?",
                   "Gambaran umum kebiasaan belanja pelanggan")

    with rak("tren"):
        per_minggu = mingguan_f.groupby("week")["penjualan"].sum().reset_index()
        judul_grafik("Penjualan mingguan stabil, dan tidak melonjak saat kampanye terbesar berjalan")
        fig = go.Figure()
        fig.add_vrect(x0=18.5, x1=26.5, fillcolor=WARNA["kuning"], opacity=0.22, line_width=0)
        fig.add_annotation(x=22.5, y=1.04, yref="paper", text="masa kampanye 8", showarrow=False,
                           font=dict(family="Barlow Condensed, sans-serif", size=12, color=WARNA["redup"]))
        fig.add_scatter(x=per_minggu["week"], y=per_minggu["penjualan"], mode="lines+markers",
                        line=dict(color=WARNA["hijau"], width=3, shape="spline", smoothing=0.5),
                        marker=dict(size=7, color=WARNA["putih"], line=dict(color=WARNA["hijau"], width=2)),
                        hovertemplate="Minggu %{x}: $%{y:,.0f}<extra></extra>")
        rapikan(fig, 300)
        fig.update_xaxes(title="minggu ke-", dtick=2)
        fig.update_yaxes(rangemode="tozero", tickprefix="$", tickfont=dict(family="Barlow Condensed, sans-serif", size=14))
        tampilkan_animasi(fig)
        if len(per_minggu) > 0:
            penjelasan(f"Rata-rata sekitar {dolar(per_minggu['penjualan'].mean())} per minggu. Di area kuning (kampanye 8), garisnya tidak naik tajam.")

    kiri, kanan = st.columns(2)
    with kiri:
        with rak("hari"):
            per_hari = hari_jam_f.groupby("hari")["kunjungan"].sum().reindex(URUTAN_HARI).fillna(0)
            dua = per_hari.sort_values(ascending=False).index[:2].tolist()
            judul_grafik(f"Paling ramai hari {dua[0]} dan {dua[1]}")
            # baca hasil klik terakhir langsung dari status grafik, supaya warna langsung berubah
            try:
                hari_pilih = st.session_state["klik_hari"]["selection"]["points"][0]["x"]
            except (KeyError, IndexError, TypeError):
                hari_pilih = None
            if hari_pilih:
                warna = [WARNA["sorot"] if h == hari_pilih else WARNA["abu"] for h in per_hari.index]
            else:
                warna = [WARNA["sorot"] if h in dua else WARNA["abu"] for h in per_hari.index]
            fig = go.Figure(go.Bar(x=per_hari.index, y=per_hari.values, marker_color=warna,
                                   text=[angka(v / 1000, 1) + " rb" for v in per_hari.values],
                                   textposition="outside", textfont=TEKS_LABEL,
                                   hovertemplate="%{x}: %{y:,.0f} kunjungan<extra></extra>"))
            rapikan(fig, 290)
            fig.update_yaxes(showticklabels=False, rangemode="tozero")
            fig.update_xaxes(tickfont=dict(family="Barlow", size=13, color=WARNA["tinta"]))
            titik = grafik_klik(fig, "klik_hari")
            st.session_state["hari_pilih"] = titik[0].get("x") if titik else None
            penjelasan("Angka = jumlah kunjungan (rb = ribu). Akhir pekan sedikit lebih ramai dari hari kerja.")
            st.caption("👆 Klik salah satu batang hari untuk melihat jam ramainya di sebelah kanan. Klik dua kali di grafik untuk kembali.")
    with kanan:
        with rak("jam"):
          hari_pilih = st.session_state.get("hari_pilih")
          if hari_pilih:
            # --- panel hasil klik: jam ramai pada hari yang dipilih (grafik bergerak) ---
            per_jam = (hari_jam_f[hari_jam_f["hari"] == hari_pilih].groupby("jam")["kunjungan"].sum()
                       .reindex(range(24), fill_value=0))
            tiga = per_jam.sort_values(ascending=False).index[:3].tolist()
            judul_grafik(f"Hari {hari_pilih}: paling ramai pukul {tiga[0]:02d}.00", stiker="Hasil klik")
            warna = [WARNA["sorot"] if j in tiga else WARNA["abu"] for j in per_jam.index]
            fig = go.Figure(go.Bar(x=[f"{j:02d}" for j in per_jam.index], y=per_jam.values, marker_color=warna,
                                   hovertemplate="Pukul %{x}.00: %{y:,.0f} kunjungan<extra></extra>"))
            rapikan(fig, 290)
            fig.update_xaxes(title="jam", dtick=3)
            fig.update_yaxes(showticklabels=False)
            tampilkan_animasi(fig)
            penjelasan(f"Tiga jam tersibuk hari {hari_pilih}: pukul {', '.join(f'{j:02d}.00' for j in sorted(tiga))}. Siapkan kasir tambahan di jam-jam ini.")
          else:
            peta = (hari_jam_f.groupby(["hari", "jam"])["kunjungan"].sum().unstack(fill_value=0)
                    .reindex(URUTAN_HARI).fillna(0))
            judul_grafik("Jam tersibuk: sore hari, sekitar 15.00–19.00")
            fig = go.Figure(go.Heatmap(
                z=peta.values, x=peta.columns, y=peta.index, xgap=2, ygap=2,
                colorscale=[[0, WARNA["putih"]], [0.5, "#F2B9A6"], [1, WARNA["sorot"]]], showscale=False,
                hovertemplate="%{y} pukul %{x}.00: %{z:,.0f} kunjungan<extra></extra>"))
            rapikan(fig, 290)
            fig.update_xaxes(title="jam", dtick=3)
            fig.update_yaxes(autorange="reversed")
            tampilkan(fig)
            penjelasan("Makin merah, makin ramai. Pagi hari kerja paling sepi, cocok untuk promo jam sepi.")

    kiri, kanan = st.columns(2)
    with kiri:
        with rak("dept"):
            per_dept = dept_f.groupby("department")["penjualan"].sum().sort_values(ascending=False).head(10)
            if len(per_dept) > 0:
                porsi = per_dept / dept_f["penjualan"].sum() * 100
                judul_grafik(f"{nama_dept(per_dept.index[0])} adalah tulang punggung toko")
                warna = [WARNA["sorot"] if i == 0 else WARNA["abu"] for i in range(len(per_dept))]
                fig = go.Figure(go.Bar(y=[nama_dept(d) for d in per_dept.index], x=per_dept.values, orientation="h",
                                       marker_color=warna, text=[dolar(v) for v in per_dept.values],
                                       textposition="outside", textfont=TEKS_LABEL,
                                       hovertemplate="%{y}: $%{x:,.0f}<extra></extra>"))
                rapikan(fig, 370)
                fig.update_yaxes(autorange="reversed")
                fig.update_xaxes(showticklabels=False)
                tampilkan_animasi(fig)
                penjelasan(f"Departemen teratas menyumbang {angka(porsi.iloc[0])}% penjualan yang ditampilkan.")
    with kanan:
        with rak("kategori"):
            judul_grafik("Minuman ringan, susu, dan roti paling sering masuk keranjang")
            data = kategori_populer.head(10).copy()
            data["nama"] = data["product_category"].apply(nama_kategori)
            warna = [WARNA["sorot"] if i < 3 else WARNA["abu"] for i in range(len(data))]
            fig = go.Figure(go.Bar(y=data["nama"], x=data["keranjang"], orientation="h", marker_color=warna,
                                   text=[angka(v) for v in data["keranjang"]], textposition="outside",
                                   textfont=TEKS_LABEL,
                                   hovertemplate="%{y}: %{x:,.0f} kunjungan<extra></extra>"))
            rapikan(fig, 370)
            fig.update_yaxes(autorange="reversed")
            fig.update_xaxes(showticklabels=False)
            tampilkan_animasi(fig)
            penjelasan("Angka = jumlah kunjungan yang membeli kategori ini. Barang harian cocok jadi \"magnet\" promosi. (Seluruh data, tidak ikut filter.)")

    with rak("pareto"):
        judul_grafik(f"20% pelanggan teratas menyumbang {angka(porsi_20)}% penjualan")
        fig = go.Figure()
        fig.add_scatter(x=[0, 100], y=[0, 100], mode="lines", line=dict(color=WARNA["abu"], dash="dot"), hoverinfo="skip")
        fig.add_scatter(x=pareto["persen_rt"], y=pareto["persen_penjualan"], mode="lines", fill="tonexty",
                        fillcolor="rgba(31,92,70,0.08)", line=dict(color=WARNA["hijau"], width=3),
                        hovertemplate="%{x:.0f}% pelanggan teratas = %{y:.0f}% penjualan<extra></extra>")
        fig.add_scatter(x=[20], y=[porsi_20], mode="markers+text", marker=dict(color=WARNA["sorot"], size=14),
                        text=[f"   20% → {angka(porsi_20)}%"], textposition="middle right",
                        textfont=dict(family="Barlow Condensed, sans-serif", color=WARNA["sorot"], size=15), hoverinfo="skip")
        rapikan(fig, 320)
        fig.update_xaxes(title="% pelanggan (urut dari belanja terbesar)", ticksuffix="%")
        fig.update_yaxes(title="% penjualan terkumpul", ticksuffix="%", tickfont=dict(family="Barlow Condensed, sans-serif", size=14))
        tampilkan_animasi(fig)
        penjelasan("Garis titik-titik = kalau semua pelanggan belanja sama besar. Kehilangan satu pelanggan besar jauh lebih merugikan.")
        deskriptif = rt_f[["recency", "frequency", "monetary", "rata_keranjang", "porsi_diskon", "porsi_merek_toko"]].describe().T
        deskriptif.index = ["Hari sejak belanja terakhir", "Jumlah kunjungan", "Total belanja ($)",
                            "Belanja per kunjungan ($)", "Porsi diskon (%)", "Porsi merek toko (%)"]
        with st.expander("📐 Detail statistik"):
            st.markdown("**Statistik deskriptif per rumah tangga (ikut filter).** Mean > median → data miring ke kanan.")
            st.dataframe(deskriptif.round(2), use_container_width=True)

    kupon_aksi([
        "Tambah kasir dan stok di <b>sore hari dan akhir pekan</b>.",
        "Beri <b>promo jam sepi</b> di pagi hari kerja agar kunjungan lebih merata.",
    ])


# =====================================================================
# ===== LORONG 3: SEGMEN PELANGGAN =====
# =====================================================================
elif halaman == HALAMAN[3]:
    kepala_halaman("LORONG 3", "Kenali pembeli",
                   "Empat kelompok pelanggan dengan kebiasaan berbeda",
                   "Dikelompokkan dari kapan, seberapa sering, dan seberapa banyak mereka belanja (RFM)")

    r1, r2, r3 = st.columns(3)
    for kol, kode, judul, isi in [
        (r1, "R", "Kapan terakhir belanja?", "Jumlah hari sejak kunjungan terakhir. Makin kecil, makin baru."),
        (r2, "F", "Seberapa sering?", "Jumlah kunjungan selama Januari–Juni 2017."),
        (r3, "M", "Berapa banyak uangnya?", "Total uang yang dibelanjakan selama Januari–Juni 2017."),
    ]:
        with kol:
            with rak("rfm_" + kode):
                st.markdown(f'<div class="angka-besar" style="color:{WARNA["hijau"]}">{kode}</div>', unsafe_allow_html=True)
                judul_grafik(judul)
                penjelasan(isi)

    with rak("porsi"):
        if "Juara" in profil.index:
            j = profil.loc["Juara"]
            judul_grafik(f"Juara: {angka(j.persen_rt)}% pelanggan, {angka(j.persen_penjualan)}% penjualan")
        else:
            judul_grafik("Porsi pelanggan dan porsi penjualan tiap segmen")
        titik_segmen = grafik_klik(grafik_porsi_segmen(300), "klik_segmen")
        penjelasan("Juara dan Setia bersama-sama menghasilkan hampir seluruh penjualan. Hampir Hilang hampir tidak menyumbang apa-apa.")
        st.caption("👆 Klik batang salah satu segmen untuk membuka kartu profilnya.")

    STRATEGI = {
        "Juara": ("Belanja paling baru, paling sering (±2x seminggu), dan paling banyak.",
                  "Program loyalitas, layanan prioritas, kupon ulang tahun."),
        "Setia": ("Rutin belanja ±1x seminggu dengan belanja menengah.",
                  "Naikkan nilai belanja: rekomendasi produk dan paket bundling."),
        "Sesekali": ("Masih aktif, tapi jarang datang dan belanjanya kecil.",
                     "Kupon untuk kunjungan berikutnya."),
        "Hampir Hilang": ("Sudah ±2 bulan tidak belanja.",
                          "Pesan \"kami rindu Anda\" yang murah lewat email/SMS."),
    }
    # --- kartu hasil klik segmen ---
    if titik_segmen:
        label_klik = str(titik_segmen[0].get("y", ""))
        nama_klik = label_klik.split(" ", 1)[1] if " " in label_klik else label_klik
        if nama_klik in profil.index:
            b = profil.loc[nama_klik]
            with rak("klik_segmen_detail"):
                kiri, kanan = st.columns([1, 3])
                kiri.markdown(f'<div style="font-size:84px;text-align:center;animation:jatuh .6s both">{IKON_SEGMEN[nama_klik]}</div>',
                              unsafe_allow_html=True)
                with kanan:
                    judul_grafik(f"{nama_klik}: {angka(b.persen_rt)}% pelanggan → {angka(b.persen_penjualan)}% penjualan", stiker="Hasil klik")
                    penjelasan(f"<i>{STRATEGI[nama_klik][0]}</i><br><b>Strategi:</b> {STRATEGI[nama_klik][1]}<br>"
                               f"Median: terakhir belanja <b>{angka(b.hari_sejak)} hari</b> lalu · <b>{angka(b.kunjungan)}×</b> kunjungan · "
                               f"belanja <b>{dolar(b.belanja)}</b> · tukar kupon <b>{angka(b.tukar_kupon, 1)}%</b>")

    kolom = st.columns(len(profil))
    for k, (nama, b) in zip(kolom, profil.iterrows()):
        with k:
            with rak("seg_" + str(URUTAN_SEGMEN.index(nama))):
                judul_grafik(f"{IKON_SEGMEN[nama]} {nama}")
                st.markdown(
                    f'<div style="font-family:Barlow Condensed,sans-serif;font-size:17px;line-height:1.7;letter-spacing:.5px">'
                    f'RUMAH TANGGA ... <b>{angka(b.jumlah_rt)}</b><br>'
                    f'TERAKHIR ...... <b>{angka(b.hari_sejak)} hr</b><br>'
                    f'KUNJUNGAN ..... <b>{angka(b.kunjungan)}×</b><br>'
                    f'BELANJA ....... <b>{dolar(b.belanja)}</b><br>'
                    f'TUKAR KUPON ... <b>{angka(b.tukar_kupon, 1)}%</b></div>',
                    unsafe_allow_html=True,
                )
                penjelasan(f"<i>{STRATEGI[nama][0]}</i><br><b>Strategi:</b> {STRATEGI[nama][1]}")
    st.caption("Angka hari, kunjungan, dan belanja adalah median (nilai tengah) tiap segmen, ikut filter.")

    with rak("pilih_k"):
        judul_grafik("Empat kelompok paling seimbang: cukup rinci, tetap jelas terpisah")
        kiri, kanan = st.columns(2)
        warna = [WARNA["sorot"] if k == 4 else WARNA["abu"] for k in pemilihan_k["k"]]
        with kiri:
            fig = go.Figure()
            fig.add_scatter(x=pemilihan_k["k"], y=pemilihan_k["inertia"], mode="lines+markers",
                            line=dict(color=WARNA["abu"], width=2), marker=dict(color=warna, size=13),
                            hovertemplate="k = %{x}: inersia %{y:,.0f}<extra></extra>")
            rapikan(fig, 250)
            fig.update_xaxes(title="jumlah kelompok (k)", dtick=1)
            fig.update_yaxes(title="inersia (elbow)", tickfont=dict(family="Barlow Condensed, sans-serif", size=14))
            tampilkan_animasi(fig)
        with kanan:
            fig = go.Figure(go.Bar(x=pemilihan_k["k"], y=pemilihan_k["silhouette"], marker_color=warna,
                                   text=[angka(v, 2) for v in pemilihan_k["silhouette"]], textposition="outside",
                                   textfont=TEKS_LABEL,
                                   hovertemplate="k = %{x}: silhouette %{y:.2f}<extra></extra>"))
            rapikan(fig, 250)
            fig.update_xaxes(title="jumlah kelompok (k)", dtick=1)
            fig.update_yaxes(title="silhouette", showticklabels=False)
            tampilkan_animasi(fig)
        penjelasan("Kiri: setelah 4 kelompok garisnya mulai landai. Kanan: 2 kelompok paling rapi, tapi terlalu kasar (\"rajin\" vs \"jarang\") untuk strategi.")
        detail_statistik(
            "**K-Means pada fitur RFM**\n\n"
            "- recency, frequency, monetary → log(1+x) karena miring → standardisasi (z-score).\n"
            "- k dicoba 2–8, `n_init = 10`, `random_state = 42`.\n"
            "- **Elbow**: inersia mulai melandai di k = 4.\n"
            "- **Silhouette** k = 4 ≈ 0,30 (struktur wajar); tertinggi di k = 2 (0,45) tapi kurang informatif.\n"
            "- Nama segmen diberikan dari urutan median *monetary* tiap kelompok.\n"
            "- Keterbatasan: K-Means mengasumsikan kelompok berbentuk bulat dan berukuran mirip."
        )

    kupon_aksi([
        "Fokuskan anggaran loyalitas pada <b>Juara</b> dan <b>Setia</b>, yang bersama-sama menghasilkan ±90% penjualan.",
        "Untuk <b>Hampir Hilang</b>, cukup pesan murah; jangan habiskan anggaran besar.",
    ])


# =====================================================================
# ===== LORONG 4: KAMPANYE & KUPON =====
# =====================================================================
elif halaman == HALAMAN[4]:
    kepala_halaman("LORONG 4", "Rak promo",
                   "Apakah promosi benar-benar menambah belanja?",
                   "Fokus pada kampanye 8 (Type A, 8 Mei – 25 Juni 2017), promosi terbesar dengan ±1.000 penerima")
    st.caption(CATATAN_UJI)

    with rak("jadwal"):
        judul_grafik("Kampanye 8 adalah promosi terbesar di periode ini")
        data = kampanye_aktif.copy()
        data["nama"] = "Kampanye " + data["campaign_id"].astype(str) + " · " + data["campaign_type"]
        data["warna"] = np.where(data["campaign_id"] == 8, "Kampanye 8", "Lainnya")
        fig = px.timeline(data, x_start="start_date", x_end="end_date", y="nama", color="warna",
                          color_discrete_map={"Kampanye 8": WARNA["sorot"], "Lainnya": WARNA["abu"]},
                          custom_data=["jml_penerima"])
        fig.update_traces(hovertemplate="%{y}<br>%{customdata[0]} penerima<extra></extra>")
        fig.add_vrect(x0="2017-01-01", x1="2017-06-30", fillcolor=WARNA["hijau_muda"], opacity=0.5, line_width=0, layer="below")
        rapikan(fig, 370)
        fig.update_yaxes(autorange="reversed", title=None)
        fig.update_xaxes(range=["2016-11-01", "2017-08-01"], title=None)
        tampilkan(fig)
        n8 = int(data.loc[data.campaign_id == 8, "jml_penerima"].iloc[0])
        penjelasan(f"Kampanye 8 dikirim ke {angka(n8)} rumah tangga. Area hijau muda = periode data transaksi (Jan–Jun).")

    kiri, kanan = st.columns(2)
    with kiri:
        with rak("slope"):
            judul_grafik("Penerima promosi tidak belanja lebih banyak saat promosi berjalan")
            med = kampanye8_f.groupby("kelompok")[["per_minggu_sebelum", "per_minggu_selama"]].median()
            fig = go.Figure()
            for nama_kel, warna in [("Bukan penerima", WARNA["abu"]), ("Penerima kampanye 8", WARNA["sorot"])]:
                if nama_kel in med.index:
                    y = med.loc[nama_kel].values
                    fig.add_scatter(x=["Sebelum", "Selama"], y=y, mode="lines+markers+text",
                                    line=dict(color=warna, width=4), marker=dict(size=12),
                                    text=[f"${angka(y[0], 0)}", f"${angka(y[1], 0)}  {nama_kel}"],
                                    textposition=["middle left", "middle right"],
                                    textfont=dict(family="Barlow Condensed, sans-serif", size=13,
                                                  color=WARNA["sorot"] if warna == WARNA["sorot"] else WARNA["redup"]),
                                    hovertemplate=nama_kel + "<br>%{x}: $%{y:.2f}/minggu<extra></extra>")
            rapikan(fig, 320)
            fig.update_xaxes(range=[-0.5, 2.4], tickfont=dict(family="Barlow", size=14, color=WARNA["tinta"]))
            fig.update_yaxes(title="median belanja per minggu ($)", rangemode="tozero",
                             tickfont=dict(family="Barlow Condensed, sans-serif", size=14))
            tampilkan(fig)
            penjelasan("Penerima memang belanja ±3,5 kali lebih banyak, tapi itu sudah begitu <b>sebelum</b> promosi. Garisnya datar.")
            detail_statistik(
                "**Wilcoxon signed-rank** (berpasangan, penerima saja)\n"
                "- H₀: belanja per minggu penerima tidak berubah. H₁: berubah.\n"
                "- Median sebelum $46,06 vs selama $44,96; **p = 0,668** → H₀ tidak ditolak.\n\n"
                "**Mann-Whitney U** (perubahan: penerima vs bukan penerima)\n"
                "- H₀: distribusi perubahan sama. H₁: berbeda.\n"
                "- Median perubahan −$0,07 vs −$0,61; U = 586.017, **p = 0,620**, r = 0,01 (hampir nol).\n\n"
                "Periode *sebelum* = 13 Mar – 7 Mei, *selama* = 8 Mei – 25 Jun 2017 (dinormalkan per minggu)."
            )
    with kanan:
        with rak("plasebo"):
            judul_grafik("Kampanye terbesar tidak membuat pelanggan belanja lebih banyak", stiker="Temuan kunci")
            if ketahanan is not None:
                pilih = ketahanan.iloc[[3, 1, 4]]
                label = ["Selisih SEBELUM promosi (plasebo)", "Selisih SELAMA promosi", "Efek bersih promosi"]
                nilai = pilih["Estimasi selisih (%)"].values
                bawah = pilih["Batas bawah 95% (%)"].values
                atas = pilih["Batas atas 95% (%)"].values
                fig = go.Figure(go.Bar(
                    y=label, x=nilai, orientation="h", marker_color=[WARNA["abu"], WARNA["abu"], WARNA["sorot"]],
                    error_x=dict(type="data", symmetric=False, array=atas - nilai, arrayminus=nilai - bawah,
                                 color=WARNA["tinta"], thickness=1.5, width=5),
                    text=["+" + angka(v, 1) + "%" for v in nilai], textposition="inside", insidetextanchor="start",
                    textfont=dict(family="Barlow Condensed, sans-serif", size=14, color=WARNA["tinta"]),
                    hovertemplate="%{y}: %{x:.1f}%<extra></extra>"))
                fig.add_vline(x=0, line_color=WARNA["tinta"], line_width=1)
                rapikan(fig, 320)
                fig.update_yaxes(autorange="reversed")
                fig.update_xaxes(title="penerima vs bukan penerima (%)", ticksuffix="%")
                tampilkan_animasi(fig)
                penjelasan("Pelanggan yang dapat promosi memang belanja lebih banyak, tapi ternyata sudah begitu sejak sebelum promosi dikirim. Promosinya sendiri hampir tidak menambah apa-apa.")
                teks = "**Uji ketahanan kampanye 8** (garis = interval kepercayaan 95%)\n\n| Skenario | Metode | Selisih | p-value | Kesimpulan |\n|---|---|---|---|---|\n"
                for _, b in ketahanan.iterrows():
                    ik = ""
                    if not pd.isna(b["Batas bawah 95% (%)"]):
                        ik = f" (IK {angka(b['Batas bawah 95% (%)'], 1)}% s.d. {angka(b['Batas atas 95% (%)'], 1)}%)"
                    teks += f"| {b['Skenario']} | {b['Metode']} | {angka(b['Estimasi selisih (%)'], 1)}%{ik} | {teks_p(b['p-value'])} | {b['Kesimpulan']} |\n"
                teks += (
                    "\n- **Selisih ganda** (ANCOVA, selama − plasebo): **+2,9%**, IK 95% bootstrap (1.000×) −8,4% s.d. +16,2%, **p = 0,29** → H₀ tidak ditolak.\n"
                    "- Skenario A–C tampak \"berhasil\" karena penerima dipilih toko (bias seleksi). Uji plasebo D: selisih ±31% **sudah ada sebelum** kampanye.\n"
                    "- Asumsi: tren selisih akan tetap sama tanpa kampanye (*parallel trends*)."
                )
                detail_statistik(teks)

    kiri, kanan = st.columns([3, 2])
    with kiri:
        with rak("tukar"):
            terbaik = tukar_tipe.loc[tukar_tipe["% tukar"].idxmax()]
            judul_grafik(f"Kupon dari kampanye {terbaik['campaign_type']} paling sering ditukar")
            warna = [WARNA["sorot"] if t == terbaik["campaign_type"] else WARNA["abu"] for t in tukar_tipe["campaign_type"]]
            fig = go.Figure(go.Bar(
                y=tukar_tipe["campaign_type"], x=tukar_tipe["% tukar"], orientation="h", marker_color=warna,
                text=[angka(v, 1) + "%" for v in tukar_tipe["% tukar"]], textposition="outside", textfont=TEKS_LABEL,
                customdata=tukar_tipe[["Tukar", "Tidak tukar"]],
                hovertemplate="%{y}: %{x:.1f}% (%{customdata[0]} tukar, %{customdata[1]} tidak)<extra></extra>"))
            rapikan(fig, 230)
            fig.update_yaxes(autorange="reversed")
            fig.update_xaxes(showticklabels=False)
            tampilkan_animasi(fig)
            penjelasan("Sekitar 13 dari 100 penerima Type A menukar kupon, dibanding 5–6 dari 100 untuk Type B. Tapi kupon yang ditukar belum tentu menambah belanja.")
            teks = (
                "**Chi-square independensi** (tipe kampanye × tukar kupon)\n"
                "- H₀: tidak berhubungan. H₁: berhubungan.\n"
                "- χ² = 44,35, df = 2, **p < 0,001**, Cramér's V = 0,13 (lemah).\n\n"
            )
            if tukar_cluster is not None:
                teks += "**Regresi logistik, SE cluster per rumah tangga** (2.466 pasangan dari 1.271 rumah tangga):\n"
                for _, b in tukar_cluster.iterrows():
                    teks += (f"- {b['Tipe']}: odds ratio (berapa kali lebih mungkin) **{angka(b['Odds Ratio (vs Type A)'], 2)}** vs Type A, "
                             f"IK 95% {angka(b['Batas bawah 95%'], 2)}–{angka(b['Batas atas 95%'], 2)}, p = {teks_p(b['p-value (cluster)'])}\n")
                teks += "\nType C hanya 3 penukaran (interval lebar). Kampanye 9 dan 10 terpotong 30 Juni, jadi tingkat tukar Type B sedikit diremehkan."
            detail_statistik(teks)
    with kanan:
        with rak("korelasi"):
            judul_grafik("Hati-hati: \"sering dapat promosi\" ≠ \"promosi bikin belanja naik\"")
            r = korelasi.loc["jml_kampanye", "monetary"]
            st.markdown(f'<div class="angka-besar">r = {angka(r, 2)}</div>', unsafe_allow_html=True)
            penjelasan("Yang banyak dapat kampanye memang belanja lebih banyak. Tapi itu karena toko <b>memilih pelanggan besar</b> sebagai penerima.")
            label = {"recency": "Hari sejak belanja", "frequency": "Kunjungan", "monetary": "Total belanja",
                     "rata_keranjang": "Belanja/kunjungan", "porsi_diskon": "Porsi diskon",
                     "porsi_merek_toko": "Porsi merek toko", "jml_kampanye": "Jumlah kampanye"}
            kor = korelasi.rename(index=label, columns=label)
            segitiga = kor.where(np.tril(np.ones(kor.shape), k=-1).astype(bool))
            with st.expander("📐 Detail statistik"):
                st.markdown("**Korelasi Spearman** (data tidak normal; −1 s.d. +1). Kampanye vs total belanja r = 0,66; porsi diskon vs kunjungan r = 0,03.")
                fig = go.Figure(go.Heatmap(
                    z=segitiga.values, x=segitiga.columns, y=segitiga.index, zmin=-1, zmax=1, xgap=2, ygap=2,
                    colorscale=[[0, WARNA["sage"]], [0.5, WARNA["putih"]], [1, WARNA["sorot"]]],
                    text=segitiga.round(2).values, texttemplate="%{text}", showscale=False,
                    textfont=dict(family="Barlow Condensed, sans-serif", size=11),
                    hovertemplate="%{y} vs %{x}: %{z:.2f}<extra></extra>"))
                rapikan(fig, 340)
                fig.update_yaxes(autorange="reversed")
                tampilkan(fig)

    kupon_aksi([
        "Jangan langsung menambah anggaran Type A. <b>Uji dengan kelompok pembanding acak</b>, lalu ukur tambahan belanja, bukan hanya kupon ditukar.",
        "Hindari mengirim promosi besar ke pelanggan yang <b>tanpa promosi pun sudah rajin</b>.",
    ])


# =====================================================================
# ===== LORONG 5: SIAPA PELANGGANNYA (DEMOGRAFI) =====
# =====================================================================
elif halaman == HALAMAN[5]:
    kepala_halaman("LORONG 5", "Profil pembeli",
                   "Apakah latar belakang keluarga menentukan belanja?",
                   "Hanya ±800 rumah tangga yang punya data umur, pendapatan, dan keluarga")
    st.caption(CATATAN_UJI)

    rt_demo = rt_f[rt_f["punya_demografi"] == "Ya"]
    if len(rt_demo) == 0:
        st.warning("Filter saat ini tidak menyisakan rumah tangga yang punya data keluarga.")
        st.stop()

    kiri, kanan = st.columns(2)
    with kiri:
        with rak("pendapatan"):
            judul_grafik("Keluarga berpendapatan tinggi belanja paling banyak, sisanya mirip")
            med = rt_demo.groupby("pendapatan_grup")["monetary"].median().sort_index()
            warna = [WARNA["sorot"] if "Tinggi" in g else WARNA["abu"] for g in med.index]
            fig = go.Figure(go.Bar(x=[g[2:] for g in med.index], y=med.values, marker_color=warna,
                                   text=[dolar(v) for v in med.values], textposition="outside", textfont=TEKS_LABEL,
                                   hovertemplate="%{x}: median $%{y:,.0f}<extra></extra>"))
            rapikan(fig, 300)
            fig.update_yaxes(showticklabels=False, rangemode="tozero")
            fig.update_xaxes(tickfont=dict(family="Barlow", size=12, color=WARNA["tinta"]))
            tampilkan_animasi(fig)
            penjelasan("Angka = median total belanja Jan–Jun. Bedanya nyata secara statistik, tapi kecil secara praktis.")
            teks = "**Kruskal-Wallis.** H₀: median belanja sama di semua kelompok; H₁: minimal satu berbeda.\n\n| Faktor | H | p-value | ε² (efek) | Kesimpulan |\n|---|---|---|---|---|\n"
            for _, b in kruskal.iterrows():
                teks += f"| {b['Faktor']} | {angka(b['Statistik H'], 2)} | {teks_p(b['p-value'])} | {angka(b['Efek ε²'], 3)} | {b['Kesimpulan']} |\n"
            if kruskal_holm is not None:
                teks += "\n**Koreksi Holm** (4 uji sekaligus): "
                teks += "; ".join(f"{b['Faktor']} p = {teks_p(b['p-value (Holm)'])}" for _, b in kruskal_holm.iterrows()) + ".\n"
            if uji_dunn is not None:
                beda = uji_dunn[uji_dunn["Kesimpulan"] == "Berbeda nyata"]
                teks += "\n**Uji lanjut Dunn (Bonferroni)**, pasangan yang berbeda nyata:\n"
                for _, b in beda.iterrows():
                    teks += f"- {b['Faktor']}: {b['Kelompok A']} vs {b['Kelompok B']} (p ≈ {angka(b['p-value (Bonferroni, 2 desimal)'], 2)})\n"
            teks += "\nε² ≤ 0,04 = efek kecil: **nyata secara statistik, tapi tidak terlalu penting secara praktis**."
            detail_statistik(teks)
    with kanan:
        with rak("juara_pend"):
            judul_grafik("Pelanggan Juara ada di semua kelompok pendapatan")
            porsi = (rt_demo.assign(juara=rt_demo["segmen"] == "Juara")
                     .groupby("pendapatan_grup")["juara"].mean().sort_index() * 100)
            # semua batang warna netral: pesannya "sama rata", tidak ada yang disorot
            fig = go.Figure(go.Bar(x=[g[2:] for g in porsi.index], y=porsi.values, marker_color=WARNA["sage"],
                                   text=[angka(v) + "%" for v in porsi.values], textposition="outside", textfont=TEKS_LABEL,
                                   hovertemplate="%{x}: %{y:.1f}% Juara<extra></extra>"))
            rapikan(fig, 300)
            fig.update_yaxes(showticklabels=False, rangemode="tozero")
            fig.update_xaxes(tickfont=dict(family="Barlow", size=12, color=WARNA["tinta"]))
            tampilkan_animasi(fig)
            penjelasan("Porsi Juara mirip di semua kelompok pendapatan. Kalau promosi hanya menyasar \"keluarga kaya\", banyak pelanggan terbaik terlewat.")
            teks = "**Chi-square independensi** (segmen × demografi). H₀: tidak berhubungan.\n\n| Faktor | χ² | df | p-value | Cramér's V | Kesimpulan |\n|---|---|---|---|---|---|\n"
            for _, b in chi_segmen.iterrows():
                cramer = b["Cramér's V"]
                teks += f"| {b['Faktor']} | {angka(b['Chi-square'], 2)} | {int(b['df'])} | {teks_p(b['p-value'])} | {angka(cramer, 3)} | {b['Kesimpulan']} |\n"
            teks += "\nSemua p > 0,05 dan Cramér's V ≤ 0,09 → segmen **tidak berhubungan** dengan demografi."
            detail_statistik(teks)

    kiri, kanan = st.columns(2)
    with kiri:
        with rak("regresi"):
            judul_grafik("Latar belakang keluarga hanya menjelaskan 6 dari 100 bagian perbedaan belanja")
            nama_faktor = {
                "C(pendapatan_grup)[T.2 Menengah Bawah (35-74K)]": "Pendapatan menengah bawah",
                "C(pendapatan_grup)[T.3 Menengah Atas (75-124K)]": "Pendapatan menengah atas",
                "C(pendapatan_grup)[T.4 Tinggi (125K+)]": "Pendapatan tinggi",
                "C(umur_grup)[T.2 Dewasa (35-54)]": "Umur dewasa (35–54)",
                "C(umur_grup)[T.3 Senior (55+)]": "Umur senior (55+)",
                "C(punya_anak)[T.Ya]": "Punya anak",
                "C(menikah)[T.Ya]": "Menikah",
                "household_size_angka": "+1 anggota keluarga",
            }
            data = regresi.copy()
            data["nama"] = data["Faktor"].map(nama_faktor).fillna(data["Faktor"])
            data = data.sort_values("% perubahan belanja")
            warna = [WARNA["sorot"] if s.startswith("Ya") else WARNA["abu"] for s in data["Signifikan?"]]
            fig = go.Figure(go.Bar(y=data["nama"], x=data["% perubahan belanja"], orientation="h", marker_color=warna,
                                   text=[("+" if v > 0 else "") + angka(v) + "%" for v in data["% perubahan belanja"]],
                                   textposition="outside", textfont=TEKS_LABEL,
                                   hovertemplate="%{y}: %{x:.1f}% belanja<extra></extra>"))
            fig.add_vline(x=0, line_color=WARNA["tinta"], line_width=1)
            rapikan(fig, 330)
            fig.update_xaxes(showticklabels=False)
            tampilkan_animasi(fig)
            penjelasan("Hanya keluarga berpendapatan tinggi (merah) yang jelas belanja lebih banyak: ±63% di atas keluarga berpendapatan rendah.")
            teks = (
                "**Regresi linear berganda.** Y = log(total belanja); pembanding: pendapatan rendah, umur muda, tanpa anak, tidak menikah.\n\n"
                "- R² = 0,058 (adj. 0,049); uji F p < 0,001. % perubahan = (e^koef − 1) × 100.\n"
                "- VIF semua < 5 (maks. 2,88): tidak ada multikolinearitas serius.\n\n"
            )
            if regresi_hc3 is not None:
                teks += "| Faktor | Koefisien | p biasa | p HC3 (robust) |\n|---|---|---|---|\n"
                for _, b in regresi_hc3.iterrows():
                    teks += f"| {nama_faktor.get(b['Faktor'], b['Faktor'])} | {angka(b['Koefisien'], 3)} | {teks_p(b['p-value biasa'])} | {teks_p(b['p-value HC3'])} |\n"
                teks += "\nUmur senior tepat di batas (p = 0,053 biasa; 0,045 HC3) → \"ada indikasi\", bukan dasar keputusan."
            detail_statistik(teks)
    with kanan:
        with rak("logit"):
            judul_grafik("Yang rajin menukar kupon: pelanggan yang sering dan banyak belanja")
            nama_or = {
                "pendapatan_grup = 2 Menengah Bawah (35-74K)": "Pendapatan menengah bawah",
                "pendapatan_grup = 3 Menengah Atas (75-124K)": "Pendapatan menengah atas",
                "pendapatan_grup = 4 Tinggi (125K+)": "Pendapatan tinggi",
                "umur_grup = 2 Dewasa (35-54)": "Umur dewasa (35–54)",
                "umur_grup = 3 Senior (55+)": "Umur senior (55+)",
                "punya_anak = Ya": "Punya anak",
                "menikah = Ya": "Menikah",
                "household_size_angka": "+1 anggota keluarga",
                "log_frekuensi": "Lebih sering datang",
                "log_keranjang": "Belanja lebih besar per kunjungan",
                "jml_kampanye": "+1 kampanye diterima",
            }
            data = odds_ratio.copy()
            data["nama"] = data["Faktor"].map(nama_or).fillna(data["Faktor"])
            data = data.sort_values("Odds Ratio")
            warna = [WARNA["sorot"] if s.startswith("Ya") else WARNA["abu"] for s in data["Signifikan?"]]
            fig = go.Figure()
            fig.add_scatter(x=data["Odds Ratio"], y=data["nama"], mode="markers+text",
                            marker=dict(color=warna, size=13, line=dict(color=WARNA["tinta"], width=1)),
                            error_x=dict(type="data", symmetric=False,
                                         array=data["Batas atas 95%"] - data["Odds Ratio"],
                                         arrayminus=data["Odds Ratio"] - data["Batas bawah 95%"],
                                         color=WARNA["abu"], thickness=1.5, width=0),
                            text=[angka(v, 1) + "×" for v in data["Odds Ratio"]], textposition="top center",
                            textfont=dict(family="Barlow Condensed, sans-serif", size=12),
                            hovertemplate="%{y}: %{x:.2f} kali lebih mungkin<extra></extra>")
            fig.add_vline(x=1, line_color=WARNA["tinta"], line_dash="dot")
            rapikan(fig, 380)
            fig.update_xaxes(title="berapa kali lebih mungkin menukar kupon (1 = tidak berpengaruh)")
            tampilkan(fig)
            penjelasan("Titik merah = berpengaruh nyata. Contoh: keluarga berpendapatan menengah bawah 2,5 kali lebih mungkin menukar kupon dibanding berpendapatan rendah.")
            teks = (
                "**Regresi logistik.** Y = pernah menukar kupon (1/0); n = 643 penerima kampanye dengan data demografi; 150 (23%) menukar.\n\n"
                "| Faktor | Odds ratio | IK 95% | p-value |\n|---|---|---|---|\n"
            )
            for _, b in odds_ratio.iterrows():
                teks += f"| {nama_or.get(b['Faktor'], b['Faktor'])} | {angka(b['Odds Ratio'], 2)} | {angka(b['Batas bawah 95%'], 2)}–{angka(b['Batas atas 95%'], 2)} | {teks_p(b['p-value'])} |\n"
            teks += "\nAUC data latih 0,739; pseudo R² 0,123. Jumlah kampanye dan frekuensi sebagian berhubungan \"otomatis\" dengan tukar kupon (lebih banyak kesempatan): asosiasi, bukan sebab-akibat."
            detail_statistik(teks)

    if auc_cv is not None:
        with rak("auc"):
            judul_grafik("Kebiasaan belanja menebak penukar kupon jauh lebih baik daripada data keluarga")
            data = auc_cv.sort_values("AUC validasi silang")
            warna = [WARNA["abu"] if "Demografi" in m else WARNA["sorot"] for m in data["Model"]]
            fig = go.Figure(go.Bar(
                y=data["Model"], x=data["AUC validasi silang"], orientation="h", marker_color=warna,
                error_x=dict(type="data", array=data["Simpangan baku"], color=WARNA["tinta"], thickness=1.5, width=4),
                text=[angka(v, 2) for v in data["AUC validasi silang"]], textposition="inside", insidetextanchor="end",
                textfont=dict(family="Barlow Condensed, sans-serif", size=14, color=WARNA["tinta"]),
                hovertemplate="%{y}: AUC %{x:.2f}<extra></extra>"))
            fig.add_vline(x=0.5, line_color=WARNA["tinta"], line_dash="dot")
            fig.add_annotation(x=0.5, y=1.1, yref="paper", text="0,5 = menebak asal", showarrow=False, xanchor="left",
                               xshift=4, font=dict(family="Barlow Condensed, sans-serif", size=12, color=WARNA["redup"]))
            rapikan(fig, 240)
            fig.update_xaxes(range=[0.4, 0.8], title="AUC (0,5 = menebak asal, 1 = sempurna)")
            tampilkan_animasi(fig)
            penjelasan("Model kebiasaan belanja saja sama baiknya dengan model lengkap (0,71). Data keluarga saja hanya 0,60, tidak jauh dari menebak asal.")
            detail_statistik(
                "**AUC validasi silang 5-fold** (stratified) untuk 3 model regresi logistik. "
                "Dipakai karena AUC data latih (0,74) terlalu optimistis. Batang galat = simpangan baku antar-fold. "
                "AUC ≥ 0,7 tergolong *acceptable*."
            )

    kupon_aksi([
        "Pilih target promosi dari <b>segmen belanja (RFM)</b>, bukan dari umur atau pendapatan saja.",
        "Kupon cocok untuk segmen <b>Setia</b>, keluarga menengah bawah, dan pelanggan senior.",
    ])


# =====================================================================
# ===== LORONG 6: PRODUK DIBELI BERSAMA =====
# =====================================================================
elif halaman == HALAMAN[6]:
    kepala_halaman("LORONG 6", "Keranjang belanja",
                   "Produk apa yang sering masuk keranjang bersamaan?",
                   "Analisis keranjang dari 58.775 kunjungan dan 40 kategori produk terpopuler")
    st.caption("ℹ️ Hasil di lorong ini dihitung dari seluruh data, tidak ikut filter.")

    data = aturan.copy()
    data["pasangan"] = data["Jika membeli"].apply(nama_kategori) + "  +  " + data["Juga membeli"].apply(nama_kategori)
    data = data.sort_values("lift", ascending=False).reset_index(drop=True)
    teratas = data.iloc[0]

    with rak("lift"):
        judul_grafik(f"Pembeli {nama_kategori(teratas['Jika membeli']).lower()} {angka(teratas['lift'], 1)} kali lebih mungkin juga membeli {nama_kategori(teratas['Juga membeli']).lower()}")
        warna = [WARNA["sorot"] if i == 0 else WARNA["abu"] for i in range(len(data))]
        fig = go.Figure(go.Bar(
            y=data["pasangan"], x=data["lift"], orientation="h", marker_color=warna,
            text=[angka(v, 1) + "×" for v in data["lift"]], textposition="outside", textfont=TEKS_LABEL,
            customdata=np.stack([data["support"] * 100, data["confidence"] * 100], axis=1),
            hovertemplate="%{y}<br>lift %{x:.2f}×<br>ada di %{customdata[0]:.1f}% keranjang"
                          "<br>peluang beli kedua: %{customdata[1]:.0f}%<extra></extra>"))
        fig.add_vline(x=1, line_color=WARNA["tinta"], line_dash="dot")
        rapikan(fig, 420)
        fig.update_yaxes(autorange="reversed")
        fig.update_xaxes(showticklabels=False)
        titik_lift = grafik_klik(fig, "klik_lift")
        st.caption("👆 Klik salah satu pasangan untuk melihat artinya dalam bahasa sehari-hari.")
        if titik_lift:
            r = data.iloc[int(titik_lift[0].get("point_index", 0))]
            a, b2 = r["Jika membeli"], r["Juga membeli"]
            st.markdown(
                f'<div class="kupon" style="margin:6px 0 14px 0"><span class="kupon-gunting">✂</span>'
                f'<div style="display:flex;align-items:center;gap:18px">'
                f'<div style="font-size:58px;white-space:nowrap;animation:jatuh .6s both">{EMOJI_KATEGORI.get(a, "🛒")}<span style="font-size:30px;color:{WARNA["sorot"]}"> + </span>{EMOJI_KATEGORI.get(b2, "🛒")}</div>'
                f'<div><h4>{nama_kategori(a)} + {nama_kategori(b2)}</h4>'
                f'Dari 100 pembeli <b>{nama_kategori(a).lower()}</b>, sekitar <b>{angka(r["confidence"] * 100)}</b> juga membeli '
                f'<b>{nama_kategori(b2).lower()}</b>. Itu <b>{angka(r["lift"], 1)} kali</b> lebih sering daripada kebetulan. '
                f'Pasangan ini muncul di {angka(r["support"] * 100, 1)}% dari semua keranjang.</div></div></div>',
                unsafe_allow_html=True)
        penjelasan("Pasangan terkuat adalah bahan masakan (bawang + kentang, pasta + sayur kaleng) dan pasangan pelengkap (salad + saus salad, sereal + snack sarapan).")
        detail_statistik(
            "**Market basket analysis (Apriori, mlxtend)** pada 40 kategori terpopuler.\n\n"
            "- **Support** = % keranjang berisi kedua produk.\n"
            "- **Confidence** = peluang membeli produk kedua jika sudah membeli produk pertama.\n"
            "- **Lift** = confidence ÷ support produk kedua; > 1 berarti lebih sering dari kebetulan.\n"
            "- BBM dan COUPON/MISC tidak dipakai karena jumlah barangnya tidak wajar."
        )

    kiri, kanan = st.columns([3, 2])
    with kiri:
        with rak("tabel_aturan"):
            judul_grafik("Rincian 10 pasangan produk")
            tabel = pd.DataFrame({
                "Jika membeli": data["Jika membeli"].apply(nama_kategori),
                "Juga membeli": data["Juga membeli"].apply(nama_kategori),
                "Ada di % keranjang": (data["support"] * 100).round(1),
                "Peluang beli keduanya (%)": (data["confidence"] * 100).round(0),
                "Lift (×)": data["lift"].round(2),
            })
            st.dataframe(tabel, hide_index=True, use_container_width=True)
    with kanan:
        with rak("arti_lift"):
            judul_grafik("Cara membaca")
            st.markdown(
                """
                - **Ada di % keranjang** (*support*): seberapa umum pasangan ini.
                - **Peluang beli keduanya** (*confidence*): dari pembeli produk pertama, berapa persen juga membeli produk kedua.
                - **Lift**: berapa kali lebih sering dibeli bersama daripada kebetulan. Lift 3,9 ≈ hampir 4 kali.
                """
            )

    kupon_aksi([
        "Buat <b>paket bundling</b> dan <b>kupon silang</b> (beli bawang, dapat kupon kentang).",
        "<b>Dekatkan raknya</b>, misalnya saus salad di samping salad siap saji.",
    ])


# =====================================================================
# ===== KASIR: REKOMENDASI (disajikan sebagai struk) =====
# =====================================================================
elif halaman == HALAMAN[7]:
    kepala_halaman("KASIR", "Terima kasih sudah berkunjung",
                   "Struk rekomendasi untuk toko",
                   "Semua temuan dari lorong 1–6, diringkas menjadi langkah yang bisa langsung dijalankan")

    rekomendasi = [
        ("Program loyalitas: poin, layanan prioritas, kupon ulang tahun.", "Juara = 28% pelanggan, 58% penjualan.", "JUARA"),
        ("Selalu sisakan kelompok pembanding acak (uji A/B) untuk setiap promosi.", "Kampanye 8: efek bersih hanya +2,9%, tidak nyata.", "SEMUA"),
        ("Uji Type A dulu; ukur tambahan belanja, bukan hanya kupon ditukar.", "Kupon Type A paling sering ditukar (13,5%).", "SEMUA"),
        ("Target promosi dari segmen belanja (RFM), bukan umur/pendapatan.", "Data keluarga hanya menjelaskan 6% perbedaan belanja.", "SETIA, SESEKALI"),
        ("Arahkan kupon ke pelanggan sering-belanja, menengah bawah, dan senior.", "Kelompok ini paling mungkin menukar kupon.", "SETIA"),
        ("Tambah kasir di jam sibuk; promo jam sepi di pagi hari kerja.", "Ramai di akhir pekan, 15.00–19.00.", "SEMUA"),
        ("Paket bundling, kupon silang, dan rak berdekatan.", "Bawang + kentang dll. (lift 3,3–3,9).", "SETIA"),
        ("Pesan \"kami rindu Anda\" yang murah lewat email/SMS.", "Hampir Hilang: ±2 bulan tidak belanja.", "HAMPIR HILANG"),
    ]
    baris = "".join(
        f'<div class="struk-baris"><span class="no">{i:02d}</span>'
        f'<span class="isi">{aksi}<br><small>karena: {alasan}</small></span>'
        f'<span class="kanan">{segmen}</span></div>'
        for i, (aksi, alasan, segmen) in enumerate(rekomendasi, start=1)
    )

    kiri, kanan = st.columns([3, 2])
    with kiri:
        st.markdown(
            f"""
            <div class="struk">
                <div class="struk-kepala"><b>DATA CORRIDOR</b><br>STRUK REKOMENDASI<br>JAN–JUN 2017 · 2.393 RT</div>
                <div class="struk-baris"><span class="no">NO</span><span class="isi"><b>AKSI</b></span><span class="kanan">UNTUK</span></div>
                {baris}
                <div class="struk-total"><span>TOTAL AKSI</span><span>{len(rekomendasi)}</span></div>
                <div class="struk-total" style="border-top:none;margin-top:0;padding-top:4px">
                    <span>PRIORITAS #1</span><span><em>JAGA JUARA</em></span></div>
                <div class="struk-kaki">*** SIMPAN STRUK INI ***<br>uji setiap promosi sebelum menambah anggaran<br><br>
                    DIANALISIS OLEH {KELOMPOK.upper()}<br>{" · ".join(nama for nama, _ in ANGGOTA)}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with kanan:
        with rak("keterbatasan"):
            judul_grafik("Syarat & ketentuan berlaku", stiker="Keterbatasan")
            st.markdown(
                """
                - Transaksi hanya **Januari–Juni 2017**, bukan setahun penuh.
                - Data keluarga hanya ada untuk **±1/3 rumah tangga**.
                - Promosi **tidak dibagikan acak**, jadi efeknya perkiraan terbaik, bukan bukti sebab-akibat sempurna.
                - 55% penerima kampanye 8 juga dapat kampanye lain (sudah dicek, hasil tidak berubah).
                - Uji plasebo mengandalkan asumsi tren yang sejajar.
                - Kupon dari kampanye yang berakhir setelah 30 Juni terpotong.
                - Data dari ritel di **Amerika Serikat** (dolar, produk AS).
                """
            )
        with rak("kamus"):
            judul_grafik("Kamus istilah")
            for istilah, arti in KAMUS.items():
                st.markdown(f"**{istilah}**: {arti}")

    kupon_aksi([
        "Mulai minggu depan: luncurkan <b>program loyalitas untuk Juara</b>.",
        "Promosi berikutnya: <b>sisihkan 10–20% calon penerima sebagai kelompok pembanding acak</b>, lalu bandingkan belanjanya.",
    ])


# =====================================================================
# Catatan kaki
# =====================================================================
st.markdown("---")
st.caption(f"{KELOMPOK}: " + " · ".join(f"{nama} ({nrp})" for nama, nrp in ANGGOTA))
st.caption("Sumber: dataset belanja ritel (2.393 rumah tangga, Jan–Jun 2017) · Analisis: Analisis_Ritel_revisi.ipynb · Streamlit + Plotly · Versi 2 (gaya aplikasi)")
