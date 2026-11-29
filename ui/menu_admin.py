from __future__ import annotations
from datetime import date, datetime

try:
    from rich.table import Table
except ImportError:
    Table = None

from models.pengguna.user import User
from models.pengguna.admin import Admin
from models.pengguna.kasir import Kasir
from models.pengguna.petugas_gudang import PetugasGudang
from models.inventaris.kategori import Kategori
from models.inventaris.supplier import Supplier
from models.inventaris.barang import Barang
from models.pembeli.aturan_penjualan import AturanPenjualan
from models.transaksi.layanan_laporan import LayananLaporan


def _ui():
    import main2 as m
    return m


def admin_kelola_pengguna(admin, users):
    ui = _ui()
    if ui.RICH_TERSEDIA and ui.console and Table:
        tabel = Table(title="Daftar Pengguna Sistem", border_style="white")
        tabel.add_column("ID")
        tabel.add_column("Username", style="bold")
        tabel.add_column("Nama Lengkap")
        tabel.add_column("Peran")
        tabel.add_column("Status")
        for u in users.values():
            st = "[green]AKTIF[/white]" if u.status_aktif else "[white]NONAKTIF[/white]"
            tabel.add_row(u.id_user, u.username, u.nama_lengkap, u.peran, st)
        ui.console.print(tabel)
    else:
        print("\n--- DAFTAR PENGGUNA ---")
        for u in users.values():
            st = "AKTIF" if u.status_aktif else "NONAKTIF"
            print(f" - [{u.id_user}] {u.username} | {u.nama_lengkap} | Peran: {u.peran} | Status: {st}")

    aksi = ui.baca_input("\nAksi (tambah / ubah / aktifkan / nonaktifkan / kembali)").lower()
    if aksi == "tambah":
        uname = ui.baca_input("Username baru")
        if not uname or uname in users:
            ui.cetak_pesan("Username kosong atau sudah digunakan.", "error")
            return
        pw = ui.baca_input("Password (min 6 karakter)")
        if len(pw) < 6:
            ui.cetak_pesan("Password minimal 6 karakter.", "error")
            return
        nama = ui.baca_input("Nama lengkap")
        peran = ui.baca_input("Peran (ADMIN / KASIR / PETUGAS_GUDANG)").upper()
        uid = f"U-{len(users)+1:02d}"

        if peran == "ADMIN":
            u_baru = Admin(uid, uname, User.hash_password(pw), nama)
        elif peran == "KASIR":
            shift = ui.baca_input("Shift kerja (Pagi/Siang/Malam)")
            u_baru = Kasir(uid, uname, User.hash_password(pw), nama, shift)
        elif peran == "PETUGAS_GUDANG":
            u_baru = PetugasGudang(uid, uname, User.hash_password(pw), nama)
        else:
            ui.cetak_pesan("Peran tidak valid.", "error")
            return

        admin.kelola_pengguna(u_baru, "tambah")
        users[uname] = u_baru
        ui.cetak_pesan(f"Pengguna '{uname}' berhasil ditambahkan.", "sukses")

    elif aksi == "ubah":
        uname = ui.baca_input("Masukkan username yang diubah")
        if uname not in users:
            ui.cetak_pesan("Username tidak ditemukan.", "error")
            return
        nama_baru = ui.baca_input(f"Nama lengkap baru ({users[uname].nama_lengkap}, Enter jika tetap)")
        if nama_baru:
            users[uname].nama_lengkap = nama_baru
        admin.kelola_pengguna(users[uname], "ubah")
        ui.cetak_pesan(f"Data pengguna '{uname}' diperbarui.", "sukses")

    elif aksi in ("aktifkan", "nonaktifkan"):
        uname = ui.baca_input("Masukkan username target")
        if uname not in users:
            ui.cetak_pesan("Username tidak ditemukan.", "error")
        elif uname == admin.username:
            ui.cetak_pesan("Tidak dapat menonaktifkan akun sendiri yang sedang login.", "error")
        else:
            admin.kelola_pengguna(users[uname], aksi)
            ui.cetak_pesan(f"Status akun '{uname}' berhasil di-{aksi}.", "sukses")


