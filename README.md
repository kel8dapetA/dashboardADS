# Data Corridor · Dashboard Belanja Ritel (Versi 2, gaya aplikasi)

*Data Corridor* (lorong data): dashboard disusun seperti berjalan di supermarket, dari Pintu Masuk, Lorong 1–6, sampai Kasir.
Nama ini hanya nama dashboard; dataset tidak menyebut nama tokonya (data ritel Amerika Serikat).

**Disusun oleh Kelompok 8**

| Nama | NRP |
|---|---|
| Fricilia | 5003241024 |
| Alifia | 5003241042 |
| Harles | 5003241058 |

Nama kelompok dan anggota diatur di satu tempat di `app.py`: variabel `KELOMPOK` dan `ANGGOTA` (bagian 2).

Isi, grafik, angka, dan warna sama dengan versi 1. Yang berubah adalah **cara berpindah halaman**:

| Bagian | Versi 1 | Versi 2 |
|---|---|---|
| Menu halaman | radio di sidebar kiri | **dok menu melayang** di bawah layar (8 tombol berikon; di HP hanya ikon) |
| Filter | di sidebar | tombol **🧺 Saring belanjaan** di atas (angka di tombol = jumlah filter aktif) |
| Kamus & unduh CSV | di sidebar | tombol **📖 Kamus istilah** dan **⬇ Unduh data (CSV)** di samping tombol Saring |
| Judul toko | etalase di semua halaman | **app bar** ringkas + pita promo di semua halaman; etalase bertenda hanya di Pintu Masuk |
| Pintu Masuk | ringkasan | ringkasan + **8 ubin lorong** dengan tombol "Masuk lorong" |

## Deploy
Sama seperti versi 1: unggah `app.py`, `requirements.txt`, folder `dashboard_data/`, dan `.streamlit/` ke GitHub,
lalu di share.streamlit.io pilih **Main file path: `app.py`**.
Kalau ingin versi 1 dan versi 2 berjalan bersamaan, buat repository baru untuk versi 2 (atau ganti nama file ini
menjadi `app_v2.py` dan pilih nama itu sebagai main file).

## Mengubah menu
- Nama halaman: daftar `HALAMAN` (bagian 8).
- Ikon & nama pendek di dok: daftar `MENU_DOK` (urutannya harus sama dengan `HALAMAN`).
  Ikon memakai Material Symbols, misalnya `:material/storefront:`.
- Ubin di Pintu Masuk: daftar `UBIN` di halaman Pintu Masuk.
- Tampilan app bar, dok, dan ubin: CSS di bagian "VERSI 2: GAYA APLIKASI".

---

## Catatan dari versi 1

# 🛒 Data Corridor: Dashboard Belanja Ritel (versi 1)

Dashboard Streamlit dari notebook `Analisis_Ritel_revisi.ipynb`
(2.393 rumah tangga, transaksi Januari–Juni 2017).

Konsepnya seperti **berjalan di dalam supermarket**:

| Halaman | Isi |
|---|---|
| Pintu Masuk | Ringkasan: 3 pesan utama dan 3 temuan |
| Lorong 1 · Masalah Data | Masalah data, penanganan, dan uji normalitas |
| Lorong 2 · Pola Belanja | Tren mingguan, hari & jam ramai, departemen, kategori, Pareto |
| Lorong 3 · Segmen Pelanggan | RFM + K-Means, alasan k = 4, profil dan strategi segmen |
| Lorong 4 · Kampanye & Kupon | Wilcoxon, Mann-Whitney, uji plasebo, tingkat tukar kupon |
| Lorong 5 · Siapa Pelanggannya | Kruskal-Wallis + Dunn + Holm, Chi-square, regresi linear & logistik, AUC |
| Lorong 6 · Produk Dibeli Bersama | Market basket analysis (lift) |
| Kasir · Rekomendasi | Struk rekomendasi, keterbatasan, kamus istilah |

**Grafik bergerak & bisa diklik:**
- Grafik batang **tumbuh dari nol** dan grafik garis **tergambar dari kiri** saat halaman dibuka.
  Setiap grafik punya tombol **▶ putar ulang** di kanan atas.
