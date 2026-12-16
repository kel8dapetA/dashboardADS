# =====================================================================
#  DATA CORRIDOR: DASHBOARD BELANJA RITEL  (VERSI 2 · GAYA APLIKASI)
#  Dataset : 2.393 rumah tangga, transaksi Januari–Juni 2017
#  Sumber  : notebook Analisis_Ritel_revisi.ipynb (bagian 13, folder dashboard_data/)
#  Disusun : Kelompok 8
#
#  Konsep cerita: pembaca "berjalan" di dalam supermarket.
#    Pintu Masuk (ringkasan) -> Lorong 1–6 (analisis) -> Kasir (rekomendasi).
#
#  Tampilan:
#    - Navigasi: dok menu melayang di bawah layar, app bar di atas, filter di tombol "Saring".
#    - Palet: 5 tingkat hijau (Hutan, Daun, Lumut, Mint, Embun) + krem Gandum.
#    - Font: Plus Jakarta Sans (judul & angka), DM Sans (teks), IBM Plex Mono (struk & pita).
#    - Grafik dibuat sendiri dengan HTML + CSS + sedikit JavaScript (tanpa library grafik):
#      tumbuh saat dibuka, tooltip saat kursor diarahkan, klik untuk keterangan, tombol putar ulang.
#
#  Jalankan di komputer/Colab :  streamlit run app.py
#  Deploy                     :  upload ke GitHub, lalu share.streamlit.io
# =====================================================================

import html
import json
import math
import os

import numpy as np
import pandas as pd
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
# 2. PALET WARNA DAN TIM (SATU TEMPAT)
#    Lima tingkat hijau dari paling gelap ke paling terang, ditambah satu krem hangat.
#    Warna paling gelap (DAUN) dipakai untuk menyorot 1 hal terpenting di tiap grafik.
# =====================================================================
HUTAN = "#142620"       # teks utama
DAUN = "#1F5240"        # warna utama & sorotan
LUMUT = "#5E9A7E"       # warna tengah: ikon, garis bantu
MINT = "#B4DCC7"        # data pendukung
EMBUN = "#DFF2E7"       # latar lembut
GANDUM = "#F6EED6"      # krem hangat: label, stiker, panel hasil klik
GANDUM_TUA = "#6B5418"  # teks di atas krem
KARAMEL = "#C99A3B"     # lawan warna DAUN untuk nilai negatif (korelasi)
LATAR = "#F3F8F5"       # latar halaman
ABU = "#5C6B64"         # teks keterangan
JALUR = "#EEF5F1"       # jalur di belakang batang
GARIS = "#E2EEE7"       # garis tepi kartu

FOLDER_DATA = "dashboard_data/"

# Tim penyusun (ubah di sini, otomatis ikut di app bar, Pintu Masuk, struk Kasir, dan catatan kaki)
KELOMPOK = "Kelompok 8"
ANGGOTA = [
    ("Fricilia", "5003241024"),
    ("Alifia", "5003241042"),
    ("Harles", "5003241058"),
]


def atr(teks):
    """Mengamankan teks yang dimasukkan ke atribut HTML (tooltip / keterangan klik)."""
    return html.escape(str(teks), quote=True)


def campur(a, b, t):
    """Mencampur dua warna hex. t = 0 -> a, t = 1 -> b."""
    a, b = a.lstrip("#"), b.lstrip("#")
    t = max(0.0, min(1.0, float(t)))
    rgb = [round(int(a[i:i + 2], 16) * (1 - t) + int(b[i:i + 2], 16) * t) for i in (0, 2, 4)]
    return "#" + "".join(f"{v:02X}" for v in rgb)


# =====================================================================
# 3. ANIMASI (dipakai di halaman utama DAN di dalam grafik)
# =====================================================================
KEYFRAMES = """
@keyframes naik { from { opacity: 0; transform: translateY(14px); } to { opacity: 1; transform: none; } }
@keyframes pudar { from { opacity: 0; } to { opacity: 1; } }
@keyframes tumbuhY { from { transform: scaleY(0); } to { transform: scaleY(1); } }
@keyframes tumbuhX { from { transform: scaleX(0); } to { transform: scaleX(1); } }
@keyframes melayang { 0%,100% { transform: translateY(0); } 50% { transform: translateY(-5px); } }
@keyframes lompat { 0%,100% { transform: translateY(0); } 50% { transform: translateY(-7px) rotate(-6deg); } }
@keyframes riak { from { transform: scale(.6); opacity: .7; } to { transform: scale(1.5); opacity: 0; } }
@keyframes gambar { from { stroke-dashoffset: var(--panjang); } to { stroke-dashoffset: 0; } }
@keyframes ayun { 0%,100% { transform: rotate(-2deg); } 50% { transform: rotate(2deg); } }
@keyframes geser { from { transform: translateX(0); } to { transform: translateX(-50%); } }
@keyframes karet { from { background-position: 0 0; } to { background-position: 36px 0; } }
@keyframes cetak { from { clip-path: inset(0 0 100% 0); } to { clip-path: inset(0 0 -20px 0); } }
@keyframes gunting { 0%,100% { left: 18px; } 50% { left: 70px; } }
@keyframes naikDok { from { opacity: 0; transform: translate(-50%, 40px); } to { opacity: 1; transform: translate(-50%, 0); } }
@keyframes denyut { 0%,100% { box-shadow: 0 0 0 4px #DFF2E7; } 50% { box-shadow: 0 0 0 8px rgba(223,242,231,.4); } }
"""

FONT_URL = ("https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@600;700;800"
            "&family=DM+Sans:wght@400;500;600;700&family=IBM+Plex+Mono:wght@400;500;600&display=swap")