def admin_kelola_barang(admin, daftar_barang, daftar_kategori):
    ui = _ui()
    if ui.RICH_TERSEDIA and ui.console and Table:
        tabel = Table(title="Daftar Master Barang", border_style="cyan")
        tabel.add_column("Kode", style="bold")
        tabel.add_column("Nama Produk")
        tabel.add_column("Kategori")
        tabel.add_column("Harga Dasar", justify="right")
        tabel.add_column("Harga Jual", justify="right")
        tabel.add_column("Stok", justify="right")
        tabel.add_column("Program")
        tabel.add_column("Status")
        for b in daftar_barang:
            st = "[white]AKTIF[/white]" if b.status_aktif else "[red]NONAKTIF[/red]"
            prog = b.aturan_penjualan.kode_program_komoditas if b.aturan_penjualan else "UMUM"
            kat = b.kategori.nama_kategori if b.kategori else "-"
            tabel.add_row(
                b.kode_barang,
                b.nama_barang,
                kat,
                f"Rp {b.harga_dasar}",
                f"Rp {b.dapatkan_harga_berlaku()}",
                f"{b.stok_tersedia} {b.satuan}",
                prog,
                st,
            )
        ui.console.print(tabel)
    else:
        print("\n--- DAFTAR MASTER BARANG ---")
        for b in daftar_barang:
            st = "AKTIF" if b.status_aktif else "NONAKTIF"
            prog = b.aturan_penjualan.kode_program_komoditas if b.aturan_penjualan else "UMUM"
            kat = b.kategori.nama_kategori if b.kategori else "-"
            print(f" - [{b.kode_barang}] {b.nama_barang} | Kat: {kat} | "
                  f"Dasar: Rp {b.harga_dasar} | Jual: Rp {b.dapatkan_harga_berlaku()} | Stok: {b.stok_tersedia} {b.satuan} | Program: {prog} | [{st}]")

    aksi = ui.baca_input("\nAksi (tambah / ubah / aktifkan / nonaktifkan / kembali)").lower()
    if aksi == "tambah":
        saran_kode = f"BRG-{len(daftar_barang)+1:03d}"
        kode = (ui.baca_input(f"Kode Barang unik (contoh {saran_kode})") or saran_kode).upper()
        if ui.cari_barang(daftar_barang, kode):
            ui.cetak_pesan("Kode barang sudah terdaftar.", "error")
            return
        nama = ui.baca_input("Nama Produk")
        satuan = ui.baca_input("Satuan (Pak/Pouch/Tabung/Kg/Sak/Pcs/dll)")
        harga = ui.input_decimal("Harga Dasar (Rp)")
        stok_min = ui.input_int("Batas Stok Minimum")

        print("Pilih Kategori:")
        for i, k in enumerate(daftar_kategori):
            print(f" [{i+1}] {k.nama_kategori}")
        idx_k = ui.input_int("Nomor kategori") - 1
        kat_pilih = daftar_kategori[idx_k] if 0 <= idx_k < len(daftar_kategori) else None

        brg_baru = Barang(kode, nama, satuan, harga, 0, stok_min, True, kat_pilih, None)
        admin.kelola_barang(brg_baru, "tambah")
        daftar_barang.append(brg_baru)
        ui.cetak_pesan(f"Produk '{nama}' ({kode}) ditambahkan dengan stok awal 0.", "sukses")
        ui.cetak_pesan("Jika produk memiliki HET/kuota khusus, atur melalui Menu 4.", "info")

    elif aksi == "ubah":
        kode = ui.baca_input("Masukkan Kode Barang yang akan diubah").upper()
        brg = ui.cari_barang(daftar_barang, kode)
        if not brg:
            ui.cetak_pesan("Barang tidak ditemukan.", "error")
            return
        brg.nama_barang = ui.baca_input(f"Nama baru ({brg.nama_barang})") or brg.nama_barang
        h_baru = ui.input_decimal(f"Harga dasar baru (Rp {brg.harga_dasar}, Enter jika tetap)", boleh_kosong=True)
        if h_baru is not None:
            brg.harga_dasar = h_baru
            if brg.aturan_penjualan and brg.aturan_penjualan.harga_eceran_tertinggi:
                if h_baru > brg.aturan_penjualan.harga_eceran_tertinggi:
                    ui.cetak_pesan(
                        f"Harga dasar (Rp {h_baru}) melebihi HET (Rp {brg.aturan_penjualan.harga_eceran_tertinggi}). "
                        f"Harga jual otomatis dibatasi ke HET.",
                        "warning",
                    )
        admin.kelola_barang(brg, "ubah")
        ui.cetak_pesan("Data barang diperbarui.", "sukses")

    elif aksi in ("aktifkan", "nonaktifkan"):
        kode = ui.baca_input(f"Masukkan Kode Barang yang akan di-{aksi}").upper()
        brg = ui.cari_barang(daftar_barang, kode)
        if not brg:
            ui.cetak_pesan("Barang tidak ditemukan.", "error")
            return
        admin.kelola_barang(brg, aksi)
        ui.cetak_pesan(f"Barang {brg.nama_barang} berhasil di-{aksi}.", "sukses")


