from __future__ import annotations
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation

try:
    from rich.table import Table
except ImportError:
    Table = None

from models.pembeli.kualifikasi_pembeli import KualifikasiPembeli


def _ui():
    import main2 as m
    return m


def kasir_pilih_atau_catat_pembeli(kasir, daftar_pembeli):
    ui = _ui()
    print("\n--- LANGKAH 1: PILIH ATAU CATAT PEMBELI ---")
    print(" [1] Pembeli Umum (Anonim tanpa NIK)")
    print(" [2] Pilih Pembeli Terdaftar")
    print(" [3] Catat Pembeli Baru")
    opsi_p = ui.baca_input("Pilih jenis pembeli (1-3)")

    if opsi_p == "1":
        return kasir.catat_data_pembeli(nama="Pembeli Umum", nik=None, alamat="-")

    if opsi_p == "2":
        if not daftar_pembeli:
            ui.cetak_pesan("Belum ada pembeli terdaftar.", "info")
            return None
        for idx, p in enumerate(daftar_pembeli):
            print(f" [{idx+1}] {p.nama_pembeli} | NIK: {p.nik_tampil_masked or 'Tidak Ada'} | Alamat: {p.alamat_domisili}")
        idx_p = ui.input_int("Pilih nomor pembeli") - 1
        if 0 <= idx_p < len(daftar_pembeli):
            return daftar_pembeli[idx_p]
        ui.cetak_pesan("Nomor pembeli tidak valid.", "error")
        return None

    if opsi_p == "3":
        nama_p = ui.baca_input("Nama Lengkap Pembeli")
        nik_p = ui.baca_input("NIK (16 digit numerik, kosongkan jika tidak ada)")
        if nik_p and (not nik_p.isdigit() or len(nik_p) != 16):
            ui.cetak_pesan("NIK harus berupa 16 digit numerik.", "error")
            return None
        alamat_p = ui.baca_input("Alamat Domisili")
        pembeli_baru = kasir.catat_data_pembeli(nama=nama_p, nik=nik_p or None, alamat=alamat_p)
        daftar_pembeli.append(pembeli_baru)
        ui.cetak_pesan(f"Pembeli terdaftar (NIK tersamar: {pembeli_baru.nik_tampil_masked or '-'}).", "sukses")
        return pembeli_baru

    ui.cetak_pesan("Pilihan tidak valid.", "error")
    return None


def kasir_proses_keranjang(transaksi, pembeli_aktif, daftar_barang, daftar_transaksi):
    ui = _ui()
    while True:
        barang_aktif = [b for b in daftar_barang if b.status_aktif]
        if ui.RICH_TERSEDIA and ui.console and Table:
            tabel = Table(title="Daftar Barang Aktif", border_style="cyan")
            tabel.add_column("No", justify="right")
            tabel.add_column("Nama Barang", style="bold")
            tabel.add_column("Program")
            tabel.add_column("Stok", justify="right")
            tabel.add_column("Harga", justify="right")
            for idx, b in enumerate(barang_aktif):
                prog = b.aturan_penjualan.kode_program_komoditas if b.aturan_penjualan else "-"
                tabel.add_row(str(idx + 1), b.nama_barang, prog, f"{b.stok_tersedia} {b.satuan}", f"Rp {b.dapatkan_harga_berlaku()}")
            ui.console.print(tabel)
        else:
            print("\n--- DAFTAR BARANG AKTIF ---")
            for idx, b in enumerate(barang_aktif):
                prog = f" [{b.aturan_penjualan.kode_program_komoditas}]" if b.aturan_penjualan else ""
                print(f" [{idx+1}] {b.nama_barang}{prog} | Stok: {b.stok_tersedia} {b.satuan} | Harga: Rp {b.dapatkan_harga_berlaku()}")

        pilih_b = ui.baca_input("\nPilih nomor barang (atau ketik 'bayar' / 'batal')").lower()
        if pilih_b == "bayar":
            return True
        if pilih_b == "batal":
            transaksi.batalkan_transaksi("Dibatalkan oleh kasir sebelum pembayaran.")
            daftar_transaksi.append(transaksi)
            ui.cetak_pesan("Transaksi dibatalkan.", "info")
            return False

        try:
            if not pilih_b.isdigit():
                raise ValueError("Masukkan nomor barang, 'bayar', atau 'batal'.")
            idx_b = int(pilih_b) - 1
            if not (0 <= idx_b < len(barang_aktif)):
                ui.cetak_pesan("Nomor barang tidak valid.", "error")
                continue

            brg = barang_aktif[idx_b]
            jml = ui.input_int(f"Masukkan jumlah beli ({brg.satuan})")

            if ui.apakah_wajib_pembeli_terdaftar(brg.aturan_penjualan) and pembeli_aktif.tipe_pembeli_umum:
                ui.cetak_pesan(f"Komoditas {brg.aturan_penjualan.kode_program_komoditas} mewajibkan pembeli terdaftar.", "error")
                continue

            akumulasi = 0
            if brg.aturan_penjualan:
                akumulasi = ui.hitung_akumulasi_kuota_pembeli(
                    pembeli_aktif,
                    brg.aturan_penjualan.kode_program_komoditas,
                    brg.aturan_penjualan.periode_kuota,
                    daftar_transaksi,
                )

            item_existing = next((d for d in transaksi.daftar_detail if d.barang.kode_barang == brg.kode_barang), None)
            if item_existing:
                total_jml_baru = item_existing.jumlah_beli + jml
                transaksi.hapus_item_barang(brg.kode_barang)
                hasil = transaksi.tambah_item_barang(barang=brg, jumlah=total_jml_baru, akumulasi_periode=akumulasi)
                if not hasil.apakah_lolos():
                    transaksi.tambah_item_barang(barang=brg, jumlah=item_existing.jumlah_beli, akumulasi_periode=akumulasi)
                    ui.cetak_pesan(hasil.pesan_validasi, "error")
                else:
                    ui.cetak_pesan(f"Kuantitas {brg.nama_barang} diperbarui menjadi {total_jml_baru} {brg.satuan}.", "sukses")
                    ui.cetak_pesan(f"Subtotal tagihan sementara: Rp {transaksi.total_tagihan}", "info")
            else:
                hasil = transaksi.tambah_item_barang(barang=brg, jumlah=jml, akumulasi_periode=akumulasi)
                if hasil.apakah_lolos():
                    ui.cetak_pesan(hasil.pesan_validasi, "sukses")
                    ui.cetak_pesan(f"Subtotal tagihan sementara: Rp {transaksi.total_tagihan}", "info")
                else:
                    ui.cetak_pesan(hasil.pesan_validasi, "error")

        except ValueError as e:
            ui.cetak_pesan(str(e), "error")