# =====================================================================
# 4. TAMPILAN HALAMAN UTAMA (CSS)
# =====================================================================
st.markdown(
    f"""
    <style>
    @import url('{FONT_URL}');
    {KEYFRAMES}

    /* ---------- teks umum ---------- */
    html, body, .stApp, p, li, label, td, th, .stMarkdown, input, textarea, button,
    [data-testid="stWidgetLabel"], [data-baseweb="select"] div {{ font-family: 'DM Sans', sans-serif; color: {HUTAN}; }}
    .stApp {{ background: {LATAR}; }}
    .stApp p, .stApp li {{ font-size: 15px; line-height: 1.55; }}
    h1, h2, h3, h4, .pj {{ font-family: 'Plus Jakarta Sans', sans-serif !important; color: {HUTAN}; }}
    header[data-testid="stHeader"] {{ background: transparent; }}
    .block-container {{ padding-top: 2.2rem; padding-bottom: 140px !important; max-width: 1280px; }}
    section[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"],
    [data-testid="collapsedControl"] {{ display: none !important; }}

    /* ---------- kartu putih lembut (container dengan key berawalan "kartu") ---------- */
    div[class*="st-key-kartu"] {{
        background: #FFFFFF; border: 1px solid {GARIS}; border-radius: 24px;
        padding: 18px 20px 16px 20px; margin-bottom: 4px;
        box-shadow: 0 10px 28px rgba(31,82,64,.06);
        animation: naik .6s ease both; transition: box-shadow .3s ease, transform .3s ease;
    }}
    div[class*="st-key-kartu"]:hover {{ box-shadow: 0 16px 34px rgba(31,82,64,.11); transform: translateY(-2px); }}
    div[class*="st-key-kartu"] div[data-testid="stVerticalBlock"] {{ gap: 0.5rem; }}

    .chip {{ display: inline-flex; align-items: center; gap: 6px; border-radius: 999px; padding: 4px 12px;
             font-size: 12.5px; font-weight: 600; background: {GANDUM}; color: {GANDUM_TUA}; }}
    .judul-kartu {{ font-family: 'Plus Jakarta Sans', sans-serif; font-weight: 700; font-size: 18px; line-height: 1.3;
                    color: {HUTAN}; margin: 4px 0 0 0; }}
    .sub-kartu {{ font-size: 14px; line-height: 1.5; color: {ABU}; margin: 0; }}
    .angka-besar {{ font-family: 'Plus Jakarta Sans', sans-serif; font-weight: 800; font-size: 34px; line-height: 1.05;
                    color: {DAUN}; white-space: nowrap; margin: 2px 0 2px 0; letter-spacing: -.5px; }}

    /* ---------- kepala halaman ---------- */
    .papan {{ display: inline-flex; align-items: center; gap: 8px; background: {DAUN}; color: #fff; border-radius: 999px;
              padding: 6px 15px; font-family: 'Plus Jakarta Sans', sans-serif; font-weight: 700; font-size: 13px;
              letter-spacing: .6px; transform-origin: top center; animation: ayun 5s ease-in-out infinite; }}
    .papan span {{ opacity: .75; font-weight: 600; }}
    .judul-halaman {{ font-family: 'Plus Jakarta Sans', sans-serif; font-weight: 800; font-size: 32px; line-height: 1.15;
                      margin: 10px 0 4px 0; color: {HUTAN}; }}
    .subjudul {{ font-size: 15.5px; color: {ABU}; margin-bottom: 14px; }}

    /* ---------- kartu temuan ---------- */
    .temuan {{ background: #fff; border: 1px solid {GARIS}; border-radius: 22px; padding: 16px 18px;
               box-shadow: 0 10px 28px rgba(31,82,64,.06); animation: naik .6s ease both; transition: transform .3s; height: 100%; }}
    .temuan:hover {{ transform: translateY(-3px); }}
    .temuan .judul-kartu {{ margin-top: 8px; font-size: 16.5px; }}
    .temuan .sub-kartu {{ font-size: 13.5px; }}

    /* ---------- app bar ---------- */
    .appbar {{ display: flex; align-items: center; justify-content: space-between; gap: 14px; flex-wrap: wrap;
               background: #fff; border: 1px solid {GARIS}; border-radius: 22px; padding: 16px 18px 12px 18px;
               margin-bottom: 12px; position: relative; overflow: hidden; box-shadow: 0 10px 28px rgba(31,82,64,.07);
               animation: naik .6s ease both; }}
    .appbar::before {{ content: ""; position: absolute; top: 0; left: 0; right: 0; height: 6px;
                       background: repeating-linear-gradient(90deg, {DAUN} 0 26px, {EMBUN} 26px 52px); }}
    .appbar-kiri {{ display: flex; align-items: center; gap: 12px; }}
    .appbar-logo {{ width: 48px; height: 48px; border-radius: 15px; background: {EMBUN}; display: flex;
                    align-items: center; justify-content: center; font-size: 26px; }}
    .appbar-logo span {{ display: inline-block; animation: melayang 3s ease-in-out infinite; }}
    .appbar-nama {{ font-family: 'Plus Jakarta Sans', sans-serif; font-weight: 800; font-size: 20px; color: {DAUN}; line-height: 1.1; }}
    .appbar-nama span {{ color: {LUMUT}; }}
    .appbar-sub {{ font-size: 12.5px; color: {LUMUT}; margin-top: 2px; }}
    .appbar-kanan {{ display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }}
    .pil {{ display: inline-flex; align-items: center; gap: 6px; border-radius: 999px; padding: 6px 13px;
            font-size: 13px; font-weight: 600; }}

    /* ---------- pita promo berjalan ---------- */
    .pita {{ background: {DAUN}; overflow: hidden; border-radius: 14px; margin-bottom: 12px; }}
    .pita-isi {{ display: inline-block; white-space: nowrap; padding: 8px 0; font-family: 'IBM Plex Mono', monospace;
                 font-size: 13.5px; color: {GANDUM}; animation: geser 55s linear infinite; }}
    .pita-isi b {{ color: #fff; font-weight: 600; }}

    /* ---------- baris alat: Saring, Kamus, Unduh ---------- */
    div.st-key-alat {{ margin-bottom: 14px; }}
    div.st-key-alat button {{ background: #fff !important; border: 1px solid {GARIS} !important; border-radius: 14px !important;
                              box-shadow: 0 6px 16px rgba(31,82,64,.06); transition: all .2s ease !important; }}
    div.st-key-alat button p {{ font-weight: 600; font-size: 14.5px; color: {DAUN} !important; }}
    div.st-key-alat button:hover {{ background: {EMBUN} !important; transform: translateY(-2px); }}
    .info-saring {{ display: flex; align-items: center; gap: 8px; flex-wrap: wrap; min-height: 42px; }}
    .info-saring .pil {{ background: {EMBUN}; color: {DAUN}; }}
    .info-saring .pil.aktif {{ background: {GANDUM}; color: {GANDUM_TUA}; }}

    /* ---------- dok menu melayang di bawah layar ---------- */
    div.st-key-dok {{
        position: fixed; left: 50%; bottom: 14px; transform: translateX(-50%); z-index: 1000;
        width: min(1120px, 96vw); background: rgba(255,255,255,.95); backdrop-filter: blur(12px);
        border: 1px solid {GARIS}; border-radius: 24px; padding: 7px 9px;
        box-shadow: 0 18px 40px rgba(20,38,32,.16); animation: naikDok .7s cubic-bezier(.2,.8,.2,1) both;
    }}
    div.st-key-dok [data-testid="stHorizontalBlock"] {{ flex-wrap: nowrap !important; gap: 5px !important; }}
    div.st-key-dok [data-testid="stColumn"], div.st-key-dok [data-testid="column"] {{ min-width: 0 !important; flex: 1 1 0 !important; width: auto !important; }}
    div.st-key-dok button {{ background: transparent !important; border: none !important; border-radius: 17px !important;
                             padding: 8px 4px !important; box-shadow: none !important; transition: all .25s ease !important; min-height: 0 !important; }}
    div.st-key-dok button p {{ font-weight: 600; font-size: 13.5px !important; color: {ABU} !important;
                               white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
    div.st-key-dok button [data-testid="stIconMaterial"] {{ color: {ABU}; }}
    div.st-key-dok button:hover {{ background: {EMBUN} !important; transform: translateY(-3px) !important; }}
    div[class*="st-key-nav_"][class*="_on"] button {{ background: {DAUN} !important; box-shadow: 0 8px 18px rgba(31,82,64,.28) !important; }}
    div[class*="st-key-nav_"][class*="_on"] button p,
    div[class*="st-key-nav_"][class*="_on"] button [data-testid="stIconMaterial"] {{ color: #fff !important; }}
    @media (max-width: 820px) {{ div.st-key-dok button p {{ display: none; }} }}

    /* ---------- ubin lorong di Pintu Masuk ---------- */
    div[class*="st-key-ubin"] {{
        background: #fff; border: 1px solid {GARIS}; border-radius: 22px; padding: 16px 16px 14px 16px; margin-bottom: 14px;
        box-shadow: 0 10px 26px rgba(31,82,64,.06); transition: transform .3s ease, box-shadow .3s ease; animation: naik .6s ease both;
    }}
    div[class*="st-key-ubin"]:hover {{ transform: translateY(-5px); box-shadow: 0 18px 34px rgba(31,82,64,.12); }}
    div[class*="st-key-ubin"] button {{ background: {EMBUN} !important; border: none !important; border-radius: 14px !important; }}
    div[class*="st-key-ubin"] button p, div[class*="st-key-ubin"] button [data-testid="stIconMaterial"] {{ color: {DAUN} !important; font-weight: 600; }}
    div[class*="st-key-ubin"] button:hover {{ background: {DAUN} !important; }}
    div[class*="st-key-ubin"] button:hover p, div[class*="st-key-ubin"] button:hover [data-testid="stIconMaterial"] {{ color: #fff !important; }}
    .ubin-atas {{ display: flex; justify-content: space-between; align-items: flex-start; }}
    .ubin-emoji {{ width: 54px; height: 54px; border-radius: 17px; background: {EMBUN}; display: flex; align-items: center;
                   justify-content: center; font-size: 30px; }}
    .ubin-emoji span {{ display: inline-block; animation: lompat 2.8s ease-in-out infinite; }}
    .ubin-judul {{ font-family: 'Plus Jakarta Sans', sans-serif; font-weight: 700; font-size: 16.5px; line-height: 1.25; margin-top: 10px; color: {HUTAN}; }}
    .ubin-isi {{ font-size: 13.5px; color: {ABU}; line-height: 1.45; min-height: 40px; margin: 2px 0 4px 0; }}
    .judul-bagian {{ font-family: 'Plus Jakarta Sans', sans-serif; font-weight: 800; font-size: 21px; margin: 8px 0 10px 4px; color: {HUTAN}; }}

    /* ---------- etalase sambutan (tenda + ban berjalan kasir) ---------- */
    .etalase {{ background: #fff; border: 1px solid {GARIS}; border-radius: 26px; overflow: hidden; margin-bottom: 18px;
                box-shadow: 0 10px 28px rgba(31,82,64,.07); animation: naik .6s ease both; }}
    .tenda {{ height: 30px; position: relative;
              background: repeating-linear-gradient(90deg, {DAUN} 0 46px, {EMBUN} 46px 92px); }}
    .tenda::after {{ content: ""; position: absolute; left: 0; right: 0; bottom: -12px; height: 12px;
        background: radial-gradient(circle at 23px 0, {DAUN} 22px, transparent 23px) 0 0 / 92px 12px repeat-x,
                    radial-gradient(circle at 69px 0, {EMBUN} 22px, transparent 23px) 0 0 / 92px 12px repeat-x; }}
    .etalase-isi {{ padding: 26px 26px 0 26px; }}
    .nama-toko {{ font-family: 'Plus Jakarta Sans', sans-serif; font-weight: 800; font-size: 32px; line-height: 1.1; color: {HUTAN}; }}
    .nama-toko span {{ color: {DAUN}; }}
    .slogan {{ font-size: 14px; color: {ABU}; margin: 6px 0 12px 0; }}
    .ban {{ overflow: hidden; position: relative; height: 50px; margin: 0 -26px; }}
    .ban-jalan {{ display: flex; gap: 46px; width: max-content; font-size: 27px; padding-left: 20px; animation: geser 26s linear infinite; }}
    .ban-karet {{ height: 10px; margin: 0 -26px; background: repeating-linear-gradient(90deg, {DAUN} 0 18px, {LUMUT} 18px 36px);
                  animation: karet 1.2s linear infinite; }}

    /* ---------- pengumuman untuk manajer ---------- */
    .pengumuman {{ background: {DAUN}; border-radius: 24px; padding: 20px 24px; margin-bottom: 16px; animation: naik .6s ease both;
                   box-shadow: 0 14px 30px rgba(31,82,64,.20); }}
    .pengumuman p {{ color: #fff !important; font-size: 16px; line-height: 1.6; margin: 0 0 6px 0; }}
    .pengumuman b {{ color: {GANDUM}; }}
    .pengumuman .kecil {{ display: inline-block; background: rgba(255,255,255,.14); color: {GANDUM}; border-radius: 999px;
                          padding: 4px 12px; font-size: 12.5px; font-weight: 600; letter-spacing: .6px; margin-bottom: 8px; }}

    /* ---------- kupon aksi (penutup tiap halaman) ---------- */
    .kupon {{ border: 2px dashed {LUMUT}; border-radius: 22px; background: #fff; padding: 18px 22px 12px 22px;
              position: relative; margin-top: 12px; transition: transform .25s; }}
    .kupon:hover {{ transform: rotate(-0.4deg) scale(1.004); }}
    .kupon-gunting {{ position: absolute; top: -14px; left: 18px; background: {LATAR}; padding: 0 6px; font-size: 18px;
                      animation: gunting 3s ease-in-out infinite; }}
    .kupon h4 {{ margin: 0 0 6px 0; font-weight: 800; font-size: 18px; color: {DAUN}; }}
    .kupon li {{ font-size: 15px; }}

    /* ---------- struk kasir ---------- */
    .struk {{ background: #fff; font-family: 'IBM Plex Mono', monospace; font-size: 14px; color: {HUTAN};
              padding: 22px 24px 26px 24px; position: relative; margin-bottom: 30px; border-radius: 6px 6px 0 0;
              box-shadow: 0 10px 28px rgba(31,82,64,.07); animation: cetak 1.8s steps(18) both; }}
    .struk::after {{ content: ""; position: absolute; left: 0; right: 0; bottom: -12px; height: 12px;
                     background: linear-gradient(135deg, #fff 6px, transparent 0) 0 0 / 12px 12px repeat-x,
                                 linear-gradient(-135deg, #fff 6px, transparent 0) 0 0 / 12px 12px repeat-x; }}
    .struk-kepala {{ text-align: center; border-bottom: 1.5px dashed {HUTAN}; padding-bottom: 10px; margin-bottom: 10px; }}
    .struk-kepala b {{ font-size: 17px; letter-spacing: 2px; color: {DAUN}; }}
    .struk-baris {{ display: flex; gap: 10px; padding: 7px 0; border-bottom: 1px dotted {MINT}; }}
    .struk-baris .no {{ min-width: 26px; color: {LUMUT}; }}
    .struk-baris .isi {{ flex: 1; }}
    .struk-baris .isi small {{ color: {ABU}; font-size: 12.5px; }}
    .struk-baris .kanan {{ white-space: nowrap; font-weight: 600; color: {DAUN}; }}
    .struk-total {{ display: flex; justify-content: space-between; font-weight: 600; font-size: 16px;
                    border-top: 1.5px dashed {HUTAN}; margin-top: 10px; padding-top: 10px; }}
    .struk-kaki {{ text-align: center; font-size: 12.5px; color: {ABU}; margin-top: 12px; }}
    .struk em {{ font-style: normal; background: {GANDUM}; color: {GANDUM_TUA}; padding: 0 4px; border-radius: 3px; }}

    /* ---------- kartu tim penyusun ---------- */
    .tim-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 12px; margin-top: 6px; }}
    .anggota {{ display: flex; align-items: center; gap: 12px; background: {LATAR}; border-radius: 18px; padding: 10px 14px;
                animation: naik .6s ease both; transition: transform .25s; }}
    .anggota:hover {{ transform: translateY(-3px); }}
    .avatar {{ width: 44px; height: 44px; min-width: 44px; border-radius: 50%; background: {DAUN}; color: #fff;
               display: flex; align-items: center; justify-content: center; font-family: 'Plus Jakarta Sans', sans-serif;
               font-weight: 800; font-size: 19px; animation: denyut 2.6s ease-in-out infinite; }}
    .anggota-nama {{ font-family: 'Plus Jakarta Sans', sans-serif; font-weight: 700; font-size: 15.5px; line-height: 1.2; }}
    .anggota-nrp {{ font-size: 12.5px; color: {ABU}; }}

    /* ---------- profil segmen (gaya struk kecil) ---------- */
    .profil {{ font-size: 14px; line-height: 1.9; }}
    .profil div {{ display: flex; justify-content: space-between; border-bottom: 1px dotted {MINT}; }}
    .profil b {{ font-family: 'Plus Jakarta Sans', sans-serif; color: {DAUN}; }}

    /* ---------- expander, tabel, tombol ---------- */
    div[data-testid="stExpander"] details {{ border: 1px dashed {MINT}; border-radius: 16px; background: {LATAR}; }}
    div[data-testid="stExpander"] summary p {{ font-weight: 600; font-size: 14.5px; color: {DAUN}; }}
    div[data-baseweb="select"] > div, div[data-baseweb="input"] > div {{ border-radius: 12px !important; }}

    @media (prefers-reduced-motion: reduce) {{ *, *::before, *::after {{ animation: none !important; transition: none !important; }} }}
    </style>
    """,
    unsafe_allow_html=True,
)


# =====================================================================
# 5. KOMPONEN GRAFIK (HTML + CSS + JavaScript di dalam iframe kecil)
# =====================================================================
GAYA_KOMPONEN = f"""
<link href="{FONT_URL}" rel="stylesheet">
<style>
{KEYFRAMES}
* {{ box-sizing: border-box; }}
body {{ margin: 0; padding: 4px 6px 8px 6px; background: transparent; font-family: 'DM Sans', sans-serif; color: {HUTAN}; overflow: hidden; }}
.pj {{ font-family: 'Plus Jakarta Sans', sans-serif; }}
.kartu {{ background: #fff; border: 1px solid {GARIS}; border-radius: 22px; padding: 16px 18px;
          box-shadow: 0 10px 26px rgba(31,82,64,.06); animation: naik .6s cubic-bezier(.2,.8,.2,1) both;
          transition: transform .3s ease, box-shadow .3s ease; }}
.kartu:hover {{ transform: translateY(-3px); box-shadow: 0 16px 32px rgba(31,82,64,.12); }}
#tt {{ position: fixed; z-index: 99; pointer-events: none; background: {HUTAN}; color: #fff; font-size: 12.5px; line-height: 1.4;
       padding: 7px 10px; border-radius: 10px; max-width: 250px; opacity: 0; transition: opacity .15s ease; box-shadow: 0 8px 18px rgba(0,0,0,.18); }}
[data-tip], [data-info] {{ cursor: pointer; }}
.bisa-klik {{ transition: filter .2s ease, opacity .3s ease; }}
.bisa-klik:hover {{ filter: brightness(1.1) saturate(1.1); }}
.ada-aktif .bisa-klik:not(.aktif) {{ opacity: .3; }}
.info {{ margin-top: 10px; min-height: 40px; background: {EMBUN}; border-radius: 14px; padding: 9px 13px; font-size: 13px;
         line-height: 1.45; color: {DAUN}; display: flex; gap: 10px; align-items: center; transition: background .3s ease; }}
.info.hidup {{ background: {GANDUM}; color: {HUTAN}; animation: pudar .4s ease both; }}
.alat {{ display: flex; gap: 6px; justify-content: flex-end; align-items: center; margin-bottom: 4px; flex-wrap: wrap; min-height: 26px; }}
.tombol {{ border: 1px solid #D5E6DC; background: #fff; color: {DAUN}; border-radius: 999px; padding: 4px 12px;
           font: 500 12px 'DM Sans', sans-serif; cursor: pointer; transition: all .2s ease; user-select: none; }}
.tombol:hover {{ background: {EMBUN}; }}
.tombol.pilih {{ background: {DAUN}; color: #fff; border-color: {DAUN}; }}
.batang-v {{ transition: height .8s cubic-bezier(.2,.8,.2,1); }}
.sumbu {{ font-size: 11.5px; fill: {ABU}; font-family: 'DM Sans', sans-serif; }}
.legenda {{ display: flex; gap: 16px; flex-wrap: wrap; font-size: 12.5px; color: {ABU}; margin: 2px 0 6px 0; }}
.legenda i {{ display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 6px; vertical-align: -1px; }}
@media (prefers-reduced-motion: reduce) {{ *, *::before, *::after {{ animation: none !important; transition: none !important; }} }}
</style>
"""

