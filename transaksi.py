"""Definisi interface IPenilaianTransaksi serta class Transaksi dan turunannya."""

from abc import ABC, abstractmethod
from datetime import datetime

from barang import Barang
from exceptions import TransaksiTidakValidError
from pengguna import Mahasiswa


class IPenilaianTransaksi(ABC):
    """Interface kontrak perhitungan nilai untuk setiap jenis transaksi."""

    @abstractmethod
    def hitung_nilai(self) -> float:
        """Menghitung nilai transaksi (total bayar atau selisih barter)."""
        pass

    @abstractmethod
    def ringkasan_nilai(self) -> str:
        """Mengembalikan keterangan singkat terkait hasil perhitungan nilai."""
        pass


class Transaksi(IPenilaianTransaksi, ABC):
    """Class induk abstrak untuk transaksi jual beli maupun barter."""

    total_transaksi: int = 0

    def __init__(
        self, kode_transaksi: str, pengaju: Mahasiswa, barang_utama: Barang
    ) -> None:
        if not barang_utama.is_tersedia():
            raise TransaksiTidakValidError(
                f"Barang '{barang_utama.get_nama_barang()}' sudah tidak tersedia."
            )
        if barang_utama.get_pemilik().get_id_pengguna() == pengaju.get_id_pengguna():
            raise TransaksiTidakValidError(
                "Mahasiswa tidak dapat mengajukan transaksi untuk barang milik sendiri."
            )

        self._kode_transaksi = kode_transaksi
        self._tanggal = datetime.now().strftime("%d-%m-%Y %H:%M")
        self._status = "Menunggu"
        self._pengaju = pengaju
        self._pemilik_barang = barang_utama.get_pemilik()
        self._barang_utama = barang_utama
        Transaksi.total_transaksi += 1

    def get_kode_transaksi(self) -> str:
        return self._kode_transaksi

    def get_tanggal(self) -> str:
        return self._tanggal

    def get_status(self) -> str:
        return self._status

    def get_pengaju(self) -> Mahasiswa:
        return self._pengaju

    def get_pemilik_barang(self) -> Mahasiswa:
        return self._pemilik_barang

    def get_barang_utama(self) -> Barang:
        return self._barang_utama

    def setujui(self) -> None:
        if self._status != "Menunggu":
            raise TransaksiTidakValidError("Transaksi ini sudah diproses sebelumnya.")
        if not self._barang_utama.is_tersedia():
            raise TransaksiTidakValidError("Barang utama sudah tidak tersedia.")
        self._status = "Disetujui"
        self._barang_utama.set_tersedia(False)

    def tolak(self) -> None:
        if self._status != "Menunggu":
            raise TransaksiTidakValidError("Transaksi ini sudah diproses sebelumnya.")
        self._status = "Ditolak"

    @abstractmethod
    def proses_transaksi(self) -> str:
        """Menjalankan ringkasan pengajuan sesuai jenis transaksi."""
        pass

    def info_transaksi(self) -> str:
        return (
            f"[{self._kode_transaksi}] {self._tanggal} | {self._pengaju.get_nama()} -> "
            f"{self._pemilik_barang.get_nama()} | Barang: {self._barang_utama.get_nama_barang()} | "
            f"{self.ringkasan_nilai()} | Status: {self._status}"
        )

    @classmethod
    def get_total_transaksi(cls) -> int:
        return cls.total_transaksi


class TransaksiJualBeli(Transaksi):
    """Transaksi pembelian barang secara tunai dengan pertemuan langsung di kampus."""

    def __init__(
        self,
        kode_transaksi: str,
        pengaju: Mahasiswa,
        barang_utama: Barang,
        nominal_tawaran: float,
        lokasi_cod: str = "Lobi Gedung F4 UMY",
    ) -> None:
        super().__init__(kode_transaksi, pengaju, barang_utama)
        if nominal_tawaran <= 0:
            raise TransaksiTidakValidError("Nominal tawaran harus lebih dari Rp0.")
        self.__nominal_tawaran = float(nominal_tawaran)
        self.__lokasi_cod = lokasi_cod.strip() or "Area Kampus"

    def get_nominal_tawaran(self) -> float:
        return self.__nominal_tawaran

    def get_lokasi_cod(self) -> str:
        return self.__lokasi_cod

    def hitung_nilai(self) -> float:
        return self.__nominal_tawaran

    def ringkasan_nilai(self) -> str:
        return f"Jual Beli Rp{self.hitung_nilai():,.0f} (COD: {self.__lokasi_cod})"

    def proses_transaksi(self) -> str:
        selisih = self._barang_utama.get_harga_taksiran() - self.__nominal_tawaran
        catatan = (
            "sesuai harga taksiran"
            if selisih == 0
            else f"nego Rp{abs(selisih):,.0f}"
        )
        return (
            f"Pengajuan Jual Beli [{self._kode_transaksi}] berhasil dicatat.\n"
            f"Barang   : {self._barang_utama.get_nama_barang()}\n"
            f"Tawaran  : Rp{self.hitung_nilai():,.0f} ({catatan})\n"
            f"COD      : {self.__lokasi_cod}\n"
            f"Status   : {self._status} persetujuan {self._pemilik_barang.get_nama()}."
        )


