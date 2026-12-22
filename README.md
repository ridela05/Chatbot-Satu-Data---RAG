# Chatbot Satu Data Aceh (RAG)

Chatbot tanya jawab yang menjawab pertanyaan **hanya berdasarkan isi dokumen** Peraturan Gubernur Aceh Nomor 24 Tahun 2022 tentang Penyelenggaraan Satu Data. Pertanyaan yang jawabannya tidak ada di dokumen dijawab dengan "Informasi tersebut tidak ditemukan di dokumen."

Proyek ini dibuat untuk Kerja Praktik (KP) di UPTD Telematika, Dinas Komunikasi, Informatika dan Persandian (Diskominfo) Aceh.

Penulis: Syakira Ridela

## Cara kerja

Sistem memakai pendekatan **RAG (Retrieval-Augmented Generation)**: model bahasa tidak dilatih ulang. Ia diberi potongan teks yang relevan dari dokumen setiap kali ada pertanyaan.

```
Persiapan (dilakukan sekali)
  PDF -> ekstrak teks per halaman -> pembersihan dan pemecahan per pasal (chunk)
      -> embedding (multilingual-e5-small) -> disimpan sebagai file .npy

Saat ada pertanyaan
  Pertanyaan -> embedding -> cari chunk paling mirip (cosine similarity, top-k)
            -> susun prompt dengan konteks -> Gemini -> jawaban + pasal sumber
```

Embedding dijalankan secara lokal di komputer. Hanya langkah penyusunan jawaban yang memanggil API Gemini.

## Struktur proyek

```
Chatbot-Satu-Data---RAG/
├── app.py                        # Program utama (yang dijalankan)
├── src/                          # Modul pendukung aplikasi
│   ├── __init__.py
│   ├── ui.py
│   ├── chat_history.py
│   └── voice.py
├── scripts/                      # Alat bantu, dijalankan manual lewat terminal
│   ├── extract_pdf.py
│   ├── chunk_document.py
│   ├── build_index.py
│   ├── check_articles.py
│   ├── check_gemini.py
│   ├── ask_cli.py
│   └── calibrate_threshold.py
├── data/                         # Dokumen sumber dan hasil olahannya
├── assets/                       # Logo dan ikon
├── .streamlit/config.toml        # Warna tema
├── .gitignore
├── requirements.txt
└── README.md
```

### Program utama

**`app.py`** adalah pusat aplikasi, dijalankan dengan `streamlit run app.py`. Isinya:

- Memuat potongan dokumen, embedding, model pencarian, dan koneksi ke Gemini (`muat_sumber`).
- Mencari potongan yang paling mirip dengan pertanyaan (`cari`).
- Jika pertanyaan menyebut nomor pasal, misalnya "isi pasal 5", mengambil seluruh pasal itu secara langsung (`nomor_pasal`, `cari_pasal`).
- Menyusun prompt, yaitu instruksi untuk Gemini beserta potongan dokumen (`siapkan`), lalu menampilkan jawaban dengan efek mengetik (`stream_llm`).
- Mengubah pertanyaan suara menjadi teks (`transkripsi`).
- Menyusun halaman: bilah atas, halaman awal, percakapan, sumber, dan umpan balik.

### Folder `src/` (modul pendukung)

File di sini tidak dijalankan sendiri. Mereka dipanggil oleh `app.py`.

| File | Fungsi |
|---|---|
| `__init__.py` | Penanda bahwa `src/` adalah paket Python, sehingga isinya bisa di-`import` |
| `ui.py` | Tampilan: CSS tema, judul halaman awal, contoh pertanyaan, gelembung chat, serta tombol salin, dengarkan, suka, dan tidak suka |
| `chat_history.py` | Riwayat obrolan: menyimpan, membuka, menyematkan, mengganti nama, dan menghapus percakapan |
| `voice.py` | Suara bantu untuk aksesibilitas: suara sambutan, membacakan teks yang diblok, dan membacakan label tombol (nyala/mati dengan Ctrl+F2) |

