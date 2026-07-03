#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
=====================================================================
 MEDICARE DESKTOP GUI
=====================================================================
"""

import os
import sqlite3
import hashlib
import secrets
import random
import datetime
import tkinter as tk
from tkinter import ttk, messagebox

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "medicare.db")

APP_TITLE = "MedicareSystem — Platform Kesehatan Digital"

FONT = "Segoe UI"

NAVY = "#0b2b4d"
NAVY_LIGHT = "#123f74"
NAVY_DARK = "#061a30"
ACCENT = "#2b9e6e"
ACCENT_HOVER = "#227a56"
ACCENT_LIGHT = "#e3f7ee"
BG_APP = "#eef6fb"
CARD_BG = "#ffffff"
TEXT_MAIN = "#1e293b"
TEXT_MUTED = "#64748b"
BORDER = "#e2e8f0"
INPUT_BG = "#f8fafc"

DANGER = "#ef4444"
DANGER_HOVER = "#dc2626"
WARNING = "#f59e0b"

BADGE = {
    "menunggu": ("#fef3c7", "#d97706"),
    "selesai": ("#dcfce7", "#15803d"),
    "batal": ("#fee2e2", "#b91c1c"),
    "konfirmasi": ("#dbeafe", "#1d4ed8"),
    "netral": ("#f1f5f9", "#475569"),
}

SPESIALIS_WARNA = {
    "Jantung": "#e74c3c",
    "Anak": "#3498db",
    "Kandungan": "#e91e63",
    "Saraf": "#9b59b6",
    "Mata": "#1abc9c",
    "Gigi": "#f39c12",
}

DAFTAR_HARGA_OBAT = {
    "paracetamol": 8000, "sanamol": 10000, "panadol": 12000, "bodrex": 6000,
    "amoxicillin": 15000, "antibiotik": 18000, "antasida": 8000, "promag": 9000,
    "mylanta": 12000, "ranitidin": 14000, "omeprazole": 22000, "obh": 15000,
    "siladex": 16000, "sanaflu": 10000, "enervon": 12000, "vitamin": 10000,
    "asam mefenamat": 10000, "loperamide": 8000, "diapet": 7000, "cetirizine": 11000,
    "metformin": 16000, "amlodipine": 20000, "salbutamol": 18000, "betadine": 15000,
}

ONGKIR = 15000

STATUS_LABEL_PESANAN = {
    "menunggu_pembayaran": "Menunggu Pembayaran",
    "diproses": "Diproses",
    "dikirim": "Dikirim",
    "selesai": "Selesai",
}


def hash_password(password: str, salt: str = None) -> str:
    if salt is None:
        salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100_000)
    return f"{salt}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        salt, hex_digest = stored.split("$")
    except (ValueError, AttributeError):
        return False
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100_000)
    return secrets.compare_digest(digest.hex(), hex_digest)


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    fresh = not os.path.exists(DB_PATH)
    conn = get_conn()
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            username TEXT,
            password TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'pasien',
            age INTEGER,
            gender TEXT,
            phone TEXT,
            alamat TEXT,
            spesialis TEXT,
            status_dokter TEXT DEFAULT 'offline',
            is_active INTEGER DEFAULT 1,
            created_at TEXT
        );

        CREATE TABLE IF NOT EXISTS jadwal_dokters (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            doctor_id INTEGER NOT NULL,
            doctor_name TEXT NOT NULL,
            spesialis TEXT NOT NULL,
            tanggal TEXT NOT NULL,
            start_time TEXT NOT NULL,
            end_time TEXT NOT NULL,
            kuota INTEGER DEFAULT 10,
            ruangan TEXT,
            FOREIGN KEY(doctor_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS konsultasis (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pasien_id INTEGER NOT NULL,
            pasien_name TEXT NOT NULL,
            dokter_id INTEGER NOT NULL,
            dokter_name TEXT NOT NULL,
            status TEXT DEFAULT 'aktif',
            rating INTEGER,
            ulasan TEXT,
            is_rated INTEGER DEFAULT 0,
            updated_at TEXT
        );

        CREATE TABLE IF NOT EXISTS pesan_chats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            konsultasi_id INTEGER NOT NULL,
            pengirim TEXT NOT NULL,
            pengirim_name TEXT NOT NULL,
            pesan TEXT,
            waktu TEXT,
            FOREIGN KEY(konsultasi_id) REFERENCES konsultasis(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS rekam_medis (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pasien_id INTEGER NOT NULL,
            pasien_name TEXT NOT NULL,
            keluhan TEXT NOT NULL,
            usia INTEGER,
            tensi_darah TEXT,
            suhu_tubuh REAL,
            detak_jantung INTEGER,
            berat_badan INTEGER,
            kesimpulan_awal TEXT,
            tanggal TEXT,
            status TEXT DEFAULT 'menunggu',
            diagnosa TEXT,
            resep TEXT
        );

        CREATE TABLE IF NOT EXISTS pesanan_obats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pasien_id INTEGER NOT NULL,
            pasien_name TEXT NOT NULL,
            rekam_medis_id INTEGER NOT NULL,
            resep TEXT,
            alamat_kirim TEXT,
            status TEXT DEFAULT 'menunggu_pembayaran',
            total_harga INTEGER,
            created_at TEXT
        );
        """
    )
    conn.commit()
    if fresh:
        _seed_data(conn)
    conn.close()


