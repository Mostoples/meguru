"""
aktor.py — API animasi sederhana untuk karakter Rigify (siswa / siswi) film use case MEGURU.

Semua koordinat DUNIA: meter, Z ke atas. Arah hadap (facing_deg) = sudut arah depan
karakter di bidang XY, derajat berlawanan jarum jam dari +X (0 = menghadap +X,
90 = +Y, -90 = -Y / pose rest Rigify). Pakai heading(dari_xy, ke_xy) untuk menghitungnya.

Cara kerja: setiap metode MENCATAT aksi pada linimasa; tidak ada yang dikey sampai
bake(...) dipanggil. bake() mengevaluasi semua lapisan per frame lalu menulis keyframe
Bezier (auto-clamped) ke kontrol Rigify: torso, hips, chest, neck, head,
foot_ik.L/R, hand_ik.L/R (IK, IK_FK=0, IK stretch=0, parent=root) dan ruas jari.
Prop (carry/hold/handover) juga dikey per frame. Panggil metode lokomosi
(place/walk/turn) berurutan sesuai waktu; lapisan lain (tangan, kepala, idle)
boleh dalam urutan apa pun.

Lapisan:
  lokomosi  : place, walk, turn          -> posisi tubuh + kaki tertanam (tanpa sliding)
  tangan    : reach, press, wave, talk, carry, hold, handover, high_five
  kepala    : look_at, nod, talk
  tubuh     : idle (napas selalu aktif, idle menambah geser berat badan & kepala)

API (f = frame, xy = (x, y), xyz = (x, y, z)):
  Aktor(name, rig)
  place(f, pos_xy, facing_deg)
  walk(f0, f1, end_xy, start_xy=None, via=None, step=0.55)
  turn(f0, f1, facing_deg)
  reach(f0, f1, hand, target_xyz, hold_until=None, palm='down', grip=0.55)
  press(f, hand, target_xyz, normal=None, approach=12)
  wave(f0, f1, hand='R')
  talk(f0, f1, intensity=1.0)          (alias gesture)
  look_at(f0, f1, target_xyz, blend=8)
  nod(f, depth_deg=12)
  idle(f0, f1, amount=1.0)
  bend(f0, f1, pitch_deg=25, drop=0.10)   (membungkuk/jongkok, ambil benda rendah)
  carry(f0, f1, obj, put_at=None, height=None, forward=0.32, ramp=12)
  hold(f0, f1, obj, hand)
  handover(f, other, obj, hand='R', other_hand='R', hold_after=48)
  high_five(f, other, hand='R', other_hand='L')
  hand_pos(f, hand) -> Vector dunia (setelah bake/evaluasi)
  bake(*aktors, frame_start=None, frame_end=None)   (fungsi modul)

Contoh (di dalam Blender):
    import sys; sys.path.append(r"C:/Users/mosto/Desktop/meguru/cad/blender/usecase")
    import karakter, aktor
    tokoh = karakter.load_characters(bpy.context.scene)
    a, b = tokoh["siswa"], tokoh["siswi"]
    a.place(1, (-3, 0), 0)                 # masuk dari kiri, menghadap +X
    a.walk(1, 72, (-0.6, 0))
    a.press(90, "R", (0.0, 0.0, 1.05))     # ujung telunjuk menekan titik ini
    a.idle(100, 144)
    b.place(1, (1.5, -1.0), 180)
    b.wave(20, 60, "R"); b.walk(60, 120, (0.6, -0.8)); b.look_at(120, 144, (0, 0, 1.4))
    aktor.bake(a, b)

Batasan: jalur walk berupa garis lurus/polyline (belok tajam -> pakai turn dulu);
target tangan di luar jangkauan dipotong ke jangkauan lengan (peringatan dicetak);
tidak ada deteksi tabrakan antar karakter/prop.
"""
import math

import bpy
from mathutils import Matrix, Quaternion, Vector

try:
    from bpy_extras import anim_utils
except Exception:  # pragma: no cover
    anim_utils = None

FINGERS = ("f_index", "f_middle", "f_ring", "f_pinky")
REST_FACING = -90.0  # pose rest Rigify menghadap -Y


# ───────────────────────────── matematika kecil ─────────────────────────────
def heading(from_xy, to_xy):
    """facing_deg dari titik from_xy menghadap ke to_xy."""
    return math.degrees(math.atan2(to_xy[1] - from_xy[1], to_xy[0] - from_xy[0]))


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def smoother(t):
    t = min(1.0, max(0.0, t))
    return t * t * t * (t * (6 * t - 15) + 10)


def lerp(a, b, t):
    return a + (b - a) * t


def ang_lerp(a, b, t):
    d = (b - a + 180.0) % 360.0 - 180.0
    return a + d * t


def envelope(f, f0, f1, ramp_in, ramp_out=None):
    """0 sebelum f0, naik halus selama ramp_in, 1, lalu turun selama ramp_out sebelum f1."""
    ramp_out = ramp_in if ramp_out is None else ramp_out
    if f <= f0 or f >= f1:
        return 0.0
    a = smooth((f - f0) / ramp_in) if ramp_in > 0 else 1.0
    b = smooth((f1 - f) / ramp_out) if ramp_out > 0 else 1.0
    return min(a, b)


def noise(t, seed):
    """Derau halus deterministik (jumlah sinus) dalam rentang kira-kira [-1, 1]."""
    s = seed * 12.9898
    return (math.sin(t * 0.83 + s) * 0.5 + math.sin(t * 1.71 + s * 1.7) * 0.3 +
            math.sin(t * 3.13 + s * 2.3) * 0.2)


def rot_z(deg):
    return Matrix.Rotation(math.radians(deg), 4, "Z")


def frame_matrix(x, y, facing, z=0.0):
    """Matriks 'rangka tubuh' dunia: memetakan ruang rest rig (hadap -Y, pusat di 0) ke dunia."""
    return Matrix.Translation((x, y, z)) @ rot_z(facing - REST_FACING)


def basis_from_axes(y_axis, palm_dir, palm_sign):
    """Rotasi 3x3 dengan sumbu lokal Y = y_axis dan sumbu lokal (palm_sign*X) = palm_dir."""
    y = Vector(y_axis).normalized()
    p = Vector(palm_dir)
    p = (p - y * p.dot(y))
    if p.length < 1e-6:
        p = y.orthogonal()
    p.normalize()
    x = p * palm_sign
    z = x.cross(y)
    m = Matrix((x, y, z)).transposed()
    return m