### Folder `scripts/` (alat bantu)

Dijalankan dari folder utama, misalnya `python scripts/build_index.py`. Aplikasi tidak memanggil file-file ini.

| File | Fungsi | Kapan dijalankan |
|---|---|---|
| `extract_pdf.py` | Mencetak jumlah halaman, jumlah karakter, dan cuplikan teks tiap halaman PDF | Memeriksa apakah teks PDF bisa dibaca |
| `chunk_document.py` | Membersihkan teks PDF, memecahnya per pasal, lalu menyimpan ke `data/chunks_24_2022.json` | Saat dokumen atau aturan pemecahan berubah |
| `build_index.py` | Membuat embedding dari setiap potongan, lalu menguji pencarian lewat terminal | Sebelum pertama kali menjalankan aplikasi |
| `check_articles.py` | Memeriksa apakah ada nomor pasal yang hilang atau label yang tercampur | Setelah `chunk_document.py` |
| `check_gemini.py` | Mengirim satu pertanyaan contoh ke Gemini | Memastikan kunci API berfungsi |
| `ask_cli.py` | Tanya jawab lewat terminal, versi sederhana tanpa tampilan web | Menguji alur RAG. Prompt dan pengaturannya berbeda dari `app.py` |
| `calibrate_threshold.py` | Membandingkan skor pertanyaan yang ada dan tidak ada jawabannya di dokumen | Menentukan ambang kemiripan |

### Folder `data/`

| File | Isi | Ada di GitHub? |
|---|---|---|
| `pergup_24_2022.pdf` | Dokumen sumber | Ya |
| `chunks_24_2022.json` | 41 potongan teks, masing-masing dengan pasal, bab, dan halaman | Ya |
| `embeddings_e5small.npy` | Representasi angka dari setiap potongan, dibuat oleh `build_index.py` | Tidak |
| `riwayat_chat.json` | Riwayat obrolan, dibuat otomatis oleh aplikasi | Tidak |
| `umpan_balik.json` | Penilaian suka dan tidak suka, dibuat otomatis | Tidak |

### Tampilan dan konfigurasi

| File | Fungsi |
|---|---|
| `assets/logo.png` | Logo di bilah atas dan avatar chatbot |
| `assets/logo.svg` | Versi vektor logo (tidak dipakai langsung oleh aplikasi) |
| `assets/favicon.png` | Ikon kecil di tab browser |
| `.streamlit/config.toml` | Warna dasar tema Streamlit |
| `requirements.txt` | Daftar library yang dipasang dengan `pip install -r requirements.txt` |
| `.gitignore` | Daftar file yang tidak boleh diunggah ke GitHub |
| `README.md` | Dokumentasi proyek (halaman ini) |

### Hanya ada di komputer lokal

| File/folder | Penjelasan |
|---|---|
| `.env` | Menyimpan kunci API Gemini. **Rahasia** |
| `venv/` | Lingkungan Python khusus proyek ini, tempat library terpasang |
| `__pycache__/` | File sementara buatan Python. Aman dihapus, akan dibuat lagi |

### Istilah penting

| Istilah | Arti sederhana |
|---|---|
| **RAG** | Model AI diberi potongan dokumen yang relevan sebelum menjawab |
| **Chunk** | Potongan kecil dari dokumen, di proyek ini dipecah per pasal |
| **Embedding** | Teks yang diubah menjadi deretan angka agar kemiripan maknanya bisa dihitung |
| **Prompt** | Instruksi yang dikirim ke model AI |
| **LLM** | Model bahasa yang menyusun jawaban, di sini Gemini |

## Prasyarat