# JavaScript: angka berjalan, tooltip, klik untuk keterangan, putar ulang, ganti mode grafik,
# donat interaktif, dan penggambar grafik garis (menyesuaikan lebar layar).
INTERAKSI_JS = """
<div id="tt"></div>
<script>
function fmtID(x, des) {
  var s = Math.abs(x).toFixed(des).split('.');
  s[0] = s[0].replace(/\\B(?=(\\d{3})+(?!\\d))/g, '.');
  return (x < 0 ? '−' : '') + s.join(',');
}
function hitung(akar) {
  (akar || document).querySelectorAll('[data-hitung]').forEach(function (el) {
    var akhir = parseFloat(el.dataset.hitung), des = parseInt(el.dataset.des || '0'),
        depan = el.dataset.depan || '', belakang = el.dataset.belakang || '', mulai = null, lama = 1300;
    function langkah(t) {
      if (!mulai) mulai = t;
      var p = Math.min((t - mulai) / lama, 1), e = 1 - Math.pow(1 - p, 3);
      el.textContent = depan + fmtID(akhir * e, des) + belakang;
      if (p < 1) requestAnimationFrame(langkah);
    }
    requestAnimationFrame(langkah);
  });
}

// ---------- grafik garis (digambar ulang mengikuti lebar layar) ----------
var NS = 'http://www.w3.org/2000/svg';
function el(nama, atribut, induk) {
  var e = document.createElementNS(NS, nama);
  for (var k in atribut) e.setAttribute(k, atribut[k]);
  if (induk) induk.appendChild(e);
  return e;
}
function gambarGaris(wadah) {
  var c = JSON.parse(wadah.dataset.cfg), W = Math.max(wadah.clientWidth, 260), H = c.tinggi;
  var pl = c.pl || 52, pr = c.pr || 26, pt = c.pt || 22, pb = c.pb || 34;
  wadah.innerHTML = '';
  var svg = el('svg', {width: W, height: H, style: 'display:block;overflow:visible'}, wadah);
  var teks = typeof c.x[0] === 'string', xs = c.x.map(function (v, i) { return teks ? i : v; });
  var xmin = c.xmin !== undefined ? c.xmin : Math.min.apply(null, xs), xmax = c.xmax !== undefined ? c.xmax : Math.max.apply(null, xs);
  if (teks) { xmin = -(c.tepi || 0); xmax = xs.length - 1 + (c.tepi || 0); }
  var semua = []; c.seri.forEach(function (s) { semua = semua.concat(s.y); });
  var ymin = c.ymin !== undefined ? c.ymin : 0, ymax = c.ymax !== undefined ? c.ymax : Math.max.apply(null, semua) * 1.12;
  function sx(v) { return pl + (v - xmin) / (xmax - xmin || 1) * (W - pl - pr); }
  function sy(v) { return pt + (1 - (v - ymin) / (ymax - ymin || 1)) * (H - pt - pb); }
  function fy(v) { return (c.ydepan || '') + fmtID(v / (c.ybagi || 1), c.ydes || 0) + (c.ybelakang || ''); }
  if (c.pita) {
    el('rect', {x: sx(c.pita[0]), y: pt - 6, width: sx(c.pita[1]) - sx(c.pita[0]), height: H - pt - pb + 6, rx: 10,
                fill: '#F6EED6', style: 'animation:pudar .6s ease both'}, svg);
    var tp = el('text', {x: (sx(c.pita[0]) + sx(c.pita[1])) / 2, y: pt + 8, 'text-anchor': 'middle', 'class': 'sumbu',
                         style: 'fill:#6B5418;font-weight:600'}, svg); tp.textContent = c.pita[2];
  }
  for (var k = 0; k <= 3; k++) {
    var v = ymin + (ymax - ymin) * k / 3, y = sy(v);
    el('line', {x1: pl, x2: W - pr, y1: y, y2: y, stroke: '#E9F1EC', 'stroke-width': 1}, svg);
    if (!c.tanpa_y) { var t = el('text', {x: pl - 8, y: y + 4, 'text-anchor': 'end', 'class': 'sumbu'}, svg); t.textContent = fy(v); }
  }
  var xt = c.xticks || (teks ? xs : null);
  if (xt) xt.forEach(function (v) {
    var t = el('text', {x: sx(v), y: H - pb + 18, 'text-anchor': 'middle', 'class': 'sumbu',
                        style: teks ? 'font-size:12.5px;fill:#142620;font-weight:500' : ''}, svg);
    t.textContent = teks ? c.x[v] : (c.xdepan || '') + fmtID(v, 0) + (c.xbelakang || '');
  });
  if (c.xjudul) { var tj = el('text', {x: (pl + W - pr) / 2, y: H - 2, 'text-anchor': 'middle', 'class': 'sumbu'}, svg); tj.textContent = c.xjudul; }
  if (c.diagonal) el('line', {x1: sx(xmin), y1: sy(ymin), x2: sx(xmax), y2: sy(ymax), stroke: '#B4DCC7', 'stroke-width': 2,
                               'stroke-dasharray': '6 5', style: 'animation:pudar .6s ease both'}, svg);
  c.seri.forEach(function (s, j) {
    var d = s.y.map(function (v, i) { return (i ? 'L' : 'M') + sx(xs[i]).toFixed(1) + ' ' + sy(v).toFixed(1); }).join(' ');
    if (s.area) el('path', {d: d + ' L' + sx(xs[xs.length - 1]) + ' ' + sy(ymin) + ' L' + sx(xs[0]) + ' ' + sy(ymin) + ' Z',
                            fill: s.warna, 'fill-opacity': .12, style: 'animation:pudar 1s ease .4s both'}, svg);
    var p = el('path', {d: d, fill: 'none', stroke: s.warna, 'stroke-width': s.tebal || 3, 'stroke-linecap': 'round',
                        'stroke-linejoin': 'round'}, svg);
    var L = p.getTotalLength();
    p.setAttribute('stroke-dasharray', L); p.style.setProperty('--panjang', L);
    p.style.animation = 'gambar 1.4s cubic-bezier(.4,0,.2,1) ' + (j * .2) + 's both';
    s.y.forEach(function (v, i) {
      var besar = s.sorot && s.sorot.indexOf(i) >= 0;
      if (s.titik === false && !besar) return;
      el('circle', {cx: sx(xs[i]), cy: sy(v), r: besar ? 8 : (s.r || 4.5), fill: besar ? '#1F5240' : '#fff', stroke: besar ? '#fff' : s.warna,
                    'stroke-width': besar ? 3 : 2.2, 'data-tip': s.tip ? s.tip[i] : fy(v), 'class': 'bisa-klik',
                    style: 'animation:pudar .4s ease ' + (0.5 + i * (1 / s.y.length)).toFixed(2) + 's both'}, svg);
    });
    if (s.label_akhir) { var la = el('text', {x: sx(xs[xs.length - 1]) + 12, y: sy(s.y[s.y.length - 1]) + 4, 'class': 'sumbu',
                          style: 'fill:' + s.warna + ';font-weight:700;font-size:12.5px;animation:pudar .5s ease 1.4s both'}, svg); la.textContent = s.label_akhir; }
    if (s.label_awal) { var lw = el('text', {x: sx(xs[0]) - 12, y: sy(s.y[0]) + 4, 'text-anchor': 'end', 'class': 'sumbu',
                         style: 'fill:' + s.warna + ';font-weight:700;font-size:12.5px;animation:pudar .5s ease .3s both'}, svg); lw.textContent = s.label_awal; }
  });
  if (c.catatan) c.catatan.forEach(function (n) {
    var ct = el('text', {x: sx(n[0]) + (n[3] || 12), y: sy(n[1]) + (n[4] || -12), 'text-anchor': n[5] || 'start', 'class': 'sumbu',
                         style: 'fill:#1F5240;font-weight:700;font-size:13px;font-family:Plus Jakarta Sans,sans-serif;animation:pudar .5s ease 1.3s both'}, svg);
    ct.textContent = n[2];
  });
}
function gambarSemua(akar) { (akar || document).querySelectorAll('[data-garis]').forEach(gambarGaris); }
gambarSemua(); hitung();
var jedaUkuran; window.addEventListener('resize', function () { clearTimeout(jedaUkuran); jedaUkuran = setTimeout(function () { gambarSemua(); }, 150); });

// ---------- tooltip mengikuti kursor ----------
var tt = document.getElementById('tt');
document.addEventListener('mousemove', function (e) {
  var t = e.target.closest('[data-tip]');
  if (!t || !t.dataset.tip) { tt.style.opacity = 0; return; }
  tt.innerHTML = t.dataset.tip; tt.style.opacity = 1;
  var x = e.clientX + 14, y = e.clientY + 14;
  if (x + tt.offsetWidth > window.innerWidth - 4) x = e.clientX - tt.offsetWidth - 10;
  if (y + tt.offsetHeight > window.innerHeight - 4) y = e.clientY - tt.offsetHeight - 10;
  tt.style.left = Math.max(2, x) + 'px'; tt.style.top = Math.max(2, y) + 'px';
});
document.addEventListener('mouseleave', function () { tt.style.opacity = 0; });

// ---------- klik: keterangan, putar ulang, ganti mode ----------
document.addEventListener('click', function (e) {
  var b = e.target.closest('[data-info]');
  if (b) {
    var grup = b.closest('[data-grup]'), aktif = b.classList.contains('aktif');
    if (grup) {
      grup.querySelectorAll('.aktif').forEach(function (a) { a.classList.remove('aktif'); });
      var panel = grup.querySelector('.info');
      if (aktif) { grup.classList.remove('ada-aktif'); if (panel) { panel.classList.remove('hidup'); panel.innerHTML = panel.dataset.awal; } return; }
      var sama = b.dataset.kunci ? grup.querySelectorAll('[data-kunci="' + b.dataset.kunci + '"]') : [b];
      sama.forEach(function (x) { x.classList.add('aktif'); });
      grup.classList.add('ada-aktif');
      if (panel) { panel.classList.remove('hidup'); void panel.offsetWidth; panel.classList.add('hidup'); panel.innerHTML = b.dataset.info; }
    }
  }
  var p = e.target.closest('[data-putar]');
  if (p) {
    var akar = document.getElementById(p.dataset.putar);
    akar.querySelectorAll('*').forEach(function (x) {
      if (x.style && x.style.animation) { var a = x.style.animation; x.style.animation = 'none'; void x.offsetWidth; x.style.animation = a; }
    });
    gambarSemua(akar); hitung(akar);
  }
  var m = e.target.closest('[data-mode]');
  if (m) {
    var g = document.getElementById(m.dataset.target), mode = m.dataset.mode;
    m.parentNode.querySelectorAll('[data-mode]').forEach(function (x) { x.classList.toggle('pilih', x === m); });
    g.querySelectorAll('[data-h-' + mode + ']').forEach(function (x) { x.style.height = x.getAttribute('data-h-' + mode); });
    g.querySelectorAll('[data-t-' + mode + ']').forEach(function (x) { x.textContent = x.getAttribute('data-t-' + mode); });
    g.querySelectorAll('[data-tip-' + mode + ']').forEach(function (x) { x.dataset.tip = x.getAttribute('data-tip-' + mode); });
    g.querySelectorAll('[data-info-' + mode + ']').forEach(function (x) { x.dataset.info = x.getAttribute('data-info-' + mode); });
    g.querySelectorAll('[data-b-' + mode + ']').forEach(function (x) { x.style.bottom = x.getAttribute('data-b-' + mode); });
  }
});

// ---------- donat: arahkan kursor ke potongan -> teks di tengah berubah ----------
document.querySelectorAll('[data-donat]').forEach(function (d) {
  var atas = d.querySelector('.d-atas'), bawah = d.querySelector('.d-bawah'), a0 = atas.textContent, b0 = bawah.textContent;
  d.querySelectorAll('circle[data-atas]').forEach(function (c) {
    c.addEventListener('mouseenter', function () { atas.textContent = c.dataset.atas; bawah.textContent = c.dataset.bawah; c.style.strokeWidth = parseFloat(c.getAttribute('stroke-width')) + 7; });
    c.addEventListener('mouseleave', function () { atas.textContent = a0; bawah.textContent = b0; c.style.strokeWidth = ''; });
  });
});
</script>
"""


def tampilkan(isi_html, tinggi):
    """Menampilkan komponen HTML (grafik, kartu angka) di dalam iframe setinggi `tinggi` piksel."""
    components.html(f"<html><head>{GAYA_KOMPONEN}</head><body>{isi_html}{INTERAKSI_JS}</body></html>", height=int(tinggi))


_nomor_id = [0]


def id_baru(awalan="g"):
    _nomor_id[0] += 1
    return f"{awalan}{_nomor_id[0]}"


def bingkai(isi, info_awal="Klik batang untuk melihat keterangannya", tombol_tambahan="", putar=True, legenda=""):
    """Membungkus grafik: legenda, tombol (ganti mode + putar ulang), dan panel keterangan klik di bawahnya."""
    gid = id_baru()
    tombol = f'<span class="tombol" data-putar="{gid}" data-tip="Putar ulang animasi grafik">↻ putar ulang</span>' if putar else ""
    awal = f"👆 {info_awal}"
    info = f'<div class="info" data-awal="{atr(awal)}">{awal}</div>' if info_awal else ""
    atas = (f'<div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">'
            f'<div class="legenda">{legenda}</div><div class="alat">{tombol_tambahan.replace("__ID__", gid)}{tombol}</div></div>')
    return f'<div id="{gid}" data-grup="{gid}">{atas}{isi.replace("__ID__", gid)}{info}</div>'


def legenda(daftar):
    """daftar = list of (warna, teks)."""
    return "".join(f'<span><i style="background:{w}"></i>{t}</span>' for w, t in daftar)


def grafik_kolom(label, nilai, warna, format_nilai, tinggi_plot=200, garis=None, keterangan_garis="",
                 tip=None, info=None, nilai2=None, format2=None, tip2=None, info2=None, nama_mode=("Jumlah", "Persentase"),
                 garis2=None, tampil_angka=True, langkah_label=1, penanda=None, lebar_batang="64%"):
    """Grafik kolom (batang tegak) bersudut bulat.
    - tip / info      : teks tooltip dan keterangan saat batang diklik
    - nilai2 dst.     : data kedua; muncul tombol untuk berganti tampilan (batang bergerak ke tinggi baru)
    - garis / garis2  : garis putus-putus (misalnya rata-rata) untuk mode pertama / kedua
    - penanda         : (posisi 0–1 dari kiri, teks) garis tegak, misalnya median"""
    maks = max(max(nilai), garis or 0) * 1.14 or 1
    maks2 = (max(max(nilai2), garis2 or 0) * 1.14 or 1) if nilai2 is not None else 1
    kolom = ""
    for i, (l, v, w) in enumerate(zip(label, nilai, warna)):
        t = v / maks * 100
        a_h = f'data-h-a="{t:.1f}%" data-h-b="{nilai2[i] / maks2 * 100:.1f}%"' if nilai2 is not None else ""
        a_t = f'data-t-a="{atr(format_nilai(v))}" data-t-b="{atr(format2(nilai2[i]))}"' if nilai2 is not None else ""
        a_tip = f'data-tip-a="{atr(tip[i])}" data-tip-b="{atr(tip2[i])}"' if (tip and tip2) else ""
        a_info = f'data-info-a="{atr(info[i])}" data-info-b="{atr(info2[i])}"' if (info and info2) else ""
        angka_atas = (f'<div class="pj" {a_t} style="font-weight:700;font-size:12px;margin-bottom:5px;white-space:nowrap;position:relative;z-index:3;background:rgba(255,255,255,.92);padding:0 5px;border-radius:6px;'
                      f'animation:pudar .5s ease {0.6 + i * .05:.2f}s both">{format_nilai(v)}</div>') if tampil_angka else ""
        teks_label = l if i % langkah_label == 0 else ""
        kolom += f"""
        <div style="flex:1;display:flex;flex-direction:column;align-items:center;min-width:0">
          <div style="height:{tinggi_plot}px;width:100%;display:flex;flex-direction:column;justify-content:flex-end;align-items:center">
            {angka_atas}
            <div class="bisa-klik batang-v" {a_h} {a_tip} {a_info} data-tip="{atr(tip[i]) if tip else ''}"
                 {f'data-info="{atr(info[i])}"' if info else ''}
                 style="width:{lebar_batang};max-width:52px;height:{t:.1f}%;background:{w};border-radius:12px 12px 5px 5px;
                 transform-origin:bottom;animation:tumbuhY 1s cubic-bezier(.2,.8,.2,1) {i * .05:.2f}s both"></div>
          </div>
          <div style="margin-top:7px;font-size:12px;color:{ABU};text-align:center;line-height:1.2;white-space:nowrap">{teks_label}</div>
        </div>"""
    lapisan = ""
    if garis is not None:
        b_a = f"{garis / maks * tinggi_plot:.0f}px"
        b_b = f'data-b-a="{b_a}" data-b-b="{(garis2 or 0) / maks2 * tinggi_plot:.0f}px"' if (nilai2 is not None and garis2 is not None) else ""
        lapisan += (f'<div {b_b} style="position:absolute;left:0;right:0;bottom:{b_a};border-top:2px dashed {LUMUT};z-index:2;'
                    f'transition:bottom .8s cubic-bezier(.2,.8,.2,1);animation:pudar .6s ease 1s both">'
                    f'<span style="position:absolute;right:0;top:-20px;font-size:11.5px;color:{LUMUT};background:#fff;'
                    f'padding:0 5px;border-radius:6px">{keterangan_garis}</span></div>')
    if penanda is not None:
        posisi, teks = penanda
        lapisan += (f'<div style="position:absolute;top:0;bottom:0;left:{posisi * 100:.1f}%;border-left:2px dashed {HUTAN};z-index:2;'
                    f'animation:pudar .6s ease 1s both"><span class="pj" style="position:absolute;left:6px;top:0;font-size:12px;'
                    f'font-weight:700;color:{DAUN};background:#fff;padding:1px 6px;border-radius:6px;white-space:nowrap">{teks}</span></div>')
    tombol = ""
    if nilai2 is not None:
        tombol = (f'<span class="tombol pilih" data-mode="a" data-target="__ID__">{nama_mode[0]}</span>'
                  f'<span class="tombol" data-mode="b" data-target="__ID__">{nama_mode[1]}</span>')
    grafik = f"""
    <div style="position:relative">
      <div style="position:absolute;left:0;right:0;top:0;height:{tinggi_plot}px;pointer-events:none">{lapisan}</div>
      <div style="display:flex;gap:{3 if len(label) > 14 else 6}px;align-items:stretch">{kolom}</div>
    </div>"""
    return grafik, tombol