# ───────────────────────────── kelas Aktor ─────────────────────────────
class Aktor:
    """Satu karakter Rigify. rig = objek armature hasil rigify_generate."""

    def __init__(self, name, rig):
        self.name = name
        self.rig = rig
        b = rig.data.bones
        self.rest = {n: b[n].matrix_local.copy() for n in b.keys()}
        self.loco = []          # segmen lokomosi berurutan
        self.hand_acts = {"L": [], "R": []}
        self.head_acts = []
        self.body_acts = []
        self.props = []         # (f0, f1, obj, fn(f)->Matrix dunia)
        self._cache = {}
        self.state0 = (0.0, 0.0, REST_FACING)
        # ukuran tubuh dari rest
        self.hip_z = b["torso"].head_local.z
        self.k = self.hip_z / 0.927           # skala relatif terhadap siswa
        self.shoulder = {s: b["ORG-upper_arm." + s].head_local.copy() for s in "LR"}
        self.arm_len = {s: b["ORG-upper_arm." + s].length + b["ORG-forearm." + s].length for s in "LR"}
        self.head_pos = b["head"].head_local.copy()
        self.eye_z = b["head"].head_local.z + 0.6 * b["head"].length
        self.side = {"L": 1.0, "R": -1.0}     # +X = kiri karakter pada rest
        self.palm_sign, self.tip_off, self.palm_off = {}, {}, {}
        for s in "LR":
            H = self.rest["hand_ik." + s]
            X = H.to_3x3().col[0]
            self.palm_sign[s] = 1.0 if X.z < 0 else -1.0  # telapak menghadap bawah saat A-pose
            Hi = H.inverted()
            tip = b["ORG-f_index.03." + s].tail_local
            self.tip_off[s] = Hi @ tip
            pc = (b["ORG-palm.02." + s].head_local + b["ORG-palm.03." + s].tail_local) * 0.5
            n = H.to_3x3().col[0] * self.palm_sign[s]
            self.palm_off[s] = Hi @ (pc + n * 0.025 * self.k)
        self._setup_rig()

    # ── persiapan rig ──
    def _setup_rig(self):
        P = self.rig.pose.bones
        for s in "LR":
            for n in ("upper_arm_parent.", "thigh_parent."):
                pb = P.get(n + s)
                if pb is None:
                    continue
                for key, val in (("IK_FK", 0.0), ("IK_Stretch", 0.0), ("IK_parent", 1), ("pole_vector", False)):
                    if key in pb.keys():
                        pb[key] = val
        if "torso" in P and "torso_parent" in P["torso"].keys():
            P["torso"]["torso_parent"] = 1
        if "torso" in P:
            P["torso"]["neck_follow"] = 0.5
            P["torso"]["head_follow"] = 0.0

    # ═════════════════════ LOKOMOSI ═════════════════════
    def place(self, frame, pos, facing_deg):
        """Letakkan karakter berdiri di pos (x, y) menghadap facing_deg mulai frame (lompat instan)."""
        st = (float(pos[0]), float(pos[1]), float(facing_deg))
        if not self.loco:
            self.state0 = st
        self.loco.append(dict(kind="place", f0=frame, f1=frame, end=st))
        self._cache.clear()
        return self

    def _end_state(self):
        if not self.loco:
            return self.state0
        return self.loco[-1]["end"]

    def walk(self, f0, f1, end_xy, start_xy=None, via=None, step=0.55):
        """Jalan dari posisi sekarang (atau start_xy) ke end_xy selama f0..f1.
        via: daftar titik antara (polyline). step: panjang langkah (m), disesuaikan agar pas.
        Kaki tertanam di tanah, pinggul naik-turun, lengan berayun berlawanan."""
        x0, y0, fac0 = self._end_state()
        if start_xy is not None:
            x0, y0 = start_xy
        pts = [Vector((x0, y0))] + [Vector(p[:2]) for p in (via or [])] + [Vector(end_xy[:2])]
        segs, total = [], 0.0
        for a, b in zip(pts, pts[1:]):
            d = (b - a).length
            if d > 1e-6:
                segs.append((a, b, total, d))
                total += d
        if total < 0.05:
            return self
        step = step * self.k
        n = max(1, round(total / step))
        L = total / n
        T = float(f1 - f0)
        ts = T / (n + 1)
        if ts > 20 or ts < 8:
            print(f"[aktor] {self.name}.walk: {ts:.1f} frame/langkah (alami ~11-14); sesuaikan durasi/jarak")

        def path(d):
            d = min(max(d, 0.0), total)
            for a, b, s0, dl in segs:
                if d <= s0 + dl + 1e-9:
                    u = (d - s0) / dl
                    v = b - a
                    return a.lerp(b, u), math.degrees(math.atan2(v.y, v.x))
            a, b, s0, dl = segs[-1]
            v = b - a
            return b.copy(), math.degrees(math.atan2(v.y, v.x))

        # kaki pertama: sisi berlawanan dari arah belok pertama -> pakai kanan default
        first = "R"
        other = "L"
        # jejak: daftar (frame_mulai, frame_selesai, sisi, d_tujuan)
        steps = []
        for k in range(1, n + 2):
            side = first if k % 2 == 1 else other
            d_to = min(k * L, total)
            s_beg = f0 + (k - 1) * ts + 0.12 * ts
            s_end = f0 + k * ts
            steps.append((s_beg, s_end, side, d_to))
        end_fac = path(total)[1]
        self.loco.append(dict(kind="walk", f0=f0, f1=f1, start=(x0, y0, fac0),
                              end=(pts[-1].x, pts[-1].y, end_fac), path=path, total=total,
                              steps=steps, ts=ts, L=L))
        self._cache.clear()
        return self

    def turn(self, f0, f1, facing_deg):
        """Berbalik di tempat ke facing_deg dengan dua langkah kecil (kaki diangkat bergantian)."""
        x, y, fac = self._end_state()
        self.loco.append(dict(kind="turn", f0=f0, f1=f1, start=(x, y, fac), end=(x, y, float(facing_deg))))
        self._cache.clear()
        return self

    def _loco_eval(self, f):
        """-> dict body=(x,y,fac), feet={s:(x,y,fac,lift,pitch)}, bob, sway, twist, arm={s:fwd}, move."""
        seg = None
        prev_end = self.state0
        for s in self.loco:
            if f < s["f0"]:
                break
            seg = s
            if f >= s["f1"]:
                prev_end = s["end"]
                seg = None
            else:
                break
        out = dict(bob=0.0, sway=0.0, twist=0.0, arm={"L": 0.0, "R": 0.0}, move=0.0)
        if seg is None:
            x, y, fac = prev_end
            out["body"] = (x, y, fac)
            out["feet"] = {s: (x, y, fac, 0.0, 0.0) for s in "LR"}
            return out
        if seg["kind"] == "walk":
            return self._walk_eval(seg, f, out)
        return self._turn_eval(seg, f, out)

    def _walk_foot_d(self, seg, side, f):
        """Jarak sepanjang jalur untuk kaki 'side' pada frame f, + fase ayun (u atau None)."""
        d = 0.0
        prev = 0.0
        for (b, e, s, dto) in seg["steps"]:
            if s != side:
                continue
            if f >= e:
                prev = dto
                d = dto
                continue
            if f > b:
                u = (f - b) / (e - b)
                return lerp(prev, dto, smoother(u)), u, prev, dto
            return prev, None, prev, prev
        return d, None, d, d

    def _walk_eval(self, seg, f, out):
        path, total, ts = seg["path"], seg["total"], seg["ts"]
        x0, y0, fac0 = seg["start"]
        feet, ds, swing = {}, {}, {}
        for s in "LR":
            d, u, dprev, dto = self._walk_foot_d(seg, s, f)
            ds[s] = d
            swing[s] = u
            p, fac = path(d)
            # kaki yang belum melangkah tetap pada arah awal
            if d <= 1e-6 and u is None:
                fac = fac0
            elif u is not None and dprev <= 1e-6:
                fac = ang_lerp(fac0, path(dto)[1], smoother(u))
            lift, pitch = 0.0, 0.0
            if u is not None and dto - dprev > 1e-4:
                h = 0.075 * self.k * min(1.0, (dto - dprev) / (0.6 * seg["L"]))
                lift = h * math.sin(math.pi * u) ** 1.2
                # jari kaki turun sedikit setelah angkat, tumit duluan saat mendarat
                pitch = 14.0 * math.sin(2 * math.pi * u) * math.sin(math.pi * u)
            feet[s] = (p.x, p.y, fac, lift, pitch)
        # pusat tubuh: rata-rata kaki, dihaluskan (rata-rata bergerak +-ts/2)
        acc, nsm = 0.0, 7
        for i in range(nsm):
            ff = f + (i / (nsm - 1) - 0.5) * ts
            ff = min(max(ff, seg["f0"]), seg["f1"])
            acc += 0.5 * (self._walk_foot_d(seg, "L", ff)[0] + self._walk_foot_d(seg, "R", ff)[0])
        db = acc / nsm
        pb, facb = path(db)
        # arah tubuh: transisi dari arah awal selama langkah pertama
        first_end = seg["steps"][0][1]
        if f < first_end:
            facb = ang_lerp(fac0, facb, smooth((f - seg["f0"]) / max(1.0, first_end - seg["f0"])))
        env = envelope(f, seg["f0"], seg["f1"], ts * 0.8, ts * 0.8)
        sw_side, sw_u = None, None
        for s in "LR":
            if swing[s] is not None:
                sw_side, sw_u = s, swing[s]
        bob, sway, twist = 0.0, 0.0, 0.0
        if sw_side:
            stance = "R" if sw_side == "L" else "L"
            bob = 0.022 * self.k * (math.sin(math.pi * sw_u) - 0.5)
            sway = 0.014 * self.k * self.side[stance] * math.sin(math.pi * sw_u)
            twist = 4.0 * self.side[sw_side] * math.cos(math.pi * sw_u)
        out["bob"] = (bob - 0.018 * self.k) * env
        out["sway"] = sway * env
        out["twist"] = twist * env
        for s in "LR":
            out["arm"][s] = -0.42 * (ds[s] - db) / self.k * env
        out["move"] = env
        out["body"] = (pb.x, pb.y, facb)
        out["feet"] = feet
        return out

    def _turn_eval(self, seg, f, out):
        x, y, fa = seg["start"]
        fb = seg["end"][2]
        t = (f - seg["f0"]) / max(1.0, seg["f1"] - seg["f0"])
        dlt = (fb - fa + 180.0) % 360.0 - 180.0
        lead = "L" if dlt > 0 else "R"
        trail = "R" if lead == "L" else "L"
        fac = ang_lerp(fa, fb, smooth(t))
        feet = {}
        for s, (a, b) in ((lead, (0.0, 0.58)), (trail, (0.42, 1.0))):
            u = (t - a) / (b - a)
            if u <= 0:
                feet[s] = (x, y, fa, 0.0, 0.0)
            elif u >= 1:
                feet[s] = (x, y, fb, 0.0, 0.0)
            else:
                feet[s] = (x, y, ang_lerp(fa, fb, smoother(u)), 0.045 * self.k * math.sin(math.pi * u), 0.0)
        out["body"] = (x, y, fac)
        out["feet"] = feet
        e = math.sin(math.pi * t)
        out["bob"] = -0.012 * self.k * e
        out["move"] = 0.5 * e
        return out

    # ═════════════════════ TANGAN ═════════════════════
    def _hand_act(self, hand, f0, f1, fn, ramp_in=10, ramp_out=10, kind="hand"):
        self.hand_acts[hand].append(dict(f0=f0, f1=f1, fn=fn, ri=ramp_in, ro=ramp_out, kind=kind))
        self._cache.clear()

    def _clamp_reach(self, f, hand, wrist):
        """Potong posisi pergelangan agar dalam jangkauan lengan (dunia)."""
        sh = self.shoulder_world(f, hand)
        v = wrist - sh
        lim = self.arm_len[hand] * 0.97
        if v.length > lim:
            if v.length > lim + 0.06:
                print(f"[aktor] {self.name}: target tangan {hand} di f{f:.0f} di luar jangkauan "
                      f"({v.length:.2f} m > {lim:.2f} m); dipotong")
            return sh + v.normalized() * lim
        return wrist

    def reach(self, f0, f1, hand, target_xyz, hold_until=None, palm="down", grip=0.55):
        """Tangan (IK) bergerak f0->f1 sehingga pusat telapak di target_xyz, jari menggenggam
        (grip 0..1) saat kontak, ditahan sampai hold_until (default f1+6), lalu kembali dengan
        durasi yang sama. palm: 'down' | 'in' | 'fwd' | vektor arah normal telapak (dunia)."""
        hold_until = f1 + 6 if hold_until is None else hold_until
        tgt = Vector(target_xyz)
        dur = max(4, f1 - f0)

        def fn(f, st):
            sh = self.shoulder_world(f, hand)
            d = (tgt - sh)
            d.z *= 0.6
            fwd_b = self.body_fwd(f)
            pd = self._palm_vec(palm, hand, f)
            fing = (d.normalized() * 0.7 + fwd_b * 0.3).normalized()
            R = basis_from_axes(fing, pd, self.palm_sign[hand])
            wrist = tgt - R @ self.palm_off[hand]
            wrist = self._clamp_reach(f, hand, wrist)
            c = grip * smooth((f - (f1 - 4)) / 4.0) if f < hold_until else grip * (1 - smooth((f - hold_until) / 5.0))
            return wrist, R, dict(curl=0.12 + c, thumb=0.1 + 0.8 * c)

        self._hand_act(hand, f0, hold_until + dur, fn, ramp_in=dur, ramp_out=dur, kind="reach")
        return self

    def press(self, frame, hand, target_xyz, normal=None, approach=12):
        """Tekan tombol: ujung telunjuk mendekat, menekan 1 cm ke dalam pada 'frame', lalu mundur.
        normal: arah keluar permukaan tombol (default dari tombol ke bahu)."""
        tgt = Vector(target_xyz)

        def fn(f, st):
            sh = self.shoulder_world(f, hand)
            n = Vector(normal).normalized() if normal is not None else (sh - tgt).normalized()
            pre = tgt + n * 0.06
            push = tgt - n * 0.01
            if f <= frame - 4:
                p = pre
            elif f <= frame:
                p = pre.lerp(push, smooth((f - (frame - 4)) / 4.0))
            elif f <= frame + 4:
                p = push.lerp(pre, smooth((f - frame) / 4.0))
            else:
                p = pre
            down = Vector((0, 0, -1))
            R = basis_from_axes(-n, down, self.palm_sign[hand])
            wrist = p - R @ self.tip_off[hand]
            wrist = self._clamp_reach(f, hand, wrist)
            return wrist, R, dict(curl=0.85, thumb=0.6, point=True)

        self._hand_act(hand, frame - approach - 4, frame + approach + 4, fn,
                       ramp_in=approach, ramp_out=approach, kind="press")
        return self

    def wave(self, f0, f1, hand="R"):
        """Melambai: tangan naik di samping kepala, telapak ke depan, berayun ~1.8 Hz."""
        def fn(f, st):
            s = self.side[hand]
            Mb = self.body_matrix(f)
            R3 = Mb.to_3x3()
            sh = self.shoulder_world(f, hand)
            ph = math.sin((f - f0) / 24.0 * 2 * math.pi * 1.8)
            fwd = R3 @ Vector((0, -1, 0))
            lat = R3 @ Vector((s, 0, 0))
            up = Vector((0, 0, 1))
            p = sh + lat * (0.20 + 0.04 * ph) * self.k + up * 0.30 * self.k + fwd * 0.10 * self.k
            fing = (up + lat * (0.25 * ph + 0.15)).normalized()
            R = basis_from_axes(fing, fwd, self.palm_sign[hand])
            wrist = p - R @ (self.palm_off[hand] * 0.5)
            return wrist, R, dict(curl=0.05, thumb=0.05)

        self._hand_act(hand, f0, f1, fn, ramp_in=10, ramp_out=10, kind="wave")
        self.head_acts.append(dict(f0=f0, f1=f1, kind="tilt", side=self.side[hand]))
        return self

    def talk(self, f0, f1, intensity=1.0):
        """Berbicara: gerak tangan kecil di depan perut + anggukan/miring kepala halus."""
        for hand, seed in (("R", 1.3), ("L", 4.7)):
            amp = intensity * (1.0 if hand == "R" else 0.6)

            def fn(f, st, hand=hand, seed=seed, amp=amp):
                s = self.side[hand]
                Mb = self.body_matrix(f)
                R3 = Mb.to_3x3()
                t = f / 24.0 * 2.2
                sh = self.shoulder_world(f, hand)
                fwd = R3 @ Vector((0, -1, 0))
                lat = R3 @ Vector((s, 0, 0))
                p = (sh + fwd * (0.24 + 0.05 * amp * noise(t, seed)) * self.k
                     + lat * (-0.02 + 0.04 * amp * noise(t, seed + 3)) * self.k
                     + Vector((0, 0, -0.30 + 0.06 * amp * noise(t * 1.3, seed + 7))) * self.k)
                fing = (fwd * 0.8 - lat * 0.5).normalized()
                palm = (Vector((0, 0, 1)) * 0.7 - lat * 0.6).normalized()
                R = basis_from_axes(fing, palm, self.palm_sign[hand])
                return p, R, dict(curl=0.25 + 0.1 * noise(t, seed + 9), thumb=0.2)

            self._hand_act(hand, f0, f1, fn, ramp_in=12, ramp_out=12, kind="talk")
        self.head_acts.append(dict(f0=f0, f1=f1, kind="talk", amp=intensity))
        return self

    gesture = talk

    def _carry_grips(self, f, width, height, forward):
        Mb = self.body_matrix(f)
        R3 = Mb.to_3x3()
        h = height(f) if callable(height) else height
        c = Mb @ Vector((0, -forward * self.k, h))
        lat = R3 @ Vector((1, 0, 0))
        return c, {"L": c + lat * (width / 2), "R": c - lat * (width / 2)}, R3

    def carry(self, f0, f1, obj, put_at=None, height=None, forward=0.32, ramp=12, start_at=None):
        """Bawa obj dengan dua tangan di depan dada f0..f1 (boleh sambil walk/turn).
        f0-ramp..f0 : tangan menjangkau obj di posisi awalnya; f0..f0+ramp : diangkat ke pose bawa.
        put_at=(x,y,z): f1-ramp..f1 obj diturunkan ke titik itu, lalu tangan kembali.
        Tanpa put_at obj tetap di pose bawa terakhir (sambung dengan hold/handover).
        start_at=(x,y,z): posisi obj saat diambil bila berbeda dari posisinya sekarang
        (mis. diambil lagi dari tempat put_at carry sebelumnya).
        height boleh fungsi f -> tinggi (m), mis. mengangkat obj ke atas di tengah jalan."""
        height = (1.02 * self.k) if height is None else height
        dims = obj.dimensions
        width = max(0.12, min(0.6, dims.x))
        start_M = obj.matrix_world.copy()
        if start_at is not None:
            start_M = Matrix.Translation(start_at) @ rot_z(self.body_facing(f0 - ramp) + 90.0)
        put = Vector(put_at) if put_at is not None else None

        def obj_M(f):
            c, g, R3 = self._carry_grips(f, width, height, forward)
            # orientasi: X lokal objek = arah kiri karakter (lebar objek di antara kedua tangan)
            Mc = Matrix.Translation(c) @ rot_z(self.body_facing(f) + 90.0)
            if f < f0 + ramp:
                t = smooth((f - f0) / ramp)
                return _blend_M(start_M, Mc, t)
            if put is not None and f > f1 - ramp:
                t = smooth((f - (f1 - ramp)) / ramp)
                Mp = Matrix.Translation(put) @ Mc.to_3x3().to_4x4()
                return _blend_M(Mc, Mp, t)
            return Mc

        self.props.append(dict(f0=f0 - 1, f1=f1, obj=obj, fn=obj_M))

        def mk(hand):
            def fn(f, st):
                M = obj_M(max(f, f0))
                c = M.translation
                lat = M.to_3x3() @ Vector((1, 0, 0))
                s = self.side[hand]
                g = c + lat * s * (width / 2 + 0.01)
                fwd = self.body_fwd(f)
                fing = (fwd * 0.75 + Vector((0, 0, -0.2)) - lat * s * 0.3).normalized()
                R = basis_from_axes(fing, -lat * s, self.palm_sign[hand])
                wrist = g - R @ self.palm_off[hand]
                wrist = self._clamp_reach(f, hand, wrist)
                return wrist, R, dict(curl=0.55, thumb=0.5)
            return fn

        end = f1 if put is not None else f1
        for h in "LR":
            self._hand_act(h, f0 - ramp, end + (ramp if put is not None else 0), mk(h),
                           ramp_in=ramp, ramp_out=ramp if put is not None else 1, kind="carry")
        return self

    def hold(self, f0, f1, obj, hand, offset=None):
        """Obj menempel ke tangan 'hand' f0..f1 (offset relatif diambil saat f0 dari posisi obj
        sekarang, atau offset Matrix eksplisit). Tangan tidak digerakkan oleh hold."""
        self.props.append(dict(f0=f0, f1=f1, obj=obj, hand=hand, offset=offset, owner=self))
        self._cache.clear()
        return self

    def handover(self, f, other, obj, hand="R", other_hand="R", hold_after=48, ramp=14):
        """Serah terima obj di frame f: kedua tangan bertemu di titik tengah setinggi perut,
        obj pindah ke tangan 'other' lalu dibawa ke depan tubuhnya selama hold_after frame."""
        def meet(ff):
            a = self.body_matrix(ff).translation
            b = other.body_matrix(ff).translation
            m = (a + b) * 0.5
            m.z = 1.0 * min(self.k, other.k)
            return m

        def mk(act, hnd, f_start, f_end):
            def fn(ff, st):
                m = meet(f)
                sh = act.shoulder_world(ff, hnd)
                d = (m - sh).normalized()
                R = basis_from_axes(d, Vector((0, 0, -1)) * 0.3 - act.side_vec(ff, hnd) * 0.7, act.palm_sign[hnd])
                w = m - R @ act.palm_off[hnd]
                return act._clamp_reach(ff, hnd, w), R, dict(curl=0.5, thumb=0.5)
            return fn

        self._hand_act(hand, f - ramp, f + ramp, mk(self, hand, f - ramp, f + ramp), ramp, ramp, kind="give")
        other._hand_act(other_hand, f - ramp, f + hold_after, mk(other, other_hand, f - ramp, f + hold_after),
                        ramp, ramp, kind="take")
        self.props.append(dict(f0=f - ramp, f1=f, obj=obj, hand=hand, offset=None, owner=self, follow=True))
        other.props.append(dict(f0=f, f1=f + hold_after, obj=obj, hand=other_hand, offset=None,
                                owner=other, follow=True))
        return self

    def high_five(self, f, other, hand="R", other_hand="L", ramp=10):
        """Tos: kedua telapak bertemu di titik tengah setinggi kepala pada frame f."""
        def mk(act, hnd, sign):
            def fn(ff, st):
                a = self.body_matrix(f).translation
                b = other.body_matrix(f).translation
                m = (a + b) * 0.5
                m.z = 1.55 * min(self.k, other.k)
                toward = ((b - a) if act is self else (a - b))
                toward.z = 0
                toward.normalize()
                R = basis_from_axes(Vector((0, 0, 1)), toward, act.palm_sign[hnd])
                w = m - toward * 0.015 - R @ act.palm_off[hnd]
                return act._clamp_reach(ff, hnd, w), R, dict(curl=0.0, thumb=0.0)
            return fn

        self._hand_act(hand, f - ramp, f + ramp, mk(self, hand, 1), ramp, ramp, kind="hi5")
        other._hand_act(other_hand, f - ramp, f + ramp, mk(other, other_hand, -1), ramp, ramp, kind="hi5")
        return self

    # ═════════════════════ KEPALA & TUBUH ═════════════════════
    def look_at(self, f0, f1, target_xyz, blend=8):
        """Kepala+leher menoleh ke target_xyz dari f0 sampai f1 (transisi 'blend' frame)."""
        self.head_acts.append(dict(f0=f0, f1=f1, kind="look", target=Vector(target_xyz), blend=blend))
        self._cache.clear()
        return self

    def nod(self, frame, depth_deg=12):
        """Mengangguk sekali, puncak di 'frame'."""
        self.head_acts.append(dict(f0=frame - 7, f1=frame + 9, kind="nod", depth=depth_deg, peak=frame))
        self._cache.clear()
        return self

    def idle(self, f0, f1, amount=1.0):
        """Diam hidup: geser berat badan, sedikit putar pinggul, kepala bergerak halus."""
        self.body_acts.append(dict(f0=f0, f1=f1, kind="idle", amp=amount))
        self._cache.clear()
        return self

    def bend(self, f0, f1, pitch_deg=25.0, drop=0.10, ramp=14):
        """Membungkuk/jongkok f0..f1: dada condong ke depan pitch_deg, pinggul turun drop (m,
        lutut menekuk karena kaki IK tertanam). Jangkauan tangan ikut (untuk ambil benda rendah)."""
        self.body_acts.append(dict(f0=f0, f1=f1, kind="bend", pitch=pitch_deg, drop=drop * self.k, ramp=ramp))
        self._cache.clear()
        return self

    def _bend(self, f):
        pitch, drop = 0.0, 0.0
        for a in self.body_acts:
            if a["kind"] == "bend":
                e = envelope(f, a["f0"], a["f1"], a["ramp"], a["ramp"])
                pitch += a["pitch"] * e
                drop += a["drop"] * e
        return pitch, drop

    # ═════════════════════ evaluasi ═════════════════════
    def _loco(self, f):
        key = ("loco", f)
        if key not in self._cache:
            self._cache[key] = self._loco_eval(f)
        return self._cache[key]

    def body_facing(self, f):
        return self._loco(f)["body"][2]

    def body_matrix(self, f):
        x, y, fac = self._loco(f)["body"]
        return frame_matrix(x, y, fac)

    def body_fwd(self, f):
        return (self.body_matrix(f).to_3x3() @ Vector((0, -1, 0))).normalized()

    def side_vec(self, f, hand):
        return (self.body_matrix(f).to_3x3() @ Vector((self.side[hand], 0, 0))).normalized()

    def _torso_offsets(self, f):
        lo = self._loco(f)
        bob, sway, twist = lo["bob"], lo["sway"], lo["twist"]
        hip_roll, chest_yaw, chest_pitch, lean = 0.0, 0.0, 0.0, 0.0
        t = f / 24.0
        # napas selalu ada
        breath = math.sin(t * 2 * math.pi * 0.26)
        chest_pitch += -0.8 * breath
        bob += 0.002 * breath * self.k
        bp, bd = self._bend(f)
        chest_pitch += bp
        bob -= bd
        for a in self.body_acts:
            if a["kind"] != "idle":
                continue
            e = envelope(f, a["f0"], a["f1"], 18, 18) * a["amp"] * (1 - lo["move"])
            if e <= 0:
                continue
            w = math.sin(t * 2 * math.pi / 5.5 + 0.7) * 0.7 + 0.3 * noise(t * 0.6, 2.0)
            sway += 0.016 * self.k * w * e
            hip_roll += 2.2 * w * e
            twist += 1.5 * noise(t * 0.5, 5.0) * e
            chest_yaw += 1.2 * noise(t * 0.4, 8.0) * e
            bob += -0.004 * abs(w) * e * self.k
        return bob, sway, twist, hip_roll, chest_yaw, chest_pitch

    def shoulder_world(self, f, hand):
        bob, sway, *_ = self._torso_offsets(f)
        Mb = self.body_matrix(f)
        p = self.shoulder[hand] + Vector((sway, 0, bob))
        bp, _ = self._bend(f)
        if bp:
            # bahu berputar di sekitar sendi dada (rest menghadap -Y: condong = ke -Y)
            piv = self.rest["chest"].translation + Vector((sway, 0, bob))
            p = piv + Matrix.Rotation(math.radians(bp), 3, "X") @ (p - piv)
        return Mb @ p

    def _palm_vec(self, palm, hand, f):
        if not isinstance(palm, str):
            return Vector(palm)
        if palm == "down":
            return Vector((0, 0, -1))
        if palm == "fwd":
            return self.body_fwd(f)
        return -self.side_vec(f, hand)  # 'in'

    def _hand_default(self, f, hand):
        """Tangan menggantung + ayunan jalan + sedikit gerak idle."""
        lo = self._loco(f)
        bob, sway, *_ = self._torso_offsets(f)
        s = self.side[hand]
        Mb = self.body_matrix(f)
        R3 = Mb.to_3x3()
        sh = self.shoulder[hand]
        swing = lo["arm"][hand]
        ln = self.arm_len[hand]
        fwd_off = swing
        local = Vector((sh.x + s * 0.045 * self.k, sh.y - fwd_off + 0.01, sh.z - ln * 0.93 + bob))
        local.z += 0.35 * fwd_off * fwd_off / self.k
        local.x += sway
        t = f / 24.0
        local.y += 0.006 * noise(t * 0.7, 11 + s)
        p = Mb @ local
        fing = R3 @ Vector((s * 0.12, -0.12 - 0.6 * fwd_off, -1.0))
        palm = R3 @ Vector((-s, 0.25, 0))
        R = basis_from_axes(fing, palm, self.palm_sign[hand])
        return p, R, dict(curl=0.32, thumb=0.25)

    def _hand_eval(self, f, hand):
        key = ("hand", hand, f)
        if key in self._cache:
            return self._cache[key]
        p, R, fg = self._hand_default(f, hand)
        q = R.to_quaternion()
        for a in self.hand_acts[hand]:
            if not (a["f0"] <= f <= a["f1"]):
                continue
            w = envelope(f, a["f0"], a["f1"], a["ri"], a["ro"]) if (a["ri"] or a["ro"]) else 1.0
            if w <= 0:
                continue
            p2, R2, fg2 = a["fn"](f, None)
            # lintasan sedikit melengkung ke depan saat transisi
            arc = math.sin(math.pi * w) * 0.04 * self.k
            p = p.lerp(p2, w) + self.body_fwd(f) * arc * (1 if w < 1 else 0)
            q2 = R2.to_quaternion()
            if q.dot(q2) < 0:
                q2.negate()
            q = q.slerp(q2, w)
            fg = {k: lerp(fg.get(k, 0.0), fg2.get(k, 0.0), w) for k in set(fg) | set(fg2) if k != "point"}
            if fg2.get("point"):
                fg["point"] = w
        res = (p, q, fg)
        self._cache[key] = res
        return res

    def hand_matrix(self, f, hand):
        p, q, fg = self._hand_eval(f, hand)
        return Matrix.Translation(p) @ q.to_matrix().to_4x4()

    def hand_pos(self, f, hand):
        return self._hand_eval(f, hand)[0].copy()

    def _head_eval(self, f):
        yaw, pitch, roll = 0.0, 0.0, 0.0
        t = f / 24.0
        Mb = self.body_matrix(f)
        for a in (x for x in self.body_acts if x["kind"] == "idle"):
            e = envelope(f, a["f0"], a["f1"], 18, 18) * a["amp"]
            yaw += 4.0 * noise(t * 0.35, 21.0) * e
            pitch += 2.0 * noise(t * 0.3, 23.0) * e
        for a in self.head_acts:
            k = a["kind"]
            if k == "look":
                e = envelope(f, a["f0"], a["f1"], a["blend"], a["blend"])
                if e <= 0:
                    continue
                eye = Mb @ Vector((0, 0, self.eye_z))
                d = Mb.inverted().to_3x3() @ (a["target"] - eye)
                # ruang rest: depan = -Y, kiri = +X
                y_ = math.degrees(math.atan2(d.x, -d.y))
                p_ = math.degrees(math.atan2(-d.z, math.hypot(d.x, d.y)))
                yaw += max(-75, min(75, y_)) * e
                pitch += max(-35, min(40, p_)) * e
            elif k == "nod":
                if a["f0"] <= f <= a["f1"]:
                    u = (f - a["f0"]) / (a["f1"] - a["f0"])
                    pitch += a["depth"] * math.sin(math.pi * u) ** 2
            elif k == "talk":
                e = envelope(f, a["f0"], a["f1"], 10, 10) * a["amp"]
                pitch += 3.0 * noise(t * 3.0, 31.0) * e
                roll += 3.0 * noise(t * 1.2, 33.0) * e
                yaw += 4.0 * noise(t * 0.9, 35.0) * e
            elif k == "tilt":
                e = envelope(f, a["f0"], a["f1"], 10, 10)
                roll += 6.0 * a["side"] * e
                pitch += -3.0 * e
        return yaw, pitch, roll

    def _fingers(self, f, hand):
        return self._hand_eval(f, hand)[2]

    # ── pose penuh pada frame f -> dict nama tulang -> Matrix basis
    def pose_at(self, f):
        rest = self.rest
        W = self.rig.matrix_world
        Wi = W.inverted()
        out = {}
        lo = self._loco(f)
        bob, sway, twist, hip_roll, chest_yaw, chest_pitch = self._torso_offsets(f)
        Mb = Wi @ frame_matrix(*lo["body"])  # dunia -> ruang armature
        # torso
        T = Mb @ Matrix.Translation((sway, 0, bob)) @ rest["torso"]
        out["torso"] = self._to_local("torso", T)
        # hips/chest: rotasi lokal (sumbu Z bone = atas, Y = belakang, X = kiri)
        out["hips"] = (Matrix.Rotation(math.radians(twist), 4, "Z") @
                       Matrix.Rotation(math.radians(hip_roll), 4, "Y"))
        out["chest"] = (Matrix.Rotation(math.radians(-twist * 0.8 + chest_yaw), 4, "Z") @
                        Matrix.Rotation(math.radians(-hip_roll * 0.6), 4, "Y") @
                        Matrix.Rotation(math.radians(chest_pitch), 4, "X"))
        # kaki
        for s in "LR":
            x, y, fac, lift, pitch = lo["feet"][s]
            Mf = Wi @ frame_matrix(x, y, fac, lift)
            F = Mf @ rest["foot_ik." + s] @ Matrix.Rotation(math.radians(pitch), 4, "X")
            out["foot_ik." + s] = self._to_local("foot_ik." + s, F)
        # kepala: neck 40%, head 60%. head: Y=atas, X=kiri, Z=depan
        yaw, pitch, roll = self._head_eval(f)
        # imbangi goyang torso supaya kepala stabil
        pitch_c = pitch - chest_pitch
        for n, k in (("neck", 0.4), ("head", 0.6)):
            out[n] = (Matrix.Rotation(math.radians(yaw * k), 4, "Y") @
                      Matrix.Rotation(math.radians(pitch_c * k), 4, "X") @
                      Matrix.Rotation(math.radians(-roll * k), 4, "Z"))
        # tangan + jari
        for s in "LR":
            p, q, fg = self._hand_eval(f, s)
            Hw = Matrix.Translation(p) @ q.to_matrix().to_4x4()
            Ha = Wi @ Hw
            out["hand_ik." + s] = self._to_local("hand_ik." + s, Ha)
            c = fg.get("curl", 0.3)
            th = fg.get("thumb", 0.25)
            point = fg.get("point", 0.0)
            for fin in FINGERS:
                cc = c * (1 - point) + 0.05 * point if fin == "f_index" else c
                spread = {"f_index": 1.0, "f_middle": 1.08, "f_ring": 1.16, "f_pinky": 1.25}[fin]
                cc = min(1.0, cc * spread)
                for i, ang in ((1, 55), (2, 80), (3, 55)):
                    out[f"{fin}.0{i}.{s}"] = Matrix.Rotation(math.radians(ang * cc), 4, "X")
            for i, ang in ((1, 12), (2, 30), (3, 35)):
                out[f"thumb.0{i}.{s}"] = Matrix.Rotation(math.radians(ang * th), 4, "X")
        return out

    def _to_local(self, bname, M):
        """Matriks ruang armature -> matrix_basis (memperhitungkan flag inherit/local location).
        Induk kontrol ini (MCH-*.parent -> root) statis, jadi aman dihitung tanpa evaluasi ulang."""
        pb = self.rig.pose.bones[bname]
        return self.rig.convert_space(pose_bone=pb, matrix=M, from_space="POSE", to_space="LOCAL")

    def frame_range(self):
        fs = []
        for s in self.loco:
            fs += [s["f0"], s["f1"]]
        for h in "LR":
            for a in self.hand_acts[h]:
                fs += [a["f0"], a["f1"]]
        for a in self.head_acts + self.body_acts + self.props:
            fs += [a["f0"], a["f1"]]
        return (int(min(fs)), int(math.ceil(max(fs)))) if fs else (1, 1)


