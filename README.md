# 🌸 Katalog Kartu Sakura

Program web untuk mengelola katalog kartu **Sakura Fields** (108 kartu unik).
Bisa dijalankan di **lokal** maupun **VPS**, database menggunakan **SQLite** (tidak perlu install DB terpisah).

## Fitur

- 🗂 **Tampilan katalog** berbentuk kartu (biaya, power, fraksi, atribut kanji, keyword, teks efek)
- ➕ **Tambah kartu** — via form modal
- ✏️ **Edit kartu** — edit semua field
- 🗑 **Hapus kartu** — dengan konfirmasi
- 🔍 **Filter & pencarian**:
  - Pencarian teks bebas (nama / sub-judul / isi teks)
  - Filter berdasarkan **faksi**, **atribut (kanji)**, **keyword**, **jenis teks**
  - Urutkan: nama A-Z, cost terendah, power tertinggi
- ⛔ **Cek duplikat otomatis**: saat menambah kartu, jika nama kartu **sudah ada di database**,
  akan muncul peringatan dan simpanan ditolak (kasus tidak sensitif huruf besar/kecil).

## Cara menjalankan

### Prasyarat
- Python 3.8+
- Flask: `pip install flask`

### Lokal
```bash
cd sakura-catalog
pip install flask
python3 app.py
```
Buka: **http://localhost:8000**

### VPS
```bash
# install python + flask (Contoh Debian/Ubuntu)
sudo apt update && sudo apt install -y python3 python3-pip
pip3 install flask

# jalankan
python3 app.py
```
Agar tetap jalan walau koneksi SSH putus, gunakan `tmux`/`screen` atau `nohup`:
```bash
nohup python3 app.py > katalog.log 2>&1 &
```
Buka melalui domain/IP VPS: **http://<ip-vps>:8000**

### Custom port / host
```bash
HOST=0.0.0.0 PORT=3000 python3 app.py
```

## Struktur file

```
sakura-catalog/
├── app.py                # Backend Flask + API + SQLite
├── cards_seed.json       # Data seed 108 kartu Sakura
├── cards.db              # Database SQLite (otomatis dibuat di run pertama)
└── templates/
    └── index.html        # Tampilan website (search, filter, modal CRUD)
```

## API (untuk integrasi)

| Method | Endpoint               | Keterangan                                    |
|--------|------------------------|------------------------------------------------|
| GET    | `/api/cards`           | List kartu, bisa dengan `q`, `faction`, `attribute`, `keyword`, `text_type`, `sort` |
| GET    | `/api/filters`         | Opsi filter yang tersedia di database          |
| GET    | `/api/cards/check`     | Cek duplikat, param `name` → `{exists, id}`    |
| POST   | `/api/cards`           | Tambah kartu (409 bila nama sudah ada)         |
| PUT    | `/api/cards/<id>`      | Edit kartu                                     |
| DELETE | `/api/cards/<id>`      | Hapus kartu                                    |

## Tips
- Data tersimpan di `cards.db`. Untuk reset ke data awal, hapus file `cards.db` lalu jalankan `app.py` lagi (akan diisi ulang dari `cards_seed.json`).
- Mengganti seed: edit `cards_seed.json` lalu reset database seperti di atas.