def grafik_batang(baris, lebar_label=170, lebar_nilai=70, rujukan=None, ket_rujukan="", minimum=None, maksimum=None):
    """Grafik batang mendatar berbentuk kapsul.
    baris = list of dict(label, nilai, warna, teks, sub, tip, info, bawah, atas)
      - bawah/atas : batas interval kepercayaan (garis galat)
    rujukan      : nilai garis putus-putus tegak (misalnya 1 = tidak berpengaruh, 0,5 = menebak asal)
    Nilai negatif digambar ke kiri dari titik nol."""
    ujung = [b["nilai"] for b in baris] + [b.get("atas", b["nilai"]) for b in baris] + [b.get("bawah", b["nilai"]) for b in baris]
    lo = min(0, min(ujung)) if minimum is None else minimum
    hi = max(0, max(ujung) * 1.04) if maksimum is None else maksimum
    rentang = (hi - lo) or 1

    def pos(v):
        return (v - lo) / rentang * 100

    nol = pos(0)
    isi = ""
    if rujukan is not None and ket_rujukan:
        isi += (f'<div style="display:grid;grid-template-columns:{lebar_label}px 1fr {lebar_nilai}px;gap:12px;height:16px">'
                f'<div></div><div style="position:relative"><span style="position:absolute;left:{pos(rujukan):.1f}%;transform:translateX(-50%);'
                f'font-size:11.5px;color:{LUMUT};white-space:nowrap">{ket_rujukan}</span></div><div></div></div>')
    for i, b in enumerate(baris):
        v = b["nilai"]
        kiri, lebar = min(nol, pos(v)), abs(pos(v) - nol)
        asal = "right" if v < 0 else "left"
        galat = ""
        if b.get("bawah") is not None and b.get("atas") is not None and not (pd.isna(b["bawah"]) or pd.isna(b["atas"])):
            g1, g2 = pos(b["bawah"]), pos(b["atas"])
            galat = (f'<div style="position:absolute;left:{g1:.1f}%;width:{g2 - g1:.1f}%;top:50%;border-top:2px solid {HUTAN};'
                     f'animation:pudar .4s ease {0.9 + i * .06:.2f}s both;pointer-events:none">'
                     f'<span style="position:absolute;left:-1px;top:-6px;height:10px;border-left:2px solid {HUTAN}"></span>'
                     f'<span style="position:absolute;right:-1px;top:-6px;height:10px;border-left:2px solid {HUTAN}"></span></div>')
        garis_rujukan = (f'<div style="position:absolute;top:-5px;bottom:-5px;left:{pos(rujukan):.1f}%;border-left:2px dashed {LUMUT};'
                         f'pointer-events:none"></div>') if rujukan is not None else ""
        garis_nol = (f'<div style="position:absolute;top:-5px;bottom:-5px;left:{nol:.1f}%;border-left:1.5px solid {HUTAN};opacity:.5;'
                     f'pointer-events:none"></div>') if lo < 0 else ""
        sub = f'<div style="font-size:11.5px;color:{ABU}">{b["sub"]}</div>' if b.get("sub") else ""
        tip = f'data-tip="{atr(b["tip"])}"' if b.get("tip") else ""
        info = f'data-info="{atr(b["info"])}"' if b.get("info") else ""
        isi += f"""
        <div style="display:grid;grid-template-columns:{lebar_label}px 1fr {lebar_nilai}px;align-items:center;gap:12px;margin:9px 0">
          <div style="font-size:13px;text-align:right;line-height:1.25">{b["label"]}{sub}</div>
          <div style="position:relative;height:20px;background:{JALUR};border-radius:999px">
            <div class="bisa-klik" {tip} {info} style="position:absolute;top:0;bottom:0;left:{kiri:.2f}%;width:{max(lebar, .6):.2f}%;
                 background:{b["warna"]};border-radius:999px;transform-origin:{asal};
                 animation:tumbuhX 1s cubic-bezier(.2,.8,.2,1) {i * .06:.2f}s both"></div>{garis_nol}{garis_rujukan}{galat}
          </div>
          <div class="pj" style="font-weight:700;font-size:13px;animation:pudar .5s ease {0.6 + i * .06:.2f}s both">{b["teks"]}</div>
        </div>"""
    return isi


def batang_pasangan(baris, lebar_label=130, maks=None):
    """Dua batang kapsul per baris (misalnya % rumah tangga vs % penjualan).
    baris = list of dict(label, a, b, warna_a, warna_b, teks_a, teks_b, tip_a, tip_b, info)"""
    maks = maks or max(max(b["a"], b["b"]) for b in baris) * 1.06 or 1
    isi = ""
    for i, b in enumerate(baris):
        kunci = f"p{i}"
        batang = ""
        for j, (v, w, tip) in enumerate([(b["a"], b["warna_a"], b["tip_a"]), (b["b"], b["warna_b"], b["tip_b"])]):
            batang += (f'<div style="height:14px;background:{JALUR};border-radius:999px">'
                       f'<div class="bisa-klik" data-kunci="{kunci}" data-tip="{atr(tip)}" data-info="{atr(b["info"])}" '
                       f'style="height:100%;width:{max(v / maks * 100, .8):.1f}%;background:{w};border-radius:999px;transform-origin:left;'
                       f'animation:tumbuhX 1s cubic-bezier(.2,.8,.2,1) {i * .08 + j * .1:.2f}s both"></div></div>')
        isi += f"""
        <div style="display:grid;grid-template-columns:{lebar_label}px 1fr 54px;gap:12px;align-items:center;margin:11px 0">
          <div class="pj" style="font-weight:700;font-size:13.5px;text-align:right;line-height:1.2">{b["label"]}</div>
          <div style="display:flex;flex-direction:column;gap:5px">{batang}</div>
          <div style="font-size:12.5px;line-height:19px;animation:pudar .5s ease {0.6 + i * .08:.2f}s both">
            <span style="color:{LUMUT}">{b["teks_a"]}</span><br><b class="pj" style="color:{DAUN}">{b["teks_b"]}</b></div>
        </div>"""
    return isi


def donat(bagian, tengah_atas, tengah_bawah, emoji="🏠", d=190, tebal=26):
    """Donat interaktif: arahkan kursor ke potongan untuk melihat angkanya.
    bagian = list of (nama, nilai, warna, satuan)"""
    r = (d - tebal) / 2
    keliling = 2 * np.pi * r
    total = sum(v for _, v, _, _ in bagian)
    lingkar, awal = "", 0
    for i, (nama, v, w, satuan) in enumerate(bagian):
        panjang = v / total * keliling
        lingkar += (f'<circle cx="{d / 2}" cy="{d / 2}" r="{r:.1f}" fill="none" stroke="{w}" stroke-width="{tebal}" '
                    f'stroke-dasharray="{panjang:.1f} {keliling:.1f}" stroke-dashoffset="{-awal:.1f}" '
                    f'transform="rotate(-90 {d / 2} {d / 2})" data-atas="{angka(v / total * 100, 1)}%" '
                    f'data-bawah="{atr(nama)} · {angka(v)} {satuan}" data-tip="{atr(nama)}: {angka(v)} {satuan}" '
                    f'style="cursor:pointer;transition:stroke-width .25s ease;animation:pudar .4s ease {i * .45:.2f}s both"/>')
        awal += panjang
    return f"""
    <div data-donat style="position:relative;width:{d}px;height:{d}px;margin:0 auto;animation:naik .7s ease both">
      <svg width="{d}" height="{d}" style="overflow:visible"><circle cx="{d / 2}" cy="{d / 2}" r="{r:.1f}" fill="none" stroke="{JALUR}" stroke-width="{tebal}"/>{lingkar}</svg>
      <div style="position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;pointer-events:none">
        <div style="font-size:20px;animation:melayang 2.6s ease-in-out infinite">{emoji}</div>
        <div class="pj d-atas" style="font-weight:800;font-size:24px;line-height:1.1;margin-top:2px">{tengah_atas}</div>
        <div class="d-bawah" style="font-size:10.5px;line-height:1.25;color:{ABU};max-width:{int(d * .46)}px;text-align:center;margin-top:2px">{tengah_bawah}</div>
      </div>
    </div>"""


def grafik_garis(x, seri, tinggi=280, **opsi):
    """Grafik garis yang tergambar dari kiri ke kanan (digambar oleh JavaScript mengikuti lebar layar).
    x    : list angka atau list teks (kategori)
    seri : list of dict(y, warna, tip, area, sorot, label_awal, label_akhir, titik, tebal)
    opsi : ymin, ymax, ydepan, ybelakang, ybagi, ydes, xticks, xdepan, xbelakang, xjudul, pita=(x0, x1, teks),
           diagonal=True, catatan=[(x, y, teks, geser_x, geser_y, anchor)], pl, pr, tepi, tanpa_y"""
    cfg = {"x": list(x), "seri": seri, "tinggi": tinggi}
    cfg.update(opsi)
    data = json.dumps(cfg, default=float)
    return f"<div data-garis data-cfg='{atr(data)}' style='width:100%;height:{tinggi}px'></div>"


def peta_panas(baris_label, kolom_label, nilai, tip, warna_rendah=EMBUN, warna_tinggi=DAUN, divergen=False, lebar_label=64,
               tampil_angka=False, format_sel=None, langkah_kolom=1, tinggi_sel=22):
    """Peta panas (heatmap) dari kotak-kotak kecil bersudut bulat.
    divergen=True: negatif -> KARAMEL, nol -> putih, positif -> DAUN (untuk korelasi -1 s.d. 1)."""
    z = np.array(nilai, dtype=float)
    zmin, zmax = np.nanmin(z), np.nanmax(z)
    kolom = len(kolom_label)
    kepala = "".join(f'<div style="font-size:11px;color:{ABU};text-align:center;white-space:nowrap;overflow:hidden">'
                     f'{k if j % langkah_kolom == 0 else ""}</div>' for j, k in enumerate(kolom_label))
    sel = ""
    for i, b in enumerate(baris_label):
        sel += f'<div style="font-size:12px;text-align:right;padding-right:6px;align-self:center;white-space:nowrap">{b}</div>'
        for j in range(kolom):
            v = z[i, j]
            if np.isnan(v):
                sel += "<div></div>"
                continue
            if divergen:
                w = campur("#FFFFFF", DAUN, v) if v >= 0 else campur("#FFFFFF", KARAMEL, -v)
            else:
                w = campur(warna_rendah, warna_tinggi, (v - zmin) / ((zmax - zmin) or 1))
            teks = format_sel(v) if (tampil_angka and format_sel) else ""
            warna_teks = "#fff" if (abs(v) > .55 if divergen else (v - zmin) / ((zmax - zmin) or 1) > .6) else HUTAN
            sel += (f'<div class="bisa-klik" data-tip="{atr(tip[i][j])}" style="height:{tinggi_sel}px;border-radius:6px;background:{w};'
                    f'display:flex;align-items:center;justify-content:center;font-size:11px;color:{warna_teks};font-weight:600;'
                    f'animation:pudar .35s ease {(i * .04 + j * .02):.2f}s both">{teks}</div>')
    return (f'<div style="display:grid;grid-template-columns:{lebar_label}px repeat({kolom},minmax(0,1fr));gap:3px">'
            f'<div></div>{kepala}{sel}</div>')


