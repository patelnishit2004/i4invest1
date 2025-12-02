import io
import re
from decimal import Decimal
from datetime import datetime

import pdfplumber
import PyPDF2
import fitz  # PyMuPDF

from contractnotes.models import ContractNoteHdr, ContractNote, CNLevies, Levy

DEBUG_MODE = True


# ----------------- HELPERS ----------------- #

def _clean(val):
    return re.sub(r"\s+", " ", val).strip() if val else None


def _decimal(val):
    """
    "351,035.99" -> Decimal
    "(147889.14)" -> Decimal negative
    "-123.45"    -> Decimal negative
    """
    if not val:
        return Decimal("0.00")

    v = str(val).replace(",", "").strip()
    negative = False

    if v.startswith("(") and v.endswith(")"):
        negative = True
        v = v[1:-1]

    try:
        d = Decimal(v)
    except Exception:
        return Decimal("0.00")

    return -d if negative else d


def _parse_date(v):
    if not v:
        return None
    v = v.strip().replace(" ", "")
    for fmt in ("%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(v, fmt).date()
        except ValueError:
            continue
    return None


def _parse_time(v):
    if not v:
        return None
    v = (
        str(v)
        .strip()
        .replace(" ", "")
        .replace("“", "")
        .replace("”", "")
        .upper()
    )

    for fmt in ("%I:%M%p", "%I:%M:%S%p", "%H:%M", "%H:%M:%S"):
        try:
            return datetime.strptime(v, fmt).time()
        except ValueError:
            continue
    return None


def extract_text_from_pdf(data, password=None):
    """Attempts reading PDF with 3 fallback methods."""
    pdf_bytes = io.BytesIO(data)

    # Try unlock with PyPDF2 (best-effort)
    try:
        reader = PyPDF2.PdfReader(pdf_bytes)
        if reader.is_encrypted and password:
            reader.decrypt(password)
    except Exception:
        pass

    # Try PyMuPDF (usually best)
    try:
        doc = fitz.open(stream=data, filetype="pdf")
        if doc.is_encrypted and password:
            doc.authenticate(password)

        extracted = "\n".join(page.get_text() or "" for page in doc)
        if extracted.strip():
            if DEBUG_MODE:
                print("\n========= PyMuPDF Extract =========\n", extracted)
            return extracted
    except Exception:
        pass

    # Try PDFPlumber
    try:
        pdf_bytes.seek(0)
        with pdfplumber.open(pdf_bytes) as pdf:
            extracted = "\n".join(page.extract_text() or "" for page in pdf.pages)
            if extracted.strip():
                if DEBUG_MODE:
                    print("\n========= PDFPlumber Extract =========\n", extracted)
                return extracted
    except Exception:
        pass

    raise Exception("PDF extract failed — file format unsupported.")


def smart(patterns, text):
    """Try multiple regex until match found."""
    for p in patterns:
        m = re.search(p, text, re.IGNORECASE)
        if m:
            return _clean(m.group(1))
    return None


def _safe_num(nums, idx):
    try:
        return _decimal(nums[idx])
    except Exception:
        return Decimal("0.00")


# ----------------- MAIN PARSER ----------------- #

def parse_contract_note_file(file_obj, password=None, request=None):
    raw = file_obj.read()
    full_text = extract_text_from_pdf(raw, password=password)

    if DEBUG_MODE:
        print("\n========= RAW TEXT =========\n", full_text)

    lines = [l.strip() for l in full_text.splitlines() if l.strip()]

    # ---------- HEADER EXTRACTION ----------

    client_name = smart(
        [r"([A-Z ]+)\s*\(\s*[0-9]+\s*\)"],
        full_text,
    )

    ucc = smart(
        [
            r"UCC.*?:\s*([A-Z0-9]+)",
            r"Client\s*code.*?:\s*([A-Z0-9]+)",
        ],
        full_text,
    )

    contract_no = smart(
        [
            r"CONTRACT\s*NOTE\s*NO\.?\s*[:\-]\s*([A-Za-z0-9/]+)",
            r"Contract\s*no\.?\s*[:\-]\s*([A-Za-z0-9/]+)",
        ],
        full_text,
    )

    invoice_no = smart(
        [
            r"Invoice\s*no\.?\s*[:\-]\s*([A-Za-z0-9/-]+)",
        ],
        full_text,
    )

    pan = smart(
        [r"PAN.*?Client.*?[:\-]\s*([A-Z0-9]+)"],
        full_text,
    )

    # Try to avoid capturing 'Invoice' as GSTIN by enforcing length
    gstin = smart(
        [r"GST.*Client.*?[:\-]\s*([A-Z0-9]{10,20})"],
        full_text,
    )

    state_code = smart(
        [r"State.*Code.*?[:\-]\s*([A-Za-z0-9/]+)"],
        full_text,
    )

    nse_bp_id = smart(
        [r"NSE.*CM.*BP.*ID.*?[:\-]\s*([A-Za-z0-9]+)"],
        full_text,
    )

    ckyc = smart(
        [r"CKYC.*Number.*?[:\-]\s*([A-Za-z0-9]+)"],
        full_text,
    )

    trade_date = _parse_date(
        smart(
            [r"Trade.*date.*?[:\-]\s*([0-9/\-]+)"],
            full_text,
        )
    )

    settlement_no = smart(
        [r"SETTLEMENT\s*NO\.?\s*([A-Za-z0-9\-]+)"],
        full_text,
    )

    settlement_date = _parse_date(
        smart(
            [r"SETTLEMENT\s*DATE.*?([0-9/\-]+)"],
            full_text,
        )
    )

    # ---------- TOTALS (STRICT 14-COLUMN + FLEXIBLE FALLBACK) ----------

    # 1) STRICT PATTERN: Angel / similar broker TOTAL row (14 numeric columns)
    strict_pattern = (
        r"TOTAL\s*"
        r"\(?\s*([0-9.,\-]+)\s*\)?\s+"   # 1: payin
        r"([0-9.,\-]+)\s+"               # 2: taxable
        r"([0-9.,\-]+)\s+"               # 3: stt
        r"([0-9.,\-]+)\s+"               # 4: cgst
        r"([0-9.,\-]+)\s+"               # 5: sgst
        r"([0-9.,\-]+)\s+"               # 6: igst
        r"([0-9.,\-]+)\s+"               # 7: utt
        r"([0-9.,\-]+)\s+"               # 8: txn_nse
        r"([0-9.,\-]+)\s+"               # 9: txn_bse
        r"([0-9.,\-]+)\s+"               # 10: sebi_fee
        r"([0-9.,\-]+)\s+"               # 11: stamp
        r"([0-9.,\-]+)\s+"               # 12: ipft
        r"([0-9.,\-]+)\s+"               # 13: round
        r"\(?\s*([0-9.,\-]+)\s*\)?"      # 14: net_amt
    )

    strict_match = re.search(strict_pattern, full_text, re.IGNORECASE)

    if strict_match:
        if DEBUG_MODE:
            print("\n[DEBUG] STRICT TOTALS MATCH GROUPS:", strict_match.groups())

        g = list(strict_match.groups())
        (
            payin,
            taxable,
            stt,
            cgst_val,
            sgst_val,
            igst_val,
            utt_val,
            txn_nse,
            txn_bse,
            sebi_fee,
            stamp_val,
            ipft_val,
            round_val,
            net_amt,
        ) = map(_decimal, g)

    else:
        # 2) FLEXIBLE MODE: existing logic as fallback
        totals_numbers = []

        # 2a) Try line with 'TOTAL'
        for idx, line in enumerate(lines):
            if "TOTAL" in line.upper():
                chunk = " ".join(lines[idx: idx + 4])  # include next lines in case wrap
                nums = re.findall(r"\(?-?\d[\d,.]*\)?", chunk)
                if DEBUG_MODE:
                    print("\n[DEBUG] TOTAL CHUNK:", chunk)
                    print("[DEBUG] TOTAL NUMBERS:", nums)

                if len(nums) >= 3:  # at least net + some charges
                    totals_numbers = nums
                    break

        # 2b) If still empty, try "Net Amount Receivable / Payable"
        if not totals_numbers:
            for idx, line in enumerate(lines):
                if re.search(r"NET\s+AMOUNT.*RECEIVABLE|PAYABLE", line, re.IGNORECASE):
                    chunk = " ".join(lines[idx: idx + 3])
                    nums = re.findall(r"\(?-?\d[\d,.]*\)?", chunk)
                    if DEBUG_MODE:
                        print("\n[DEBUG] NET AMOUNT CHUNK:", chunk)
                        print("[DEBUG] NET AMOUNT NUMBERS:", nums)
                    if nums:
                        totals_numbers = nums
                        break

        # 2c) Still empty → try last few lines (many brokers put summary at end)
        if not totals_numbers:
            tail = " ".join(lines[-10:])
            nums = re.findall(r"\(?-?\d[\d,.]*\)?", tail)
            if DEBUG_MODE:
                print("\n[DEBUG] TAIL CHUNK:", tail)
                print("[DEBUG] TAIL NUMBERS:", nums)
            if nums:
                totals_numbers = nums

        if DEBUG_MODE:
            print("\n[DEBUG] FINAL TOTALS NUMBERS LIST:", totals_numbers)

        if totals_numbers:
            # common pattern: last number is net amount, first payin
            net_amt = _decimal(totals_numbers[-1])
            payin = _decimal(totals_numbers[0])
            taxable = _safe_num(totals_numbers, 1)
            stt = Decimal("0.00")
            cgst_val = Decimal("0.00")
            sgst_val = Decimal("0.00")
            igst_val = Decimal("0.00")
            utt_val = Decimal("0.00")
            txn_nse = Decimal("0.00")
            txn_bse = Decimal("0.00")
            sebi_fee = Decimal("0.00")
            stamp_val = Decimal("0.00")
            ipft_val = Decimal("0.00")
            round_val = Decimal("0.00")
        else:
            if DEBUG_MODE:
                print("[DEBUG] No totals detected at all, defaulting all amounts to 0.")
            net_amt = Decimal("0.00")
            payin = Decimal("0.00")
            taxable = Decimal("0.00")
            stt = Decimal("0.00")
            cgst_val = Decimal("0.00")
            sgst_val = Decimal("0.00")
            igst_val = Decimal("0.00")
            utt_val = Decimal("0.00")
            txn_nse = Decimal("0.00")
            txn_bse = Decimal("0.00")
            sebi_fee = Decimal("0.00")
            stamp_val = Decimal("0.00")
            ipft_val = Decimal("0.00")
            round_val = Decimal("0.00")

    # ---------- SAVE HEADER (WITH DUPLICATE VALIDATION) ----------

    member = (
        request.user
        if (request and getattr(request, "user", None) and request.user.is_authenticated)
        else None
    )

    # 🔥 DUPLICATE CHECK: same ucc + contract_no + invoice + settlement_no
    existing = ContractNoteHdr.objects.filter(
        ucc=ucc,
        contract_note_nbr=contract_no,
        invoice_no=invoice_no,
        settlement_nbr=settlement_no,
    ).first()

    if existing:
        raise Exception(f"Duplicate Contract Note — already exists (ID: {existing.id})")

    hdr = ContractNoteHdr.objects.create(
        client_name=_clean(client_name),
        ucc=ucc,
        contract_note_nbr=contract_no,
        invoice_no=invoice_no,
        pan_of_client=pan,
        gstin=gstin,
        state_code=state_code,
        nse_cm_bp_id=nse_bp_id,
        ckcy_number=ckyc,
        trade_date=trade_date,
        settlement_nbr=settlement_no,
        settlement_date=settlement_date,
        payin_payout=payin,
        taxable_value_of_supply=taxable,
        securities_transaction_tax=stt,
        cgst=cgst_val,
        sgst=sgst_val,
        igst=igst_val,
        utt=utt_val,
        transaction_charges_nse=txn_nse,
        transaction_charges_bse=txn_bse,
        sebi_turnover_fee=sebi_fee,
        stamp_duty=stamp_val,
        ipf_charges=ipft_val,
        round_off=round_val,
        net_amount_receivable_payable=net_amt,
        member=member,
    )

    # ---------- TRADE ROWS (ISIN + QTY + RATE) ----------

    # Very flexible: match any ISIN-like + name + qty + rate
    trade_rows = re.findall(
        r"(IN[A-Z0-9]{8,12})\s+([A-Za-z0-9 .\-]+?)\s+([0-9]+)\s+([0-9.]+)",
        full_text,
    )

    # Order / trade details (optional, best-effort)
    order_trades = re.findall(
        r"([0-9]{6,})\s+([0-9:APMamp]+)\s+([0-9]{6,})\s+([0-9:APMamp]+).*?([0-9.]+)",
        full_text,
    )

    for idx, (isin, name, qty, price) in enumerate(trade_rows):
        if idx < len(order_trades):
            order_no, order_time_raw, trade_no, trade_time_raw, _ = order_trades[idx]
        else:
            order_no = order_time_raw = trade_no = trade_time_raw = None

        ContractNote.objects.create(
            cn_hdr=hdr,
            isin=isin,
            security_name=_clean(name),
            quantity_bought=int(qty),
            gross_rate_per_security=_decimal(price),
            order_nbr=order_no,
            order_time=_parse_time(order_time_raw),
            trade_nbr=trade_no,
            trade_time=_parse_time(trade_time_raw),
            member=member,
        )

    # ---------- LEVIES (only what we are sure about) ----------

    levy_items = {
        "CGST": cgst_val,
        "SGST": sgst_val,
        "IGST": igst_val,
        "Stamp Duty": stamp_val,
        "Transaction Charges NSE": txn_nse,
        "SEBI Fees": sebi_fee,
        "IPFT Charges": ipft_val,
    }

    for name, amount in levy_items.items():
        if amount and amount != Decimal("0.00"):
            levy, _ = Levy.objects.get_or_create(name=name)
            CNLevies.objects.create(
                cn_hdr=hdr,
                cn_levy=levy,
                cn_levy_amount=amount,
                member=member,
            )

    return hdr
