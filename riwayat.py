"""Riwayat obrolan, disimpan lokal di data/riwayat_chat.json."""
import json
import uuid
from datetime import datetime
from pathlib import Path

import streamlit as st

BERKAS = Path("data/riwayat_chat.json")


def _muat():
    try:
        return json.loads(BERKAS.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}


def _tulis(data):
    BERKAS.parent.mkdir(exist_ok=True)
    teks = json.dumps(data, ensure_ascii=False, indent=2,
                      default=lambda o: float(o) if hasattr(o, "item") else None)
    BERKAS.write_text(teks, encoding="utf-8")


def simpan(pesan):
    """Simpan obrolan yang sedang berjalan (judul dan status sematan dipertahankan)."""
    if not pesan:
        return
    id_obrolan = st.session_state.setdefault("id_obrolan", uuid.uuid4().hex)
    data = _muat()
    lama = data.get(id_obrolan, {})
    data[id_obrolan] = {
        "judul": lama.get("judul", pesan[0]["isi"][:40]),
        "sematkan": lama.get("sematkan", False),
        "waktu": datetime.now().isoformat(timespec="seconds"),
        "pesan": pesan,
    }
    _tulis(data)


def obrolan_baru():
    st.session_state.pop("id_obrolan", None)


def _tutup_menu():
    st.session_state.pop("menu_id", None)
    st.session_state.pop("rename_id", None)


def tombol_riwayat():
    """Tombol Riwayat: daftar obrolan dengan menu titik tiga (Sematkan, Ganti nama, Hapus)."""
    with st.popover("Riwayat", icon=":material/history:"):
        data = _muat()
        if not data:
            st.caption("Belum ada obrolan tersimpan.")

        # yang disematkan di atas, lalu urut waktu terbaru
        urut = sorted(data.items(), key=lambda x: x[1]["waktu"], reverse=True)
        urut.sort(key=lambda x: not x[1].get("sematkan", False))

        for id_obrolan, o in urut:
            with st.container(key=f"baris_{id_obrolan}"):
                kiri, kanan = st.columns([6, 1], vertical_alignment="center")

                # --- mode ganti nama ---
                if st.session_state.get("rename_id") == id_obrolan:
                    judul_baru = kiri.text_input("Nama obrolan", value=o["judul"],
                                                 key=f"input_nama_{id_obrolan}",
                                                 label_visibility="collapsed")
                    simpan_btn, batal_btn = kanan.columns(2)
                    if simpan_btn.button("", icon=":material/check:", key=f"ok_{id_obrolan}"):
                        data[id_obrolan]["judul"] = judul_baru.strip() or o["judul"]
                        _tulis(data)
                        _tutup_menu()
                        st.rerun()
                    if batal_btn.button("", icon=":material/close:", key=f"batal_{id_obrolan}"):
                        _tutup_menu()
                        st.rerun()
                    continue

                # --- baris biasa ---
                ikon = ":material/push_pin:" if o.get("sematkan") else None
                if kiri.button(o["judul"], key=f"buka_{id_obrolan}", icon=ikon, width="stretch"):
                    st.session_state.riwayat = o["pesan"]
                    st.session_state.id_obrolan = id_obrolan
                    _tutup_menu()
                    st.rerun()

                if kanan.button("", icon=":material/more_horiz:", key=f"more_{id_obrolan}",
                                help="Opsi"):
                    # klik lagi pada titik tiga yang sama = tutup menu
                    if st.session_state.get("menu_id") == id_obrolan:
                        st.session_state.pop("menu_id")
                    else:
                        st.session_state.menu_id = id_obrolan
                    st.rerun()

                # --- menu muncul di bawah baris ---
                if st.session_state.get("menu_id") == id_obrolan:
                    with st.container(key="menu_obrolan"):
                        label_pin = "Lepas sematan" if o.get("sematkan") else "Sematkan"
                        if st.button(label_pin, icon=":material/push_pin:",
                                     key="aksi_pin", width="stretch"):
                            data[id_obrolan]["sematkan"] = not o.get("sematkan", False)
                            _tulis(data)
                            _tutup_menu()
                            st.rerun()
                        if st.button("Ganti nama", icon=":material/edit:",
                                     key="aksi_ganti", width="stretch"):
                            st.session_state.rename_id = id_obrolan
                            st.session_state.pop("menu_id", None)
                            st.rerun()
                        if st.button("Hapus", icon=":material/delete:",
                                     key="aksi_hapus", width="stretch"):
                            del data[id_obrolan]
                            _tulis(data)
                            if st.session_state.get("id_obrolan") == id_obrolan:
                                st.session_state.riwayat = []
                                obrolan_baru()
                            _tutup_menu()
                            st.rerun()