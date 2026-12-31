# Chatbot Satu Data Aceh (RAG)

Chatbot tanya jawab yang menjawab pertanyaan **hanya berdasarkan isi dua dokumen**:

- Peraturan Gubernur Aceh Nomor 24 Tahun 2022 tentang Penyelenggaraan Satu Data (aturan dasar).
- Peraturan Gubernur Aceh Nomor 22 Tahun 2025 (perubahannya).

Pertanyaan yang jawabannya tidak ada di dokumen dijawab dengan "Informasi tersebut tidak ditemukan di dokumen."

Proyek ini dibuat untuk Kerja Praktik (KP) di UPTD Telematika, Dinas Komunikasi, Informatika dan Persandian (Diskominfo) Aceh.

Penulis: Syakira Ridela

## Cara kerja

Sistem memakai pendekatan **RAG (Retrieval-Augmented Generation)**: model bahasa tidak dilatih ulang. Ia diberi potongan teks yang relevan dari dokumen setiap kali ada pertanyaan.

```
Persiapan (dilakukan sekali)
  PDF -> ekstrak teks per halaman -> pembersihan dan pemecahan per pasal (chunk)
      -> embedding (multilingual-e5-small) -> disimpan sebagai file .npy (satu per dokumen)

Saat ada pertanyaan
  Pertanyaan -> embedding + pencarian kata kunci (BM25)
              -> gabungkan peringkat (RRF) -> pilih chunk hybrid top-k
            -> susun prompt dengan konteks -> Gemini -> jawaban + pasal sumber
```

Pencarian embedding dan kata kunci dijalankan secara lokal di komputer. Ambang penolakan tetap diperiksa memakai skor kemiripan embedding; skor gabungan hybrid digunakan untuk mengurutkan potongan. Hanya langkah penyusunan jawaban yang memanggil API Gemini.

## Model yang dipakai

| Kegunaan | Model | Dijalankan di |
|---|---|---|
| Embedding (pencarian potongan dokumen) | `intfloat/multilingual-e5-small` | Komputer lokal |
| Menyusun jawaban (LLM) | `gemini-3.5-flash-lite` | Gemini API |
| Mengubah pertanyaan suara menjadi teks | `gemini-3.5-flash-lite` | Gemini API |

Model jawaban diatur lewat `LLM_MODEL` di `app.py`, dan model embedding lewat `EMB_MODEL` di `src/corpus.py`. Kalau model embedding diganti, hapus juga file `data/embeddings_*` supaya dibuat ulang.

## Struktur proyek