- Python 3.10 atau lebih baru (dikembangkan dengan Python 3.14)
- Git
- Kunci API Gemini dari [Google AI Studio](https://aistudio.google.com/)

## Instalasi

```powershell
git clone https://github.com/ridela05/Chatbot-Satu-Data---RAG.git
cd Chatbot-Satu-Data---RAG

python -m venv venv
venv\Scripts\activate

pip install -r requirements.txt
```

Jika PowerShell menolak mengaktifkan `venv` (soal *execution policy*), jalankan dulu:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Buat file `.env` di folder utama proyek, berisi:

```
GEMINI_API_KEY=isi_kunci_api_kamu
```

File `.env` bersifat rahasia dan sudah dikecualikan lewat `.gitignore`. Jangan pernah mengunggahnya ke GitHub.

## Menjalankan

File embedding **tidak disertakan** di repositori, jadi buat dulu sekali:

1. (Opsional) `python scripts/chunk_document.py` untuk membuat ulang `data/chunks_24_2022.json`. Hasilnya sudah ada di repositori. Jalankan hanya jika kamu mengubah aturan pemecahan.
2. `python scripts/build_index.py` untuk membuat `data/embeddings_e5small.npy`. Pertama kali, model embedding (sekitar 470 MB) akan diunduh otomatis. Setelah muncul tulisan "Siap", ketik `keluar` untuk menutup.
3. `streamlit run app.py` untuk membuka aplikasi di browser.

`build_index.py` hanya membuat ulang embedding jika jumlah potongan berubah. Jika isi potongan berubah tetapi jumlahnya tetap, hapus dulu `data/embeddings_e5small.npy`.

Jika file chunk atau embedding diubah saat aplikasi sedang berjalan, pilih **Clear cache** di menu Streamlit lalu **Rerun**.

## Pengaturan di aplikasi

| Pengaturan | Bawaan | Arti |
|---|---|---|
| Ambang kemiripan penolakan | 0.72 | Pencarian dengan kemiripan di bawah ambang ditolak tanpa memanggil Gemini |
| Jumlah potongan yang dibaca | 5 | Banyaknya chunk yang dikirim ke Gemini sebagai konteks |

## Catatan dan keterbatasan

- **Kualitas teks sumber.** PDF punya lapisan teks hasil OCR bawaan yang mengandung salah baca (misalnya "Kade Referensi" yang seharusnya "Kode Referensi"). Kesalahan yang ditemukan dikoreksi manual lewat daftar `KOREKSI` di `scripts/chunk_document.py`, dan mungkin masih ada yang belum terdeteksi.
- **Skor kemiripan bukan tingkat akurasi.** Skor model embedding menumpuk di rentang sempit (sekitar 0.70 sampai 0.90), jadi hanya berguna untuk mengurutkan. Keputusan "tidak ditemukan" diambil Gemini berdasarkan aturan di prompt, dengan ambang skor sebagai penyaring kasar.
- **Satu dokumen.** Chatbot hanya memuat Pergub Aceh No. 24 Tahun 2022. Peraturan ini telah diubah dengan Pergub Aceh No. 22 Tahun 2025, yang belum dimasukkan. Jawaban untuk pasal yang diubah (misalnya Pasal 5) bisa belum mutakhir.
- **Kuota API.** Panggilan ke Gemini dibatasi per menit dan per hari. Jika kuota habis, aplikasi menampilkan pesan kesalahan.
- **Bukan rujukan hukum resmi.** Selalu cocokkan jawaban dengan dokumen aslinya di [JDIH Aceh](https://jdih.acehprov.go.id/dih/view/12b9dd3c-739d-48ef-8467-13dd15eeae65).

## Rencana pengembangan

- Evaluasi dengan 30 sampai 50 pertanyaan uji berlabel sumber, termasuk pertanyaan yang jawabannya tidak ada, untuk mengukur ketepatan jawaban, ketepatan sumber, dan penolakan yang tepat.
- Menambahkan Pergub Aceh No. 22 Tahun 2025 sebagai dokumen kedua.
- Pemecahan Pasal 1 per butir definisi dan pencarian hybrid (kata kunci dan vektor).

## Sumber dokumen

Jaringan Dokumentasi dan Informasi Hukum (JDIH) Aceh: <https://jdih.acehprov.go.id/dih>
