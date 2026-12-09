"""Standarisasi nama provinsi. Ejaan mengikuti data OJK."""

# Nama dari sumber BPS -> ejaan OJK (agar join berjalan)
NAMA_BPS_KE_OJK = {
    "Aceh": "Nangroe Aceh Darussalam",
    "Dki Jakarta": "DKI Jakarta",
    "Di Yogyakarta": "DI Yogyakarta",
    "Kepulauan Bangka Belitung": "Kepualauan Bangka Belitung",
}


def standarkan_nama_bps(nama_mentah: str) -> str:
    """'PROV SUMATERA UTARA' -> 'Sumatera Utara', lalu disamakan dengan ejaan OJK."""
    s = nama_mentah.strip()
    if s.upper().startswith("PROV "):
        s = s[5:]
    s = s.title()
    return NAMA_BPS_KE_OJK.get(s, s)
