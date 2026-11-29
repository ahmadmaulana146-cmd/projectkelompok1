from __future__ import annotations
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
import os
import sys

from models.pengguna.user import User
from models.pengguna.admin import Admin
from models.pengguna.kasir import Kasir
from models.pengguna.petugas_gudang import PetugasGudang

from models.inventaris.kategori import Kategori
from models.inventaris.supplier import Supplier
from models.inventaris.barang import Barang

from models.pembeli.pembeli import Pembeli
from models.pembeli.kualifikasi_pembeli import KualifikasiPembeli
from models.pembeli.aturan_penjualan import AturanPenjualan

from ui.menu_admin import menu_admin
from ui.menu_kasir import menu_kasir
from ui.menu_petugas_gudang import menu_petugas_gudang

try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.table import Table
    from rich.prompt import Prompt

    console = Console()
    RICH_TERSEDIA = True
except ImportError:
    console = None
    Panel = None
    Table = None
    Prompt = None
    RICH_TERSEDIA = False


def bersihkan_layar():
    """Membersihkan layar terminal lintas sistem operasi menggunakan modul os."""
    perintah = "cls" if os.name == "nt" else "clear"
    os.system(perintah)


def jeda_lanjut():
    """Menahan layar sejenak sebelum melanjutkan alur."""
    if RICH_TERSEDIA and console and Prompt:
        Prompt.ask("\n[dim]Tekan Enter untuk melanjutkan...[/dim]", console=console, default="")
    else:
        input("\nTekan Enter untuk melanjutkan...")


def cetak_panel(judul: str, isi: str = "", gaya: str = "cyan"):
    """Menampilkan panel judul/informasi menggunakan rich jika tersedia."""
    if RICH_TERSEDIA and console and Panel:
        teks = f"{isi}" if isi else f"[bold]{judul}[/bold]"
        console.print(Panel(teks, title=f"[bold]{judul}[/bold]", border_style=gaya, expand=False))
    else:
        print("\n" + "=" * 56)
        print(f"  {judul}")
        if isi:
            print(isi)
        print("=" * 56)


def cetak_pesan(pesan: str, tipe: str = "info"):
    """Menampilkan pesan status berwarna sesuai tingkat kepentingannya."""
    warna = {
        "info": "cyan",
        "sukses": "green",
        "warning": "yellow",
        "error": "bold red",
    }.get(tipe, "white")
    label = {
        "info": "Info",
        "sukses": "Sukses",
        "warning": "Peringatan",
        "error": "Error",
    }.get(tipe, "Info")

    if RICH_TERSEDIA and console:
        console.print(f"[{warna}][{label}] {pesan}[/{warna}]")
    else:
        print(f"[{label}] {pesan}")


def baca_input(prompt: str) -> str:
    """Membaca input teks dengan dukungan rich Prompt bila tersedia."""
    if RICH_TERSEDIA and console and Prompt:
        return Prompt.ask(prompt, console=console).strip()
    return input(prompt).strip()