def _blend_M(A, B, t):
    la, ra, sa = A.decompose()
    lb, rb, sb = B.decompose()
    if ra.dot(rb) < 0:
        rb.negate()
    return Matrix.LocRotScale(la.lerp(lb, t), ra.slerp(rb, t), sa.lerp(sb, t))


# ───────────────────────────── penulisan keyframe ─────────────────────────────
def _channelbag(idblock, name):
    ad = idblock.animation_data or idblock.animation_data_create()
    act = bpy.data.actions.new(name)
    ad.action = act
    if anim_utils is not None and hasattr(anim_utils, "action_ensure_channelbag_for_slot"):
        slot = ad.action_slot
        if slot is None:
            slot = act.slots.new(idblock.id_type, idblock.name)
            ad.action_slot = slot
        return anim_utils.action_ensure_channelbag_for_slot(act, slot).fcurves
    return act.fcurves  # Blender lama


def _write(fcurves, path, idx, group, frames, values):
    fc = fcurves.find(path, index=idx) or fcurves.new(path, index=idx, group_name=group)
    fc.keyframe_points.clear()
    fc.keyframe_points.add(len(frames))
    co = []
    for f, v in zip(frames, values):
        co += [f, v]
    fc.keyframe_points.foreach_set("co", co)
    n = len(frames)
    fc.keyframe_points.foreach_set("interpolation", [bpy.types.Keyframe.bl_rna.properties["interpolation"].enum_items["BEZIER"].value] * n)
    hv = bpy.types.Keyframe.bl_rna.properties["handle_left_type"].enum_items["AUTO_CLAMPED"].value
    fc.keyframe_points.foreach_set("handle_left_type", [hv] * n)
    fc.keyframe_points.foreach_set("handle_right_type", [hv] * n)
    fc.update()