def _seed_data(conn):
    now = datetime.datetime.now().isoformat()
    dokter_seed = [
        ("dr. Budi Santoso", "budi.jantung@medicare.test", "Jantung"),
        ("dr. Siti Aminah", "siti.anak@medicare.test", "Anak"),
        ("dr. Andi Wijaya", "andi.gigi@medicare.test", "Gigi"),
        ("dr. Rina Kusuma", "rina.mata@medicare.test", "Mata"),
        ("dr. Hendra Saputra", "hendra.umum@medicare.test", "Penyakit Dalam"),
    ]
    dokter_ids = []
    for name, email, spesialis in dokter_seed:
        cur = conn.execute(
            """INSERT INTO users (name, email, username, password, role, spesialis,
                                   status_dokter, is_active, created_at)
               VALUES (?, ?, ?, ?, 'dokter', ?, 'online', 1, ?)""",
            (name, email, email.split("@")[0], hash_password("dokter123"), spesialis, now),
        )
        dokter_ids.append((cur.lastrowid, name, spesialis))

    today = datetime.date.today()
    rooms = ["R.101", "R.102", "R.103", "R.201", "R.202"]
    for i, (did, name, spesialis) in enumerate(dokter_ids):
        for d in (0, 2, 4):
            tanggal = (today + datetime.timedelta(days=d + i)).isoformat()
            conn.execute(
                """INSERT INTO jadwal_dokters (doctor_id, doctor_name, spesialis, tanggal,
                                                start_time, end_time, kuota, ruangan)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (did, name, spesialis, tanggal, "08:00", "12:00", 10, rooms[i % len(rooms)]),
            )

    conn.execute(
        """INSERT INTO users (name, email, username, password, role, age, gender, phone,
                               alamat, is_active, created_at)
           VALUES (?, ?, ?, ?, 'pasien', ?, ?, ?, ?, 1, ?)""",
        ("Pasien Uji Coba", "pasien@test.com", "pasien", hash_password("pasien123"),
         28, "Laki-laki", "081234567890", "Jl. Contoh No. 1, Madiun", now),
    )
    conn.execute(
        """INSERT INTO users (name, email, username, password, role, is_active, created_at)
           VALUES (?, ?, ?, ?, 'admin', 1, ?)""",
        ("Administrator", "admin@medicare.test", "admin", hash_password("admin123"), now),
    )
    conn.commit()


def hitung_kesimpulan_awal(keluhan, suhu, tensi, detak):
    indikator = []

    if suhu:
        try:
            suhu_f = float(suhu)
            if suhu_f >= 37.5:
                indikator.append(f"Hipertermia/Demam ({suhu_f} °C)")
            elif suhu_f < 36.0:
                indikator.append(f"Hipotermia ({suhu_f} °C)")
            else:
                indikator.append(f"Suhu Tubuh Normal ({suhu_f} °C)")
        except ValueError:
            pass

    if tensi and "/" in tensi:
        try:
            sistolik, diastolik = (int(x) for x in tensi.split("/", 1))
            if sistolik >= 140 or diastolik >= 90:
                indikator.append(f"Kecenderungan Hipertensi ({tensi} mmHg)")
            elif sistolik < 90 or diastolik < 60:
                indikator.append(f"Kecenderungan Hipotensi ({tensi} mmHg)")
            else:
                indikator.append(f"Tekanan Darah Normal ({tensi} mmHg)")
        except ValueError:
            pass

    if detak:
        try:
            detak_i = int(detak)
            if detak_i > 100:
                indikator.append(f"Takikardia (Detak Jantung Cepat: {detak_i} bpm)")
            elif detak_i < 60:
                indikator.append(f"Bradikardia (Detak Jantung Lambat: {detak_i} bpm)")
            else:
                indikator.append(f"Detak Jantung Normal ({detak_i} bpm)")
        except ValueError:
            pass

    if indikator:
        kesimpulan = "Berdasarkan parameter fisik: " + ", ".join(indikator) + ". "
    else:
        kesimpulan = "Parameter klinis awal tidak lengkap. "

    kl = keluhan.lower()
    if any(w in kl for w in ("dada", "jantung", "sesak")):
        kesimpulan += ("Indikasi berkaitan dengan sistem pernapasan atau kardiovaskular. "
                        "Disarankan konsultasi dengan Dokter Spesialis Jantung.")
    elif any(w in kl for w in ("anak", "bayi", "balita")):
        kesimpulan += "Disarankan konsultasi dengan Dokter Spesialis Anak."
    elif any(w in kl for w in ("mata", "buram", "kabur")):
        kesimpulan += "Disarankan konsultasi dengan Dokter Spesialis Mata."
    elif any(w in kl for w in ("gigi", "gusi", "linu")):
        kesimpulan += "Disarankan konsultasi dengan Dokter Gigi."
    elif any(w in kl for w in ("saraf", "pusing", "vertigo")):
        kesimpulan += "Disarankan konsultasi dengan Dokter Spesialis Saraf."
    else:
        kesimpulan += "Disarankan konsultasi lanjutan dengan Dokter Spesialis Penyakit Dalam / Umum."

    return kesimpulan


def hitung_harga_obat(resep_text):
    resep = (resep_text or "").lower()
    total = 0
    matched = False
    for key, harga in DAFTAR_HARGA_OBAT.items():
        if key in resep:
            total += harga
            matched = True
    if not matched or total == 0:
        total = random.randint(15, 45) * 1000
    return total + ONGKIR


class PillButton(tk.Button):
    def __init__(self, parent, text, command=None, kind="primary", small=False, **kw):
        palette = {
            "primary": (ACCENT, ACCENT_HOVER, "white"),
            "danger": (DANGER, DANGER_HOVER, "white"),
            "warning": (WARNING, "#d97706", "white"),
            "muted": ("#e2e8f0", "#cbd5e1", "#475569"),
            "navy": (NAVY, NAVY_LIGHT, "white"),
        }
        bg, active_bg, fg = palette.get(kind, palette["primary"])
        pad_x = 14 if small else 22
        pad_y = 5 if small else 10
        font_size = 9 if small else 10
        super().__init__(
            parent, text=text, command=command, bg=bg, fg=fg,
            activebackground=active_bg, activeforeground=fg,
            relief="flat", bd=0, cursor="hand2",
            font=(FONT, font_size, "bold"), padx=pad_x, pady=pad_y,
            highlightthickness=0, **kw,
        )


def badge(parent, text, status_key="netral", small=True):
    bg, fg = BADGE.get(status_key, BADGE["netral"])
    return tk.Label(parent, text=f"  {text}  ", bg=bg, fg=fg,
                     font=(FONT, 8 if small else 9, "bold"))


def status_key_for(status):
    mapping = {
        "menunggu": "menunggu", "aktif": "selesai", "selesai": "selesai",
        "dibatalkan": "batal", "batal": "batal",
        "menunggu_pembayaran": "menunggu", "diproses": "konfirmasi",
        "dikirim": "konfirmasi", "konfirmasi": "konfirmasi",
        "nonaktif": "batal",
    }
    return mapping.get(status, "netral")


class Card(tk.Frame):
    def __init__(self, parent, title=None, icon="", **kw):
        super().__init__(parent, bg=CARD_BG, highlightbackground=BORDER,
                          highlightthickness=1, **kw)
        if title:
            head = tk.Frame(self, bg=CARD_BG)
            head.pack(fill="x", padx=24, pady=(20, 4))
            tk.Label(head, text=f"{icon}  {title}".strip(), font=(FONT, 12, "bold"),
                      bg=CARD_BG, fg=NAVY).pack(anchor="w")
        self.body = tk.Frame(self, bg=CARD_BG)
        self.body.pack(fill="both", expand=True, padx=24, pady=(4, 20))


class LabeledEntry(tk.Frame):
    def __init__(self, parent, label, show=None, width=30, values=None, **kw):
        bg = kw.pop("bg", CARD_BG)
        super().__init__(parent, bg=bg)
        tk.Label(self, text=label, font=(FONT, 9, "bold"), bg=bg, fg=NAVY,
                  anchor="w").pack(fill="x")
        self.var = tk.StringVar()
        if values is not None:
            self.entry = ttk.Combobox(self, textvariable=self.var, values=values,
                                       state="readonly", width=width - 2, font=(FONT, 10))
        else:
            self.entry = tk.Entry(self, textvariable=self.var, show=show or "",
                                   font=(FONT, 10), width=width, relief="flat",
                                   bg=INPUT_BG, fg=TEXT_MAIN, highlightthickness=1,
                                   highlightbackground=BORDER, highlightcolor=ACCENT,
                                   insertbackground=TEXT_MAIN)
        self.entry.pack(fill="x", ipady=6, pady=(4, 10))

    def get(self):
        return self.var.get().strip()

    def set(self, value):
        self.var.set(value)


def make_scrollable(parent, bg=BG_APP):
    canvas = tk.Canvas(parent, bg=bg, highlightthickness=0)
    vbar = ttk.Scrollbar(parent, orient="vertical", command=canvas.yview)
    inner = tk.Frame(canvas, bg=bg)

    inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
    win = canvas.create_window((0, 0), window=inner, anchor="nw")
    canvas.bind("<Configure>", lambda e: canvas.itemconfig(win, width=e.width))
    canvas.configure(yscrollcommand=vbar.set)

    def _on_wheel(event):
        canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    canvas.bind_all("<MouseWheel>", _on_wheel, add="+")
    canvas.pack(side="left", fill="both", expand=True)
    vbar.pack(side="right", fill="y")
    return canvas, inner


class BrandPanel(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=NAVY, width=380)
        self.pack_propagate(False)

        top = tk.Frame(self, bg=NAVY)
        top.pack(fill="x", padx=40, pady=(40, 0))
        logo_badge = tk.Label(top, text="🩺", font=(FONT, 16), bg="white", fg=ACCENT,
                                width=2, height=1)
        logo_badge.pack(side="left")
        tk.Label(top, text="MedicareSystem", font=(FONT, 15, "bold"), bg=NAVY,
                  fg="white").pack(side="left", padx=12)

        mid = tk.Frame(self, bg=NAVY)
        mid.pack(fill="both", expand=True, padx=40, pady=20)
        tk.Label(mid, text="Kesehatan Anda,\nPrioritas Kami.", font=(FONT, 22, "bold"),
                  bg=NAVY, fg="white", justify="left").pack(anchor="w", pady=(20, 14))
        tk.Label(mid, text="Konsultasi dokter, jadwal praktik, rekam medis, dan\n"
                            "pemesanan obat — semua dalam satu platform digital.",
                  font=(FONT, 10), bg=NAVY, fg="#cfe3f2", justify="left",
                  wraplength=300).pack(anchor="w", pady=(0, 24))

        features = [
            ("💬", "Konsultasi Chat dengan Dokter"),
            ("📅", "Jadwal Praktik Real-time"),
            ("📋", "Rekam Medis Digital"),
            ("💊", "Pemesanan Obat Online"),
        ]
        for icon, text in features:
            row = tk.Frame(mid, bg=NAVY)
            row.pack(anchor="w", pady=6)
            tk.Label(row, text=icon, font=(FONT, 11), bg="#1c4a72", fg="white",
                      width=3, height=1).pack(side="left")
            tk.Label(row, text=text, font=(FONT, 9, "bold"), bg=NAVY, fg="white").pack(
                side="left", padx=10)

        tk.Label(self, text="© MedicareSystem — Platform Kesehatan Digital",
                  font=(FONT, 7), bg=NAVY, fg="#7ea0bd").pack(side="bottom", pady=20)


class LoginFrame(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG_APP)
        self.app = app

        shell = tk.Frame(self, bg=CARD_BG, highlightbackground=BORDER, highlightthickness=1)
        shell.place(relx=0.5, rely=0.5, anchor="center", width=860, height=560)

        BrandPanel(shell).pack(side="left", fill="y")

        right = tk.Frame(shell, bg=CARD_BG)
        right.pack(side="left", fill="both", expand=True)

        tabs = tk.Frame(right, bg=CARD_BG)
        tabs.pack(fill="x", padx=50, pady=(46, 0))
        tk.Label(tabs, text="Masuk", font=(FONT, 13, "bold"), bg=CARD_BG,
                  fg=ACCENT).pack(side="left")
        tk.Frame(tabs, bg=ACCENT, height=3, width=46).place(x=0, y=30)
        daftar_tab = tk.Label(tabs, text="Daftar", font=(FONT, 13, "bold"), bg=CARD_BG,
                                fg="#94a3b8", cursor="hand2")
        daftar_tab.pack(side="left", padx=24)
        daftar_tab.bind("<Button-1>", lambda e: self.app.show_register())
        tk.Frame(right, bg=BORDER, height=2).pack(fill="x", padx=50, pady=(10, 24))

        form = tk.Frame(right, bg=CARD_BG)
        form.pack(fill="x", padx=50)

        self.email_field = LabeledEntry(form, "Email / Username", bg=CARD_BG, width=32)
        self.email_field.pack(fill="x")
        self.pass_field = LabeledEntry(form, "Password", show="•", bg=CARD_BG, width=32)
        self.pass_field.pack(fill="x")

        self.error_lbl = tk.Label(form, text="", fg=DANGER_HOVER, bg=CARD_BG,
                                   font=(FONT, 9, "bold"), wraplength=340, justify="left")
        self.error_lbl.pack(fill="x", pady=(0, 4))

        PillButton(form, "Masuk", command=self.do_login, kind="primary").pack(
            fill="x", pady=(8, 12))

        link = tk.Label(form, text="Belum punya akun? Daftar di sini", fg=ACCENT, bg=CARD_BG,
                         font=(FONT, 9, "bold", "underline"), cursor="hand2")
        link.pack()
        link.bind("<Button-1>", lambda e: self.app.show_register())

        tk.Label(right, text="Akun uji: pasien@test.com / pasien123",
                  fg="#aaa", bg=CARD_BG, font=(FONT, 8)).pack(side="bottom", pady=14)

        self.email_field.entry.bind("<Return>", lambda e: self.do_login())
        self.pass_field.entry.bind("<Return>", lambda e: self.do_login())
        self.email_field.entry.focus_set()

    def do_login(self):
        login = self.email_field.get()
        password = self.pass_field.get()
        if not login or not password:
            self.error_lbl.config(text="Email/Username dan password wajib diisi.")
            return

        field = "email" if "@" in login else "username"
        conn = get_conn()
        row = conn.execute(
            f"SELECT * FROM users WHERE {field} = ? AND is_active = 1", (login,)
        ).fetchone()
        conn.close()

        if row and verify_password(password, row["password"]):
            self.app.show_dashboard(dict(row))
        else:
            self.error_lbl.config(text="Email/Username atau password salah!")


class RegisterFrame(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG_APP)
        self.app = app

        canvas, scroll_area = make_scrollable(self, bg=BG_APP)
        outer = tk.Frame(scroll_area, bg=BG_APP)
        outer.pack(pady=30)

        shell = tk.Frame(outer, bg=CARD_BG, highlightbackground=BORDER, highlightthickness=1)
        shell.pack()

        BrandPanel(shell).pack(side="left", fill="y")

        right = tk.Frame(shell, bg=CARD_BG)
        right.pack(side="left", fill="both", expand=True)

        tabs = tk.Frame(right, bg=CARD_BG)
        tabs.pack(fill="x", padx=50, pady=(46, 0))
        masuk_tab = tk.Label(tabs, text="Masuk", font=(FONT, 13, "bold"), bg=CARD_BG,
                               fg="#94a3b8", cursor="hand2")
        masuk_tab.pack(side="left")
        masuk_tab.bind("<Button-1>", lambda e: self.app.show_login())
        tk.Label(tabs, text="Daftar", font=(FONT, 13, "bold"), bg=CARD_BG,
                  fg=ACCENT).pack(side="left", padx=24)
        tk.Frame(tabs, bg=ACCENT, height=3, width=46).place(x=70, y=30)
        tk.Frame(right, bg=BORDER, height=2).pack(fill="x", padx=50, pady=(10, 20))

        form = tk.Frame(right, bg=CARD_BG)
        form.pack(padx=50)

        row1 = tk.Frame(form, bg=CARD_BG)
        row1.pack(fill="x")
        self.f_name = LabeledEntry(row1, "Nama Lengkap *", bg=CARD_BG, width=20)
        self.f_name.pack(side="left", padx=(0, 12))
        self.f_age = LabeledEntry(row1, "Usia *", bg=CARD_BG, width=8)
        self.f_age.pack(side="left")

        self.f_email = LabeledEntry(form, "Email *", bg=CARD_BG, width=34)
        self.f_email.pack(fill="x")

        row2 = tk.Frame(form, bg=CARD_BG)
        row2.pack(fill="x")
        self.f_phone = LabeledEntry(row2, "No. HP *", bg=CARD_BG, width=18)
        self.f_phone.pack(side="left", padx=(0, 12))
        self.f_gender = LabeledEntry(row2, "Jenis Kelamin *", bg=CARD_BG, width=16,
                                      values=["Laki-laki", "Perempuan"])
        self.f_gender.pack(side="left")

        self.f_address = LabeledEntry(form, "Alamat", bg=CARD_BG, width=34)
        self.f_address.pack(fill="x")

        row3 = tk.Frame(form, bg=CARD_BG)
        row3.pack(fill="x")
        self.f_pass = LabeledEntry(row3, "Password (min. 6) *", show="•", bg=CARD_BG, width=16)
        self.f_pass.pack(side="left", padx=(0, 12))
        self.f_confirm = LabeledEntry(row3, "Konfirmasi Password *", show="•", bg=CARD_BG, width=16)
        self.f_confirm.pack(side="left")

        self.agree_var = tk.BooleanVar()
        tk.Checkbutton(form, text="Saya menyetujui syarat & ketentuan", variable=self.agree_var,
                        bg=CARD_BG, fg=TEXT_MAIN, font=(FONT, 9),
                        activebackground=CARD_BG).pack(anchor="w", pady=(2, 6))

        self.error_lbl = tk.Label(form, text="", fg=DANGER_HOVER, bg=CARD_BG, font=(FONT, 9, "bold"),
                                   wraplength=340, justify="left")
        self.error_lbl.pack(fill="x")

        PillButton(form, "Daftar Sekarang", command=self.do_register, kind="primary").pack(
            fill="x", pady=(8, 10))

        back = tk.Label(form, text="Sudah punya akun? Masuk", fg=ACCENT, bg=CARD_BG,
                         font=(FONT, 9, "bold", "underline"), cursor="hand2")
        back.pack(pady=(0, 24))
        back.bind("<Button-1>", lambda e: self.app.show_login())

    def do_register(self):
        name = self.f_name.get()
        age_raw = self.f_age.get()
        email = self.f_email.get()
        phone = self.f_phone.get()
        gender = self.f_gender.get()
        address = self.f_address.get()
        pw = self.f_pass.get()
        confirm = self.f_confirm.get()

        if not all([name, age_raw, email, phone, gender, pw, confirm]):
            self.error_lbl.config(text="Semua kolom bertanda * wajib diisi.")
            return
        if "@" not in email or "." not in email.split("@")[-1]:
            self.error_lbl.config(text="Format email tidak valid.")
            return
        if not age_raw.isdigit() or int(age_raw) < 1:
            self.error_lbl.config(text="Usia harus berupa angka positif.")
            return
        if len(pw) < 6:
            self.error_lbl.config(text="Password minimal 6 karakter!")
            return
        if pw != confirm:
            self.error_lbl.config(text="Konfirmasi password tidak cocok!")
            return
        if not self.agree_var.get():
            self.error_lbl.config(text="Anda harus menyetujui syarat & ketentuan.")
            return

        conn = get_conn()
        if conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone():
            self.error_lbl.config(text="Email sudah terdaftar! Silakan gunakan email lain.")
            conn.close()
            return

        conn.execute(
            """INSERT INTO users (name, email, username, password, role, age, gender, phone,
                                   alamat, is_active, created_at)
               VALUES (?, ?, ?, ?, 'pasien', ?, ?, ?, ?, 1, ?)""",
            (name, email, email.split("@")[0], hash_password(pw), int(age_raw), gender,
             phone, address, datetime.datetime.now().isoformat()),
        )
        conn.commit()
        conn.close()
        messagebox.showinfo("Registrasi Berhasil",
                             "Pendaftaran berhasil! Silakan login dengan akun Anda.")
        self.app.show_login()


class DashboardFrame(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG_APP)
        self.app = app
        self.user = app.current_user
        self.nav_buttons = {}
        self.active_key = None

        self._build_navbar()

        body_wrap = tk.Frame(self, bg=BG_APP)
        body_wrap.pack(fill="both", expand=True)

        self._build_sidebar(body_wrap)
        self.content = tk.Frame(body_wrap, bg=BG_APP)
        self.content.pack(side="left", fill="both", expand=True)

        role = self.user["role"]
        if role == "pasien":
            self.go("home")
        elif role == "dokter":
            self.go("home_dokter")
        else:
            self.go("home_admin")

    def _build_navbar(self):
        bar = tk.Frame(self, bg=NAVY, height=64)
        bar.pack(fill="x", side="top")
        bar.pack_propagate(False)

        left = tk.Frame(bar, bg=NAVY)
        left.pack(side="left", padx=24)
        logo_badge = tk.Label(left, text="🩺", font=(FONT, 13), bg="#1c4a72", fg=ACCENT,
                                width=2, height=1)
        logo_badge.pack(side="left")
        tk.Label(left, text="MedicareSystem", font=(FONT, 13, "bold"), bg=NAVY,
                  fg="white").pack(side="left", padx=10)

        right = tk.Frame(bar, bg=NAVY)
        right.pack(side="right", padx=24)
        prefix = "Dr. " if self.user["role"] == "dokter" else ""
        tk.Label(right, text=f"Halo, {prefix}{self.user['name']}", font=(FONT, 9, "bold"),
                  bg=NAVY, fg="white").pack(side="left", padx=(0, 16))
        PillButton(right, "🚪 Keluar", command=self.app.logout, kind="danger", small=True).pack(
            side="left")

    def _build_sidebar(self, parent):
        sidebar = tk.Frame(parent, bg=CARD_BG, width=250, highlightbackground=BORDER,
                            highlightthickness=1)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        nav_wrap = tk.Frame(sidebar, bg=CARD_BG)
        nav_wrap.pack(fill="both", expand=True, padx=12, pady=20)

        role = self.user["role"]
        if role == "pasien":
            items = [
                ("home", "🏠", "Dashboard"),
                ("chat", "💬", "Sesi Chat"),
                ("jadwal", "📅", "Jadwal Dokter"),
                ("rekam", "📋", "Rekam Medis"),
                ("obat", "💊", "Pesan Obat"),
                ("riwayat_obat", "🧾", "Riwayat Pesanan"),
            ]
        elif role == "dokter":
            items = [
                ("home_dokter", "🏠", "Dashboard"),
                ("chat_dokter", "💬", "Sesi Chat Pasien"),
                ("jadwal_dokter", "📅", "Jadwal Praktik"),
                ("rekam_dokter", "📋", "Rekam Medis Pasien"),
            ]
        else:
            items = [
                ("home_admin", "🏠", "Ringkasan Sistem"),
                ("users_admin", "👥", "Data Pengguna"),
                ("obat_admin", "💊", "Semua Pesanan Obat"),
            ]

        for key, icon, label in items:
            b = tk.Button(
                nav_wrap, anchor="w", relief="flat", bg=CARD_BG, fg=TEXT_MUTED,
                font=(FONT, 10, "bold"), bd=0, padx=16, pady=11, cursor="hand2",
                activebackground=ACCENT_LIGHT, activeforeground=ACCENT,
                text=f"  {icon}   {label}", highlightthickness=0,
                command=lambda k=key: self.go(k),
            )
            b.pack(fill="x", pady=3)
            self.nav_buttons[key] = b

    def _mark_active(self, key):
        for k, b in self.nav_buttons.items():
            if k == key:
                b.config(bg=ACCENT, fg="white", activebackground=ACCENT_HOVER,
                          activeforeground="white")
            else:
                b.config(bg=CARD_BG, fg=TEXT_MUTED, activebackground=ACCENT_LIGHT,
                          activeforeground=ACCENT)
        self.active_key = key

    def go(self, key):
        self._mark_active(key)
        for w in self.content.winfo_children():
            w.destroy()
        getattr(self, f"view_{key}")()

    def _header(self, title, subtitle=""):
        head = tk.Frame(self.content, bg=BG_APP)
        head.pack(fill="x", padx=32, pady=(26, 6))
        tk.Label(head, text=title, font=(FONT, 19, "bold"), bg=BG_APP,
                  fg=NAVY).pack(anchor="w")
        if subtitle:
            tk.Label(head, text=subtitle, font=(FONT, 9), bg=BG_APP,
                      fg=TEXT_MUTED).pack(anchor="w", pady=(2, 0))
        return head

    def _body(self):
        canvas, inner = make_scrollable(self.content, bg=BG_APP)
        inner.configure(padx=32)
        wrap = tk.Frame(inner, bg=BG_APP)
        wrap.pack(fill="both", expand=True, pady=(4, 24))
        return wrap

    def _stat_card(self, parent, title, value, icon="📊"):
        card = tk.Frame(parent, bg=CARD_BG, highlightbackground=BORDER, highlightthickness=1)
        row = tk.Frame(card, bg=CARD_BG)
        row.pack(fill="x", padx=20, pady=18)
        icon_box = tk.Label(row, text=icon, font=(FONT, 18), bg=ACCENT_LIGHT, fg=ACCENT,
                              width=3, height=1)
        icon_box.pack(side="left", padx=(0, 14))
        text_box = tk.Frame(row, bg=CARD_BG)
        text_box.pack(side="left")
        tk.Label(text_box, text=str(value), font=(FONT, 20, "bold"), bg=CARD_BG,
                  fg=NAVY).pack(anchor="w")
        tk.Label(text_box, text=title.upper(), font=(FONT, 8, "bold"), bg=CARD_BG,
                  fg=TEXT_MUTED).pack(anchor="w")
        return card

    def _list_item(self, parent, title, subtitle="", right_widget_factory=None):
        item = tk.Frame(parent, bg=INPUT_BG, highlightbackground=BORDER, highlightthickness=1)
        item.pack(fill="x", pady=5)
        left = tk.Frame(item, bg=INPUT_BG)
        left.pack(side="left", fill="x", expand=True, padx=18, pady=12)
        tk.Label(left, text=title, font=(FONT, 10, "bold"), bg=INPUT_BG, fg=NAVY,
                  wraplength=420, justify="left").pack(anchor="w")
        if subtitle:
            tk.Label(left, text=subtitle, font=(FONT, 8, "bold"), bg=INPUT_BG, fg=ACCENT,
                      wraplength=420, justify="left").pack(anchor="w", pady=(2, 0))
        if right_widget_factory:
            right = tk.Frame(item, bg=INPUT_BG)
            right.pack(side="right", padx=18)
            right_widget_factory(right)
        return item

    def view_home(self):
        self._header(f"Selamat datang, {self.user['name']} 👋",
                      "Ringkasan aktivitas kesehatan Anda")
        body = self._body()

        conn = get_conn()
        total_dokter = conn.execute("SELECT COUNT(*) c FROM users WHERE role='dokter'").fetchone()["c"]
        total_chat = conn.execute("SELECT COUNT(*) c FROM konsultasis WHERE pasien_id=?",
                                   (self.user["id"],)).fetchone()["c"]
        total_rekam = conn.execute("SELECT COUNT(*) c FROM rekam_medis WHERE pasien_id=?",
                                    (self.user["id"],)).fetchone()["c"]
        total_pesanan = conn.execute("SELECT COUNT(*) c FROM pesanan_obats WHERE pasien_id=?",
                                      (self.user["id"],)).fetchone()["c"]
        dokters = conn.execute("SELECT * FROM users WHERE role='dokter' ORDER BY name").fetchall()
        conn.close()

        stats = tk.Frame(body, bg=BG_APP)
        stats.pack(fill="x", pady=(0, 24))
        for i in range(4):
            stats.columnconfigure(i, weight=1)
        self._stat_card(stats, "Dokter Spesialis", total_dokter, "🩺").grid(row=0, column=0, sticky="ew", padx=(0, 10))
        self._stat_card(stats, "Sesi Konsultasi", total_chat, "💬").grid(row=0, column=1, sticky="ew", padx=10)
        self._stat_card(stats, "Rekam Medis", total_rekam, "📋").grid(row=0, column=2, sticky="ew", padx=10)
        self._stat_card(stats, "Pesanan Obat", total_pesanan, "💊").grid(row=0, column=3, sticky="ew", padx=(10, 0))

        card = Card(body, "Konsultasi Dokter Spesialis", "🩺")
        card.pack(fill="x")
        for d in dokters:
            status = d["status_dokter"] or "offline"
            status_txt = {"online": "🟢 Online & Aktif", "sibuk": "🟡 Sedang Sibuk"}.get(
                status, "🔴 Offline")

            def make_right(container, did=d["id"], st=status):
                if st == "offline":
                    tk.Label(container, text="Offline", bg=INPUT_BG, fg="#94a3b8",
                              font=(FONT, 9, "bold")).pack()
                else:
                    PillButton(container, "💬 Chat", small=True,
                               command=lambda: self._quick_chat(did)).pack()

            self._list_item(card.body, f"🩺 {d['name']}", f"{d['spesialis'] or '-'} • {status_txt}",
                             make_right)

    def _quick_chat(self, dokter_id):
        self.go("chat")
        self._open_chat(dokter_id)

    def view_chat(self):
        self._header("Sesi Chat", "Konsultasi langsung dengan dokter pilihan Anda")
        body = tk.Frame(self.content, bg=BG_APP)
        body.pack(fill="both", expand=True, padx=32, pady=(0, 20))
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)

        left = tk.Frame(body, bg=CARD_BG, width=270, highlightbackground=BORDER,
                         highlightthickness=1)
        left.grid(row=0, column=0, sticky="ns", padx=(0, 14))
        left.grid_propagate(False)
        tk.Label(left, text="🩺 Pilih Dokter", font=(FONT, 10, "bold"), bg=CARD_BG,
                  fg=NAVY).pack(anchor="w", padx=14, pady=(14, 8))

        conn = get_conn()
        dokters = conn.execute("SELECT * FROM users WHERE role='dokter' ORDER BY name").fetchall()
        conn.close()

        list_frame = tk.Frame(left, bg=CARD_BG)
        list_frame.pack(fill="both", expand=True, padx=8)
        self._chat_doctor_buttons = {}
        for d in dokters:
            status_dot = {"online": "🟢", "sibuk": "🟡"}.get(d["status_dokter"], "🔴")
            btn = tk.Button(
                list_frame, anchor="w", justify="left", bg=INPUT_BG, relief="flat",
                cursor="hand2", padx=10, pady=8, bd=0, highlightthickness=1,
                highlightbackground=BORDER,
                text=f"{d['name']}\n{status_dot} {d['spesialis'] or '-'}",
                font=(FONT, 9, "bold"), fg=NAVY,
                command=lambda did=d["id"]: self._open_chat(did),
            )
            btn.pack(fill="x", pady=3)
            self._chat_doctor_buttons[d["id"]] = btn

        self.chat_right = tk.Frame(body, bg=CARD_BG, highlightbackground=BORDER,
                                    highlightthickness=1)
        self.chat_right.grid(row=0, column=1, sticky="nsew")
        self._render_chat_placeholder()

        self._active_konsultasi_id = None
        self._active_dokter_id = None

    def _render_chat_placeholder(self):
        for w in self.chat_right.winfo_children():
            w.destroy()
        tk.Label(self.chat_right, text="💬  Pilih dokter di sebelah kiri untuk memulai konsultasi.",
                  bg=CARD_BG, fg=TEXT_MUTED, font=(FONT, 10)).pack(expand=True)

    def _get_or_create_konsultasi(self, pasien_id, pasien_name, dokter):
        conn = get_conn()
        row = conn.execute(
            """SELECT * FROM konsultasis WHERE pasien_id=? AND dokter_id=?
               AND (status='aktif' OR (status='selesai' AND is_rated=0))
               ORDER BY id DESC LIMIT 1""",
            (pasien_id, dokter["id"]),
        ).fetchone()
        if not row:
            now = datetime.datetime.now().isoformat()
            cur = conn.execute(
                """INSERT INTO konsultasis (pasien_id, pasien_name, dokter_id, dokter_name,
                                             status, is_rated, updated_at)
                   VALUES (?, ?, ?, ?, 'aktif', 0, ?)""",
                (pasien_id, pasien_name, dokter["id"], dokter["name"], now),
            )
            conn.commit()
            kid = cur.lastrowid
            row = conn.execute("SELECT * FROM konsultasis WHERE id=?", (kid,)).fetchone()
        conn.close()
        return dict(row)

    def _open_chat(self, dokter_id):
        conn = get_conn()
        dokter = conn.execute("SELECT * FROM users WHERE id=?", (dokter_id,)).fetchone()
        conn.close()
        konsultasi = self._get_or_create_konsultasi(self.user["id"], self.user["name"], dokter)

        self._active_konsultasi_id = konsultasi["id"]
        self._active_dokter_id = dokter_id

        for did, btn in self._chat_doctor_buttons.items():
            btn.config(bg=ACCENT if did == dokter_id else INPUT_BG,
                       fg="white" if did == dokter_id else NAVY)

        self._render_chat_window(dokter, konsultasi)

    def _render_chat_window(self, dokter, konsultasi):
        for w in self.chat_right.winfo_children():
            w.destroy()

        top = tk.Frame(self.chat_right, bg=CARD_BG)
        top.pack(fill="x", padx=16, pady=12)
        tk.Label(top, text=f"🩺 {dokter['name']} — {dokter['spesialis'] or ''}",
                  font=(FONT, 11, "bold"), bg=CARD_BG, fg=NAVY).pack(side="left")
        badge(top, "Aktif" if konsultasi["status"] == "aktif" else "Selesai",
              "selesai" if konsultasi["status"] == "aktif" else "netral").pack(side="left", padx=10)

        if konsultasi["status"] == "aktif":
            PillButton(top, "Akhiri & Beri Rating", small=True, kind="warning",
                       command=lambda: self._end_and_rate(konsultasi["id"], dokter)).pack(side="right")

        msg_frame = tk.Frame(self.chat_right, bg=INPUT_BG)
        msg_frame.pack(fill="both", expand=True, padx=16)
        canvas = tk.Canvas(msg_frame, bg=INPUT_BG, highlightthickness=0)
        scroll = ttk.Scrollbar(msg_frame, orient="vertical", command=canvas.yview)
        inner = tk.Frame(canvas, bg=INPUT_BG)
        inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=inner, anchor="nw", width=520)
        canvas.configure(yscrollcommand=scroll.set)
        canvas.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        conn = get_conn()
        pesan_list = conn.execute(
            "SELECT * FROM pesan_chats WHERE konsultasi_id=? ORDER BY waktu", (konsultasi["id"],)
        ).fetchall()
        conn.close()

        if not pesan_list:
            tk.Label(inner, text="Belum ada pesan. Mulai percakapan dengan mengetik di bawah.",
                      bg=INPUT_BG, fg=TEXT_MUTED, font=(FONT, 9)).pack(pady=20)

        for p in pesan_list:
            is_me = p["pengirim"] == "pasien"
            row = tk.Frame(inner, bg=INPUT_BG)
            row.pack(fill="x", pady=4, padx=6, anchor="e" if is_me else "w")
            bubble = tk.Label(
                row, text=p["pesan"], bg=(ACCENT if is_me else "white"),
                fg=("white" if is_me else TEXT_MAIN), font=(FONT, 10),
                wraplength=340, justify="left", padx=12, pady=8,
                highlightbackground=BORDER, highlightthickness=(0 if is_me else 1),
            )
            bubble.pack(side="right" if is_me else "left")
            waktu = p["waktu"][:16].replace("T", " ") if p["waktu"] else ""
            tk.Label(row, text=waktu, bg=INPUT_BG, fg="#94a3b8", font=(FONT, 7)).pack(
                side="right" if is_me else "left", padx=4)

        canvas.update_idletasks()
        canvas.yview_moveto(1.0)

        bottom = tk.Frame(self.chat_right, bg=CARD_BG)
        bottom.pack(fill="x", padx=16, pady=12)
        msg_var = tk.StringVar()
        entry = tk.Entry(bottom, textvariable=msg_var, font=(FONT, 10), relief="flat",
                          bg=INPUT_BG, highlightthickness=1, highlightbackground=BORDER,
                          highlightcolor=ACCENT)
        entry.pack(side="left", fill="x", expand=True, ipady=7, padx=(0, 8))
        entry.focus_set()

        def send(_event=None):
            text = msg_var.get().strip()
            if not text:
                return
            if konsultasi["status"] != "aktif":
                messagebox.showwarning("Sesi Berakhir", "Sesi konsultasi ini telah berakhir.")
                return
            conn2 = get_conn()
            conn2.execute(
                """INSERT INTO pesan_chats (konsultasi_id, pengirim, pengirim_name, pesan, waktu)
                   VALUES (?, 'pasien', ?, ?, ?)""",
                (konsultasi["id"], self.user["name"], text, datetime.datetime.now().isoformat()),
            )
            conn2.execute("UPDATE konsultasis SET updated_at=? WHERE id=?",
                           (datetime.datetime.now().isoformat(), konsultasi["id"]))
            conn2.commit()
            conn2.close()
            msg_var.set("")
            self._open_chat(dokter["id"])

        entry.bind("<Return>", send)
        PillButton(bottom, "Kirim ➤", command=send, kind="primary").pack(side="left")

    def _end_and_rate(self, konsultasi_id, dokter):
        win = tk.Toplevel(self)
        win.title("Beri Rating Konsultasi")
        win.geometry("380x320")
        win.configure(bg=CARD_BG)
        win.grab_set()

        tk.Label(win, text=f"Bagaimana konsultasi Anda dengan\n{dokter['name']}?",
                  font=(FONT, 12, "bold"), bg=CARD_BG, fg=NAVY, justify="center").pack(pady=(24, 12))

        rating_var = tk.IntVar(value=5)
        ttk.Combobox(win, textvariable=rating_var, values=[1, 2, 3, 4, 5],
                     state="readonly", width=5, font=(FONT, 11), justify="center").pack()

        tk.Label(win, text="Ulasan (opsional)", bg=CARD_BG, fg=NAVY,
                  font=(FONT, 9, "bold")).pack(anchor="w", padx=34, pady=(16, 4))
        ulasan_txt = tk.Text(win, height=4, width=38, font=(FONT, 9), relief="flat",
                              bg=INPUT_BG, highlightthickness=1, highlightbackground=BORDER)
        ulasan_txt.pack(padx=34)

        def submit():
            conn = get_conn()
            conn.execute(
                """UPDATE konsultasis SET status='selesai', rating=?, ulasan=?, is_rated=1
                   WHERE id=?""",
                (rating_var.get(), ulasan_txt.get("1.0", "end").strip(), konsultasi_id),
            )
            conn.commit()
            conn.close()
            win.destroy()
            self._open_chat(dokter["id"])

        PillButton(win, "Kirim Rating & Akhiri Sesi", command=submit, kind="primary").pack(pady=22)

    def view_jadwal(self):
        self._header("Jadwal Dokter", "Lihat jadwal praktik dokter yang tersedia")
        body = self._body()

        card = Card(body, "Daftar Jadwal Dokter", "📅")
        card.pack(fill="both", expand=True)

        filt_frame = tk.Frame(card.body, bg=CARD_BG)
        filt_frame.pack(fill="x", pady=(0, 12))
        tk.Label(filt_frame, text="Filter Spesialis:", bg=CARD_BG, fg=NAVY,
                  font=(FONT, 9, "bold")).pack(side="left")

        conn = get_conn()
        spesialis_list = ["Semua"] + sorted({
            r["spesialis"] for r in conn.execute(
                "SELECT DISTINCT spesialis FROM jadwal_dokters WHERE spesialis IS NOT NULL")
        })
        filt_var = tk.StringVar(value="Semua")
        combo = ttk.Combobox(filt_frame, textvariable=filt_var, values=spesialis_list,
                              state="readonly", width=20, font=(FONT, 9))
        combo.pack(side="left", padx=8)

        self._setup_treeview_style()
        cols = ("dokter", "spesialis", "tanggal", "jam", "ruangan", "kuota")
        headers = ["Dokter", "Spesialis", "Tanggal", "Jam Praktik", "Ruangan", "Kuota"]
        tree = ttk.Treeview(card.body, columns=cols, show="headings", height=14,
                             style="Medicare.Treeview")
        for c, h in zip(cols, headers):
            tree.heading(c, text=h)
            tree.column(c, width=130, anchor="center")
        tree.column("dokter", width=190, anchor="w")
        tree.pack(fill="both", expand=True, pady=(4, 0))

        def refresh(*_):
            tree.delete(*tree.get_children())
            spes = filt_var.get()
            q = "SELECT * FROM jadwal_dokters WHERE tanggal >= ?"
            params = [datetime.date.today().isoformat()]
            if spes != "Semua":
                q += " AND spesialis = ?"
                params.append(spes)
            q += " ORDER BY tanggal, start_time"
            rows = get_conn().execute(q, params).fetchall()
            for r in rows:
                jam = f"{r['start_time']} - {r['end_time']}"
                tree.insert("", "end", values=(r["doctor_name"], r["spesialis"], r["tanggal"],
                                                 jam, r["ruangan"] or "-", r["kuota"]))

        combo.bind("<<ComboboxSelected>>", refresh)
        conn.close()
        refresh()

    def _setup_treeview_style(self):
        style = ttk.Style()
        style.configure("Medicare.Treeview", rowheight=30, font=(FONT, 9),
                         background=CARD_BG, fieldbackground=CARD_BG, borderwidth=0)
        style.configure("Medicare.Treeview.Heading", font=(FONT, 9, "bold"),
                         background="#f8fafc", foreground=NAVY, relief="flat")
        style.map("Medicare.Treeview", background=[("selected", ACCENT_LIGHT)],
                  foreground=[("selected", NAVY)])

    def view_rekam(self):
        self._header("Rekam Medis", "Isi data pemeriksaan awal & lihat riwayat rekam medis Anda")
        body = self._body()

        form_card = Card(body, "Formulir Pemeriksaan Awal", "📝")
        form_card.pack(fill="x", pady=(0, 20))

        grid = form_card.body
        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=1)

        tk.Label(grid, text="Keluhan *", bg=CARD_BG, fg=NAVY, font=(FONT, 9, "bold")).grid(
            row=0, column=0, columnspan=2, sticky="w")
        keluhan_txt = tk.Text(grid, height=3, font=(FONT, 10), relief="flat", bg=INPUT_BG,
                               highlightthickness=1, highlightbackground=BORDER,
                               highlightcolor=ACCENT)
        keluhan_txt.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(4, 12))

        f_usia = LabeledEntry(grid, "Usia", bg=CARD_BG, width=20)
        f_usia.grid(row=2, column=0, sticky="ew", padx=(0, 10))
        f_tensi = LabeledEntry(grid, "Tensi Darah (contoh: 120/80)", bg=CARD_BG, width=20)
        f_tensi.grid(row=2, column=1, sticky="ew")

        f_suhu = LabeledEntry(grid, "Suhu Tubuh (°C)", bg=CARD_BG, width=20)
        f_suhu.grid(row=3, column=0, sticky="ew", padx=(0, 10))
        f_detak = LabeledEntry(grid, "Detak Jantung (bpm)", bg=CARD_BG, width=20)
        f_detak.grid(row=3, column=1, sticky="ew")

        f_berat = LabeledEntry(grid, "Berat Badan (kg)", bg=CARD_BG, width=20)
        f_berat.grid(row=4, column=0, sticky="ew", padx=(0, 10))

        error_lbl = tk.Label(grid, text="", fg=DANGER_HOVER, bg=CARD_BG, font=(FONT, 9, "bold"))
        error_lbl.grid(row=5, column=0, columnspan=2, sticky="w", pady=(2, 8))

        def submit():
            keluhan = keluhan_txt.get("1.0", "end").strip()
            if not keluhan:
                error_lbl.config(text="Keluhan wajib diisi.")
                return
            try:
                if f_suhu.get():
                    float(f_suhu.get())
                if f_detak.get():
                    int(f_detak.get())
                if f_berat.get():
                    int(f_berat.get())
                if f_tensi.get() and "/" not in f_tensi.get():
                    raise ValueError
            except ValueError:
                error_lbl.config(text="Periksa kembali format angka tensi/suhu/detak/berat badan.")
                return

            kesimpulan = hitung_kesimpulan_awal(keluhan, f_suhu.get(), f_tensi.get(), f_detak.get())
            conn = get_conn()
            conn.execute(
                """INSERT INTO rekam_medis (pasien_id, pasien_name, keluhan, usia, tensi_darah,
                                             suhu_tubuh, detak_jantung, berat_badan,
                                             kesimpulan_awal, tanggal, status)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'menunggu')""",
                (self.user["id"], self.user["name"], keluhan,
                 int(f_usia.get()) if f_usia.get().isdigit() else self.user["age"],
                 f_tensi.get() or None,
                 float(f_suhu.get()) if f_suhu.get() else None,
                 int(f_detak.get()) if f_detak.get() else None,
                 int(f_berat.get()) if f_berat.get() else None,
                 kesimpulan, datetime.date.today().isoformat()),
            )
            conn.commit()
            conn.close()
            error_lbl.config(text="")
            keluhan_txt.delete("1.0", "end")
            for f in (f_usia, f_tensi, f_suhu, f_detak, f_berat):
                f.set("")
            messagebox.showinfo("Berhasil", "Rekam medis & data pemeriksaan awal berhasil dikirim ke Dokter!")
            self.go("rekam")

        PillButton(grid, "Kirim ke Dokter ➤", command=submit, kind="primary").grid(
            row=6, column=0, sticky="w", pady=(4, 0))

        tk.Label(body, text="🕘  Riwayat Rekam Medis", font=(FONT, 12, "bold"), bg=BG_APP,
                  fg=NAVY).pack(anchor="w", pady=(6, 10))

        conn = get_conn()
        riwayat = conn.execute(
            "SELECT * FROM rekam_medis WHERE pasien_id=? ORDER BY tanggal DESC, id DESC",
            (self.user["id"],),
        ).fetchall()
        conn.close()

        if not riwayat:
            tk.Label(body, text="Belum ada riwayat rekam medis.", bg=BG_APP, fg=TEXT_MUTED).pack(anchor="w")

        for r in riwayat:
            card = tk.Frame(body, bg=CARD_BG, highlightbackground=BORDER, highlightthickness=1)
            card.pack(fill="x", pady=6)
            top = tk.Frame(card, bg=CARD_BG)
            top.pack(fill="x", padx=18, pady=(14, 4))
            tk.Label(top, text=r["tanggal"], font=(FONT, 9, "bold"), bg=CARD_BG,
                      fg=NAVY).pack(side="left")
            badge(top, r["status"].capitalize(), status_key_for(r["status"])).pack(side="right")

            tk.Label(card, text=f"Keluhan: {r['keluhan']}", bg=CARD_BG, fg=TEXT_MAIN,
                      font=(FONT, 9), wraplength=760, justify="left").pack(anchor="w", padx=18)
            if r["kesimpulan_awal"]:
                tk.Label(card, text=f"Kesimpulan awal: {r['kesimpulan_awal']}", bg=CARD_BG,
                          fg=TEXT_MUTED, font=(FONT, 8), wraplength=760,
                          justify="left").pack(anchor="w", padx=18, pady=(3, 0))
            if r["diagnosa"]:
                tk.Label(card, text=f"Diagnosa Dokter: {r['diagnosa']}", bg=CARD_BG,
                          fg=NAVY, font=(FONT, 9, "bold"), wraplength=760,
                          justify="left").pack(anchor="w", padx=18, pady=(8, 0))
            if r["resep"]:
                tk.Label(card, text=f"Resep: {r['resep']}", bg=CARD_BG, fg=TEXT_MAIN,
                          font=(FONT, 9), wraplength=760, justify="left").pack(
                    anchor="w", padx=18, pady=(0, 8))

            bottom = tk.Frame(card, bg=CARD_BG)
            bottom.pack(fill="x", padx=18, pady=(6, 16))
            PillButton(bottom, "💊 Pesan Obat dari Resep Ini", small=True, kind="primary",
                       command=lambda rid=r["id"]: self._go_pesan_obat(rid)).pack(side="left")

    def _go_pesan_obat(self, rekam_medis_id):
        self._preselect_rekam_medis_id = rekam_medis_id
        self.go("obat")

    def view_obat(self):
        self._header("Pesan Obat", "Buat pesanan obat berdasarkan resep dari rekam medis Anda")
        body = self._body()

        conn = get_conn()
        rekam_list = conn.execute(
            "SELECT * FROM rekam_medis WHERE pasien_id=? ORDER BY tanggal DESC, id DESC",
            (self.user["id"],),
        ).fetchall()
        conn.close()

        if not rekam_list:
            tk.Label(body, text="Anda belum memiliki rekam medis. Isi rekam medis terlebih dahulu.",
                      bg=BG_APP, fg=TEXT_MUTED).pack(anchor="w", pady=20)
            return

        card = Card(body, "Formulir Pesanan Obat", "💊")
        card.pack(fill="x", pady=10)

        tk.Label(card.body, text="Pilih Rekam Medis", font=(FONT, 9, "bold"), bg=CARD_BG,
                  fg=NAVY).pack(anchor="w")

        options = {
            f"#{r['id']} — {r['tanggal']} — {(r['resep'] or 'Belum ada resep dari dokter')}": r["id"]
            for r in rekam_list
        }
        rm_var = tk.StringVar()
        preselect = getattr(self, "_preselect_rekam_medis_id", None)
        default_label = next((k for k, v in options.items() if v == preselect), list(options.keys())[0])
        rm_var.set(default_label)
        ttk.Combobox(card.body, textvariable=rm_var, values=list(options.keys()), state="readonly",
                     width=70, font=(FONT, 9)).pack(anchor="w", pady=(4, 14))

        f_alamat = LabeledEntry(card.body, "Alamat Pengiriman *", bg=CARD_BG, width=60)
        f_alamat.set(self.user["alamat"] or "")
        f_alamat.pack(anchor="w")

        preview_lbl = tk.Label(card.body, text="", bg=ACCENT_LIGHT, fg=ACCENT_HOVER,
                                font=(FONT, 9, "bold"), justify="left", wraplength=600, padx=14, pady=10)
        preview_lbl.pack(anchor="w", pady=(6, 0), fill="x")

        def update_preview(*_):
            rid = options[rm_var.get()]
            conn2 = get_conn()
            rm = conn2.execute("SELECT * FROM rekam_medis WHERE id=?", (rid,)).fetchone()
            conn2.close()
            resep = rm["resep"] or "Obat Umum"
            harga = hitung_harga_obat(resep)
            preview_lbl.config(
                text=f"Resep: {resep}\nEstimasi total (termasuk ongkir Rp{ONGKIR:,}): "
                     f"Rp{harga:,}".replace(",", "."))

        rm_var.trace_add("write", update_preview)
        update_preview()

        error_lbl = tk.Label(card.body, text="", fg=DANGER_HOVER, bg=CARD_BG, font=(FONT, 9, "bold"))
        error_lbl.pack(anchor="w", pady=(8, 0))

        def submit():
            if not f_alamat.get():
                error_lbl.config(text="Alamat pengiriman wajib diisi.")
                return
            rid = options[rm_var.get()]
            conn2 = get_conn()
            rm = conn2.execute("SELECT * FROM rekam_medis WHERE id=?", (rid,)).fetchone()
            resep = rm["resep"] or "Obat Umum"
            total = hitung_harga_obat(resep)
            conn2.execute(
                """INSERT INTO pesanan_obats (pasien_id, pasien_name, rekam_medis_id, resep,
                                               alamat_kirim, status, total_harga, created_at)
                   VALUES (?, ?, ?, ?, ?, 'menunggu_pembayaran', ?, ?)""",
                (self.user["id"], self.user["name"], rid, resep, f_alamat.get(), total,
                 datetime.datetime.now().isoformat()),
            )
            conn2.commit()
            conn2.close()
            self._preselect_rekam_medis_id = None
            messagebox.showinfo("Berhasil", "Pesanan obat berhasil dibuat! Silakan lakukan pembayaran.")
            self.go("riwayat_obat")

        PillButton(card.body, "Buat Pesanan ➤", command=submit, kind="primary").pack(
            anchor="w", pady=(16, 0))

    def view_riwayat_obat(self):
        self._header("Riwayat Pesanan Obat", "Pantau status pesanan obat Anda")
        body = self._body()

        conn = get_conn()
        pesanan = conn.execute(
            "SELECT * FROM pesanan_obats WHERE pasien_id=? ORDER BY created_at DESC",
            (self.user["id"],),
        ).fetchall()
        conn.close()

        if not pesanan:
            tk.Label(body, text="Belum ada pesanan obat.", bg=BG_APP, fg=TEXT_MUTED).pack(anchor="w", pady=20)
            return

        for p in pesanan:
            card = tk.Frame(body, bg=CARD_BG, highlightbackground=ACCENT, highlightthickness=1)
            left_bar = tk.Frame(card, bg=ACCENT, width=6)
            left_bar.pack(side="left", fill="y")
            content = tk.Frame(card, bg=CARD_BG)
            content.pack(side="left", fill="both", expand=True)
            card.pack(fill="x", pady=6)

            top = tk.Frame(content, bg=CARD_BG)
            top.pack(fill="x", padx=16, pady=(14, 4))
            tk.Label(top, text=f"Pesanan #{p['id']}", font=(FONT, 10, "bold"), bg=CARD_BG,
                      fg=NAVY).pack(side="left")
            status_label = STATUS_LABEL_PESANAN.get(p["status"], p["status"])
            badge(top, status_label, status_key_for(p["status"])).pack(side="right")

            tk.Label(content, text=f"Resep: {p['resep']}", bg=CARD_BG, fg=TEXT_MAIN,
                      font=(FONT, 9)).pack(anchor="w", padx=16)
            tk.Label(content, text=f"Alamat kirim: {p['alamat_kirim']}", bg=CARD_BG,
                      fg=TEXT_MUTED, font=(FONT, 8), wraplength=700, justify="left").pack(
                anchor="w", padx=16)
            harga_fmt = f"Rp{p['total_harga']:,}".replace(",", ".")
            tk.Label(content, text=f"Total: {harga_fmt}", bg=CARD_BG, font=(FONT, 10, "bold"),
                      fg=ACCENT).pack(anchor="w", padx=16, pady=(4, 10))

            if p["status"] == "menunggu_pembayaran":
                PillButton(content, "Konfirmasi Pembayaran", small=True, kind="primary",
                           command=lambda pid=p["id"]: self._bayar_pesanan(pid)).pack(
                    anchor="w", padx=16, pady=(0, 14))

    def _bayar_pesanan(self, pesanan_id):
        conn = get_conn()
        conn.execute("UPDATE pesanan_obats SET status='diproses' WHERE id=?", (pesanan_id,))
        conn.commit()
        conn.close()
        messagebox.showinfo("Pembayaran Dikonfirmasi", "Pembayaran diterima, pesanan sedang diproses.")
        self.go("riwayat_obat")

    def view_home_dokter(self):
        self._header(f"Selamat datang, Dr. {self.user['name']} 👋", "Ringkasan aktivitas praktik Anda")
        body = self._body()

        conn = get_conn()
        total_pasien = conn.execute(
            "SELECT COUNT(DISTINCT pasien_id) c FROM konsultasis WHERE dokter_id=?",
            (self.user["id"],)).fetchone()["c"]
        total_aktif = conn.execute(
            "SELECT COUNT(*) c FROM konsultasis WHERE dokter_id=? AND status='aktif'",
            (self.user["id"],)).fetchone()["c"]
        total_menunggu_rm = conn.execute(
            "SELECT COUNT(*) c FROM rekam_medis WHERE status='menunggu'").fetchone()["c"]
        conn.close()

        stats = tk.Frame(body, bg=BG_APP)
        stats.pack(fill="x", pady=(0, 10))
        for i in range(3):
            stats.columnconfigure(i, weight=1)
        self._stat_card(stats, "Total Pasien Dilayani", total_pasien, "👥").grid(row=0, column=0, sticky="ew", padx=(0, 10))
        self._stat_card(stats, "Sesi Chat Aktif", total_aktif, "💬").grid(row=0, column=1, sticky="ew", padx=10)
        self._stat_card(stats, "Rekam Medis Menunggu", total_menunggu_rm, "📋").grid(
            row=0, column=2, sticky="ew", padx=(10, 0))

    def view_chat_dokter(self):
        self._header("Sesi Chat Pasien", "Balas konsultasi dari pasien Anda")
        body = tk.Frame(self.content, bg=BG_APP)
        body.pack(fill="both", expand=True, padx=32, pady=(0, 20))
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)

        left = tk.Frame(body, bg=CARD_BG, width=280, highlightbackground=BORDER, highlightthickness=1)
        left.grid(row=0, column=0, sticky="ns", padx=(0, 14))
        left.grid_propagate(False)
        tk.Label(left, text="💬 Sesi Konsultasi", font=(FONT, 10, "bold"), bg=CARD_BG,
                  fg=NAVY).pack(anchor="w", padx=14, pady=(14, 8))

        conn = get_conn()
        sesi = conn.execute(
            "SELECT * FROM konsultasis WHERE dokter_id=? ORDER BY updated_at DESC",
            (self.user["id"],)).fetchall()
        conn.close()

        list_frame = tk.Frame(left, bg=CARD_BG)
        list_frame.pack(fill="both", expand=True, padx=8)
        if not sesi:
            tk.Label(list_frame, text="Belum ada sesi konsultasi.", bg=CARD_BG,
                      fg=TEXT_MUTED, font=(FONT, 9)).pack(pady=10)

        self._sesi_buttons = {}
        for s in sesi:
            status_txt = "🟢 Aktif" if s["status"] == "aktif" else "⚪ Selesai"
            btn = tk.Button(
                list_frame, anchor="w", justify="left", bg=INPUT_BG, relief="flat", cursor="hand2",
                padx=10, pady=8, bd=0, highlightthickness=1, highlightbackground=BORDER,
                text=f"{s['pasien_name']}\n{status_txt}",
                font=(FONT, 9, "bold"), fg=NAVY,
                command=lambda sid=s["id"]: self._open_chat_dokter(sid),
            )
            btn.pack(fill="x", pady=3)
            self._sesi_buttons[s["id"]] = btn

        self.chat_right_dokter = tk.Frame(body, bg=CARD_BG, highlightbackground=BORDER, highlightthickness=1)
        self.chat_right_dokter.grid(row=0, column=1, sticky="nsew")
        tk.Label(self.chat_right_dokter, text="💬  Pilih sesi konsultasi di sebelah kiri.",
                  bg=CARD_BG, fg=TEXT_MUTED, font=(FONT, 10)).pack(expand=True)

    def _open_chat_dokter(self, konsultasi_id):
        conn = get_conn()
        konsultasi = dict(conn.execute("SELECT * FROM konsultasis WHERE id=?", (konsultasi_id,)).fetchone())
        pesan_list = conn.execute(
            "SELECT * FROM pesan_chats WHERE konsultasi_id=? ORDER BY waktu", (konsultasi_id,)).fetchall()
        conn.close()

        for sid, btn in self._sesi_buttons.items():
            btn.config(bg=ACCENT if sid == konsultasi_id else INPUT_BG,
                       fg="white" if sid == konsultasi_id else NAVY)

        for w in self.chat_right_dokter.winfo_children():
            w.destroy()

        top = tk.Frame(self.chat_right_dokter, bg=CARD_BG)
        top.pack(fill="x", padx=16, pady=12)
        tk.Label(top, text=f"🧑 Pasien: {konsultasi['pasien_name']}", font=(FONT, 11, "bold"),
                  bg=CARD_BG, fg=NAVY).pack(side="left")
        if konsultasi["status"] == "aktif":
            PillButton(top, "Akhiri Konsultasi", small=True, kind="warning",
                       command=lambda: self._end_konsultasi_dokter(konsultasi_id)).pack(side="right")
        else:
            badge(top, "Selesai", "netral").pack(side="right")

        msg_frame = tk.Frame(self.chat_right_dokter, bg=INPUT_BG)
        msg_frame.pack(fill="both", expand=True, padx=16)
        canvas = tk.Canvas(msg_frame, bg=INPUT_BG, highlightthickness=0)
        scroll = ttk.Scrollbar(msg_frame, orient="vertical", command=canvas.yview)
        inner = tk.Frame(canvas, bg=INPUT_BG)
        inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=inner, anchor="nw", width=520)
        canvas.configure(yscrollcommand=scroll.set)
        canvas.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        for p in pesan_list:
            is_me = p["pengirim"] == "dokter"
            row = tk.Frame(inner, bg=INPUT_BG)
            row.pack(fill="x", pady=4, padx=6, anchor="e" if is_me else "w")
            bubble = tk.Label(row, text=p["pesan"], bg=(ACCENT if is_me else "white"),
                               fg=("white" if is_me else TEXT_MAIN), font=(FONT, 10),
                               wraplength=340, justify="left", padx=12, pady=8,
                               highlightbackground=BORDER, highlightthickness=(0 if is_me else 1))
            bubble.pack(side="right" if is_me else "left")

        canvas.update_idletasks()
        canvas.yview_moveto(1.0)

        bottom = tk.Frame(self.chat_right_dokter, bg=CARD_BG)
        bottom.pack(fill="x", padx=16, pady=12)
        msg_var = tk.StringVar()
        entry = tk.Entry(bottom, textvariable=msg_var, font=(FONT, 10), relief="flat",
                          bg=INPUT_BG, highlightthickness=1, highlightbackground=BORDER,
                          highlightcolor=ACCENT)
        entry.pack(side="left", fill="x", expand=True, ipady=7, padx=(0, 8))

        def send(_event=None):
            text = msg_var.get().strip()
            if not text or konsultasi["status"] != "aktif":
                return
            conn2 = get_conn()
            conn2.execute(
                """INSERT INTO pesan_chats (konsultasi_id, pengirim, pengirim_name, pesan, waktu)
                   VALUES (?, 'dokter', ?, ?, ?)""",
                (konsultasi_id, self.user["name"], text, datetime.datetime.now().isoformat()))
            conn2.execute("UPDATE konsultasis SET updated_at=? WHERE id=?",
                           (datetime.datetime.now().isoformat(), konsultasi_id))
            conn2.commit()
            conn2.close()
            msg_var.set("")
            self._open_chat_dokter(konsultasi_id)

        entry.bind("<Return>", send)
        PillButton(bottom, "Kirim ➤", command=send, kind="primary").pack(side="left")

    def _end_konsultasi_dokter(self, konsultasi_id):
        conn = get_conn()
        conn.execute("UPDATE konsultasis SET status='selesai' WHERE id=?", (konsultasi_id,))
        conn.commit()
        conn.close()
        self._open_chat_dokter(konsultasi_id)

    def view_jadwal_dokter(self):
        self._header("Jadwal Praktik", "Kelola jadwal praktik Anda")
        body = self._body()

        form = Card(body, "Tambah Jadwal Baru", "➕")
        form.pack(fill="x", pady=(0, 18))
        row = tk.Frame(form.body, bg=CARD_BG)
        row.pack(fill="x")

        f_tgl = LabeledEntry(row, "Tanggal (YYYY-MM-DD)", bg=CARD_BG, width=16)
        f_tgl.set(datetime.date.today().isoformat())
        f_tgl.pack(side="left", padx=(0, 10))
        f_mulai = LabeledEntry(row, "Jam Mulai", bg=CARD_BG, width=10)
        f_mulai.set("08:00")
        f_mulai.pack(side="left", padx=(0, 10))
        f_selesai = LabeledEntry(row, "Jam Selesai", bg=CARD_BG, width=10)
        f_selesai.set("12:00")
        f_selesai.pack(side="left", padx=(0, 10))
        f_kuota = LabeledEntry(row, "Kuota", bg=CARD_BG, width=8)
        f_kuota.set("10")
        f_kuota.pack(side="left", padx=(0, 10))
        f_ruang = LabeledEntry(row, "Ruangan", bg=CARD_BG, width=12)
        f_ruang.pack(side="left")

        def tambah():
            if not f_tgl.get():
                messagebox.showwarning("Data kurang", "Tanggal wajib diisi.")
                return
            conn = get_conn()
            conn.execute(
                """INSERT INTO jadwal_dokters (doctor_id, doctor_name, spesialis, tanggal,
                                                start_time, end_time, kuota, ruangan)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (self.user["id"], self.user["name"], self.user["spesialis"], f_tgl.get(),
                 f_mulai.get(), f_selesai.get(), int(f_kuota.get() or 10), f_ruang.get()))
            conn.commit()
            conn.close()
            self.go("jadwal_dokter")

        PillButton(form.body, "Tambah Jadwal", command=tambah, kind="primary").pack(
            anchor="w", pady=(12, 0))

        card2 = Card(body, "Jadwal Praktik Saya", "📅")
        card2.pack(fill="both", expand=True)

        self._setup_treeview_style()
        cols = ("tanggal", "jam", "ruangan", "kuota")
        tree = ttk.Treeview(card2.body, columns=cols, show="headings", height=12,
                             style="Medicare.Treeview")
        for c, h in zip(cols, ["Tanggal", "Jam", "Ruangan", "Kuota"]):
            tree.heading(c, text=h)
            tree.column(c, anchor="center", width=150)
        tree.pack(fill="both", expand=True)

        conn = get_conn()
        rows = conn.execute(
            "SELECT * FROM jadwal_dokters WHERE doctor_id=? ORDER BY tanggal", (self.user["id"],)
        ).fetchall()
        conn.close()
        for r in rows:
            tree.insert("", "end", values=(r["tanggal"], f"{r['start_time']}-{r['end_time']}",
                                             r["ruangan"] or "-", r["kuota"]))

    def view_rekam_dokter(self):
        self._header("Rekam Medis Pasien", "Isi diagnosa & resep untuk rekam medis yang menunggu")
        body = self._body()

        conn = get_conn()
        rows = conn.execute(
            "SELECT * FROM rekam_medis ORDER BY (status='menunggu') DESC, tanggal DESC"
        ).fetchall()
        conn.close()

        if not rows:
            tk.Label(body, text="Belum ada data rekam medis pasien.", bg=BG_APP, fg=TEXT_MUTED).pack(anchor="w")
            return

        for r in rows:
            card = tk.Frame(body, bg=CARD_BG, highlightbackground=BORDER, highlightthickness=1)
            card.pack(fill="x", pady=6)
            top = tk.Frame(card, bg=CARD_BG)
            top.pack(fill="x", padx=18, pady=(14, 4))
            tk.Label(top, text=f"🧑 {r['pasien_name']} — {r['tanggal']}", font=(FONT, 10, "bold"),
                      bg=CARD_BG, fg=NAVY).pack(side="left")
            badge(top, r["status"].capitalize(), status_key_for(r["status"])).pack(side="right")

            tk.Label(card, text=f"Keluhan: {r['keluhan']}", bg=CARD_BG, fg=TEXT_MAIN,
                      font=(FONT, 9), wraplength=760, justify="left").pack(anchor="w", padx=18)
            if r["kesimpulan_awal"]:
                tk.Label(card, text=f"Kesimpulan awal sistem: {r['kesimpulan_awal']}", bg=CARD_BG,
                          fg=TEXT_MUTED, font=(FONT, 8), wraplength=760, justify="left").pack(
                    anchor="w", padx=18, pady=(3, 8))

            if r["status"] == "selesai":
                tk.Label(card, text=f"Diagnosa: {r['diagnosa']}", bg=CARD_BG, fg=NAVY,
                          font=(FONT, 9, "bold")).pack(anchor="w", padx=18)
                tk.Label(card, text=f"Resep: {r['resep']}", bg=CARD_BG, fg=TEXT_MAIN,
                          font=(FONT, 9)).pack(anchor="w", padx=18, pady=(0, 14))
                continue

            diag_var = tk.StringVar()
            resep_var = tk.StringVar()
            row_form = tk.Frame(card, bg=CARD_BG)
            row_form.pack(fill="x", padx=18, pady=(4, 12))
            tk.Entry(row_form, textvariable=diag_var, font=(FONT, 9), width=30,
                      relief="flat", bg=INPUT_BG, highlightthickness=1,
                      highlightbackground=BORDER, highlightcolor=ACCENT).grid(
                row=0, column=0, padx=(0, 8), ipady=5)
            tk.Entry(row_form, textvariable=resep_var, font=(FONT, 9), width=30,
                      relief="flat", bg=INPUT_BG, highlightthickness=1,
                      highlightbackground=BORDER, highlightcolor=ACCENT).grid(
                row=0, column=1, padx=(0, 8), ipady=5)
            row_form.grid_columnconfigure(0, weight=1)
            row_form.grid_columnconfigure(1, weight=1)
            tk.Label(row_form, text="Diagnosa", bg=CARD_BG, fg=TEXT_MUTED, font=(FONT, 7, "bold")).grid(
                row=1, column=0, sticky="w")
            tk.Label(row_form, text="Resep (pisahkan dengan koma)", bg=CARD_BG, fg=TEXT_MUTED,
                      font=(FONT, 7, "bold")).grid(row=1, column=1, sticky="w")

            def simpan(rid=r["id"], dv=diag_var, rv=resep_var):
                if not dv.get().strip() or not rv.get().strip():
                    messagebox.showwarning("Data kurang", "Diagnosa dan resep wajib diisi.")
                    return
                conn2 = get_conn()
                conn2.execute(
                    "UPDATE rekam_medis SET diagnosa=?, resep=?, status='selesai' WHERE id=?",
                    (dv.get().strip(), rv.get().strip(), rid))
                conn2.commit()
                conn2.close()
                self.go("rekam_dokter")

            PillButton(card, "Simpan Diagnosa & Resep", small=True, kind="primary",
                       command=simpan).pack(anchor="w", padx=18, pady=(0, 16))

    def view_home_admin(self):
        self._header("Ringkasan Sistem", "Statistik keseluruhan MediCare")
        body = self._body()
        conn = get_conn()
        total_pasien = conn.execute("SELECT COUNT(*) c FROM users WHERE role='pasien'").fetchone()["c"]
        total_dokter = conn.execute("SELECT COUNT(*) c FROM users WHERE role='dokter'").fetchone()["c"]
        total_chat = conn.execute("SELECT COUNT(*) c FROM konsultasis").fetchone()["c"]
        total_pesanan = conn.execute("SELECT COUNT(*) c FROM pesanan_obats").fetchone()["c"]
        conn.close()

        stats = tk.Frame(body, bg=BG_APP)
        stats.pack(fill="x")
        for i in range(4):
            stats.columnconfigure(i, weight=1)
        self._stat_card(stats, "Total Pasien", total_pasien, "🧑").grid(row=0, column=0, sticky="ew", padx=(0, 10))
        self._stat_card(stats, "Total Dokter", total_dokter, "🩺").grid(row=0, column=1, sticky="ew", padx=10)
        self._stat_card(stats, "Sesi Konsultasi", total_chat, "💬").grid(row=0, column=2, sticky="ew", padx=10)
        self._stat_card(stats, "Pesanan Obat", total_pesanan, "💊").grid(row=0, column=3, sticky="ew", padx=(10, 0))

    def view_users_admin(self):
        self._header("Data Pengguna", "Seluruh akun terdaftar di sistem")
        body = self._body()
        card = Card(body, "Daftar Pengguna", "👥")
        card.pack(fill="both", expand=True)
        self._setup_treeview_style()
        cols = ("nama", "email", "role", "status")
        tree = ttk.Treeview(card.body, columns=cols, show="headings", height=18,
                             style="Medicare.Treeview")
        for c, h in zip(cols, ["Nama", "Email", "Role", "Status"]):
            tree.heading(c, text=h)
            tree.column(c, anchor="w", width=180)
        tree.pack(fill="both", expand=True)
        conn = get_conn()
        for u in conn.execute("SELECT * FROM users ORDER BY role, name"):
            tree.insert("", "end", values=(u["name"], u["email"], u["role"],
                                             "Aktif" if u["is_active"] else "Nonaktif"))
        conn.close()

    def view_obat_admin(self):
        self._header("Semua Pesanan Obat", "Pantau seluruh transaksi pesanan obat")
        body = self._body()
        card = Card(body, "Transaksi Pesanan Obat", "💊")
        card.pack(fill="both", expand=True)
        self._setup_treeview_style()
        cols = ("pasien", "resep", "total", "status", "tanggal")
        tree = ttk.Treeview(card.body, columns=cols, show="headings", height=18,
                             style="Medicare.Treeview")
        for c, h in zip(cols, ["Pasien", "Resep", "Total", "Status", "Tanggal"]):
            tree.heading(c, text=h)
            tree.column(c, anchor="w", width=170)
        tree.pack(fill="both", expand=True)
        conn = get_conn()
        for p in conn.execute("SELECT * FROM pesanan_obats ORDER BY created_at DESC"):
            harga_fmt = f"Rp{p['total_harga']:,}".replace(",", ".")
            tree.insert("", "end", values=(p["pasien_name"], p["resep"], harga_fmt,
                                             STATUS_LABEL_PESANAN.get(p["status"], p["status"]),
                                             p["created_at"][:10]))
        conn.close()


class MedicareApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("1180x740")
        self.minsize(1000, 640)
        self.configure(bg=BG_APP)
        self.current_user = None
        self._setup_style()

        self.container = tk.Frame(self, bg=BG_APP)
        self.container.pack(fill="both", expand=True)
        self.show_login()

    def _setup_style(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TCombobox", font=(FONT, 9))

    def clear(self):
        for w in self.container.winfo_children():
            w.destroy()

    def show_login(self):
        self.clear()
        self.current_user = None
        LoginFrame(self.container, self).pack(fill="both", expand=True)

    def show_register(self):
        self.clear()
        RegisterFrame(self.container, self).pack(fill="both", expand=True)

    def show_dashboard(self, user):
        self.clear()
        self.current_user = user
        DashboardFrame(self.container, self).pack(fill="both", expand=True)

    def logout(self):
        self.show_login()


def main():
    init_db()
    app = MedicareApp()
    app.mainloop()


if __name__ == "__main__":
    main()