class TransaksiBarter(Transaksi):
    """Transaksi tukar barang antar mahasiswa dengan opsional tambahan uang."""

    def __init__(
        self,
        kode_transaksi: str,
        pengaju: Mahasiswa,
        barang_utama: Barang,
        barang_tawaran: Barang,
        tambahan_uang: float = 0.0,
    ) -> None:
        if not barang_utama.is_bisa_barter():
            raise TransaksiTidakValidError(
                f"Barang '{barang_utama.get_nama_barang()}' hanya untuk dijual, tidak menerima barter."
            )
        if not barang_tawaran.is_tersedia():
            raise TransaksiTidakValidError(
                f"Barang tawaran '{barang_tawaran.get_nama_barang()}' sedang tidak tersedia."
            )
        if barang_tawaran.get_pemilik().get_id_pengguna() != pengaju.get_id_pengguna():
            raise TransaksiTidakValidError(
                "Barang yang ditawarkan untuk barter harus milik pengaju sendiri."
            )
        if tambahan_uang < 0:
            raise TransaksiTidakValidError("Tambahan uang tidak boleh bernilai negatif.")

        super().__init__(kode_transaksi, pengaju, barang_utama)
        self.__barang_tawaran = barang_tawaran
        self.__tambahan_uang = float(tambahan_uang)

    def get_barang_tawaran(self) -> Barang:
        return self.__barang_tawaran

    def get_tambahan_uang(self) -> float:
        return self.__tambahan_uang

    def hitung_nilai(self) -> float:
        """Menghitung selisih antara harga barang utama dan total nilai tawaran."""
        nilai_tawaran = self.__barang_tawaran.get_harga_taksiran() + self.__tambahan_uang
        return self._barang_utama.get_harga_taksiran() - nilai_tawaran

    def ringkasan_nilai(self) -> str:
        selisih = self.hitung_nilai()
        tambahan = (
            f" + Rp{self.__tambahan_uang:,.0f}" if self.__tambahan_uang > 0 else ""
        )
        ket_selisih = (
            "sepadan"
            if selisih == 0
            else f"selisih Rp{abs(selisih):,.0f}"
        )
        return (
            f"Barter dengan {self.__barang_tawaran.get_nama_barang()}{tambahan} "
            f"({ket_selisih})"
        )

    def setujui(self) -> None:
        if not self.__barang_tawaran.is_tersedia():
            raise TransaksiTidakValidError("Barang tawaran barter sudah tidak tersedia.")
        super().setujui()
        self.__barang_tawaran.set_tersedia(False)

    def proses_transaksi(self) -> str:
        selisih = self.hitung_nilai()
        if selisih == 0:
            info_selisih = "Nilai tukar sepadan."
        elif selisih > 0:
            info_selisih = f"Tawaran lebih rendah Rp{selisih:,.0f} dari taksiran."
        else:
            info_selisih = f"Tawaran lebih tinggi Rp{abs(selisih):,.0f} dari taksiran."

        return (
            f"Pengajuan Barter [{self._kode_transaksi}] berhasil dicatat.\n"
            f"Barang Diminta   : {self._barang_utama.get_nama_barang()} "
            f"(Rp{self._barang_utama.get_harga_taksiran():,.0f})\n"
            f"Barang Ditawarkan: {self.__barang_tawaran.get_nama_barang()} "
            f"(Rp{self.__barang_tawaran.get_harga_taksiran():,.0f})\n"
            f"Tambahan Uang    : Rp{self.__tambahan_uang:,.0f}\n"
            f"Evaluasi Nilai   : {info_selisih}\n"
            f"Status           : {self._status} persetujuan {self._pemilik_barang.get_nama()}."
        )