def admin_kelola_kategori_supplier(admin, daftar_kategori, daftar_supplier):
    ui = _ui()
    if ui.RICH_TERSEDIA and ui.console and Table:
        t_kat = Table(title="Daftar Kategori", border_style="cyan")
        t_kat.add_column("ID")
        t_kat.add_column("Nama Kategori")
        t_kat.add_column("Deskripsi")
        for k in daftar_kategori:
            t_kat.add_row(k.id_kategori, k.nama_kategori, k.deskripsi)
        ui.console.print(t_kat)

        t_sup = Table(title="Daftar Supplier", border_style="cyan")
        t_sup.add_column("ID")
        t_sup.add_column("Nama Supplier")
        t_sup.add_column("Jenis Instansi")
        t_sup.add_column("Telepon")
        for s in daftar_supplier:
            t_sup.add_row(s.id_supplier, s.nama_supplier, s.jenis_instansi, s.kontak_telepon)
        ui.console.print(t_sup)
    else:
        print("\n--- KATEGORI ---")
        for k in daftar_kategori:
            print(f" - [{k.id_kategori}] {k.nama_kategori}: {k.deskripsi}")
        print("\n--- SUPPLIER ---")
        for s in daftar_supplier:
            print(f" - [{s.id_supplier}] {s.nama_supplier} ({s.jenis_instansi}) | Telp: {s.kontak_telepon}")

    sub = ui.baca_input("\nAksi (tambah_kategori / tambah_supplier / ubah_kategori / ubah_supplier / kembali)").lower()
    if sub == "tambah_kategori":
        kid = f"KAT-{len(daftar_kategori)+1:02d}"
        kat_baru = Kategori(kid, ui.baca_input("Nama Kategori"), ui.baca_input("Deskripsi"))
        admin.kelola_kategori(kat_baru, "tambah")
        daftar_kategori.append(kat_baru)
        ui.cetak_pesan("Kategori ditambahkan.", "sukses")

    elif sub == "tambah_supplier":
        sid = f"SUP-{len(daftar_supplier)+1:02d}"
        snama = ui.baca_input("Nama Supplier")
        sjenis = ui.baca_input("Jenis Instansi (BUMN_BULOG / AGEN_PERTAMINA / DISTRIBUTOR_UMUM / dll)").upper()
        stelp = ui.baca_input("Telepon")
        salamat = ui.baca_input("Alamat")
        sup_baru = Supplier(sid, snama, sjenis, stelp, salamat)
        admin.kelola_supplier(sup_baru, "tambah")
        daftar_supplier.append(sup_baru)
        ui.cetak_pesan("Supplier ditambahkan.", "sukses")

    elif sub == "ubah_kategori":
        id_kat = ui.baca_input("ID kategori yang diubah").upper()
        target = next((k for k in daftar_kategori if k.id_kategori == id_kat), None)
        if not target:
            ui.cetak_pesan("ID kategori tidak ditemukan.", "error")
            return
        target.perbarui_info(ui.baca_input("Nama baru"), ui.baca_input("Deskripsi baru"))
        admin.kelola_kategori(target, "ubah")
        ui.cetak_pesan("Kategori diperbarui.", "sukses")

    elif sub == "ubah_supplier":
        id_sup = ui.baca_input("ID supplier yang diubah").upper()
        target = next((s for s in daftar_supplier if s.id_supplier == id_sup), None)
        if not target:
            ui.cetak_pesan("ID supplier tidak ditemukan.", "error")
            return
        target.perbarui_kontak(ui.baca_input("Telepon baru"), ui.baca_input("Alamat baru"))
        admin.kelola_supplier(target, "ubah")
        ui.cetak_pesan("Kontak supplier diperbarui.", "sukses")