def grafik_titik(baris, lo, hi, rujukan=1.0, ket_rujukan="1 = tidak berpengaruh", lebar_label=190, lebar_nilai=56):
    """Forest plot (skala log): titik = nilai, garis = interval kepercayaan 95%.
    baris = list of dict(label, nilai, bawah, atas, warna, teks, tip, info)"""
    llo, lhi = math.log(lo), math.log(hi)

    def pos(v):
        return (math.log(min(max(v, lo), hi)) - llo) / (lhi - llo) * 100

    isi = (f'<div style="display:grid;grid-template-columns:{lebar_label}px 1fr {lebar_nilai}px;gap:12px;height:16px"><div></div>'
           f'<div style="position:relative"><span style="position:absolute;left:{pos(rujukan):.1f}%;transform:translateX(-50%);'
           f'font-size:11.5px;color:{LUMUT};white-space:nowrap">{ket_rujukan}</span></div><div></div></div>')
    for i, b in enumerate(baris):
        g1, g2, p = pos(b["bawah"]), pos(b["atas"]), pos(b["nilai"])
        isi += f"""
        <div style="display:grid;grid-template-columns:{lebar_label}px 1fr {lebar_nilai}px;align-items:center;gap:12px;margin:7px 0">
          <div style="font-size:13px;text-align:right;line-height:1.2">{b["label"]}</div>
          <div style="position:relative;height:22px;background:{JALUR};border-radius:999px">
            <div style="position:absolute;top:-4px;bottom:-4px;left:{pos(rujukan):.1f}%;border-left:2px dashed {LUMUT}"></div>
            <div style="position:absolute;top:50%;left:{g1:.1f}%;width:{max(g2 - g1, .5):.1f}%;border-top:3px solid {b["warna"]};
                 border-radius:3px;opacity:.55;transform-origin:left;animation:tumbuhX .8s ease {i * .06:.2f}s both"></div>
            <div class="bisa-klik" data-tip="{atr(b["tip"])}" data-info="{atr(b["info"])}" style="position:absolute;top:50%;left:{p:.1f}%;
                 width:15px;height:15px;margin:-7.5px 0 0 -7.5px;border-radius:50%;background:{b["warna"]};border:2.5px solid #fff;
                 box-shadow:0 2px 6px rgba(0,0,0,.18);animation:pudar .4s ease {0.5 + i * .06:.2f}s both"></div>
          </div>
          <div class="pj" style="font-weight:700;font-size:13px">{b["teks"]}</div>
        </div>"""
    return isi


def tinggi_batang(jumlah_baris, ada_rujukan=False):
    """Tinggi iframe untuk grafik_batang dengan `jumlah_baris` baris."""
    return 122 + 28 * jumlah_baris + (18 if ada_rujukan else 0)


def kartu_kpi(daftar):
    """daftar = list of (emoji, judul, angka, desimal, depan, belakang, keterangan, tooltip)."""
    isi = ""
    for i, (emoji, judul, nilai, des, depan, belakang, ket, tip) in enumerate(daftar):
        isi += f"""
        <div class="kartu" data-tip="{atr(tip)}" style="flex:1;min-width:0;display:flex;flex-direction:column;gap:6px;animation-delay:{i * .08:.2f}s">
          <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:8px">
            <div style="width:44px;height:44px;border-radius:14px;background:{EMBUN};display:flex;align-items:center;justify-content:center;font-size:23px">
              <span style="display:inline-block;animation:melayang 3s ease-in-out {i * .3:.1f}s infinite">{emoji}</span></div>
            <span style="font-size:11.5px;color:{ABU};text-align:right;line-height:1.3;max-width:58%">{ket}</span>
          </div>
          <div style="font-size:13px;color:{ABU};margin-top:2px">{judul}</div>
          <div class="pj" style="font-weight:800;font-size:26px;line-height:1;white-space:nowrap"
               data-hitung="{nilai}" data-des="{des}" data-depan="{atr(depan)}" data-belakang="{atr(belakang)}">{depan}0{belakang}</div>
        </div>"""
    return f'<div style="display:flex;gap:14px">{isi}</div>'


def jadwal(baris, awal, akhir, sorot_periode=None, lebar_label=150):
    """Jadwal kampanye (gantt). baris = list of dict(label, mulai, selesai, warna, tip, info)."""
    total = (akhir - awal).days or 1

    def pos(t):
        return max(0, min(100, (t - awal).days / total * 100))

    bulan = pd.date_range(awal, akhir, freq="MS")
    nama_bulan = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
    sumbu = "".join(f'<span style="position:absolute;left:{pos(b):.1f}%;font-size:11px;color:{ABU};transform:translateX(-50%)">'
                    f'{nama_bulan[b.month - 1]}{" " + str(b.year)[2:] if b.month == 1 else ""}</span>' for b in bulan if pos(b) < 97)
    latar_periode = ""
    if sorot_periode:
        p1, p2, teks = sorot_periode
        latar_periode = (f'<div style="position:absolute;top:0;bottom:0;left:{pos(p1):.1f}%;width:{pos(p2) - pos(p1):.1f}%;'
                         f'background:{GANDUM};border-radius:10px;animation:pudar .6s ease both"></div>'
                         f'<div style="position:absolute;top:-1px;left:{(pos(p1) + pos(p2)) / 2:.1f}%;transform:translateX(-50%);'
                         f'font-size:11px;color:{GANDUM_TUA};font-weight:600;white-space:nowrap">{teks}</div>')
    isi = ""
    for i, b in enumerate(baris):
        kiri, kanan = pos(b["mulai"]), pos(b["selesai"])
        isi += (f'<div style="display:grid;grid-template-columns:{lebar_label}px 1fr;gap:10px;align-items:center;height:24px">'
                f'<div style="font-size:12px;text-align:right;white-space:nowrap">{b["label"]}</div>'
                f'<div style="position:relative;height:14px"><div class="bisa-klik" data-tip="{atr(b["tip"])}" data-info="{atr(b["info"])}" '
                f'style="position:absolute;left:{kiri:.1f}%;width:{max(kanan - kiri, .8):.1f}%;top:0;bottom:0;background:{b["warna"]};'
                f'border-radius:999px;transform-origin:left;animation:tumbuhX .9s cubic-bezier(.2,.8,.2,1) {i * .05:.2f}s both"></div></div></div>')
    return (f'<div style="display:grid;grid-template-columns:{lebar_label}px 1fr;gap:10px"><div></div>'
            f'<div style="position:relative;height:18px">{sumbu}</div></div>'
            f'<div style="position:relative"><div style="position:absolute;top:0;bottom:0;left:{lebar_label + 10}px;right:0">'
            f'<div style="position:relative;width:100%;height:100%">{latar_periode}</div></div>'
            f'<div style="position:relative;padding-top:14px">{isi}</div></div>')


# =====================================================================
# 6. FORMAT ANGKA INDONESIA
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
# 7. MEMBACA DATA (cache supaya cepat)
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
# 8. MERAPIKAN DATA UNTUK TAMPILAN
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
# 9. NAVIGASI GAYA APLIKASI: app bar + baris alat (Saring, Kamus, Unduh) + dok menu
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
        <span class="pil" style="background:{EMBUN};color:{DAUN}">📍 {halaman.split(" · ")[0]}</span>
        <span class="pil" style="background:{GANDUM};color:{GANDUM_TUA}">👥 {KELOMPOK}</span>
        <span class="pil" style="background:{DAUN};color:#fff">🗓️ Jan–Jun 2017</span>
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
            st.markdown('<p class="judul-kartu">🧺 Saring belanjaan</p>', unsafe_allow_html=True)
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
# 10. MENERAPKAN FILTER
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
# 11. FUNGSI KECIL UNTUK HALAMAN UTAMA (kartu, judul, penjelasan, kupon)
# =====================================================================
_nomor_kartu = [0]


def kartu(nama=None):
    """Kartu putih lembut. Setiap kartu diberi key unik agar bisa diberi gaya CSS."""
    _nomor_kartu[0] += 1
    return st.container(key=f"kartu_{nama or _nomor_kartu[0]}")


def judul_kartu(teks, chip=None, sub=None):
    """Lapis 1: judul = kesimpulan. Chip krem opsional di atasnya, subjudul opsional di bawahnya."""
    label = f'<span class="chip">{chip}</span>' if chip else ""
    bawah = f'<p class="sub-kartu">{sub}</p>' if sub else ""
    st.markdown(f'{label}<p class="judul-kartu">{teks}</p>{bawah}', unsafe_allow_html=True)


def penjelasan(teks):
    """Lapis 2: penjelasan untuk orang awam."""
    st.markdown(f'<p class="sub-kartu">{teks}</p>', unsafe_allow_html=True)


def detail_statistik(teks_markdown):
    """Lapis 3: rincian untuk pembaca statistik (tertutup secara default)."""
    with st.expander("📐 Detail statistik"):
        st.markdown(teks_markdown)


def kupon_aksi(daftar_aksi):
    """Penutup setiap halaman: kupon berisi 1–2 aksi konkret."""
    isi = "".join(f"<li>{a}</li>" for a in daftar_aksi)
    st.markdown(
        f'<div class="kupon"><span class="kupon-gunting">✂</span>'
        f'<h4 class="pj">Jadi, apa yang harus dilakukan toko?</h4><ul>{isi}</ul></div>',
        unsafe_allow_html=True,
    )


def kartu_temuan(kolom, nomor, judul, angka_utama, isi, jeda=0.0):
    kolom.markdown(
        f'<div class="temuan" style="animation-delay:{jeda:.2f}s"><span class="chip">{nomor}</span>'
        f'<p class="judul-kartu">{judul}</p><div class="angka-besar">{angka_utama}</div>'
        f'<p class="sub-kartu">{isi}</p></div>',
        unsafe_allow_html=True,
    )


barang = "🥕 🍞 🥛 🧀 🍎 🥚 🧅 🥔 🍅 🥫 🍝 🥬 🍌 🥩 🧃 🍕"
barang_dua_kali = "".join(f"<span>{b}</span>" for b in (barang.split() * 2))


