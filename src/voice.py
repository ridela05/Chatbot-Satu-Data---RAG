"""Suara bantu (aksesibilitas) untuk Chatbot Satu Data Aceh.

Fitur:
- Kotak izin "ingin memutar suara" saat halaman dibuka, lalu suara sambutan.
- Teks yang dipilih (diblok) pengguna dibacakan.
- Mengarahkan kursor / fokus ke tombol dan judul membacakan labelnya.
- Tombol di pojok kiri bawah dan pintasan Ctrl+F2 untuk menyalakan/mematikan.

Cara pakai di app.py, tepat setelah ui.terapkan_tema():
    from src import voice
    voice.pasang()

Suara memakai speechSynthesis bawaan browser (gratis, tanpa kuota API).
Semua kode berjalan di browser; tidak menyentuh logika RAG.
"""
import streamlit as st

SAMBUTAN = [
    "Selamat datang di Chatbot Satu Data Aceh.",
    "Silakan tanyakan apa saja tentang Peraturan Gubernur Aceh Nomor 24 Tahun 2022 "
    "tentang Penyelenggaraan Satu Data, beserta perubahannya.",
]

# Kode ini dijalankan di halaman utama (bukan di dalam iframe) supaya bisa
# mendengarkan klik, pilihan teks, dan kursor di seluruh halaman.
_JS_UTAMA = r"""
function () {
  if (window.__suaraBantu) { return; }
  window.__suaraBantu = true;

  var SAMBUTAN = __SAMBUTAN__;
  var synth = window.speechSynthesis;
  var KUNCI = "sd_suara_bantu";
  var KUNCI_SALAM = "sd_suara_salam";

  function simpan(k, v) { try { localStorage.setItem(k, v); } catch (e) {} }
  function baca(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function simpanSesi(k, v) { try { sessionStorage.setItem(k, v); } catch (e) {} }
  function bacaSesi(k) { try { return sessionStorage.getItem(k); } catch (e) { return null; } }

  var aktif = baca(KUNCI) === "on";

  /* ---------- Gaya ---------- */
  var css = document.createElement("style");
  css.textContent =
    "#sd-modal-latar{position:fixed;inset:0;background:rgba(11,42,91,.35);backdrop-filter:blur(3px);z-index:999999;display:flex;align-items:center;justify-content:center;font-family:'Plus Jakarta Sans',system-ui,sans-serif}" +
    "#sd-modal{background:#fff;border-radius:18px;max-width:520px;width:calc(100% - 40px);padding:26px 28px 22px;box-shadow:0 24px 70px rgba(11,42,91,.35);color:#0B2A5B}" +
    "#sd-modal h2{margin:0 0 8px;font-size:19px;font-weight:800}" +
    "#sd-modal p{margin:0 0 10px;font-size:14.5px;line-height:1.6;color:#33496E}" +
    "#sd-modal .sd-aksi{display:flex;gap:10px;justify-content:flex-end;margin-top:18px}" +
    ".sd-tbl{font:700 14px 'Plus Jakarta Sans',system-ui,sans-serif;border-radius:999px;padding:9px 22px;cursor:pointer;border:1.5px solid #2F7BF0;background:#fff;color:#1E63C9}" +
    ".sd-tbl.utama{background:linear-gradient(180deg,#2F7BF0,#1E63C9);color:#fff;border-color:transparent;box-shadow:0 6px 16px rgba(30,99,201,.3)}" +
    "#sd-tombol{position:fixed;left:14px;bottom:14px;z-index:99998;display:flex;align-items:center;gap:8px;background:#0B2A5B;color:#fff;border:2px solid #fff;border-radius:999px;padding:9px 14px 9px 10px;font:700 12.5px 'Plus Jakarta Sans',system-ui,sans-serif;cursor:pointer;box-shadow:0 8px 22px rgba(11,42,91,.35)}" +
    "#sd-tombol svg{width:20px;height:20px;fill:currentColor;flex:none}" +
    "#sd-tombol[data-on='1']{background:#1E63C9}" +
    "#sd-tombol small{font-weight:600;opacity:.8;font-size:11px}" +
    "#sd-toast{position:fixed;left:50%;bottom:76px;transform:translateX(-50%);z-index:99999;background:#0B2A5B;color:#fff;border-radius:14px;padding:10px 18px;font:600 13px 'Plus Jakarta Sans',system-ui,sans-serif;box-shadow:0 10px 30px rgba(11,42,91,.35);max-width:90vw;text-align:center}";
  document.head.appendChild(css);

  /* ---------- Suara ---------- */
  function suaraIndonesia() {
    var d = synth ? synth.getVoices() : [];
    for (var i = 0; i < d.length; i++) {
      var l = (d[i].lang || "").toLowerCase().replace("_", "-");
      if (l.indexOf("id") === 0) { return d[i]; }
    }
    return null;
  }
  if (synth) { synth.getVoices(); }

  function bacakan(daftar) {
    if (!synth) { return; }
    synth.cancel();
    if (typeof daftar === "string") { daftar = [daftar]; }
    var v = suaraIndonesia();
    daftar.forEach(function (t) {
      var u = new SpeechSynthesisUtterance(t);
      u.lang = "id-ID";
      if (v) { u.voice = v; }
      synth.speak(u);
    });
  }

  function bersihkan(t) {
    return (t || "").replace(/\s+/g, " ").replace(/[*_`#>]/g, "").trim();
  }

  /* ---------- Toast ---------- */
  var toastTimer = null;
  function toast(pesan) {
    var t = document.getElementById("sd-toast");
    if (!t) { t = document.createElement("div"); t.id = "sd-toast"; t.setAttribute("role", "status"); document.body.appendChild(t); }
    t.textContent = pesan;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { if (t.parentNode) { t.parentNode.removeChild(t); } }, 5200);
  }

  /* ---------- Tombol pojok kiri bawah ---------- */
  var tombol = document.createElement("button");
  tombol.id = "sd-tombol";
  tombol.type = "button";
  tombol.setAttribute("aria-label", "Suara bantu. Tekan Control F2 untuk menyalakan atau mematikan.");
  tombol.innerHTML =
    '<svg viewBox="0 0 24 24"><path d="M3 10v4h4l5 4V6L7 10H3zm13.5 2A4.5 4.5 0 0 0 14 8v8a4.5 4.5 0 0 0 2.5-4zM14 3.2v2.1a7 7 0 0 1 0 13.4v2.1a9 9 0 0 0 0-17.6z"/></svg>' +
    '<span><span id="sd-status">Suara bantu</span><br><small>CTRL+F2</small></span>';
  document.body.appendChild(tombol);

  function tampilStatus() {
    tombol.setAttribute("data-on", aktif ? "1" : "0");
    document.getElementById("sd-status").textContent = aktif ? "Suara bantu: aktif" : "Suara bantu: mati";
  }

  function atur(nilai, bicara) {
    aktif = nilai;
    simpan(KUNCI, aktif ? "on" : "off");
    tampilStatus();
    if (aktif) {
      if (bicara !== false) { bacakan("Suara bantu aktif."); }
      toast("Suara bantu aktif. Pilih (blok) teks atau arahkan kursor ke tombol untuk mendengarnya.");
    } else {
      if (synth) { synth.cancel(); }
      toast("Suara bantu dimatikan.");
    }
  }
  tombol.addEventListener("click", function () { atur(!aktif); });
  document.addEventListener("keydown", function (e) {
    if (e.ctrlKey && e.key === "F2") { e.preventDefault(); atur(!aktif); }
  });
  tampilStatus();

  /* ---------- Sambutan ---------- */
  var sedangSalam = false;
  function salam() {
    simpanSesi(KUNCI_SALAM, "1");
    sedangSalam = true;
    bacakan(SAMBUTAN);
    // Selama sambutan, kursor yang kebetulan lewat tidak boleh memotongnya.
    setTimeout(function () { sedangSalam = false; }, 11000);
  }

  function modalIzin() {
    var latar = document.createElement("div");
    latar.id = "sd-modal-latar";
    latar.innerHTML =
      '<div id="sd-modal" role="dialog" aria-modal="true" aria-labelledby="sd-jdl">' +
      '<h2 id="sd-jdl">Satu Data Aceh ingin memutar suara</h2>' +
      '<p>Chatbot ini dapat membacakan sambutan dan teks yang Anda pilih.</p>' +
      '<p>Anda dapat mengaktifkan suara dengan memilih (memblok) teks yang ingin didengar, ' +
      'atau mengarahkan kursor ke tombol dan judul. Tekan <b>CTRL+F2</b> atau tombol di pojok kiri bawah ' +
      'untuk menyalakan atau mematikan suara.</p>' +
      '<div class="sd-aksi"><button type="button" class="sd-tbl" id="sd-tolak">Tolak</button>' +
      '<button type="button" class="sd-tbl utama" id="sd-izin">Izinkan</button></div></div>';
    document.body.appendChild(latar);
    function tutup() { if (latar.parentNode) { latar.parentNode.removeChild(latar); } }
    document.getElementById("sd-izin").addEventListener("click", function () {
      tutup(); aktif = true; simpan(KUNCI, "on"); tampilStatus(); salam();
    });
    document.getElementById("sd-tolak").addEventListener("click", function () {
      tutup(); aktif = false; simpan(KUNCI, "off"); tampilStatus();
      toast("Suara dimatikan. Anda bisa menyalakannya lewat tombol di pojok kiri bawah.");
    });
    document.getElementById("sd-izin").focus();
  }

  var pilihan = baca(KUNCI);
  if (pilihan === null) {
    modalIzin();
  } else if (pilihan === "on" && bacaSesi(KUNCI_SALAM) !== "1") {
    // Browser belum mengizinkan suara sebelum ada sentuhan pertama: tunggu satu klik.
    var sekali = function () {
      document.removeEventListener("pointerdown", sekali, true);
      document.removeEventListener("keydown", sekali, true);
      if (aktif) { salam(); }
    };
    document.addEventListener("pointerdown", sekali, true);
    document.addEventListener("keydown", sekali, true);
    toast("Suara bantu aktif. Klik di mana saja untuk mendengar sambutan.");
  }

  /* ---------- Teks yang dipilih dibacakan ---------- */
  function dalamWidget(el) {
    return el && el.closest && el.closest("#sd-tombol, #sd-modal-latar, #sd-toast");
  }
  var timerPilih = null;
  function bacaPilihan() {
    if (!aktif) { return; }
    clearTimeout(timerPilih);
    timerPilih = setTimeout(function () {
      var s = window.getSelection();
      if (!s || s.isCollapsed) { return; }
      var node = s.anchorNode && (s.anchorNode.nodeType === 1 ? s.anchorNode : s.anchorNode.parentElement);
      if (dalamWidget(node)) { return; }
      var teks = bersihkan(s.toString());
      if (teks.length > 0 && teks.length <= 1200) { bacakan(teks); }
    }, 200);
  }
  document.addEventListener("mouseup", bacaPilihan);
  document.addEventListener("keyup", function (e) { if (e.shiftKey) { bacaPilihan(); } });

  /* ---------- Kursor / fokus ke tombol dan judul dibacakan ---------- */
  var PENGENAL = "button, [role='button'], a, summary, h1, h2, h3, label, .tag, [data-testid='stChatInput']";
  function labelDari(el) {
    if (el.matches("[data-testid='stChatInput']")) { return "Kolom pertanyaan. Ketik, atau tekan ikon mikrofon untuk bertanya dengan suara."; }
    var t = el.getAttribute("aria-label") || el.getAttribute("title");
    if (!t) {
      var salinan = el.cloneNode(true);  // buang nama ikon (mis. "add") dari teks tombol
      var ikon = salinan.querySelectorAll("[data-testid='stIconMaterial'], [class*='material'], svg");
      for (var i = 0; i < ikon.length; i++) { ikon[i].parentNode.removeChild(ikon[i]); }
      t = salinan.textContent;
    }
    t = bersihkan(t);
    return t.length > 0 && t.length <= 120 ? t : "";
  }
  var timerKursor = null, terakhir = "", waktuTerakhir = 0;
  function jadwalBaca(el) {
    if (!aktif || sedangSalam || dalamWidget(el)) { return; }
    var t = labelDari(el);
    if (!t) { return; }
    clearTimeout(timerKursor);
    timerKursor = setTimeout(function () {
      var sekarang = Date.now();
      if (t === terakhir && sekarang - waktuTerakhir < 1800) { return; }
      terakhir = t; waktuTerakhir = sekarang;
      bacakan(t);
    }, 450);
  }
  document.addEventListener("mouseover", function (e) {
    var el = e.target.closest ? e.target.closest(PENGENAL) : null;
    if (el) { jadwalBaca(el); }
  });
  document.addEventListener("mouseout", function () { clearTimeout(timerKursor); });
  // Fokus hanya dibacakan saat pengguna berpindah dengan tombol Tab
  // (Streamlit memfokuskan kolom input sendiri, itu tidak perlu dibacakan).
  var lewatTab = false;
  document.addEventListener("keydown", function (e) { if (e.key === "Tab") { lewatTab = true; } }, true);
  document.addEventListener("pointerdown", function () { lewatTab = false; }, true);
  document.addEventListener("focusin", function (e) {
    if (!lewatTab) { return; }
    var el = e.target.closest ? e.target.closest(PENGENAL) : null;
    if (el) { jadwalBaca(el); }
  });
}
"""