def admin_atur_penjualan(admin, daftar_barang):
    ui = _ui()
    print("\n--- PENGATURAN ATURAN PENJUALAN & HET ---")
    for i, b in enumerate(daftar_barang):
        het_info = "Tidak Ada (Produk Umum)"
        if b.aturan_penjualan:
            het_info = f"[{b.aturan_penjualan.kode_program_komoditas}] HET Rp {b.aturan_penjualan.harga_eceran_tertinggi}"
        print(f" [{i+1}] {b.nama_barang} | Harga Dasar: Rp {b.harga_dasar} | Aturan: {het_info}")

    idx = ui.input_int("Pilih nomor barang") - 1
    if not (0 <= idx < len(daftar_barang)):
        ui.cetak_pesan("Nomor barang tidak valid.", "error")
        return

    b = daftar_barang[idx]
    mode_aturan = ui.baca_input("Aksi (atur / hapus_aturan)").lower() or "atur"
    if mode_aturan == "hapus_aturan":
        b.aturan_penjualan = None
        ui.cetak_pesan(f"Aturan khusus dicabut. {b.nama_barang} sekarang dijual sebagai produk umum.", "sukses")
        return

    prog = ui.baca_input("Kode Program Komoditas (mis. BERAS_SPHP / MINYAKITA / LPG_3KG / PUPUK_SUBSIDI)").upper()
    het_baru = ui.input_decimal("Harga Eceran Tertinggi / HET baru (Rp)")
    max_tx = ui.input_int("Batas maksimal per transaksi (angka)")
    max_per = ui.input_int("Batas maksimal per periode (kosongkan jika tanpa batas)", boleh_kosong=True)
    periode = ui.baca_input("Periode kuota (HARIAN / MINGGUAN / BULANAN)").upper() or "HARIAN"
    wajib_nik = ui.baca_input("Wajib verifikasi NIK 16 digit? (y/n)").lower() == "y"
    kat_izin_str = ui.baca_input("Kategori sasaran diizinkan (pisahkan koma, mis. RUMAH_TANGGA,PETANI_SASARAN atau kosong)")
    kat_izin = [x.strip().upper() for x in kat_izin_str.split(",") if x.strip()]

    aturan_baru = AturanPenjualan(
        id_aturan=f"ATR-{datetime.now().strftime('%H%M%S')}",
        kode_program_komoditas=prog,
        harga_eceran_tertinggi=het_baru,
        batas_maksimal_per_transaksi=max_tx,
        batas_maksimal_per_periode=max_per,
        periode_kuota=periode,
        wajib_identitas_nik=wajib_nik,
        daftar_kategori_pembeli_diizinkan=kat_izin,
        status_aktif=True,
    )
    admin.tetapkan_aturan_penjualan(b, aturan_baru)
    if b.harga_dasar > het_baru:
        ui.cetak_pesan(
            f"Harga dasar (Rp {b.harga_dasar}) > HET baru (Rp {het_baru}). Harga jual dibatasi ke Rp {het_baru}.",
            "warning",
        )
    ui.cetak_pesan("Aturan penjualan baru berhasil diterapkan!", "sukses")


