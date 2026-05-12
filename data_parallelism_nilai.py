import multiprocessing
import time
import random
import os
from datetime import datetime


random.seed(42)
MAHASISWA_DATA = [
    {"nim": f"10223{i:04d}", "nama": f"Mahasiswa_{i:02d}", "nilai_raw": random.randint(40, 99)}
    for i in range(1, 41)
]


def proses_partisi_nilai(args):
    """
    Satu worker memproses satu partisi data mahasiswa.
    Langkah: normalisasi → konversi huruf → hitung statistik partisi.
    """
    partisi_id, data_chunk = args
    pid = os.getpid()
    waktu_mulai = time.time()

    print(f"  [PID {pid}] Partisi-{partisi_id} MULAI  | "
          f"{len(data_chunk)} mahasiswa | pukul {datetime.now().strftime('%H:%M:%S.%f')[:-3]}")

    hasil = []
    for mhs in data_chunk:
        nilai = mhs["nilai_raw"]

        # Langkah 1 – Normalisasi ke skala 0–4 (GPA-style)
        gpa = round((nilai / 100) * 4.0, 2)

        # Langkah 2 – Konversi ke grade huruf
        if nilai >= 85:
            grade = "A"
        elif nilai >= 75:
            grade = "B"
        elif nilai >= 65:
            grade = "C"
        elif nilai >= 55:
            grade = "D"
        else:
            grade = "E"

        # Langkah 3 – Tentukan status kelulusan
        lulus = "LULUS" if nilai >= 55 else "TIDAK LULUS"

        # Simulasi beban komputasi per mahasiswa (10ms)
        time.sleep(0.01)

        hasil.append({
            "nim": mhs["nim"],
            "nama": mhs["nama"],
            "nilai_raw": nilai,
            "gpa": gpa,
            "grade": grade,
            "status": lulus,
            "diproses_oleh": f"Partisi-{partisi_id} (PID {pid})"
        })

    durasi = round(time.time() - waktu_mulai, 3)
    rata_rata = round(sum(r["nilai_raw"] for r in hasil) / len(hasil), 2)

    print(f"  [PID {pid}] Partisi-{partisi_id} SELESAI | "
          f"Durasi: {durasi}s | Rata-rata nilai: {rata_rata} | "
          f"pukul {datetime.now().strftime('%H:%M:%S.%f')[:-3]}")

    return {
        "partisi_id": partisi_id,
        "pid": pid,
        "hasil": hasil,
        "durasi": durasi,
        "rata_rata_partisi": rata_rata
    }



def proses_sekuensial(data):
    """Proses semua data satu per satu (tanpa paralel) – sebagai pembanding."""
    hasil = []
    for mhs in data:
        nilai = mhs["nilai_raw"]
        gpa   = round((nilai / 100) * 4.0, 2)
        grade = "A" if nilai >= 85 else "B" if nilai >= 75 else "C" if nilai >= 65 else "D" if nilai >= 55 else "E"
        lulus = "LULUS" if nilai >= 55 else "TIDAK LULUS"
        time.sleep(0.01)
        hasil.append({"nim": mhs["nim"], "nilai_raw": nilai, "gpa": gpa, "grade": grade, "status": lulus})
    return hasil



def bagi_data(data, n_partisi):
    """Membagi list data menjadi n_partisi bagian yang seimbang."""
    ukuran = len(data) // n_partisi
    return [data[i * ukuran:(i + 1) * ukuran] for i in range(n_partisi)]


def main():
    N_PROSES = 4   # jumlah proses paralel (sesuai jumlah core yang umum)

    print("=" * 65)
    print("  DATA PARALLELISM – Pengolahan Nilai Mahasiswa")
    print("  Komputasi Paralel & Terdistribusi | ITENAS")
    print("=" * 65)
    print(f"\nTotal mahasiswa  : {len(MAHASISWA_DATA)}")
    print(f"Jumlah proses    : {N_PROSES}")
    print(f"CPU core tersedia: {multiprocessing.cpu_count()}\n")

    # ── A. SEKUENSIAL ──────────────────────────────
    print("─" * 65)
    print("[ A ] PEMROSESAN SEKUENSIAL (satu per satu)")
    print("─" * 65)
    t0 = time.time()
    _ = proses_sekuensial(MAHASISWA_DATA)
    durasi_seq = round(time.time() - t0, 3)
    print(f"\n  → Selesai dalam {durasi_seq} detik\n")

    # ── B. PARALEL ─────────────────────────────────
    print("─" * 65)
    print("[ B ] PEMROSESAN PARALEL – DATA PARALLELISM")
    print("      (setiap proses mengolah SUBSET DATA berbeda)")
    print("─" * 65)

    partisi = bagi_data(MAHASISWA_DATA, N_PROSES)
    args_list = [(i + 1, partisi[i]) for i in range(N_PROSES)]

    t1 = time.time()
    with multiprocessing.Pool(processes=N_PROSES) as pool:
        semua_hasil = pool.map(proses_partisi_nilai, args_list)
    durasi_par = round(time.time() - t1, 3)

    # ── C. TAMPILKAN HASIL ─────────────────────────
    print("\n" + "=" * 65)
    print("  REKAP HASIL PER PARTISI")
    print("=" * 65)
    print(f"{'Partisi':<10} {'PID':<8} {'Jml':<6} {'Rata-rata':<12} {'Durasi'}")
    print("-" * 65)
    for r in semua_hasil:
        print(f"Partisi-{r['partisi_id']:<3} {r['pid']:<8} "
              f"{len(r['hasil']):<6} {r['rata_rata_partisi']:<12} {r['durasi']}s")

    # ── D. TABEL LENGKAP ───────────────────────────
    print("\n" + "=" * 65)
    print("  DETAIL NILAI MAHASISWA (10 data pertama)")
    print("=" * 65)
    print(f"{'NIM':<13} {'Nama':<16} {'Nilai':>6} {'GPA':>5} {'Grade':>6} {'Status':<12}")
    print("-" * 65)
    semua_detail = [item for r in semua_hasil for item in r["hasil"]]
    for d in semua_detail[:10]:
        print(f"{d['nim']:<13} {d['nama']:<16} {d['nilai_raw']:>6} "
              f"{d['gpa']:>5} {d['grade']:>6}  {d['status']}")
    print(f"  ... dan {len(semua_detail) - 10} mahasiswa lainnya")

    # ── E. PERBANDINGAN PERFORMA ───────────────────
    speedup = round(durasi_seq / durasi_par, 2)
    print("\n" + "=" * 65)
    print("  PERBANDINGAN PERFORMA")
    print("=" * 65)
    print(f"  Sekuensial : {durasi_seq} detik")
    print(f"  Paralel    : {durasi_par} detik")
    print(f"  Speedup    : {speedup}x lebih cepat")
    print(f"  Efisiensi  : {round(speedup / N_PROSES * 100, 1)}%")
    print("=" * 65)

    return {
        "semua_hasil": semua_hasil,
        "durasi_seq": durasi_seq,
        "durasi_par": durasi_par,
        "speedup": speedup,
        "n_proses": N_PROSES,
        "semua_detail": semua_detail
    }


if __name__ == "__main__":
    hasil_run = main()