def kasir_proses_pembayaran(kasir, transaksi, pembeli_aktif, daftar_barang, daftar_transaksi):
    ui = _ui()
    if len(transaksi.daftar_detail) == 0:
        transaksi.batalkan_transaksi("Keranjang belanja kosong.")
        daftar_transaksi.append(transaksi)
        ui.cetak_pesan("Keranjang kosong, transaksi dibatalkan otomatis.", "info")
        return

    print("\n================ RINGKASAN TAGIHAN ================")
    for d in transaksi.daftar_detail:
        print(f" - {d.barang.nama_barang} ({d.jumlah_beli} x Rp {d.harga_satuan_saat_transaksi}) = Rp {d.subtotal}")
    print(f"TOTAL TAGIHAN: Rp {transaksi.total_tagihan}")

    while True:
        try:
            bayar_str = ui.baca_input("Masukkan nominal tunai diterima (Rp) atau 'batal'")
            if bayar_str.lower() == "batal":
                transaksi.batalkan_transaksi("Pembayaran dibatalkan kasir.")
                daftar_transaksi.append(transaksi)
                ui.cetak_pesan("Transaksi dibatalkan.", "info")
                return

            nominal_bayar = Decimal(bayar_str)
            pembayaran = transaksi.proses_pembayaran(nominal_bayar=nominal_bayar, metode="TUNAI")
            transaksi.selesaikan_transaksi()
            daftar_transaksi.append(transaksi)

            rincian_item = "\n".join(
                f"{d.barang.nama_barang} x{d.jumlah_beli} @Rp {d.harga_satuan_saat_transaksi} = Rp {d.subtotal}"
                for d in transaksi.daftar_detail
            )
            isi_struk = (
                f"No. transaksi : {transaksi.nomor_transaksi}\n"
                f"Waktu         : {transaksi.waktu_transaksi.strftime('%Y-%m-%d %H:%M:%S')}\n"
                f"Kasir         : {kasir.nama_lengkap}\n"
                f"Pembeli       : {pembeli_aktif.nama_pembeli} ({pembeli_aktif.nik_tampil_masked or 'Umum'})\n"
                f"--------------------------------------------------\n"
                f"{rincian_item}\n"
                f"--------------------------------------------------\n"
                f"Total tagihan : Rp {transaksi.total_tagihan}\n"
                f"Tunai dibayar : Rp {pembayaran.nominal_dibayar}\n"
                f"Kembalian     : Rp {pembayaran.nominal_kembalian}"
            )
            ui.cetak_panel("STRUK PEMBAYARAN - KOPDES MERAH PUTIH", isi_struk, "green")

            ui.cek_peringatan_stok_minimum(daftar_barang)
            return
        except (ValueError, InvalidOperation) as e:
            ui.cetak_pesan(f"Gagal pembayaran: {e}", "error")