def setup_initial_data():
    """Membuat data awal untuk 3 aktor (admin, kasir, gudang) serta master data awal di memori."""
    kat_sembako = Kategori("KAT-01", "Sembako & Pangan Bersubsidi", "Komoditas pangan program pemerintah")
    kat_energi = Kategori("KAT-02", "Energi Bersubsidi", "Tabung gas LPG 3 kg bersubsidi")
    kat_umum = Kategori("KAT-03", "Kebutuhan Umum", "Barang dagangan umum non-subsidi")

    sup_bulog = Supplier("SUP-01", "Perum Bulog", "BUMN_BULOG", "021-5252209", "Jakarta")
    sup_pertamina = Supplier("SUP-02", "Agen Gas Sejahtera", "AGEN_PERTAMINA", "08129876543", "Semarang")
    sup_umum = Supplier("SUP-03", "CV Distributor Makmur", "DISTRIBUTOR_UMUM", "08123456789", "Surabaya")

    aturan_sphp = AturanPenjualan(
        id_aturan="ATR-SPHP-01",
        kode_program_komoditas="BERAS_SPHP",
        harga_eceran_tertinggi=Decimal("62500"),
        batas_maksimal_per_transaksi=5,
        batas_maksimal_per_periode=5,
        periode_kuota="HARIAN",
        wajib_identitas_nik=False,
        daftar_kategori_pembeli_diizinkan=[],
        status_aktif=True,
    )

    aturan_minyakita = AturanPenjualan(
        id_aturan="ATR-MYK-01",
        kode_program_komoditas="MINYAKITA",
        harga_eceran_tertinggi=Decimal("15700"),
        batas_maksimal_per_transaksi=5,
        batas_maksimal_per_periode=None,
        periode_kuota="HARIAN",
        wajib_identitas_nik=False,
        daftar_kategori_pembeli_diizinkan=[],
        status_aktif=True,
    )

    aturan_lpg = AturanPenjualan(
        id_aturan="ATR-LPG-01",
        kode_program_komoditas="LPG_3KG",
        harga_eceran_tertinggi=Decimal("18000"),
        batas_maksimal_per_transaksi=2,
        batas_maksimal_per_periode=4,
        periode_kuota="MINGGUAN",
        wajib_identitas_nik=True,
        daftar_kategori_pembeli_diizinkan=[
            "RUMAH_TANGGA",
            "USAHA_MIKRO",
            "NELAYAN_SASARAN",
            "PETANI_SASARAN",
        ],
        status_aktif=True,
    )

    daftar_barang = [
        Barang("BRG-001", "Beras SPHP 5kg", "Pak", Decimal("60000"), 45, 5, True, kat_sembako, aturan_sphp),
        Barang("BRG-002", "Minyakita 1 Liter", "Pouch", Decimal("15500"), 55, 10, True, kat_sembako, aturan_minyakita),
        Barang("BRG-003", "LPG Tabung 3 Kg", "Tabung", Decimal("17500"), 22, 5, True, kat_energi, aturan_lpg),
        Barang("BRG-004", "Gula Pasir Kemasan 1kg", "Kg", Decimal("16500"), 35, 5, True, kat_umum, None),
    ]

    users = {
        "admin": Admin("U-01", "admin", User.hash_password("admin123"), "Administrator Koperasi"),
        "kasir": Kasir("U-02", "kasir", User.hash_password("kasir123"), "Budi Santoso", "Pagi"),
        "gudang": PetugasGudang("U-03", "gudang", User.hash_password("gudang123"), "Siti Aminah"),
    }

    pembeli_contoh = Pembeli(
        id_pembeli="CUST-001",
        nama_pembeli="Ahmad Subarjo",
        alamat_domisili="Jl. Merdeka No. 10, Desa Merah Putih",
        nik_terenkripsi="3374123456780001",
        tipe_pembeli_umum=False,
    )
    pembeli_contoh.tambah_kualifikasi_komoditas(
        KualifikasiPembeli(
            id_kualifikasi="KUAL-001",
            kode_program_komoditas="LPG_3KG",
            kategori_sasaran="RUMAH_TANGGA",
            nomor_dokumen_pendukung="KK-3374010101900001",
            status_verifikasi=True,
            tanggal_berlaku_sampai=date.today() + timedelta(days=365),
        )
    )

    pembeli_2 = Pembeli(
        id_pembeli="CUST-002",
        nama_pembeli="Dewi Lestari (Warung)",
        alamat_domisili="Dusun Krajan RT 03/02, Desa Merah Putih",
        nik_terenkripsi="3374123456780002",
        tipe_pembeli_umum=False,
    )
    pembeli_2.tambah_kualifikasi_komoditas(
        KualifikasiPembeli(
            id_kualifikasi="KUAL-002",
            kode_program_komoditas="LPG_3KG",
            kategori_sasaran="USAHA_MIKRO",
            nomor_dokumen_pendukung="NIB-UMKM-2026002",
            status_verifikasi=True,
            tanggal_berlaku_sampai=date.today() + timedelta(days=365),
        )
    )

    pembeli_3 = Pembeli(
        id_pembeli="CUST-003",
        nama_pembeli="Hendra Wijaya",
        alamat_domisili="Jl. Melati No. 5, Desa Merah Putih",
        nik_terenkripsi="3374123456780003",
        tipe_pembeli_umum=False,
    )
    pembeli_3.tambah_kualifikasi_komoditas(
        KualifikasiPembeli(
            id_kualifikasi="KUAL-003",
            kode_program_komoditas="LPG_3KG",
            kategori_sasaran="PETANI_SASARAN",
            nomor_dokumen_pendukung="KT-33740003",
            status_verifikasi=True,
            tanggal_berlaku_sampai=date.today() + timedelta(days=365),
        )
    )

    pembeli_umum = Pembeli(
        id_pembeli="CUST-UMUM",
        nama_pembeli="Pembeli Umum",
        alamat_domisili="-",
        nik_terenkripsi=None,
        tipe_pembeli_umum=True,
    )

    daftar_pembeli = [pembeli_contoh, pembeli_2, pembeli_3]
    daftar_transaksi = []

    kasir_demo = users["kasir"]
    skenario_tx = [
        (pembeli_contoh, [(daftar_barang[0], 2), (daftar_barang[2], 1)], Decimal("150000"), "TUNAI", "SELESAI"),
        (pembeli_umum, [(daftar_barang[0], 1), (daftar_barang[3], 2)], Decimal("100000"), "TUNAI", "SELESAI"),
        (pembeli_2, [(daftar_barang[2], 2), (daftar_barang[1], 3)], Decimal("100000"), "QRIS", "SELESAI"),
        (pembeli_umum, [(daftar_barang[3], 3)], Decimal("50000"), "TUNAI", "SELESAI"),
        (pembeli_3, [(daftar_barang[0], 3), (daftar_barang[1], 2), (daftar_barang[2], 1)], Decimal("250000"), "TUNAI", "SELESAI"),
        (pembeli_contoh, [(daftar_barang[1], 4), (daftar_barang[3], 2)], Decimal("100000"), "TRANSFER", "SELESAI"),
        (pembeli_umum, [(daftar_barang[0], 2)], Decimal("120000"), "TUNAI", "SELESAI"),
        (pembeli_2, [(daftar_barang[2], 2), (daftar_barang[3], 5)], Decimal("120000"), "TUNAI", "SELESAI"),
        (pembeli_3, [(daftar_barang[1], 5), (daftar_barang[3], 2)], Decimal("120000"), "QRIS", "SELESAI"),
        (pembeli_umum, [(daftar_barang[0], 1), (daftar_barang[1], 1)], Decimal("0"), "TUNAI", "DIBATALKAN"),
    ]

    for p_tx, items, bayar, metode, status_akhir in skenario_tx:
        tx = kasir_demo.buat_transaksi_baru(p_tx)
        for brg_tx, jml_tx in items:
            tx.tambah_item_barang(brg_tx, jml_tx)
        if status_akhir == "SELESAI":
            tx.proses_pembayaran(bayar, metode)
            tx.selesaikan_transaksi()
        else:
            tx.batalkan_transaksi("Pembeli membatalkan pesanan di kasir.")
        daftar_transaksi.append(tx)

    return (
        users,
        daftar_barang,
        [sup_bulog, sup_pertamina, sup_umum],
        [kat_sembako, kat_energi, kat_umum],
        daftar_transaksi,
        [],
        daftar_pembeli,
    )


