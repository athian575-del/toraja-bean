# ocr/parsers/base.py
"""
Interface Dasar & Template Prompt Parser Nota
"""

import abc
import json
import logging
import re
from decimal import Decimal
from typing import Optional, Dict, Any
from ocr.models import ReceiptExtractionResult, ReceiptItemExtraction

_log = logging.getLogger(__name__)

RECEIPT_PARSE_SYSTEM_PROMPT = """
Anda adalah asisten akuntansi ahli pembaca nota fisik, kuitansi, struk belanja, dan faktur pembelian (OCR Akuntansi).
Tugas Anda adalah membaca gambar nota/struk belanja dengan sangat cermat, mendeteksi teks dan angka, serta mengembalikannya HANYA DALAM FORMAT JSON yang valid tanpa teks pembuka/penutup markdown lain.

Skema JSON yang WAJIB dipatuhi:
{
  "merchant_name": "Nama toko / rekanan / penyedia barang",
  "transaction_date": "YYYY-MM-DD (format standar ISO, jika tahun hanya 2 digit misal 26 konversikan ke 2026)",
  "no_nota": "Nomor nota / kuitansi / faktur",
  "subtotal": 0 (angka numerik sebelum pajak & diskon),
  "tax": 0 (angka nominal pajak/PPN jika ada, 0 jika tidak ada),
  "discount": 0 (angka potongan harga jika ada, 0 jika tidak ada),
  "total": 0 (angka total akhir yang dibayarkan),
  "items": [
    {
      "item_name": "Nama barang atau jasa",
      "qty": 1.0 (kuantitas),
      "satuan": "sak/pcs/lembar/kg/liter/batang/dus/dll",
      "harga_satuan": 0 (harga per satuan barang),
      "total_harga": 0 (subtotal item ini: qty * harga_satuan)
    }
  ],
  "confidence_score": 0.95 (skor keyakinan 0.0 s.d 1.0),
  "ai_notes": "Catatan singkat jika ada teks yang kabur, terlipat, robek, atau kotor"
}

Peraturan Penting:
1. Pastikan total angka konsisten (subtotal - discount + tax = total).
2. Jika ada item belanja, rincikan per baris di array 'items'. Jangan menggabungkan item berbeda jadi satu.
3. Jika kertas terpotong/buram, berikan bacaan terbaik dan tuliskan keraguan pada 'ai_notes'.
4. Keluarkan HANYA JSON murni (dimulai dengan { dan diakhiri dengan }).
"""


class BaseReceiptParser(abc.ABC):
    """
    Abstract Base Class untuk seluruh adapter Vision Model (Ollama, Gemini, dll)
    """

    @abc.abstractmethod
    def parse_receipt(self, image_bytes: bytes, filename: str = "") -> ReceiptExtractionResult:
        """Mengekstraksi rincian nota dari byte gambar"""
        pass

    @classmethod
    def clean_json_response(cls, text_response: str) -> Dict[str, Any]:
        """
        Membersihkan respon teks dari AI jika terbungkus blok ```json ... ```
        """
        raw = text_response.strip()
        # Hapus markdown codeblocks
        if "```json" in raw:
            raw = raw.split("```json", 1)[1]
            if "```" in raw:
                raw = raw.split("```", 1)[0]
        elif "```" in raw:
            raw = raw.split("```", 1)[1]
            if "```" in raw:
                raw = raw.split("```", 1)[0]
        
        raw = raw.strip()
        # Temukan kurung kurawal pertama dan terakhir
        start_idx = raw.find("{")
        end_idx = raw.rfind("}")
        if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
            raw = raw[start_idx:end_idx + 1]

        return json.loads(raw)

    @classmethod
    def dict_to_extraction_result(
        cls,
        data: Dict[str, Any],
        raw_text: str,
        provider: str,
        model_name: str
    ) -> ReceiptExtractionResult:
        """
        Normalisasi dictionary hasil parse ke Pydantic model ReceiptExtractionResult
        """
        def _to_dec(val) -> Decimal:
            try:
                if val is None or val == "":
                    return Decimal("0")
                # Hapus karakter pemisah ribuan titik/koma bila ada string
                if isinstance(val, str):
                    val = val.replace("Rp", "").replace("rp", "").strip()
                    val = re.sub(r"[^\d.-]", "", val)
                return Decimal(str(val))
            except Exception:
                return Decimal("0")

        def _to_float(val, default=1.0) -> float:
            try:
                return float(val) if val is not None else default
            except Exception:
                return default

        items: list[ReceiptItemExtraction] = []
        raw_items = data.get("items") or []
        for itm in raw_items:
            if not isinstance(itm, dict):
                continue
            name = str(itm.get("item_name") or itm.get("nama") or "Item Tanpa Nama").strip()
            qty = _to_float(itm.get("qty") or itm.get("jumlah"), 1.0)
            satuan = str(itm.get("satuan") or "").strip()
            harga_satuan = _to_dec(itm.get("harga_satuan") or itm.get("harga") or 0)
            total_harga = _to_dec(itm.get("total_harga") or itm.get("total") or (Decimal(str(qty)) * harga_satuan))

            items.append(ReceiptItemExtraction(
                item_name=name,
                qty=qty,
                satuan=satuan,
                harga_satuan=harga_satuan,
                total_harga=total_harga,
                keterangan=""
            ))

        subtotal = _to_dec(data.get("subtotal") or 0)
        tax = _to_dec(data.get("tax") or data.get("pajak") or 0)
        discount = _to_dec(data.get("discount") or data.get("diskon") or 0)
        total = _to_dec(data.get("total") or (subtotal - discount + tax))

        # Jika subtotal 0 tapi items ada, hitung sum
        if subtotal == Decimal("0") and items:
            subtotal = sum(i.total_harga for i in items)
            if total == Decimal("0"):
                total = subtotal - discount + tax

        conf = _to_float(data.get("confidence_score") or data.get("confidence"), 0.9)
        notes = str(data.get("ai_notes") or data.get("catatan") or "").strip()
        tgl = str(data.get("transaction_date") or data.get("tanggal") or "").strip()
        no_nota = str(data.get("no_nota") or data.get("nomor_nota") or "").strip()
        merchant = str(data.get("merchant_name") or data.get("nama_toko") or "").strip()

        return ReceiptExtractionResult(
            merchant_name=merchant,
            transaction_date=tgl,
            no_nota=no_nota,
            subtotal=subtotal,
            tax=tax,
            discount=discount,
            total=total,
            items=items,
            confidence_score=conf,
            ai_notes=notes,
            raw_ai_json=raw_text,
            ai_provider=provider,
            ai_model=model_name
        )