def _decompose_series(pb, mats):
    locs, rots = [], []
    prev_q = None
    prev_e = None
    for M in mats:
        l, q, _s = M.decompose()
        locs.append(l)
        if pb.rotation_mode == "QUATERNION":
            if prev_q is not None and prev_q.dot(q) < 0:
                q.negate()
            prev_q = q
            rots.append(tuple(q))
        elif pb.rotation_mode == "AXIS_ANGLE":
            ax, an = q.to_axis_angle()
            rots.append((an, *ax))
        else:
            e = q.to_euler(pb.rotation_mode, prev_e) if prev_e else q.to_euler(pb.rotation_mode)
            prev_e = e
            rots.append(tuple(e))
    return locs, rots


def bake(*aktors, frame_start=None, frame_end=None, step=1):
    """Tulis keyframe semua aktor (dan prop) untuk rentang frame.
    Default rentang = gabungan scene.frame_start..frame_end dan semua aksi."""
    sc = bpy.context.scene
    lo, hi = sc.frame_start, sc.frame_end
    for a in aktors:
        r = a.frame_range()
        lo, hi = min(lo, r[0]), max(hi, r[1])
    lo = frame_start if frame_start is not None else lo
    hi = frame_end if frame_end is not None else hi
    frames = list(range(lo, hi + 1, step))
    if frames[-1] != hi:
        frames.append(hi)
    for a in aktors:
        a._cache.clear()
        poses = [a.pose_at(f) for f in frames]
        fcs = _channelbag(a.rig, f"{a.name}_aksi")
        for bname in poses[0].keys():
            pb = a.rig.pose.bones.get(bname)
            if pb is None:
                continue
            mats = [p[bname] for p in poses]
            locs, rots = _decompose_series(pb, mats)
            if bname in ("torso",) or bname.startswith(("foot_ik", "hand_ik")):
                for i in range(3):
                    _write(fcs, f'pose.bones["{bname}"].location', i, bname, frames, [l[i] for l in locs])
            rp = {"QUATERNION": "rotation_quaternion", "AXIS_ANGLE": "rotation_axis_angle"}.get(pb.rotation_mode, "rotation_euler")
            for i in range(len(rots[0])):
                _write(fcs, f'pose.bones["{bname}"].{rp}', i, bname, frames, [r[i] for r in rots])
    # prop
    _bake_props(aktors, frames)
    print(f"[aktor] bake {len(aktors)} aktor, frame {lo}-{hi}")