def input_int(prompt: str, boleh_kosong: bool = False):
    teks = baca_input(prompt)
    if boleh_kosong and teks == "":
        return None
    if not teks.lstrip("-").isdigit():
        raise ValueError("Input harus berupa bilangan bulat.")
    return int(teks)


def input_decimal(prompt: str, boleh_kosong: bool = False):
    teks = baca_input(prompt)
    if boleh_kosong and teks == "":
        return None
    try:
        return Decimal(teks)
    except InvalidOperation:
        raise ValueError("Input harus berupa angka desimal yang valid.")


def cari_barang(daftar_barang, kode):
    for b in daftar_barang:
        if b.kode_barang == kode:
            return b
    return None


def apakah_wajib_pembeli_terdaftar(aturan):
    if aturan is None or not aturan.status_aktif:
        return False
    return bool(
        aturan.wajib_identitas_nik
        or aturan.batas_maksimal_per_periode is not None
        or len(aturan.daftar_kategori_pembeli_diizinkan) > 0
    )


def hitung_akumulasi_kuota_pembeli(pembeli, kode_program, periode_kuota, daftar_transaksi):
    if pembeli.tipe_pembeli_umum or not kode_program:
        return 0

    hari_ini = date.today()
    total_akumulasi = 0

    for tx in daftar_transaksi:
        if tx.status_transaksi != "SELESAI" or tx.pembeli.id_pembeli != pembeli.id_pembeli:
            continue

        tgl_tx = tx.waktu_transaksi.date()
        dalam_periode = (
            (periode_kuota == "HARIAN" and tgl_tx == hari_ini)
            or (periode_kuota == "MINGGUAN" and (hari_ini - tgl_tx).days < 7)
            or (periode_kuota == "BULANAN" and tgl_tx.year == hari_ini.year and tgl_tx.month == hari_ini.month)
        )

        if dalam_periode:
            for det in tx.daftar_detail:
                if det.kode_aturan_diterapkan == kode_program:
                    total_akumulasi += det.jumlah_beli

    return total_akumulasi