_PEMASANG = """
<script>
(function () {
  try {
    var P = window.parent;
    if (!P || P.__suaraBantu) { return; }
    var kode = __KODE__;
    var s = P.document.createElement("script");
    s.textContent = "(" + kode + ")();";
    P.document.head.appendChild(s);
  } catch (e) { console.warn("Suara bantu tidak bisa dipasang:", e); }
})();
</script>
"""

_CSS_SEMBUNYI = """
<style>
/* iframe pemasang tidak perlu terlihat */
.st-key-suara_bantu { position: absolute; height: 0; width: 0; overflow: hidden; margin: 0; padding: 0; }
/* ikon tautan di samping judul (muncul saat kursor di atas judul) */
[data-testid="stHeaderActionElements"] { display: none !important; }
/* garis fokus di sekeliling isi halaman setelah "Skip to main content" */
[data-testid="stMain"]:focus, [data-testid="stMain"] :focus:not(:focus-visible),
section.main:focus { outline: none !important; }
</style>
"""


def pasang() -> None:
    """Panggil sekali, setelah ui.terapkan_tema()."""
    import json

    import streamlit.components.v1 as components

    kode = _JS_UTAMA.replace("__SAMBUTAN__", json.dumps(SAMBUTAN, ensure_ascii=False))
    html_pemasang = _PEMASANG.replace("__KODE__", json.dumps(kode))
    st.markdown(_CSS_SEMBUNYI, unsafe_allow_html=True)
    with st.container(key="suara_bantu"):
        if hasattr(st, "iframe"):
            st.iframe(html_pemasang, height=1)
        else:
            components.html(html_pemasang, height=1)