def _old_world(obj, frames):
    """Matriks dunia obj per frame dari action yang sudah ada (induk dianggap statis)."""
    ad = obj.animation_data
    if not frames or ad is None or ad.action is None:
        return {}
    if anim_utils is not None and hasattr(anim_utils, "action_get_channelbag_for_slot"):
        cb = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
        fcs = list(cb.fcurves) if cb else []
    else:
        fcs = list(ad.action.fcurves)
    fcs = [fc for fc in fcs if fc.data_path in ("location", "rotation_euler", "scale")]
    if not fcs:
        return {}
    P = (obj.parent.matrix_world @ obj.matrix_parent_inverse) if obj.parent else Matrix()
    out = {}
    for f in frames:
        ch = {"location": list(obj.location), "rotation_euler": list(obj.rotation_euler), "scale": list(obj.scale)}
        for fc in fcs:
            ch[fc.data_path][fc.array_index] = fc.evaluate(f)
        from mathutils import Euler
        B = Matrix.LocRotScale(Vector(ch["location"]), Euler(ch["rotation_euler"], obj.rotation_mode if obj.rotation_mode in
                               ("XYZ", "XZY", "YXZ", "YZX", "ZXY", "ZYX") else "XYZ"), Vector(ch["scale"]))
        out[f] = P @ B
    return out