def cek_peringatan_stok_minimum(daftar_barang):
    barang_kritis = [b for b in daftar_barang if b.status_aktif and b.apakah_mencapai_batas_minimum()]
    if barang_kritis:
        if RICH_TERSEDIA and console and Table:
            tabel = Table(title="Peringatan Stok Minimum", border_style="bold red")
            tabel.add_column("Kode", style="bold")
            tabel.add_column("Nama Barang")
            tabel.add_column("Stok Tersedia", justify="right", style="red")
            tabel.add_column("Batas Min", justify="right")
            for b in barang_kritis:
                tabel.add_row(b.kode_barang, b.nama_barang, f"{b.stok_tersedia} {b.satuan}", str(b.stok_minimum))
            console.print(tabel)
        else:
            print("\n" + "!" * 60)
            print("PERINGATAN STOK MINIMUM - SEGERA LAKUKAN PENGADAAN")
            for b in barang_kritis:
                print(f" * [{b.kode_barang}] {b.nama_barang} -> Sisa: {b.stok_tersedia} {b.satuan} (Min: {b.stok_minimum})")
            print("!" * 60)
    return barang_kritis


def main():
    users, daftar_barang, daftar_supplier, daftar_kategori, daftar_transaksi, daftar_aktivitas, daftar_pembeli = setup_initial_data()

    while True:
        bersihkan_layar()
        cetak_panel(
            "SIMIP - KOPERASI DESA MERAH PUTIH",
            "Akun Bawaan (3 Aktor):\n"
            " - Admin          : admin  / admin123\n"
            " - Kasir          : kasir  / kasir123\n"
            " - Petugas Gudang : gudang / gudang123\n\n"
            "Ketik 'keluar' pada Username untuk menghentikan program.",
            "cyan",
        )

        username = baca_input("\nUsername")
        if username.lower() == "keluar":
            cetak_pesan("Berhasil keluar dari SIMIP Kopdes Merah Putih.", "info")
            sys.exit(0)

        password = baca_input("Password")

        user_obj = users.get(username)
        if user_obj and user_obj.login(username, password):
            cetak_pesan(f"Selamat datang, {user_obj.nama_lengkap} (Peran: {user_obj.peran})", "sukses")
            if isinstance(user_obj, Admin):
                menu_admin(user_obj, users, daftar_barang, daftar_kategori, daftar_supplier, daftar_transaksi, daftar_aktivitas)
            elif isinstance(user_obj, Kasir):
                menu_kasir(user_obj, daftar_barang, daftar_pembeli, daftar_transaksi)
            elif isinstance(user_obj, PetugasGudang):
                menu_petugas_gudang(user_obj, daftar_barang, daftar_supplier, daftar_aktivitas)
        else:
            cetak_pesan("Username/password salah atau akun dalam status NONAKTIF.", "error")
            jeda_lanjut()


if __name__ == "__main__":
    main()