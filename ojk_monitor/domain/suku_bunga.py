"""Aturan BI Rate: dari tanggal rapat ke seri bulanan yang berlaku."""
from datetime import date
from typing import Optional


def _awal_bulan(iso: str) -> str:
    return iso[:7] + "-01"


def seri_bulanan(rapat: list[dict]) -> list[dict]:
    """
    rapat: [{'tanggal_rapat': 'YYYY-MM-DD', 'bi_rate_pct': float}, ...]
    Kembalikan satu baris per bulan dari bulan rapat pertama sampai terakhir.
    Bulan tanpa rapat memakai suku bunga rapat sebelumnya (masih berlaku).
    Diasumsikan paling banyak satu rapat per bulan.
    """
    if not rapat:
        return []
    per_bulan: dict[str, dict] = {}
    for r in sorted(rapat, key=lambda x: x["tanggal_rapat"]):
        kunci = _awal_bulan(r["tanggal_rapat"])
        if kunci in per_bulan:
            raise ValueError(f"Lebih dari satu rapat di bulan {kunci}")
        per_bulan[kunci] = r

    bulan_awal = min(per_bulan)
    bulan_akhir = max(per_bulan)
    hasil = []
    terakhir: Optional[float] = None
    for bulan in _rentang_bulan(bulan_awal, bulan_akhir):
        if bulan in per_bulan:
            r = per_bulan[bulan]
            terakhir = r["bi_rate_pct"]
            hasil.append({
                "periode": bulan,
                "tanggal_rapat": r["tanggal_rapat"],
                "bi_rate_pct": terakhir,
                "sumber": "BI-7Day-RR (rapat bulanan)",
            })
        else:
            hasil.append({
                "periode": bulan,
                "tanggal_rapat": "",
                "bi_rate_pct": terakhir,
                "sumber": "berlaku dari rapat sebelumnya",
            })
    return hasil


def _rentang_bulan(awal: str, akhir: str) -> list[str]:
    y, m = int(awal[:4]), int(awal[5:7])
    y2, m2 = int(akhir[:4]), int(akhir[5:7])
    out = []
    while (y, m) <= (y2, m2):
        out.append(f"{y:04d}-{m:02d}-01")
        m += 1
        if m > 12:
            y, m = y + 1, 1
    return out