def admin_laporan_dan_audit(daftar_transaksi, daftar_barang, daftar_aktivitas, mode: str):
    ui = _ui()
    svc = LayananLaporan(daftar_transaksi, daftar_barang, daftar_aktivitas)
    if mode == "laporan":
        hari_ini = date.today()
        lap_jual = svc.hasilkan_laporan_penjualan(date(hari_ini.year, 1, 1), hari_ini)
        ringkasan = (
            f"Periode           : {lap_jual['periode_awal']} s.d. {lap_jual['periode_akhir']}\n"
            f"Transaksi selesai : {lap_jual['jumlah_transaksi']}\n"
            f"Total item terjual: {lap_jual['total_item_terjual']}\n"
            f"Total omset       : Rp {lap_jual['total_omset']}"
        )
        ui.cetak_panel("LAPORAN PENJUALAN", ringkasan, "green")

        hanya_kritis = ui.baca_input("Tampilkan hanya barang stok kritis? (y/n)").lower() == "y"
        baris_stok = svc.hasilkan_laporan_persediaan(hanya_kritis)
        if ui.RICH_TERSEDIA and ui.console and Table:
            tabel = Table(title="Laporan Persediaan", border_style="cyan")
            tabel.add_column("Kode")
            tabel.add_column("Nama Barang")
            tabel.add_column("Stok", justify="right")
            tabel.add_column("Min", justify="right")
            tabel.add_column("Status")
            for st in baris_stok:
                status_teks = "[bold red]KRITIS <= MIN[/bold red]" if st["status_kritis"] else "[green]AMAN[/green]"
                tabel.add_row(st["kode_barang"], st["nama_barang"], f"{st['stok_tersedia']} {st['satuan']}", str(st["stok_minimum"]), status_teks)
            ui.console.print(tabel)
        else:
            print("\n================ LAPORAN PERSEDIAAN ===============")
            for st in baris_stok:
                flag = " [STOK KRITIS <= MIN]" if st["status_kritis"] else ""
                print(f" - [{st['kode_barang']}] {st['nama_barang']}: Stok={st['stok_tersedia']} {st['satuan']} (Min={st['stok_minimum']}){flag}")
    else:
        print("\n--- AUDIT RIWAYAT TRANSAKSI (SEMUA) ---")
        if not daftar_transaksi:
            ui.cetak_pesan("Belum ada riwayat transaksi penjualan.", "info")
        else:
            print("Daftar transaksi tersedia:")
            for tx in daftar_transaksi:
                print(f" - [{tx.nomor_transaksi}] {tx.waktu_transaksi.strftime('%Y-%m-%d %H:%M')} | Kasir: {tx.kasir.nama_lengkap} | "
                      f"Pembeli: {tx.pembeli.nama_pembeli} (NIK: {tx.pembeli.nik_tampil_masked or '-'}) | Status: {tx.status_transaksi} | Total: Rp {tx.total_tagihan}")

            kunci = ui.baca_input("\nCari kata kunci (nomor tx / pembeli / kasir, kosong=lewati): ")
            st_filter = ui.baca_input("Filter status (SELESAI / DIBATALKAN / DITOLAK, kosong=semua): ")
            if kunci or st_filter:
                hasil_tx = svc.cari_riwayat_transaksi(kunci, st_filter or None)
                print("\nHasil filter transaksi:")
                if not hasil_tx:
                    ui.cetak_pesan("Tidak ada transaksi yang cocok dengan filter.", "info")
                else:
                    for tx in hasil_tx:
                        print(f" - [{tx.nomor_transaksi}] {tx.waktu_transaksi.strftime('%Y-%m-%d %H:%M')} | Kasir: {tx.kasir.nama_lengkap} | "
                              f"Pembeli: {tx.pembeli.nama_pembeli} (NIK: {tx.pembeli.nik_tampil_masked or '-'}) | Status: {tx.status_transaksi} | Total: Rp {tx.total_tagihan}")

        print("\n--- AUDIT RIWAYAT PERSEDIAAN (SEMUA) ---")
        if not daftar_aktivitas:
            ui.cetak_pesan("Belum ada riwayat mutasi stok persediaan.", "info")
        else:
            print("Daftar aktivitas persediaan tersedia:")
            for akt in daftar_aktivitas:
                r = akt.dapatkan_ringkasan_audit()
                print(f" - [{r['id_aktivitas']}] {akt.__class__.__name__} | [{r['kode_barang']}] {r['nama_barang']} | "
                      f"Stok: {r['stok_sebelum']} -> {r['stok_sesudah']} ({r['jumlah_perubahan']:+d}) | Petugas: {r['nama_petugas']}")

            kd_filter = ui.baca_input("\nFilter kode barang (kosong=lewati): ")
            if kd_filter:
                hasil_akt = svc.cari_riwayat_persediaan(kd_filter, None)
                print("\nHasil filter persediaan:")
                if not hasil_akt:
                    ui.cetak_pesan("Tidak ada aktivitas persediaan yang cocok dengan filter.", "info")
                else:
                    for akt in hasil_akt:
                        r = akt.dapatkan_ringkasan_audit()
                        print(f" - [{r['id_aktivitas']}] {akt.__class__.__name__} | [{r['kode_barang']}] {r['nama_barang']} | "
                              f"Stok: {r['stok_sebelum']} -> {r['stok_sesudah']} ({r['jumlah_perubahan']:+d}) | Petugas: {r['nama_petugas']}")