def etalase_sambutan():
    """Tenda bergaris + ban berjalan kasir. Hanya tampil di Pintu Masuk."""
    st.markdown(
        f"""
        <div class="etalase"><div class="tenda"></div>
          <div class="etalase-isi">
            <div class="nama-toko">Selamat datang di <span>Data Corridor</span> 👋</div>
            <div class="slogan">Laporan belanja 2.393 rumah tangga, Januari–Juni 2017. Pilih lorong lewat menu di bawah layar.</div>
            <div class="ban"><div class="ban-jalan">{barang_dua_kali}</div></div>
            <div class="ban-karet"></div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


if len(rt_f) == 0:
    st.warning("Tidak ada rumah tangga yang cocok dengan filter ini. Buka **Saring belanjaan** di atas, "
               "lalu tekan **Kosongkan keranjang filter**.")
    st.stop()


# =====================================================================
# 12. KARTU ANGKA (KPI) + KEPALA HALAMAN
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


def bagian_dolar(x):
    """Memecah dolar untuk angka berjalan: (depan, nilai, desimal, belakang)."""
    if abs(x) >= 1_000_000:
        return "$", x / 1_000_000, 2, " jt"
    if abs(x) >= 1_000:
        return "$", x / 1_000, 1, " rb"
    return "$", x, 2, ""


def label_rak():
    depan, nilai_dolar, des, belakang = bagian_dolar(total_penjualan)
    tampilkan(kartu_kpi([
        ("🛒", "Kunjungan", total_kunjungan, 0, "", "", catatan_kunjungan, "Jumlah kunjungan belanja"),
        ("💰", "Penjualan", nilai_dolar, des, depan, belakang, catatan_penjualan, "Total uang yang dibelanjakan"),
        ("🏠", "Rumah tangga", jumlah_rt, 0, "", "", f"dari {angka(len(rt))}", "Rumah tangga yang cocok dengan filter"),
        ("🎟️", "Tukar kupon", rt_tukar, 0, "", "", f"{angka(rt_tukar / jumlah_rt * 100, 1)}% rumah tangga",
         "Rumah tangga yang pernah menukar kupon"),
    ]), 160)


def kepala_halaman(nomor, nama_lorong, judul, subjudul):
    st.markdown(
        f'<div class="papan">{nomor} <span>· {nama_lorong}</span></div>'
        f'<div class="judul-halaman">{judul}</div><div class="subjudul">{subjudul}</div>',
        unsafe_allow_html=True,
    )
    label_rak()


CATATAN_UJI = "ℹ️ Hasil uji statistik di lorong ini dihitung dari **seluruh data** notebook, jadi tidak ikut berubah saat filter dipakai."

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



def grafik_porsi_segmen():
    """Dua batang per segmen: % rumah tangga (mint) vs % penjualan (hijau tua). Klik untuk profil dan strategi."""
    baris = []
    for nama, b in profil.iterrows():
        baris.append({
            "label": f"{IKON_SEGMEN[nama]} {nama}", "a": b.persen_rt, "b": b.persen_penjualan,
            "warna_a": MINT, "warna_b": DAUN, "teks_a": f"{angka(b.persen_rt)}%", "teks_b": f"{angka(b.persen_penjualan)}%",
            "tip_a": f"<b>{nama}</b><br>{angka(b.persen_rt, 1)}% rumah tangga ({angka(b.jumlah_rt)} RT)",
            "tip_b": f"<b>{nama}</b><br>{angka(b.persen_penjualan, 1)}% penjualan ({dolar(b.penjualan)})",
            "info": (f"<b>{IKON_SEGMEN[nama]} {nama}:</b> {STRATEGI[nama][0]} Median belanja {dolar(b.belanja)}, "
                     f"{angka(b.kunjungan)}× kunjungan. <b>Strategi:</b> {STRATEGI[nama][1]}"),
        })
    isi = bingkai(batang_pasangan(baris, lebar_label=140), "Klik batang segmen untuk melihat profil dan strateginya",
                  legenda=legenda([(MINT, "% rumah tangga"), (DAUN, "% penjualan")]))
    return isi, 82 + 52 * len(baris)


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
        ("🧹", "Lorong 1", "Masalah Data", "10 masalah data dan cara menyortirnya."),
        ("⏰", "Lorong 2", "Pola Belanja", "Kapan toko ramai dan apa yang dibeli."),
        ("👥", "Lorong 3", "Segmen Pelanggan", "Empat kelompok pelanggan dari RFM."),
        ("🎟️", "Lorong 4", "Kampanye & Kupon", "Apakah promosi benar-benar menambah belanja?"),
        ("👨‍👩‍👧", "Lorong 5", "Siapa Pelanggannya", "Peran umur, pendapatan, dan keluarga."),
        ("🧺", "Lorong 6", "Produk Dibeli Bersama", "Pasangan produk yang sering satu keranjang."),
        ("🧾", "Kasir", "Struk Rekomendasi", "Delapan langkah yang bisa langsung dijalankan."),
        ("🔄", "Alat", "Mulai dari Awal", "Hapus semua filter dan lihat seluruh pelanggan."),
    ]
    for awal in range(0, len(UBIN), 4):
        for urutan, (k, (emoji, nomor, judul, isi)) in enumerate(zip(st.columns(4, gap="medium"), UBIN[awal:awal + 4])):
            i = awal + urutan
            with k:
                with st.container(key=f"ubin_{i}"):
                    st.markdown(
                        f'<div class="ubin-atas"><div class="ubin-emoji"><span style="animation-delay:{i * 0.25:.2f}s">{emoji}</span></div>'
                        f'<span class="chip">{nomor}</span></div>'
                        f'<div class="ubin-judul">{judul}</div><div class="ubin-isi">{isi}</div>',
                        unsafe_allow_html=True,
                    )
                    if i + 1 < len(HALAMAN):
                        st.button("Masuk lorong", key=f"buka_{i}", icon=":material/arrow_forward:",
                                  on_click=pindah, args=(HALAMAN[i + 1],), use_container_width=True)
                    else:
                        st.button("Kosongkan filter", key=f"buka_{i}", icon=":material/restart_alt:",
                                  on_click=reset_filter, use_container_width=True)

    with kartu("tim"):
        judul_kartu(f"Disusun oleh {KELOMPOK}", chip="Tim penyusun")
        kartu_anggota = "".join(
            f'<div class="anggota" style="animation-delay:{i * 0.15:.2f}s"><div class="avatar">{nama[0]}</div>'
            f'<div><div class="anggota-nama">{nama}</div><div class="anggota-nrp">NRP {nrp}</div></div></div>'
            for i, (nama, nrp) in enumerate(ANGGOTA)
        )
        st.markdown(f'<div class="tim-grid">{kartu_anggota}</div>', unsafe_allow_html=True)

    st.write("")
    st.markdown(
        """
        <div class="pengumuman">
        <span class="kecil">📢 PENGUMUMAN UNTUK MANAJER TOKO</span>
        <p>1. Penjualan sangat bergantung pada <b>sekelompok kecil pelanggan setia</b>: 28% rumah tangga menyumbang 58% penjualan.</p>
        <p>2. Promosi terbesar periode ini <b>tidak terbukti menambah belanja</b>. Penerimanya memang sudah rajin belanja sebelum promosi.</p>
        <p>3. Pilih target promosi dari <b>cara orang berbelanja</b>, bukan umur atau pendapatan, dan uji setiap promosi dengan kelompok pembanding acak.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    k1, k2, k3 = st.columns(3)
    kartu_temuan(k1, "Temuan 1", "Pelanggan Juara", "28% → 58%",
                 "28 dari 100 rumah tangga menghasilkan 58 dari setiap 100 dolar penjualan.")
    kartu_temuan(k2, "Temuan 2", "Kampanye terbesar (no. 8)", "+2,9%",
                 "Tambahan belanja yang benar-benar karena promosi hanya ±3%, dan masih bisa kebetulan.", .08)
    kartu_temuan(k3, "Temuan 3", "Latar belakang keluarga", "6 dari 100",
                 "Umur, pendapatan, dan anak hanya menjelaskan 6% perbedaan belanja.", .16)
    st.write("")

    kiri, kanan = st.columns([3, 2], gap="medium")
    with kiri:
        with kartu("segmen"):
            if "Juara" in profil.index:
                j = profil.loc["Juara"]
                judul_kartu(f"Juara hanya {angka(j.persen_rt)}% rumah tangga, tapi menyumbang {angka(j.persen_penjualan)}% penjualan")
            else:
                judul_kartu("Porsi rumah tangga dan porsi penjualan tiap segmen")
            isi, tinggi = grafik_porsi_segmen()
            tampilkan(isi, tinggi)
    with kanan:
        with kartu("peta"):
            judul_kartu("Denah toko ini", chip="🗺️ Panduan")
            st.markdown(
                """
                Dashboard ini disusun seperti **berjalan di supermarket**. Pindah lorong lewat **menu di bawah layar**:

                - **Lorong 1–2**: kondisi data dan pola belanja
                - **Lorong 3–5**: siapa pelanggannya dan apakah promosi berhasil
                - **Lorong 6**: produk yang sering dibeli bersama
                - **Kasir**: struk rekomendasi

                Setiap kartu berisi **judul = kesimpulan**, penjelasan singkat, dan kotak **📐 Detail statistik**.
                Warna **hijau tua** menandai hal terpenting di tiap grafik. Arahkan kursor atau klik grafik untuk keterangan.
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

    with kartu("tabel"):
        judul_kartu("Ada 10 masalah data, dan semuanya ditangani sebelum analisis", chip="🧹 Sortir data")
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

    kiri, kanan = st.columns(2, gap="medium")
    with kiri:
        with kartu("demo"):
            ada = int((rt_f["punya_demografi"] == "Ya").sum())
            tidak = len(rt_f) - ada
            judul_kartu(f"Hanya {angka(ada / len(rt_f) * 100)}% rumah tangga punya data latar belakang keluarga",
                        sub="Arahkan kursor ke donat untuk melihat angkanya.")
            tampilkan(donat([("Ada data keluarga", ada, DAUN, "RT"), ("Tidak ada data", tidak, MINT, "RT")],
                            f"{angka(ada / len(rt_f) * 100, 1)}%", "punya data keluarga") + f"""
                <div class="legenda" style="justify-content:center;margin-top:14px">
                  {legenda([(DAUN, f"Ada ({angka(ada)})"), (MINT, f"Tidak ada ({angka(tidak)})")])}</div>""", 238)
            penjelasan("Kesimpulan tentang umur, pendapatan, dan anak hanya berlaku untuk rumah tangga yang datanya ada.")
    with kanan:
        with kartu("langkah"):
            judul_kartu("Langkah menyortir data", chip="🧺 5 langkah")
            st.markdown(
                """
                1. **Batasi periode** ke Januari–Juni 2017 (transaksi, kampanye, kupon).
                2. **Buang 5.247 baris** bernilai belanja 0 (kurang dari 1% data).
                3. **Gabungkan** transaksi dengan info produk; yang tak dikenal diberi label *TIDAK DIKETAHUI*.
                4. **Ubah teks jadi angka** ("5+" → 5) dan ringkas 12 kelompok pendapatan menjadi 4.
                5. **Ringkas** 723.724 baris transaksi jadi **1 baris per rumah tangga** (kapan terakhir, berapa kali, berapa banyak).
                """
            )

    with kartu("hist"):
        judul_kartu("Kebanyakan rumah tangga belanja sedikit, hanya segelintir yang belanja sangat banyak",
                    sub="Jumlah rumah tangga di setiap rentang total belanja Jan–Jun. Arahkan kursor atau klik batang.")
        lebar_bin, jumlah_bin = 250, 20
        median_belanja = rt_f["monetary"].median()
        potong = np.minimum((rt_f["monetary"] // lebar_bin).astype(int), jumlah_bin)
        hitung_bin = potong.value_counts().reindex(range(jumlah_bin + 1), fill_value=0)
        label_bin = [("$0" if i == 0 else f"${angka(i * lebar_bin / 1000, 0 if i % 4 == 0 else 2)}rb") for i in range(jumlah_bin)] + ["> $5rb"]
        rentang_bin = [f"${angka(i * lebar_bin)}–${angka((i + 1) * lebar_bin)}" for i in range(jumlah_bin)] + [f"lebih dari ${angka(jumlah_bin * lebar_bin)}"]
        warna_bin = [DAUN if (i + 1) * lebar_bin <= median_belanja else (LUMUT if i * lebar_bin <= median_belanja else MINT)
                     for i in range(jumlah_bin + 1)]
        tip_bin = [f"<b>{r}</b><br>{angka(v)} rumah tangga" for r, v in zip(rentang_bin, hitung_bin.values)]
        info_bin = [f"<b>Belanja {r}:</b> {angka(v)} rumah tangga ({angka(v / len(rt_f) * 100, 1)}% dari yang ditampilkan)."
                    for r, v in zip(rentang_bin, hitung_bin.values)]
        posisi_median = min(median_belanja / lebar_bin, jumlah_bin + 1) / (jumlah_bin + 1)
        grafik, _ = grafik_kolom(label_bin, list(hitung_bin.values), warna_bin, lambda v: angka(v), 210,
                                 tip=tip_bin, info=info_bin, tampil_angka=False, langkah_label=4,
                                 penanda=(posisi_median, f"median {dolar(median_belanja)}"), lebar_batang="78%")
        tampilkan(bingkai(grafik, "Klik batang untuk melihat jumlah rumah tangganya",
                          legenda=legenda([(DAUN, "di bawah median"), (MINT, "di atas median")])), 332)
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

    with kartu("tren"):
        per_minggu = mingguan_f.groupby("week")["penjualan"].sum().reset_index()
        judul_kartu("Penjualan mingguan stabil, dan tidak melonjak saat kampanye terbesar berjalan",
                    sub="Arahkan kursor ke titik untuk melihat penjualan tiap minggu.")
        if len(per_minggu) > 1:
            minggu = [int(w) for w in per_minggu["week"]]
            pita = None
            if minggu[-1] >= 19:
                pita = [max(18.5, minggu[0] - .3), min(26.5, minggu[-1] + .3), "masa kampanye 8"]
            tampilkan(bingkai(grafik_garis(
                minggu, [{"y": list(per_minggu["penjualan"]), "warna": DAUN, "area": True,
                          "tip": [f"<b>Minggu {w}</b><br>{dolar(v)}" for w, v in zip(minggu, per_minggu["penjualan"])]}],
                tinggi=270, ydepan="$", ybagi=1000, ybelakang=" rb", xticks=[w for w in minggu if w % 2 == 0],
                xjudul="minggu ke-", pita=pita), None), 312)
            penjelasan(f"Rata-rata sekitar {dolar(per_minggu['penjualan'].mean())} per minggu. "
                       f"Di area krem (kampanye 8), garisnya tidak naik tajam.")
        else:
            st.info("Pilih rentang minggu yang lebih panjang untuk melihat tren.")

    kiri, kanan = st.columns(2, gap="medium")
    with kiri:
        with kartu("hari"):
            per_hari = hari_jam_f.groupby("hari")["kunjungan"].sum().reindex(URUTAN_HARI).fillna(0)
            dua = per_hari.sort_values(ascending=False).index[:2].tolist()
            judul_kartu(f"Paling ramai hari {dua[0]} dan {dua[1]}",
                        sub="Ganti tampilan, arahkan kursor, atau klik batang hari.")
            total_hari = per_hari.sum() or 1
            persen_hari = per_hari / total_hari * 100
            rata_hari = per_hari.mean()
            warna = [DAUN if h in dua else MINT for h in per_hari.index]
            tip = [f"<b>{h}</b><br>{angka(v)} kunjungan" for h, v in per_hari.items()]
            tip2 = [f"<b>{h}</b><br>{angka(p, 1)}% dari semua kunjungan" for h, p in persen_hari.items()]
            info = [f"<b>{h}:</b> {angka(v)} kunjungan, {'di atas' if v > rata_hari else 'di bawah'} rata-rata harian "
                    f"({angka(rata_hari)}). " + ("Siapkan kasir dan stok tambahan." if h in dua else "Cocok untuk promo jam sepi.")
                    for h, v in per_hari.items()]
            grafik, tombol = grafik_kolom(
                [h[:3] for h in per_hari.index], list(per_hari.values), warna, lambda v: angka(v / 1000, 1) + " rb", 200,
                garis=rata_hari, keterangan_garis="rata-rata", tip=tip, info=info,
                nilai2=list(persen_hari.values), format2=lambda v: angka(v, 1) + "%", tip2=tip2, info2=info,
                garis2=100 / 7, nama_mode=("Kunjungan", "Persentase"))
            tampilkan(bingkai(grafik, "Klik batang hari untuk melihat ceritanya", tombol), 322)
    with kanan:
        with kartu("jam"):
            pilihan_hari = st.pills("Lihat jam ramai untuk", ["Semua hari"] + URUTAN_HARI, default="Semua hari",
                                    key="pil_hari") or "Semua hari"
            if pilihan_hari == "Semua hari":
                peta = (hari_jam_f.groupby(["hari", "jam"])["kunjungan"].sum().unstack(fill_value=0)
                        .reindex(index=URUTAN_HARI, columns=range(24)).fillna(0))
                judul_kartu("Jam tersibuk: sore hari, sekitar 15.00–19.00",
                            sub="Makin hijau tua, makin ramai. Arahkan kursor ke kotak.")
                tip = [[f"<b>{h} pukul {j:02d}.00</b><br>{angka(peta.loc[h, j])} kunjungan" for j in range(24)] for h in URUTAN_HARI]
                tampilkan(peta_panas([h[:3] for h in URUTAN_HARI], [f"{j:02d}" for j in range(24)], peta.values, tip,
                                     langkah_kolom=3, lebar_label=40, tinggi_sel=24) +
                          f'<div class="legenda" style="margin-top:12px">{legenda([(EMBUN, "sepi"), (LUMUT, "sedang"), (DAUN, "ramai")])}</div>', 246)
                penjelasan("Pagi hari kerja paling sepi, cocok untuk promo jam sepi.")
            else:
                per_jam = (hari_jam_f[hari_jam_f["hari"] == pilihan_hari].groupby("jam")["kunjungan"].sum()
                           .reindex(range(24), fill_value=0))
                tiga = per_jam.sort_values(ascending=False).index[:3].tolist()
                judul_kartu(f"Hari {pilihan_hari}: paling ramai pukul {tiga[0]:02d}.00",
                            sub="Arahkan kursor atau klik batang jam.")
                grafik, _ = grafik_kolom(
                    [f"{j:02d}" for j in per_jam.index], list(per_jam.values),
                    [DAUN if j in tiga else MINT for j in per_jam.index], lambda v: angka(v), 190,
                    tip=[f"<b>Pukul {j:02d}.00</b><br>{angka(v)} kunjungan" for j, v in per_jam.items()],
                    info=[f"<b>{pilihan_hari}, pukul {j:02d}.00:</b> {angka(v)} kunjungan." for j, v in per_jam.items()],
                    tampil_angka=False, langkah_label=3, lebar_batang="80%")
                tampilkan(bingkai(grafik, "Klik batang jam"), 312)
                penjelasan(f"Tiga jam tersibuk: pukul {', '.join(f'{j:02d}.00' for j in sorted(tiga))}. Siapkan kasir tambahan di jam-jam ini.")

    kiri, kanan = st.columns(2, gap="medium")
    with kiri:
        with kartu("dept"):
            per_dept = dept_f.groupby("department")["penjualan"].sum().sort_values(ascending=False).head(10)
            if len(per_dept) > 0:
                total_dept = dept_f["penjualan"].sum() or 1
                judul_kartu(f"{nama_dept(per_dept.index[0])} adalah tulang punggung toko",
                            sub="Penjualan per departemen (10 teratas). Klik batang.")
                baris = [{"label": nama_dept(d), "nilai": v, "warna": DAUN if i == 0 else MINT, "teks": dolar(v),
                          "tip": f"<b>{nama_dept(d)}</b><br>{dolar(v)}",
                          "info": f"<b>{nama_dept(d)}:</b> {dolar(v)}, atau {angka(v / total_dept * 100, 1)}% penjualan yang ditampilkan."}
                         for i, (d, v) in enumerate(per_dept.items())]
                tampilkan(bingkai(grafik_batang(baris, lebar_label=160, lebar_nilai=74)), tinggi_batang(len(baris)))
    with kanan:
        with kartu("kategori"):
            judul_kartu("Minuman ringan, susu, dan roti paling sering masuk keranjang",
                        sub="Jumlah kunjungan yang membeli kategori ini (seluruh data, tidak ikut filter).")
            data = kategori_populer.head(10).copy()
            baris = [{"label": nama_kategori(k), "nilai": v, "warna": DAUN if i < 3 else MINT, "teks": angka(v),
                      "tip": f"<b>{nama_kategori(k)}</b><br>{angka(v)} kunjungan",
                      "info": f"<b>{nama_kategori(k)}:</b> dibeli di {angka(v)} kunjungan. Barang harian seperti ini cocok jadi \"magnet\" promosi."}
                     for i, (k, v) in enumerate(zip(data["product_category"], data["keranjang"]))]
            tampilkan(bingkai(grafik_batang(baris, lebar_label=160, lebar_nilai=64)), tinggi_batang(len(baris)))

    with kartu("pareto"):
        judul_kartu(f"20% pelanggan teratas menyumbang {angka(porsi_20)}% penjualan",
                    sub="Kurva Pareto: pelanggan diurutkan dari belanja terbesar. Arahkan kursor ke titik.")
        titik_x = list(range(0, 101, 2))
        titik_y = [0.0] + [float(np.interp(x, pareto["persen_rt"], pareto["persen_penjualan"])) for x in titik_x[1:]]
        tampilkan(bingkai(grafik_garis(
            titik_x, [{"y": titik_y, "warna": DAUN, "area": True, "titik": False, "sorot": [10],
                       "tip": [f"{x}% pelanggan teratas = {angka(y)}% penjualan" for x, y in zip(titik_x, titik_y)]}],
            tinggi=280, ymin=0, ymax=100, ybelakang="%", xticks=[0, 20, 40, 60, 80, 100], xbelakang="%",
            xjudul="% pelanggan (urut dari belanja terbesar)", diagonal=True,
            catatan=[[20, porsi_20, f"20% → {angka(porsi_20)}%", 14, 18]]), None,
            legenda=legenda([(DAUN, "kurva penjualan"), (MINT, "kalau semua belanja sama besar")])), 330)
        penjelasan("Garis putus-putus = kalau semua pelanggan belanja sama besar. Kehilangan satu pelanggan besar jauh lebih merugikan.")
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

    r1, r2, r3 = st.columns(3, gap="medium")
    for kol, kode, emoji, judul, isi in [
        (r1, "R", "📅", "Kapan terakhir belanja?", "Jumlah hari sejak kunjungan terakhir. Makin kecil, makin baru."),
        (r2, "F", "🔁", "Seberapa sering?", "Jumlah kunjungan selama Januari–Juni 2017."),
        (r3, "M", "💵", "Berapa banyak uangnya?", "Total uang yang dibelanjakan selama Januari–Juni 2017."),
    ]:
        kol.markdown(
            f'<div class="temuan"><div style="display:flex;justify-content:space-between;align-items:center">'
            f'<div class="angka-besar" style="font-size:40px">{kode}</div><div class="ubin-emoji"><span>{emoji}</span></div></div>'
            f'<p class="judul-kartu">{judul}</p><p class="sub-kartu">{isi}</p></div>', unsafe_allow_html=True)
    st.write("")

    with kartu("porsi"):
        if "Juara" in profil.index:
            j = profil.loc["Juara"]
            judul_kartu(f"Juara: {angka(j.persen_rt)}% pelanggan, {angka(j.persen_penjualan)}% penjualan",
                        sub="Juara dan Setia bersama-sama menghasilkan hampir seluruh penjualan. Klik batang segmen untuk strateginya.")
        else:
            judul_kartu("Porsi pelanggan dan porsi penjualan tiap segmen")
        isi, tinggi = grafik_porsi_segmen()
        tampilkan(isi, tinggi)

    kolom = st.columns(len(profil), gap="medium")
    for k, (nama, b) in zip(kolom, profil.iterrows()):
        with k:
            with kartu("seg_" + str(URUTAN_SEGMEN.index(nama))):
                judul_kartu(f"{IKON_SEGMEN[nama]} {nama}")
                st.markdown(
                    f'<div class="profil">'
                    f'<div><span>Rumah tangga</span><b>{angka(b.jumlah_rt)}</b></div>'
                    f'<div><span>Terakhir belanja</span><b>{angka(b.hari_sejak)} hari</b></div>'
                    f'<div><span>Kunjungan</span><b>{angka(b.kunjungan)}×</b></div>'
                    f'<div><span>Belanja</span><b>{dolar(b.belanja)}</b></div>'
                    f'<div><span>Tukar kupon</span><b>{angka(b.tukar_kupon, 1)}%</b></div></div>',
                    unsafe_allow_html=True,
                )
                penjelasan(f"<i>{STRATEGI[nama][0]}</i><br><b>Strategi:</b> {STRATEGI[nama][1]}")
    st.caption("Angka hari, kunjungan, dan belanja adalah median (nilai tengah) tiap segmen, ikut filter.")

    with kartu("pilih_k"):
        judul_kartu("Empat kelompok paling seimbang: cukup rinci, tetap jelas terpisah", chip="🔍 Memilih jumlah kelompok")
        kiri, kanan = st.columns(2, gap="medium")
        k_list = [int(k) for k in pemilihan_k["k"]]
        with kiri:
            tampilkan(bingkai(grafik_garis(
                k_list, [{"y": list(pemilihan_k["inertia"]), "warna": LUMUT, "sorot": [k_list.index(4)] if 4 in k_list else [],
                          "tip": [f"<b>k = {k}</b><br>inersia {angka(v)}" for k, v in zip(k_list, pemilihan_k["inertia"])]}],
                tinggi=240, xticks=k_list, xjudul="jumlah kelompok (k) · inersia (elbow)", ymin=0,
                catatan=[[4, float(pemilihan_k.loc[pemilihan_k["k"] == 4, "inertia"].iloc[0]), "k = 4", 12, -12]] if 4 in k_list else None),
                None), 285)
        with kanan:
            grafik, _ = grafik_kolom(
                [f"k={k}" for k in k_list], list(pemilihan_k["silhouette"]), [DAUN if k == 4 else MINT for k in k_list],
                lambda v: angka(v, 2), 180,
                tip=[f"<b>k = {k}</b><br>silhouette {angka(v, 2)}" for k, v in zip(k_list, pemilihan_k["silhouette"])],
                info=[f"<b>k = {k}:</b> silhouette {angka(v, 2)}. " + ("Dipilih: cukup rinci untuk strategi dan masih terpisah wajar."
                      if k == 4 else ("Paling rapi, tapi hanya membagi pelanggan jadi \"rajin\" vs \"jarang\"." if k == 2 else ""))
                      for k, v in zip(k_list, pemilihan_k["silhouette"])])
            tampilkan(bingkai(grafik, "Klik batang"), 300)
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

    with kartu("jadwal"):
        judul_kartu("Kampanye 8 adalah promosi terbesar di periode ini",
                    sub="Jadwal semua kampanye yang aktif. Area krem = periode data transaksi (Jan–Jun). Klik batang.")
        data = kampanye_aktif.sort_values("start_date").reset_index(drop=True)
        fmt_tgl = lambda t: f"{t.day} {['Jan', 'Feb', 'Mar', 'Apr', 'Mei', 'Jun', 'Jul', 'Agu', 'Sep', 'Okt', 'Nov', 'Des'][t.month - 1]} {t.year}"
        baris = [{"label": f"{'⭐ ' if r.campaign_id == 8 else ''}Kampanye {r.campaign_id} · {r.campaign_type.replace('Type ', '')}",
                  "mulai": r.start_date, "selesai": r.end_date, "warna": DAUN if r.campaign_id == 8 else MINT,
                  "tip": f"<b>Kampanye {r.campaign_id} ({r.campaign_type})</b><br>{angka(r.jml_penerima)} penerima",
                  "info": f"<b>Kampanye {r.campaign_id} ({r.campaign_type}):</b> {fmt_tgl(r.start_date)} – {fmt_tgl(r.end_date)}, "
                          f"dikirim ke {angka(r.jml_penerima)} rumah tangga."}
                 for r in data.itertuples()]
        tampilkan(bingkai(jadwal(baris, pd.Timestamp("2016-11-01"), pd.Timestamp("2017-08-01"),
                                 (pd.Timestamp("2017-01-01"), pd.Timestamp("2017-06-30"), "periode data transaksi"), lebar_label=140),
                          "Klik batang kampanye untuk melihat tanggal dan jumlah penerimanya",
                          legenda=legenda([(DAUN, "kampanye 8"), (MINT, "kampanye lain")])), 128 + 24 * len(baris))
        n8 = int(data.loc[data.campaign_id == 8, "jml_penerima"].iloc[0])
        penjelasan(f"Kampanye 8 dikirim ke {angka(n8)} rumah tangga, jauh lebih banyak dari kampanye lain.")

    kiri, kanan = st.columns(2, gap="medium")
    with kiri:
        with kartu("slope"):
            judul_kartu("Penerima promosi tidak belanja lebih banyak saat promosi berjalan",
                        sub="Median belanja per minggu, sebelum dan selama kampanye 8.")
            med = kampanye8_f.groupby("kelompok")[["per_minggu_sebelum", "per_minggu_selama"]].median()
            seri = []
            for nama_kel, warna in [("Bukan penerima", LUMUT), ("Penerima kampanye 8", DAUN)]:
                if nama_kel in med.index:
                    y = [float(v) for v in med.loc[nama_kel].values]
                    seri.append({"y": y, "warna": warna, "tebal": 4, "r": 6, "label_akhir": f"${angka(y[1])}  {nama_kel}",
                                 "label_awal": f"${angka(y[0])}",
                                 "tip": [f"<b>{nama_kel}</b><br>{p}: ${angka(v, 2)}/minggu" for p, v in zip(["Sebelum", "Selama"], y)]})
            if seri:
                tampilkan(bingkai(grafik_garis(["Sebelum", "Selama"], seri, tinggi=260, ydepan="$", ymin=0, tepi=.3,
                                               pl=46, pr=150), None), 300)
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
        with kartu("plasebo"):
            judul_kartu("Kampanye terbesar tidak membuat pelanggan belanja lebih banyak", chip="⭐ Temuan kunci",
                        sub="Selisih belanja penerima vs bukan penerima. Garis hitam = interval kepercayaan 95%.")
            if ketahanan is not None:
                pilih = ketahanan.iloc[[3, 1, 4]]
                label = ["Selisih SEBELUM promosi (plasebo)", "Selisih SELAMA promosi", "Efek bersih promosi"]
                arti = ["Penerima sudah belanja lebih banyak <b>sebelum</b> promosi dikirim, jadi selisih ini bukan karena promosi.",
                        "Selama promosi, penerima memang belanja lebih banyak, tapi sebagian besar selisihnya sudah ada sebelumnya.",
                        "Setelah dikurangi selisih yang sudah ada, tambahan karena promosi hanya ±3% dan intervalnya melewati nol: <b>tidak terbukti</b>."]
                baris = [{"label": l, "nilai": float(b["Estimasi selisih (%)"]), "bawah": b["Batas bawah 95% (%)"],
                          "atas": b["Batas atas 95% (%)"], "warna": DAUN if i == 2 else MINT,
                          "teks": f"+{angka(b['Estimasi selisih (%)'], 1)}%",
                          "tip": f"<b>{l}</b><br>{angka(b['Estimasi selisih (%)'], 1)}% (IK {angka(b['Batas bawah 95% (%)'], 1)}% s.d. {angka(b['Batas atas 95% (%)'], 1)}%)",
                          "info": f"<b>{l}:</b> {arti[i]}"}
                         for i, (l, (_, b)) in enumerate(zip(label, pilih.iterrows()))]
                tampilkan(bingkai(grafik_batang(baris, lebar_label=150, lebar_nilai=60)), tinggi_batang(len(baris)) + 10)
                penjelasan("Pelanggan yang dapat promosi memang belanja lebih banyak, tapi ternyata sudah begitu sejak sebelum promosi dikirim. Promosinya sendiri hampir tidak menambah apa-apa.")
                teks = "**Uji ketahanan kampanye 8** (IK = interval kepercayaan 95%)\n\n| Skenario | Metode | Selisih | p-value | Kesimpulan |\n|---|---|---|---|---|\n"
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

    kiri, kanan = st.columns([3, 2], gap="medium")
    with kiri:
        with kartu("tukar"):
            terbaik = tukar_tipe.loc[tukar_tipe["% tukar"].idxmax()]
            judul_kartu(f"Kupon dari kampanye {terbaik['campaign_type']} paling sering ditukar",
                        sub="Persentase penerima yang menukar kupon, per tipe kampanye.")
            baris = [{"label": r["campaign_type"], "nilai": r["% tukar"], "warna": DAUN if r["campaign_type"] == terbaik["campaign_type"] else MINT,
                      "teks": f"{angka(r['% tukar'], 1)}%",
                      "tip": f"<b>{r['campaign_type']}</b><br>{angka(r['Tukar'])} tukar, {angka(r['Tidak tukar'])} tidak",
                      "info": f"<b>{r['campaign_type']}:</b> sekitar {angka(r['% tukar'])} dari 100 penerima menukar kupon "
                              f"({angka(r['Tukar'])} dari {angka(r['Tukar'] + r['Tidak tukar'])})."}
                     for _, r in tukar_tipe.iterrows()]
            tampilkan(bingkai(grafik_batang(baris, lebar_label=80, lebar_nilai=60)), tinggi_batang(len(baris)))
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
        with kartu("korelasi"):
            judul_kartu("Hati-hati: \"sering dapat promosi\" ≠ \"promosi bikin belanja naik\"", chip="⚠️ Korelasi")
            r = korelasi.loc["jml_kampanye", "monetary"]
            st.markdown(f'<div class="angka-besar">r = {angka(r, 2)}</div>', unsafe_allow_html=True)
            penjelasan("Yang banyak dapat kampanye memang belanja lebih banyak. Tapi itu karena toko <b>memilih pelanggan besar</b> sebagai penerima.")
            label = {"recency": "Hari sejak belanja", "frequency": "Kunjungan", "monetary": "Total belanja",
                     "rata_keranjang": "Belanja/kunjungan", "porsi_diskon": "Porsi diskon",
                     "porsi_merek_toko": "Porsi merek toko", "jml_kampanye": "Jumlah kampanye"}
            kor = korelasi.rename(index=label, columns=label)
            nama_k = list(kor.index)
            segitiga = kor.where(np.tril(np.ones(kor.shape), k=-1).astype(bool)).values
            with st.expander("📐 Detail statistik"):
                st.markdown("**Korelasi Spearman** (data tidak normal; −1 s.d. +1). Hijau = searah, karamel = berlawanan. "
                            "Kampanye vs total belanja r = 0,66; porsi diskon vs kunjungan r = 0,03.")
                tip = [[f"<b>{a}</b> vs <b>{b}</b><br>r = {angka(segitiga[i, j], 2)}" if not np.isnan(segitiga[i, j]) else ""
                        for j, b in enumerate(nama_k)] for i, a in enumerate(nama_k)]
                pendek = ["Hari", "Kunjungan", "Total", "Blj/kunj", "Diskon", "Merek"]
                tampilkan(peta_panas(nama_k[1:], pendek[:len(nama_k) - 1], segitiga[1:, :-1], [t[:-1] for t in tip[1:]],
                                     divergen=True, lebar_label=120, tampil_angka=True, format_sel=lambda v: angka(v, 2),
                                     tinggi_sel=30), 230)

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

    kiri, kanan = st.columns(2, gap="medium")
    with kiri:
        with kartu("pendapatan"):
            judul_kartu("Keluarga berpendapatan tinggi belanja paling banyak, sisanya mirip",
                        sub="Median total belanja Jan–Jun per kelompok pendapatan. Klik batang.")
            med = rt_demo.groupby("pendapatan_grup")["monetary"].median().sort_index()
            jml = rt_demo.groupby("pendapatan_grup").size().reindex(med.index)
            grafik, _ = grafik_kolom(
                [g[2:].split(" (")[0] for g in med.index], list(med.values),
                [DAUN if "Tinggi" in g else MINT for g in med.index], dolar, 200,
                tip=[f"<b>{g[2:]}</b><br>median {dolar(v)}" for g, v in med.items()],
                info=[f"<b>{g[2:]}:</b> median belanja {dolar(v)} dari {angka(n)} rumah tangga." for (g, v), n in zip(med.items(), jml)])
            tampilkan(bingkai(grafik), 322)
            penjelasan("Bedanya nyata secara statistik, tapi kecil secara praktis.")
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
        with kartu("juara_pend"):
            judul_kartu("Pelanggan Juara ada di semua kelompok pendapatan",
                        sub="Persentase pelanggan Juara di tiap kelompok pendapatan. Klik batang.")
            porsi = (rt_demo.assign(juara=rt_demo["segmen"] == "Juara")
                     .groupby("pendapatan_grup")["juara"].mean().sort_index() * 100)
            grafik, _ = grafik_kolom(
                [g[2:].split(" (")[0] for g in porsi.index], list(porsi.values), [LUMUT] * len(porsi),
                lambda v: angka(v) + "%", 200, garis=float(porsi.mean()), keterangan_garis="rata-rata",
                tip=[f"<b>{g[2:]}</b><br>{angka(v, 1)}% pelanggan Juara" for g, v in porsi.items()],
                info=[f"<b>{g[2:]}:</b> {angka(v, 1)}% rumah tangganya termasuk Juara." for g, v in porsi.items()])
            tampilkan(bingkai(grafik), 322)
            penjelasan("Porsi Juara mirip di semua kelompok pendapatan. Kalau promosi hanya menyasar \"keluarga kaya\", banyak pelanggan terbaik terlewat.")
            teks = "**Chi-square independensi** (segmen × demografi). H₀: tidak berhubungan.\n\n| Faktor | χ² | df | p-value | Cramér's V | Kesimpulan |\n|---|---|---|---|---|---|\n"
            for _, b in chi_segmen.iterrows():
                teks += f"| {b['Faktor']} | {angka(b['Chi-square'], 2)} | {int(b['df'])} | {teks_p(b['p-value'])} | {angka(b['Cramér' + chr(39) + 's V'], 3)} | {b['Kesimpulan']} |\n"
            teks += "\nSemua p > 0,05 dan Cramér's V ≤ 0,09 → segmen **tidak berhubungan** dengan demografi."
            detail_statistik(teks)

    kiri, kanan = st.columns(2, gap="medium")
    with kiri:
        with kartu("regresi"):
            judul_kartu("Latar belakang keluarga hanya menjelaskan 6 dari 100 bagian perbedaan belanja",
                        sub="Perubahan belanja dibanding kelompok pembanding. Hijau tua = berpengaruh nyata.")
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
            data = data.sort_values("% perubahan belanja", ascending=False)
            baris = [{"label": r["nama"], "nilai": r["% perubahan belanja"],
                      "warna": DAUN if str(r["Signifikan?"]).startswith("Ya") else MINT,
                      "teks": ("+" if r["% perubahan belanja"] > 0 else "") + angka(r["% perubahan belanja"]) + "%",
                      "tip": f"<b>{r['nama']}</b><br>{angka(r['% perubahan belanja'], 1)}% belanja, p = {teks_p(r['p-value'])}",
                      "info": f"<b>{r['nama']}:</b> belanja {'lebih tinggi' if r['% perubahan belanja'] > 0 else 'lebih rendah'} "
                              f"{angka(abs(r['% perubahan belanja']), 1)}% dibanding pembanding, "
                              + ("<b>berpengaruh nyata</b>." if str(r["Signifikan?"]).startswith("Ya") else "tapi tidak nyata secara statistik.")}
                     for _, r in data.iterrows()]
            tampilkan(bingkai(grafik_batang(baris, lebar_label=170, lebar_nilai=56)), tinggi_batang(len(baris)) + 12)
            penjelasan("Hanya keluarga berpendapatan tinggi yang jelas belanja lebih banyak: ±63% di atas keluarga berpendapatan rendah.")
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
        with kartu("logit"):
            judul_kartu("Yang rajin menukar kupon: pelanggan yang sering dan banyak belanja",
                        sub="Berapa kali lebih mungkin menukar kupon. Titik hijau tua = berpengaruh nyata.")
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
            data = data.sort_values("Odds Ratio", ascending=False)
            baris = [{"label": r["nama"], "nilai": r["Odds Ratio"], "bawah": r["Batas bawah 95%"], "atas": r["Batas atas 95%"],
                      "warna": DAUN if str(r["Signifikan?"]).startswith("Ya") else LUMUT, "teks": angka(r["Odds Ratio"], 1) + "×",
                      "tip": f"<b>{r['nama']}</b><br>{angka(r['Odds Ratio'], 2)}× (IK {angka(r['Batas bawah 95%'], 2)}–{angka(r['Batas atas 95%'], 2)})",
                      "info": f"<b>{r['nama']}:</b> {angka(r['Odds Ratio'], 2)} kali "
                              f"{'lebih' if r['Odds Ratio'] >= 1 else 'kurang'} mungkin menukar kupon, "
                              + ("<b>berpengaruh nyata</b>." if str(r["Signifikan?"]).startswith("Ya") else "tapi tidak nyata secara statistik.")}
                     for _, r in data.iterrows()]
            lo = min(data["Batas bawah 95%"].min() * .85, .5)
            hi = max(data["Batas atas 95%"].max() * 1.15, 2)
            tampilkan(bingkai(grafik_titik(baris, lo, hi, lebar_label=180)), 125 + 30 * len(baris))
            penjelasan("Contoh: keluarga berpendapatan menengah bawah 2,5 kali lebih mungkin menukar kupon dibanding berpendapatan rendah.")
            teks = (
                "**Regresi logistik.** Y = pernah menukar kupon (1/0); n = 643 penerima kampanye dengan data demografi; 150 (23%) menukar.\n\n"
                "| Faktor | Odds ratio | IK 95% | p-value |\n|---|---|---|---|\n"
            )
            for _, b in odds_ratio.iterrows():
                teks += f"| {nama_or.get(b['Faktor'], b['Faktor'])} | {angka(b['Odds Ratio'], 2)} | {angka(b['Batas bawah 95%'], 2)}–{angka(b['Batas atas 95%'], 2)} | {teks_p(b['p-value'])} |\n"
            teks += "\nAUC data latih 0,739; pseudo R² 0,123. Jumlah kampanye dan frekuensi sebagian berhubungan \"otomatis\" dengan tukar kupon (lebih banyak kesempatan): asosiasi, bukan sebab-akibat."
            detail_statistik(teks)

    if auc_cv is not None:
        with kartu("auc"):
            judul_kartu("Kebiasaan belanja menebak penukar kupon jauh lebih baik daripada data keluarga",
                        sub="AUC validasi silang 5-fold. Garis hitam = ± simpangan baku antar-fold.")
            data = auc_cv.sort_values("AUC validasi silang", ascending=False)
            baris = [{"label": r["Model"], "nilai": r["AUC validasi silang"],
                      "bawah": r["AUC validasi silang"] - r["Simpangan baku"], "atas": r["AUC validasi silang"] + r["Simpangan baku"],
                      "warna": MINT if "Demografi" in r["Model"] else DAUN, "teks": angka(r["AUC validasi silang"], 2),
                      "tip": f"<b>{r['Model']}</b><br>AUC {angka(r['AUC validasi silang'], 3)} ± {angka(r['Simpangan baku'], 3)}",
                      "info": f"<b>{r['Model']}:</b> AUC {angka(r['AUC validasi silang'], 2)}. "
                              + ("Tidak jauh dari menebak asal (0,5)." if "Demografi" in r["Model"] else "Tergolong cukup baik (≥ 0,7).")}
                     for _, r in data.iterrows()]
            tampilkan(bingkai(grafik_batang(baris, lebar_label=210, lebar_nilai=50, rujukan=.5, ket_rujukan="0,5 = menebak asal",
                                            minimum=0, maksimum=.85)), tinggi_batang(len(baris), True))
            penjelasan("Model kebiasaan belanja saja sama baiknya dengan model lengkap (0,71). Data keluarga saja hanya 0,60, tidak jauh dari menebak asal.")
            detail_statistik(
                "**AUC validasi silang 5-fold** (stratified) untuk 3 model regresi logistik. "
                "Dipakai karena AUC data latih (0,74) terlalu optimistis. Garis galat = simpangan baku antar-fold. "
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

    data = aturan.copy().sort_values("lift", ascending=False).reset_index(drop=True)
    teratas = data.iloc[0]

    with kartu("lift"):
        judul_kartu(f"Pembeli {nama_kategori(teratas['Jika membeli']).lower()} {angka(teratas['lift'], 1)} kali lebih mungkin "
                    f"juga membeli {nama_kategori(teratas['Juga membeli']).lower()}",
                    sub="Lift = berapa kali lebih sering dibeli bersama daripada kebetulan. Klik pasangan untuk artinya.")
        baris = []
        for i, r in data.iterrows():
            a, b2 = r["Jika membeli"], r["Juga membeli"]
            baris.append({
                "label": f"{EMOJI_KATEGORI.get(a, '🛒')} {nama_kategori(a)} + {EMOJI_KATEGORI.get(b2, '🛒')} {nama_kategori(b2)}",
                "nilai": r["lift"], "warna": DAUN if i == 0 else MINT, "teks": angka(r["lift"], 1) + "×",
                "tip": f"lift {angka(r['lift'], 2)}× · ada di {angka(r['support'] * 100, 1)}% keranjang",
                "info": (f"Dari 100 pembeli <b>{nama_kategori(a).lower()}</b>, sekitar <b>{angka(r['confidence'] * 100)}</b> juga membeli "
                         f"<b>{nama_kategori(b2).lower()}</b>. Itu <b>{angka(r['lift'], 1)} kali</b> lebih sering daripada kebetulan. "
                         f"Pasangan ini muncul di {angka(r['support'] * 100, 1)}% dari semua keranjang."),
            })
        tampilkan(bingkai(grafik_batang(baris, lebar_label=300, lebar_nilai=50, rujukan=1, ket_rujukan="1 = kebetulan", minimum=0),
                          "Klik pasangan produk untuk membaca artinya dalam bahasa sehari-hari"), tinggi_batang(len(baris), True))
        penjelasan("Pasangan terkuat adalah bahan masakan (bawang + kentang, pasta + sayur kaleng) dan pasangan pelengkap (salad + saus salad, sereal + snack sarapan).")
        detail_statistik(
            "**Market basket analysis (Apriori, mlxtend)** pada 40 kategori terpopuler.\n\n"
            "- **Support** = % keranjang berisi kedua produk.\n"
            "- **Confidence** = peluang membeli produk kedua jika sudah membeli produk pertama.\n"
            "- **Lift** = confidence ÷ support produk kedua; > 1 berarti lebih sering dari kebetulan.\n"
            "- BBM dan COUPON/MISC tidak dipakai karena jumlah barangnya tidak wajar."
        )

    kiri, kanan = st.columns([3, 2], gap="medium")
    with kiri:
        with kartu("tabel_aturan"):
            judul_kartu("Rincian 10 pasangan produk")
            tabel = pd.DataFrame({
                "Jika membeli": data["Jika membeli"].apply(nama_kategori),
                "Juga membeli": data["Juga membeli"].apply(nama_kategori),
                "Ada di % keranjang": (data["support"] * 100).round(1),
                "Peluang beli keduanya (%)": (data["confidence"] * 100).round(0),
                "Lift (×)": data["lift"].round(2),
            })
            st.dataframe(tabel, hide_index=True, use_container_width=True)
    with kanan:
        with kartu("arti_lift"):
            judul_kartu("Cara membaca", chip="📖 Panduan")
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

    kiri, kanan = st.columns([3, 2], gap="medium")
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
        with kartu("keterbatasan"):
            judul_kartu("Syarat & ketentuan berlaku", chip="⚠️ Keterbatasan")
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
        with kartu("kamus"):
            judul_kartu("Kamus istilah", chip="📖 Kamus")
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
st.caption("Sumber: dataset belanja ritel (2.393 rumah tangga, Jan–Jun 2017) · Analisis: Analisis_Ritel_revisi.ipynb · "
           "Streamlit + grafik HTML buatan sendiri · Versi 2 (gaya aplikasi)")