```
Chatbot-Satu-Data---RAG/
├── app.py                        # Program utama (yang dijalankan)
├── src/                          # Modul pendukung aplikasi
│   ├── __init__.py
│   ├── corpus.py
│   ├── ui.py
│   ├── chat_history.py
│   └── voice.py
├── scripts/                      # Alat bantu, dijalankan manual lewat terminal
│   ├── extract_pdf.py
│   ├── chunk_document.py
│   ├── chunk_amendment.py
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
- Jika pertanyaan menyebut nomor pasal, misalnya "isi pasal 5" atau "pasal 12C", mengambil seluruh pasal itu dari kedua dokumen (`nomor_pasal`, `cari_pasal`).
- Merapikan tampilan ayat dan huruf pada jawaban (`rapikan`).
- Menyusun prompt, yaitu instruksi untuk Gemini beserta potongan dokumen (`siapkan`), lalu menampilkan jawaban dengan efek mengetik (`stream_llm`).
- Mengubah pertanyaan suara menjadi teks (`transkripsi`).
- Menyusun halaman: bilah atas, halaman awal, percakapan, sumber, dan umpan balik.

### Folder `src/` (modul pendukung)

File di sini tidak dijalankan sendiri. Mereka dipanggil oleh `app.py`.

| File | Fungsi |
|---|---|
| `__init__.py` | Penanda bahwa `src/` adalah paket Python, sehingga isinya bisa di-`import` |
| `corpus.py` | Menggabungkan kedua dokumen, membuat atau memuat embedding, dan menandai pasal yang diubah atau dihapus |
| `ui.py` | Tampilan: CSS tema, judul halaman awal, contoh pertanyaan, gelembung chat, serta tombol salin, dengarkan, suka, dan tidak suka |
| `chat_history.py` | Riwayat obrolan: menyimpan, membuka, menyematkan, mengganti nama, dan menghapus percakapan |
| `voice.py` | Suara bantu untuk aksesibilitas: suara sambutan, membacakan teks yang diblok, dan membacakan label tombol (nyala/mati dengan Ctrl+F2) |

### Folder `scripts/` (alat bantu)

Dijalankan dari folder utama, misalnya `python scripts/build_index.py`. Aplikasi tidak memanggil file-file ini.

| File | Fungsi | Kapan dijalankan |
|---|---|---|
| `extract_pdf.py` | Mencetak jumlah halaman, jumlah karakter, dan cuplikan teks tiap halaman PDF | Memeriksa apakah teks PDF bisa dibaca |
| `chunk_document.py` | Memecah Pergub 24/2022 per pasal ke `data/chunks_24_2022.json` | Saat aturan pemecahan berubah |
| `chunk_amendment.py` | Memecah Pergub 22/2025 per pasal yang diubah, disisipkan, atau dihapus ke `data/chunks_22_2025.json` | Saat aturan pemecahan berubah |
| `build_index.py` | Membuat embedding kedua dokumen, lalu menguji pencarian lewat terminal | Opsional |
| `check_articles.py` | Memeriksa nomor pasal yang hilang atau label tercampur (hanya Pergub 24/2022) | Setelah `chunk_document.py` |
| `check_gemini.py` | Mengirim satu pertanyaan contoh ke Gemini | Memastikan kunci API berfungsi |
| `ask_cli.py` | Tanya jawab lewat terminal, versi sederhana (hanya Pergub 24/2022) | Menguji alur RAG dasar |
| `calibrate_threshold.py` | Membandingkan skor pertanyaan yang ada dan tidak ada jawabannya (hanya Pergub 24/2022) | Menentukan ambang kemiripan |

### Folder `data/`

| File | Isi | Ada di GitHub? |
|---|---|---|
| `pergup_24_2022.pdf`, `pergub_22_2025.pdf` | Dokumen sumber | Ya |
| `chunks_24_2022.json` | 41 potongan teks Pergub 24/2022 | Ya |
| `chunks_22_2025.json` | 33 potongan teks Pergub 22/2025 beserta status perubahannya | Ya |
| `embeddings_e5small.npy`, `embeddings_22_2025.npy`, `*.sha1` | Embedding tiap dokumen dan penanda untuk mendeteksi perubahan isi | Tidak |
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

```powershell
streamlit run app.py
```

File embedding tidak disertakan di repositori. Aplikasi membuatnya otomatis saat pertama kali dijalankan, jadi butuh waktu lebih lama. Model embedding (sekitar 470 MB) juga diunduh otomatis. Jika isi potongan berubah, embedding dibuat ulang dengan sendirinya.

Potongan dokumen sudah tersedia di `data/`. Skrip `chunk_document.py` dan `chunk_amendment.py` hanya perlu dijalankan kalau aturan pemecahan diubah.

Jika file chunk diubah saat aplikasi sedang berjalan, pilih **Clear cache** di menu Streamlit lalu **Rerun**.

## Pengaturan di aplikasi

| Pengaturan | Bawaan | Arti |
|---|---|---|
| Ambang kemiripan penolakan | 0.72 | Pencarian dengan kemiripan di bawah ambang ditolak tanpa memanggil Gemini |
| Jumlah potongan yang dibaca | 5 | Banyaknya chunk yang dikirim ke Gemini sebagai konteks |

## Catatan dan keterbatasan

- **Kualitas teks sumber.** PDF punya lapisan teks hasil OCR yang mengandung salah baca. Kesalahan yang ditemukan dikoreksi lewat daftar `KOREKSI` di kedua skrip pemecah, dan mungkin masih ada yang belum terdeteksi.
- **Skor kemiripan bukan tingkat akurasi.** Skor model embedding menumpuk di rentang sempit (sekitar 0.70 sampai 0.90), jadi hanya berguna untuk mengurutkan. Keputusan "tidak ditemukan" diambil Gemini berdasarkan aturan di prompt, dengan ambang skor sebagai penyaring kasar.
- **Pencarian hybrid.** Peringkat embedding dan BM25 digabungkan dengan Reciprocal Rank Fusion. Pencarian kata kunci menormalkan beberapa imbuhan umum bahasa Indonesia, tetapi belum memakai stemmer bahasa Indonesia lengkap; variasi kata tetap perlu diuji.
- **Pasal yang berubah.** Pasal Pergub 24/2022 yang diubah atau dihapus oleh Pergub 22/2025 ditandai, dan Gemini diminta memakai versi terbaru. Ini bergantung pada kepatuhan model terhadap prompt, jadi jawaban tetap perlu diperiksa.
- **Lampiran berupa gambar.** Bagan di lampiran Pergub 22/2025 ditulis ulang secara manual menjadi teks.
- **Kuota API.** Panggilan ke Gemini dibatasi per menit dan per hari. Jika kuota habis, aplikasi menampilkan pesan kesalahan.
- **Bukan rujukan hukum resmi.** Selalu cocokkan jawaban dengan dokumen aslinya di [JDIH Aceh](https://jdih.acehprov.go.id/dih/view/12b9dd3c-739d-48ef-8467-13dd15eeae65).

## Rencana pengembangan

- Perluas evaluasi awal 42 pertanyaan dengan parafrasa dan variasi pertanyaan agar ketepatan retrieval dan penolakan dapat diuji lebih menyeluruh.
- Pemecahan Pasal 1 per butir definisi.

## Sumber dokumen

Jaringan Dokumentasi dan Informasi Hukum (JDIH) Aceh: <https://jdih.acehprov.go.id/dih>
