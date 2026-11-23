"""koreografi.py — animasi siswa & siswi untuk film use case MEGURU B2 (Blender 5.2).

Dipanggil film.py:  info = koreografi.jalankan(sc, R, T, F)  ->  {"f_tuang": frame}
Semua waktu = detik (dikonversi lewat F). Dunia: meter, Z atas, mesin di titik asal
(muka depan y=-0.34). Tutup hopper & pintu ruang produk dianimasikan film.py (pintu_tutup):
tutup buka isi+3..+6 / tutup isi+15..+18; pintu buka panen+3..+6 / tutup panen+18..+21
(engsel kiri x=-0.30, ayun ke -Y: siapa pun di dalam radius ±0.6 m dari engsel minggir).
Jangkauan pergelangan aktor ±0.43 m dari bahu -> target rendah pakai bend().
"""
import math

from mathutils import Matrix, Vector

import aktor
import karakter

KEC = 1.0  # m/s jalan santai (langkah 0.55 m ≈ 13 frame)


def jalankan(sc, R, T, F):
    tokoh = karakter.load_characters(sc)
    a = tokoh["siswa"]          # laki-laki, 1.75 m
    b = tokoh["siswi"]          # perempuan, 1.60 m
    ker, ponsel, spool = R["keranjang"], R["ponsel"], R["spool"]

    D0, S0, M0 = T["datang"][0], T["isi"][0], T["mulai"][0]
    P0, U0, H0 = T["proses"][0], T["surya"][0], T["panen"][0]
    O0, O1 = T["outro"]

    pos = {}

    def jalan(ak, t0, ke, hadap=None):
        """walk lurus dengan durasi alami lalu (opsional) turn; kembalikan detik selesai."""
        t1 = t0 + max(0.8, math.dist(pos[ak.name], ke) / KEC + 0.3)
        ak.walk(F(t0), F(t1), ke)
        pos[ak.name] = ke
        if hadap is not None:
            if not isinstance(hadap, (int, float)):
                hadap = aktor.heading(ke, hadap)
            ak.turn(F(t1), F(t1 + 0.8), hadap)
            t1 += 0.8
        return t1

    # ── titik dunia ──
    TUTUP = (0.00, -0.32, 2.00)        # pegangan tutup hopper
    PINTU = (0.24, -0.37, 0.65)        # pegangan pintu ruang produk
    LAYAR = (-0.03, -0.35, 1.28)       # tombol Start
    MULUT = (0.00, 0.00, 1.86)
    TENGAH = (0.00, 0.00, 1.20)
    ATAS = (0.00, 0.00, 2.50)
    SPOOL = (0.00, -0.12, 0.68)
    MEJA_ATAS = (-1.25, -0.55, 0.62)   # tempat keranjang di meja
    KAMERA = (0.00, -5.00, 1.30)

    A_AWAL, A_MEJA, A_TUANG = (-3.40, -1.60), (-1.25, -0.90), (-0.15, -0.62)
    A_TEKAN, A_LIHAT = (-0.42, -0.70), (-0.80, -0.35)       # kiri layar / samping kiri mesin
    A_MINGGIR, A_TOS, A_OUTRO = (-0.80, -0.95), (-0.15, -0.95), (-0.35, -1.00)
    B_AWAL, B_MESIN, B_LIHAT = (2.60, -1.40), (0.75, -0.85), (0.85, -0.40)  # B_LIHAT: samping kanan
    B_PINTU, B_SPOOL, B_TOS, B_OUTRO = (0.46, -0.70), (0.12, -0.62), (0.40, -0.95), (0.30, -1.00)

    f_tuang = F(S0 + 9.0)

    # ══════════════════════ SISWA ══════════════════════
    pos[a.name] = A_AWAL
    a.place(1, A_AWAL, aktor.heading(A_AWAL, A_MEJA))
    a.idle(1, F(D0 + 3.0))
    # datang: ke meja, ambil keranjang, bawa ke depan mesin
    t = jalan(a, D0 + 3.0, A_MEJA, 90.0)
    a.bend(F(t), F(t + 3.4), pitch_deg=40.0, drop=0.15)
    t_ambil = t + 1.6
    hb = 1.02 * a.k

    def tinggi(f):   # keranjang diangkat ke mulut hopper saat menuang
        return hb + (1.72 - hb) * aktor.envelope(f, f_tuang - 32, f_tuang + 64, 24, 24)
    t = jalan(a, t + 3.6, A_TUANG, 90.0)
    a.idle(F(t), F(S0 + 2.2))
    # isi: tangan kiri mengangkat pegangan tutup (tutup lalu membuka sendiri isi+3..+6)
    a.reach(F(S0 + 2.4), F(S0 + 3.0), "L", TUTUP, hold_until=F(S0 + 3.8), grip=0.7)
    # tuang di f_tuang, lalu keranjang dikembalikan ke meja
    t = jalan(a, S0 + 13.0, A_MEJA, 90.0)
    a.bend(F(t + 0.4), F(t + 3.4), pitch_deg=40.0, drop=0.15)
    t_taruh = t + 2.4
    a.carry(F(t_ambil), F(t_taruh), ker, put_at=MEJA_ATAS, height=tinggi, forward=0.30, ramp=20)
    t = jalan(a, t + 3.6, A_TEKAN, LAYAR[:2])
    a.idle(F(t), F(P0 + 2.0))
    # mulai: tekan Start (kedua tekanan jatuh di shot close-up layar 64–75 dtk)
    a.press(F(M0 + 9.5), "R", LAYAR, normal=(0.0, -1.0, 0.0), approach=10)
    a.press(F(M0 + 13.0), "R", LAYAR, normal=(0.0, -1.0, 0.0), approach=10)
    # proses: ke samping kiri mesin agar kasing transparan terlihat (shot 75–110 dtk)
    t = jalan(a, P0 + 2.0, A_LIHAT, (0.0, 0.0))
    a.idle(F(t), F(H0 - 4.5))
    # panen: menyingkir dari ayunan pintu, setelah pintu menutup maju untuk tos
    t = jalan(a, H0 - 4.5, A_MINGGIR, PINTU[:2])
    a.idle(F(t), F(H0 + 21.5))
    t = jalan(a, H0 + 21.5, A_TOS, 0.0)
    a.high_five(F(H0 + 24.0), b, hand="R", other_hand="L")
    t = jalan(a, H0 + 26.5, A_OUTRO, -90.0)
    a.wave(F(O0 + 4.0), F(O0 + 12.0), "R")
    a.idle(F(t), F(O1))
    # kepala
    a.look_at(F(D0 + 3.0), F(t_ambil + 1.0), MEJA_ATAS)
    a.look_at(F(t_ambil + 1.0), F(S0 + 2.0), (0.75, -0.85, 1.45))   # melihat siswi melambai
    a.look_at(F(S0 + 2.0), F(S0 + 7.0), TUTUP)
    a.look_at(F(S0 + 7.0), F(S0 + 12.5), MULUT)
    a.look_at(F(S0 + 13.0), F(S0 + 22.0), MEJA_ATAS)
    a.look_at(F(S0 + 22.0), F(M0 + 16.0), LAYAR)
    a.nod(F(M0 + 17.0))
    a.look_at(F(M0 + 18.0), F(P0 + 14.0), TENGAH)
    a.look_at(F(P0 + 14.0), F(P0 + 30.0), (B_LIHAT[0], B_LIHAT[1], 1.35))
    a.nod(F(P0 + 27.0))
    a.look_at(F(P0 + 30.0), F(U0 + 1.0), TENGAH)
    a.look_at(F(U0 + 1.0), F(U0 + 18.0), ATAS)
    a.talk(F(U0 + 4.0), F(U0 + 9.0))
    a.look_at(F(H0 - 1.0), F(H0 + 21.0), (0.10, -0.40, 0.75))
    a.look_at(F(H0 + 21.0), F(O0 - 1.0), (B_TOS[0], B_TOS[1], 1.40))
    a.look_at(F(O0 - 1.0), F(O1), KAMERA)

    # ══════════════════════ SISWI ══════════════════════
    pos[b.name] = B_AWAL
    b.place(1, B_AWAL, aktor.heading(B_AWAL, B_MESIN))
    b.idle(1, F(D0 + 5.0))
    # ponsel di tangan kiri sejak awal (telapak), disimpan ke saku sebelum panen
    b.hold(1, F(P0 + 30.4), ponsel, "L", offset=Matrix.Translation(b.palm_off["L"]))
    # datang: masuk dari kanan, melambai ke siswa di meja
    t = jalan(b, D0 + 5.0, B_MESIN, A_MEJA)
    b.wave(F(t + 0.3), F(t + 6.3), "R")
    b.turn(F(t + 6.8), F(t + 7.8), aktor.heading(B_MESIN, (0.0, 0.0)))
    b.idle(F(t + 7.8), F(P0 + 2.5))
    b.talk(F(S0 + 11.0), F(S0 + 17.0), intensity=0.8)
    # proses: ke samping kanan mesin, cek aplikasi di ponsel, cerita ke siswa, simpan ponsel
    hadap_b = aktor.heading(B_LIHAT, (0.0, -0.45))
    t = jalan(b, P0 + 2.5, B_LIHAT, hadap_b)
    b.idle(F(t), F(H0 - 1.0))
    fac = math.radians(hadap_b)
    depan = Vector(B_LIHAT) + Vector((math.cos(fac), math.sin(fac))) * 0.26
    LIHAT_PONSEL = (depan.x + 0.06 * math.sin(fac), depan.y - 0.06 * math.cos(fac), 1.12)
    SAKU = (B_LIHAT[0] - 0.16 * math.sin(fac), B_LIHAT[1] + 0.16 * math.cos(fac), 0.82)   # sisi kiri
    b.reach(F(P0 + 14.0), F(P0 + 15.5), "L", LIHAT_PONSEL, hold_until=F(P0 + 24.0), palm="in", grip=0.6)
    b.talk(F(P0 + 25.0), F(P0 + 29.0), intensity=0.8)
    b.reach(F(P0 + 29.5), F(P0 + 30.3), "L", SAKU, hold_until=F(P0 + 30.8), palm="in", grip=0.5)
    for o in [ponsel] + list(ponsel.children_recursive):
        for f, h in ((1, False), (F(P0 + 30.4), True)):
            o.hide_render = h
            o.keyframe_insert("hide_render", frame=f)
            o.hide_viewport = h
            o.keyframe_insert("hide_viewport", frame=f)
    # panen: di kanan pintu (di luar ayunan daun pintu), tarik pegangan, ambil spool
    t = jalan(b, H0 - 1.0, B_PINTU, PINTU[:2])
    b.bend(F(H0 + 2.0), F(H0 + 4.4), pitch_deg=40.0, drop=0.25)
    b.reach(F(H0 + 2.5), F(H0 + 3.0), "R", PINTU, hold_until=F(H0 + 3.6), grip=0.7)
    t = jalan(b, H0 + 5.0, B_SPOOL, 90.0)
    b.bend(F(t), F(t + 4.0), pitch_deg=45.0, drop=0.30)
    b.reach(F(t + 0.8), F(t + 2.0), "R", SPOOL, hold_until=F(t + 2.6), palm="in", grip=0.85)
    b.hold(F(t + 2.0), F(O1), spool, "R")
    t_spool = t + 2.0
    t = jalan(b, H0 + 14.0, B_TOS, A_TOS)          # keluar dari ayunan pintu sebelum menutup
    b.idle(F(t), F(H0 + 26.5))
    t = jalan(b, H0 + 26.5, B_OUTRO, -90.0)
    b.idle(F(t), F(O1))
    # outro: tunjukkan spool ke kamera, melambai
    b.reach(F(O0 + 1.0), F(O0 + 2.5), "R", (B_OUTRO[0] - 0.05, B_OUTRO[1] - 0.30, 1.12),
            hold_until=F(O0 + 13.0), palm="in", grip=0.85)
    b.wave(F(O0 + 4.5), F(O0 + 12.5), "L")
    # kepala
    b.look_at(F(D0 + 5.0), F(D0 + 18.0), (-1.25, -0.80, 1.40))
    b.look_at(F(D0 + 18.0), F(S0 + 9.0), MULUT)
    b.look_at(F(S0 + 9.0), F(S0 + 18.0), (A_TUANG[0], A_TUANG[1], 1.55))
    b.look_at(F(S0 + 18.0), F(M0 + 16.0), LAYAR)
    b.nod(F(M0 + 14.0))
    b.look_at(F(M0 + 16.0), F(P0 + 14.0), TENGAH)
    b.look_at(F(P0 + 14.5), F(P0 + 24.0), LIHAT_PONSEL)
    b.look_at(F(P0 + 24.5), F(P0 + 30.0), (A_LIHAT[0], A_LIHAT[1], 1.55))
    b.look_at(F(P0 + 30.0), F(U0 + 1.0), TENGAH)
    b.look_at(F(U0 + 1.0), F(U0 + 18.0), ATAS)
    b.talk(F(U0 + 10.0), F(U0 + 16.0), intensity=0.9)
    b.look_at(F(H0 - 1.0), F(H0 + 14.0), SPOOL)
    b.look_at(F(H0 + 15.0), F(O0 - 1.0), (A_TOS[0], A_TOS[1], 1.55))
    b.look_at(F(O0 - 1.0), F(O1), KAMERA)

    aktor.bake(a, b, frame_start=1, frame_end=F(180))

    print("[koreo] f_tuang", f_tuang, "| tutup", F(S0 + 3), "-", F(S0 + 18),
          "| tekan", F(M0 + 9.5), F(M0 + 13), "| pintu", F(H0 + 3),
          "| spool", F(t_spool), "| tos", F(H0 + 24))
    return {"f_tuang": f_tuang}
