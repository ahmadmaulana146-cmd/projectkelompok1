from __future__ import annotations

try:
    from rich.table import Table
except ImportError:
    Table = None


def _ui():
    import main2 as m
    return m


def gudang_catat_mutasi(petugas, daftar_barang, daftar_supplier, daftar_aktivitas, jenis: str):
    ui = _ui()
    if not daftar_barang:
        ui.cetak_pesan("Master barang kosong.", "error")
        return

    print("\n--- PILIH BARANG ---")
    for idx, b in enumerate(daftar_barang):
        print(f" [{idx+1}] [{b.kode_barang}] {b.nama_barang} | Stok Saat Ini: {b.stok_tersedia} {b.satuan}")

    idx_b = ui.input_int("Pilih nomor barang") - 1
    if not (0 <= idx_b < len(daftar_barang)):
        ui.cetak_pesan("Nomor barang tidak valid.", "error")
        return
    brg = daftar_barang[idx_b]

    if jenis == "masuk":
        print("\n--- FORM BARANG MASUK ---")
        for i, s in enumerate(daftar_supplier):
            print(f" [{i+1}] {s.nama_supplier} ({s.jenis_instansi})")
        idx_s = ui.input_int("Pilih nomor supplier") - 1
        if not (0 <= idx_s < len(daftar_supplier)):
            ui.cetak_pesan("Supplier tidak valid.", "error")
            return
        sup = daftar_supplier[idx_s]
        jml = ui.input_int(f"Jumlah masuk ({brg.satuan})")
        no_sj = ui.baca_input("Nomor Surat Jalan (wajib diisi)")
        harga_beli = ui.input_decimal("Harga beli satuan (Rp)")
        ket = ui.baca_input("Catatan tambahan")

        akt = petugas.catat_barang_masuk(brg, sup, jml, no_sj, harga_beli, ket)
        daftar_aktivitas.append(akt)
        ui.cetak_pesan(f"Barang masuk tercatat (ID: {akt.id_aktivitas}). Stok baru: {brg.stok_tersedia} {brg.satuan}.", "sukses")

    elif jenis == "keluar":
        print("\n--- FORM BARANG KELUAR NONPENJUALAN ---")
        jml = ui.input_int(f"Jumlah keluar ({brg.satuan})")
        keperluan = ui.baca_input("Keperluan (RUSAK / KEDALUWARSA / KEBUTUHAN_INTERNAL)").upper()
        if keperluan not in ("RUSAK", "KEDALUWARSA", "KEBUTUHAN_INTERNAL"):
            ui.cetak_pesan("Jenis keperluan harus RUSAK, KEDALUWARSA, atau KEBUTUHAN_INTERNAL.", "error")
            return
        penerima = ui.baca_input("Nama penerima / penanggung jawab")
        ket = ui.baca_input("Catatan")

        akt = petugas.catat_barang_keluar(brg, jml, keperluan, penerima, ket)
        daftar_aktivitas.append(akt)
        ui.cetak_pesan(f"Barang keluar tercatat (ID: {akt.id_aktivitas}). Stok baru: {brg.stok_tersedia} {brg.satuan}.", "sukses")

    elif jenis == "opname":
        print("\n--- FORM STOCK OPNAME ---")
        stok_fisik = ui.input_int(f"Masukkan stok fisik hasil hitung aktual ({brg.satuan})")
        if stok_fisik == brg.stok_tersedia:
            ui.cetak_pesan("Stok fisik sama dengan stok sistem (selisih 0). Penyesuaian dibatalkan.", "info")
            return
        alasan = ui.baca_input("Alasan penyesuaian stok (wajib diisi)")
        ket = ui.baca_input("Catatan tambahan")

        akt = petugas.catat_penyesuaian_stok(brg, stok_fisik, alasan, ket)
        daftar_aktivitas.append(akt)
        ui.cetak_pesan(f"Stock opname tercatat (ID: {akt.id_aktivitas}). Selisih: {akt.selisih_stok:+d}. Stok akhir: {brg.stok_tersedia}.", "sukses")


def gudang_tampilkan_riwayat(daftar_aktivitas):
    ui = _ui()
    if not daftar_aktivitas:
        ui.cetak_pesan("Belum ada riwayat mutasi gudang.", "info")
        return

    if ui.RICH_TERSEDIA and ui.console and Table:
        tabel = Table(title="Riwayat Aktivitas Persediaan (Baca Saja)", border_style="cyan")
        tabel.add_column("ID")
        tabel.add_column("Waktu")
        tabel.add_column("Jenis")
        tabel.add_column("Barang")
        tabel.add_column("Perubahan Stok")
        tabel.add_column("Petugas")
        tabel.add_column("Catatan")
        for akt in daftar_aktivitas:
            r = akt.dapatkan_ringkasan_audit()
            tabel.add_row(
                r["id_aktivitas"],
                r["waktu_aktivitas"][:19],
                akt.__class__.__name__,
                r["nama_barang"],
                f"{r['stok_sebelum']} -> {r['stok_sesudah']} ({r['jumlah_perubahan']:+d})",
                r["nama_petugas"],
                r["catatan"],
            )
        ui.console.print(tabel)
    else:
        print("\n--- RIWAYAT AKTIVITAS PERSEDIAAN (BACA SAJA) ---")
        for akt in daftar_aktivitas:
            r = akt.dapatkan_ringkasan_audit()
            print(f" - [{r['id_aktivitas']}] {r['waktu_aktivitas'][:19]} | {akt.__class__.__name__} | "
                  f"{r['nama_barang']} | {r['stok_sebelum']} -> {r['stok_sesudah']} ({r['jumlah_perubahan']:+d}) | "
                  f"Petugas: {r['nama_petugas']} | Ket: {r['catatan']}")


def menu_petugas_gudang(petugas, daftar_barang, daftar_supplier, daftar_aktivitas):
    ui = _ui()
    while True:
        ui.bersihkan_layar()
        ui.cek_peringatan_stok_minimum(daftar_barang)
        ui.cetak_panel(
            f"MENU PETUGAS GUDANG ({petugas.nama_lengkap})",
            "1. Catat barang masuk dari supplier\n"
            "2. Catat barang keluar nonpenjualan\n"
            "3. Penyesuaian stok / stock opname\n"
            "4. Lihat semua riwayat aktivitas persediaan\n"
            "5. Logout",
            "cyan",
        )
        pilih = ui.baca_input("Pilih menu (1-5)")

        try:
            if pilih == "1":
                gudang_catat_mutasi(petugas, daftar_barang, daftar_supplier, daftar_aktivitas, "masuk")
                ui.jeda_lanjut()
            elif pilih == "2":
                gudang_catat_mutasi(petugas, daftar_barang, daftar_supplier, daftar_aktivitas, "keluar")
                ui.jeda_lanjut()
            elif pilih == "3":
                gudang_catat_mutasi(petugas, daftar_barang, daftar_supplier, daftar_aktivitas, "opname")
                ui.jeda_lanjut()
            elif pilih == "4":
                gudang_tampilkan_riwayat(daftar_aktivitas)
                ui.jeda_lanjut()
            elif pilih == "5":
                petugas.logout()
                ui.cetak_pesan("Logout dari akun Petugas Gudang.", "info")
                break
            else:
                ui.cetak_pesan("Pilihan tidak valid.", "error")
                ui.jeda_lanjut()
        except Exception as e:
            ui.cetak_pesan(str(e), "error")
            ui.jeda_lanjut()