- **Klik batang hari** (Lorong 2) → muncul grafik jam ramai untuk hari itu.
- **Klik batang segmen** (Lorong 3) → muncul kartu profil dan strategi segmen.
- **Klik pasangan produk** (Lorong 6) → muncul penjelasan dalam bahasa sehari-hari.
- Klik dua kali di grafik untuk membatalkan pilihan.
- Grafik bergerak memuat Plotly.js dari `cdn.plot.ly` di browser pengguna.

**Bagian yang bergerak:** ban berjalan kasir berisi barang belanjaan, pita promo berjalan,
papan lorong yang bergoyang pelan, label harga yang "jatuh" ke rak, struk yang tercetak,
dan gunting di kupon aksi. Semua animasi otomatis mati jika perangkat pengguna
mengaktifkan mode "kurangi gerakan".

---

## 📁 Isi folder

```
├── app.py                ← kode dashboard
├── requirements.txt      ← library yang dipasang Streamlit Cloud
├── README.md
├── .streamlit/
│   └── config.toml       ← warna tema dasar
└── dashboard_data/       ← 27 file CSV kecil hasil ekspor notebook (bagian 13)
```

---

## 🔁 Mengganti dashboard lama di GitHub

Repository dan aplikasi Streamlit yang sudah ada **tidak perlu dibuat ulang**:

1. Buka repository di GitHub → **Add file → Upload files**.
2. Seret file berikut: `app.py`, `requirements.txt`, `README.md`, dan folder `dashboard_data`
   (file dengan nama sama akan ditimpa otomatis; ada 1 file baru: `uji_dunn.csv`).
3. Klik **Commit changes**.
4. Buka `.streamlit/config.toml` di GitHub → ikon ✏️ → ganti isinya dengan
   `config.toml` yang baru → **Commit changes**.
5. Tunggu ±1–2 menit, lalu refresh dashboard. Kalau belum berubah:
   **Manage app → ⋮ → Reboot app**.

## 🚀 Deploy dari nol (jika belum pernah)

1. Buat repository **Public** di GitHub, upload semua isi folder ini.
   Folder `.streamlit` tersembunyi di Windows: buat lewat **Add file → Create new file**,
   ketik nama `.streamlit/config.toml`, tempel isinya.
2. Buka **share.streamlit.io** → **Create app** → **Deploy a public app from GitHub**.
3. Pilih repository, branch `main`, main file `app.py`.
4. **Advanced settings → Python 3.12** (versi library di `requirements.txt` cocok dengan 3.12).
5. Klik **Deploy**.

## 🧪 Mencoba di Google Colab

```python
!unzip -q -o dashboard_toko_kita.zip -d /content
%cd /content/dashboard_toko_kita
!pip install -q streamlit==1.45.1 plotly==5.24.1
!streamlit run app.py --server.port 8501 &>/content/log.txt &
!wget -q https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64 -O cf && chmod +x cf
!./cf tunnel --url http://localhost:8501 --no-autoupdate
```
Cari alamat `https://....trycloudflare.com` di output (Ctrl+F `trycloudflare`).

---

## ✏️ Cara mengedit

| Ingin mengubah | Lokasi di `app.py` |
|---|---|
| Warna (grafik, label rak, struk, sidebar) | bagian **2. PALET WARNA** (`WARNA = {...}`) |
| Font, animasi, bentuk tenda/struk/kupon | bagian **3. GAYA TAMPILAN (CSS) + ANIMASI** |
| Kecepatan animasi CSS | cari `animation:` (contoh `geser 26s` → angka lebih kecil = lebih cepat) |
| Kecepatan grafik tumbuh | `JUMLAH_BINGKAI` dan `duration` di `OPSI_ANIMASI` (bagian 5b) |
| Grafik mana yang bergerak | ganti `tampilkan(fig)` ↔ `tampilkan_animasi(fig)` |
| Barang di ban berjalan | variabel `barang` di bagian **10** |
| Teks pita promo | variabel `pesan_pita` di bagian **10** |
| Isi struk rekomendasi | daftar `rekomendasi` di halaman **Kasir** |
| Kamus istilah | `KAMUS = {...}` |

Setiap grafik memakai pola 3 lapis: `judul_grafik(...)` (kesimpulan) →
`penjelasan(...)` (untuk orang awam) → `detail_statistik(...)` (untuk orang statistik).