def _bake_props(aktors, frames):
    tracks = {}
    for a in aktors:
        for p in a.props:
            tracks.setdefault(p["obj"].name, []).append((p, a))
    for oname, lst in tracks.items():
        obj = bpy.data.objects[oname]
        lst.sort(key=lambda x: x[0]["f0"])
        cur = obj.matrix_world.copy()
        # animasi lama (mis. spool berputar dari film.py) dipertahankan sebelum aksi pertama
        keys = {f: m for f, m in _old_world(obj, [f for f in frames if f < lst[0][0]["f0"]]).items()}
        if keys:
            cur = keys[max(keys)]
        for p, a in lst:
            if "fn" in p:
                for f in frames:
                    if p["f0"] <= f <= p["f1"]:
                        keys[f] = p["fn"](f)
            else:
                hand = p["hand"]
                f0 = p["f0"]
                base = keys.get(max([k for k in keys if k <= f0], default=None), cur) if keys else cur
                off = p["offset"] or (a.hand_matrix(f0, hand).inverted() @ base)
                for f in frames:
                    if p["f0"] <= f <= p["f1"]:
                        keys[f] = a.hand_matrix(f, hand) @ off
            if keys:
                cur = keys[max(keys)]
        if not keys:
            continue
        fs = sorted(keys)
        if obj.parent:
            pinv = obj.parent.matrix_world.inverted()
            mats = [pinv @ keys[f] for f in fs]
        else:
            mats = [keys[f] for f in fs]
        fcs = _channelbag(obj, f"{oname}_aksi")
        prev = None
        locs, rots = [], []
        obj.rotation_mode = "XYZ"
        for M in mats:
            l, q, s = M.decompose()
            e = q.to_euler("XYZ", prev) if prev else q.to_euler("XYZ")
            prev = e
            locs.append(l)
            rots.append(e)
        for i in range(3):
            _write(fcs, "location", i, "Object", fs, [l[i] for l in locs])
            _write(fcs, "rotation_euler", i, "Object", fs, [r[i] for r in rots])