def menu_admin(admin, users, daftar_barang, daftar_kategori, daftar_supplier, daftar_transaksi, daftar_aktivitas):
    ui = _ui()
    while True:
        ui.bersihkan_layar()
        ui.cetak_panel(
            f"MENU ADMIN ({admin.nama_lengkap})",
            "1. Kelola pengguna sistem\n"
            "2. Kelola master barang / tambah produk\n"
            "3. Kelola kategori & supplier\n"
            "4. Tetapkan / cabut aturan penjualan & HET komoditas\n"
            "5. Laporan penjualan & persediaan\n"
            "6. Audit riwayat transaksi & mutasi stok\n"
            "7. Logout",
            "cyan",
        )
        pilih = ui.baca_input("Pilih menu (1-7)")

        try:
            if pilih == "1":
                admin_kelola_pengguna(admin, users)
                ui.jeda_lanjut()
            elif pilih == "2":
                admin_kelola_barang(admin, daftar_barang, daftar_kategori)
                ui.jeda_lanjut()
            elif pilih == "3":
                admin_kelola_kategori_supplier(admin, daftar_kategori, daftar_supplier)
                ui.jeda_lanjut()
            elif pilih == "4":
                admin_atur_penjualan(admin, daftar_barang)
                ui.jeda_lanjut()
            elif pilih == "5":
                admin_laporan_dan_audit(daftar_transaksi, daftar_barang, daftar_aktivitas, "laporan")
                ui.jeda_lanjut()
            elif pilih == "6":
                admin_laporan_dan_audit(daftar_transaksi, daftar_barang, daftar_aktivitas, "audit")
                ui.jeda_lanjut()
            elif pilih == "7":
                admin.logout()
                ui.cetak_pesan("Logout dari akun Admin.", "info")
                break
            else:
                ui.cetak_pesan("Pilihan tidak valid.", "error")
                ui.jeda_lanjut()
        except Exception as e:
            ui.cetak_pesan(str(e), "error")
            ui.jeda_lanjut()