def kasir_daftar_kualifikasi(daftar_barang, daftar_pembeli):
    ui = _ui()
    print("\n--- TAMBAH KUALIFIKASI KOMODITAS PEMBELI ---")
    if not daftar_pembeli:
        ui.cetak_pesan("Belum ada pembeli terdaftar.", "info")
        return

    for idx, p in enumerate(daftar_pembeli):
        print(f" [{idx+1}] {p.nama_pembeli} | NIK: {p.nik_tampil_masked or '-'}")

    idx_p = ui.input_int("Pilih nomor pembeli") - 1
    if not (0 <= idx_p < len(daftar_pembeli)):
        ui.cetak_pesan("Nomor pembeli tidak valid.", "error")
        return

    p = daftar_pembeli[idx_p]
    program_aktif = sorted({
        b.aturan_penjualan.kode_program_komoditas
        for b in daftar_barang
        if b.aturan_penjualan and b.aturan_penjualan.status_aktif
    })
    if program_aktif:
        print(f"Program komoditas terdaftar saat ini: {', '.join(program_aktif)}")

    prog = ui.baca_input("Kode Program Komoditas").upper()
    kat_sasaran = ui.baca_input("Kategori Sasaran (mis. RUMAH_TANGGA / USAHA_MIKRO / PETANI_SASARAN / NELAYAN_SASARAN)").upper()
    no_dok = ui.baca_input("Nomor Dokumen Pendukung (mis. No. KK / Kartu Tani)")
    masa_hari = ui.input_int("Masa berlaku dalam hari (mis. 365)")

    kual = KualifikasiPembeli(
        id_kualifikasi=f"KUAL-{datetime.now().strftime('%H%M%S')}",
        kode_program_komoditas=prog,
        kategori_sasaran=kat_sasaran,
        nomor_dokumen_pendukung=no_dok or None,
        status_verifikasi=True,
        tanggal_berlaku_sampai=date.today() + timedelta(days=masa_hari),
    )
    p.tambah_kualifikasi_komoditas(kual)
    ui.cetak_pesan(f"Kualifikasi {prog} ({kat_sasaran}) ditambahkan untuk {p.nama_pembeli}.", "sukses")


def menu_kasir(kasir, daftar_barang, daftar_pembeli, daftar_transaksi):
    ui = _ui()
    while True:
        ui.bersihkan_layar()
        ui.cetak_panel(
            f"MENU KASIR ({kasir.nama_lengkap} - Shift {kasir.shift_kerja})",
            "1. Transaksi Penjualan Baru\n"
            "2. Daftarkan Kualifikasi Komoditas Pembeli\n"
            "3. Riwayat Penjualan Saya\n"
            "4. Logout",
            "cyan",
        )
        pilih = ui.baca_input("Pilih menu (1-4)")

        try:
            if pilih == "1":
                pembeli_aktif = kasir_pilih_atau_catat_pembeli(kasir, daftar_pembeli)
                if not pembeli_aktif:
                    ui.jeda_lanjut()
                    continue
                transaksi = kasir.buat_transaksi_baru(pembeli=pembeli_aktif)
                ui.cetak_pesan(f"Draft Transaksi dibuat: {transaksi.nomor_transaksi}", "sukses")
                if kasir_proses_keranjang(transaksi, pembeli_aktif, daftar_barang, daftar_transaksi):
                    kasir_proses_pembayaran(kasir, transaksi, pembeli_aktif, daftar_barang, daftar_transaksi)
                ui.jeda_lanjut()

            elif pilih == "2":
                kasir_daftar_kualifikasi(daftar_barang, daftar_pembeli)
                ui.jeda_lanjut()

            elif pilih == "3":
                print(f"\n--- RIWAYAT PENJUALAN KASIR: {kasir.nama_lengkap} ---")
                tx_saya = [tx for tx in daftar_transaksi if tx.kasir.id_user == kasir.id_user]
                if not tx_saya:
                    ui.cetak_pesan("Anda belum memproses transaksi apa pun.", "info")
                for tx in tx_saya:
                    print(f" - [{tx.nomor_transaksi}] {tx.waktu_transaksi.strftime('%Y-%m-%d %H:%M')} | "
                          f"Pembeli: {tx.pembeli.nama_pembeli} | Status: {tx.status_transaksi} | Total: Rp {tx.total_tagihan}")
                ui.jeda_lanjut()

            elif pilih == "4":
                kasir.logout()
                ui.cetak_pesan("Logout dari akun Kasir.", "info")
                break
            else:
                ui.cetak_pesan("Pilihan tidak valid.", "error")
                ui.jeda_lanjut()
        except Exception as e:
            ui.cetak_pesan(str(e), "error")
            ui.jeda_lanjut()