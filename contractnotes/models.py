from decimal import Decimal
from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator


# ================== COMMON BASE MODEL ==================
class BaseModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True, null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True, null=True, blank=True)

    class Meta:
        abstract = True


# ================== CONTRACT NOTE HEADER ==================
class ContractNoteHdr(BaseModel):
    class Meta:
        db_table = "contract_note_hdr"
        indexes = [
            models.Index(fields=["ucc"]),
            models.Index(fields=["contract_note_nbr"]),
            models.Index(fields=["trade_date"]),
        ]

    # identity & metadata (from pdf header)
    client_name = models.CharField(max_length=255, blank=True, null=True)
    client_address = models.TextField(blank=True, null=True)
    ucc = models.CharField(max_length=100, blank=True, null=True, db_index=True)
    contract_note_nbr = models.CharField(max_length=120, blank=True, null=True, db_index=True)
    invoice_no = models.CharField(max_length=120, blank=True, null=True)
    trade_date = models.DateField(blank=True, null=True)
    settlement_nbr = models.CharField(max_length=100, blank=True, null=True)
    settlement_date = models.DateField(blank=True, null=True)
    back_office_code = models.CharField(max_length=100, blank=True, null=True)
    pan_of_client = models.CharField(max_length=20, blank=True, null=True)
    gstin = models.CharField(max_length=32, blank=True, null=True)
    state_code = models.CharField(max_length=50, blank=True, null=True)
    nse_cm_bp_id = models.CharField(max_length=50, blank=True, null=True)
    ckcy_number = models.CharField(max_length=50, blank=True, null=True)

    # master references (simplified)
    member = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
        related_name="cn_headers",
    )
    broker = models.CharField(max_length=100, blank=True, null=True)
    fin_year = models.CharField(max_length=20, blank=True, null=True)

    # exchange & settlement level totals (from totals table in pdf)
    payin_payout = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0.00"))
    taxable_value_of_supply = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0.00"))
    securities_transaction_tax = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0.00"))
    cgst = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0.00"))
    sgst = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0.00"))
    igst = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0.00"))
    utt = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0.00"))  # if used
    transaction_charges_nse = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0.00"))
    transaction_charges_bse = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0.00"))
    sebi_turnover_fee = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0.00"))
    stamp_duty = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0.00"))
    ipf_charges = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0.00"))
    other_charges = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0.00"))
    commodity_charges = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0.00"))
    round_off = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    net_amount_receivable_payable = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Net Amount Receivable by Client (negative if payable)",
    )
    verified = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.contract_note_nbr or self.pk} / {self.ucc or 'UCC-?'}"


# ================== CONTRACT NOTE LINES ==================
class ContractNote(BaseModel):
    class Meta:
        db_table = "contract_note"
        indexes = [
            models.Index(fields=["cn_hdr"]),
            models.Index(fields=["trade_nbr"]),
            models.Index(fields=["isin"]),
        ]

    cn_hdr = models.ForeignKey(
        ContractNoteHdr,
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
        related_name="lines",
    )
    member = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
        related_name="contract_notes",
    )
    broker = models.CharField(max_length=100, blank=True, null=True)
    segment = models.CharField(max_length=50, blank=True, null=True)

    # order/trade identifiers
    order_nbr = models.CharField(max_length=120, blank=True, null=True)
    order_time = models.TimeField(blank=True, null=True)
    trade_nbr = models.CharField(max_length=120, blank=True, null=True)
    trade_time = models.TimeField(blank=True, null=True)

    # security details (matches PDF trade table)
    isin = models.CharField(max_length=50, blank=True, null=True)
    security_description = models.CharField(max_length=255, blank=True, null=True)
    security_name = models.CharField(max_length=255, blank=True, null=True)
    script_code = models.CharField(max_length=100, blank=True, null=True)

    # quantities & prices
    quantity_bought = models.BigIntegerField(blank=True, null=True)
    quantity_sold = models.BigIntegerField(blank=True, null=True)
    net_quantity = models.BigIntegerField(
        blank=True,
        null=True,
        help_text="net buy - sell for this ISIN / line",
    )
    gross_rate_per_security = models.DecimalField(max_digits=14, decimal_places=4, blank=True, null=True)
    gross_price_fc = models.DecimalField(max_digits=18, decimal_places=4, blank=True, null=True)
    gross_price_inr = models.DecimalField(max_digits=18, decimal_places=4, blank=True, null=True)
    brokerage_per_share = models.DecimalField(max_digits=12, decimal_places=4, blank=True, null=True)
    brokerage_inr = models.DecimalField(max_digits=18, decimal_places=2, blank=True, null=True)
    net_price_inr = models.DecimalField(max_digits=18, decimal_places=4, blank=True, null=True)
    closing_price_derivative_inr = models.DecimalField(max_digits=18, decimal_places=4, blank=True, null=True)
    net_total_before_levies_inr = models.DecimalField(max_digits=20, decimal_places=2, blank=True, null=True)

    # WAP & totals columns from PDF (buy/sell side)
    wap_buy = models.DecimalField(
        max_digits=18,
        decimal_places=6,
        blank=True,
        null=True,
        help_text="Weighted Average Price - buy side (across exchanges)",
    )
    wap_sell = models.DecimalField(
        max_digits=18,
        decimal_places=6,
        blank=True,
        null=True,
        help_text="Weighted Average Price - sell side (across exchanges)",
    )
    total_buy_value_after_brokerage = models.DecimalField(max_digits=20, decimal_places=2, blank=True, null=True)
    total_sell_value_after_brokerage = models.DecimalField(max_digits=20, decimal_places=2, blank=True, null=True)
    net_obligation_for_isin = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        blank=True,
        null=True,
        help_text="Net obligation (Rs) for this ISIN before levies",
    )

    buy_sell = models.CharField(
        max_length=1,
        blank=True,
        null=True,
        choices=[("B", "Buy"), ("S", "Sell")],
    )
    matched = models.BooleanField(default=False)
    intraday = models.BooleanField(default=False)
    splitted = models.BooleanField(default=False)
    parsed_status = models.CharField(max_length=10, blank=True, null=True)

    expiry_date = models.DateField(blank=True, null=True)
    strike_price = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)

    def __str__(self):
        return f"{self.security_description or self.isin} ({self.cn_hdr_id})"


# ================== LEVY ==================
class Levy(BaseModel):
    class Meta:
        db_table = "levy"

    name = models.CharField(max_length=50)
    short_name = models.CharField(max_length=50, blank=True, null=True)
    eff_start_date = models.DateField(blank=True, null=True, default=None)
    eff_end_date = models.DateField(blank=True, null=True, default=None)
    sort_order = models.IntegerField(null=True)
    # for now keep ledger as simple text; later you can link to Ledger model
    ledger = models.CharField(max_length=100, blank=True, null=True)

    def __str__(self):
        return self.name


# ================== CONTRACT NOTE LEVIES ==================
class CNLevies(BaseModel):
    class Meta:
        db_table = "contract_note_levy"
        indexes = [
            models.Index(fields=["cn_hdr", "cn_levy"]),
        ]

    cn_hdr = models.ForeignKey(
        ContractNoteHdr,
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
        related_name="levies",
    )
    cn_levy = models.ForeignKey(
        Levy,
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
        related_name="cn_levies",
    )
    segment = models.CharField(max_length=50, blank=True, null=True)
    cn_levy_amount = models.DecimalField(max_digits=18, decimal_places=2, blank=True, null=True)
    member = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
        related_name="cn_levy_members",
    )
    fin_year = models.CharField(max_length=20, blank=True, null=True)

    def __str__(self):
        return f"{self.cn_levy and self.cn_levy.name}: {self.cn_levy_amount or 0}"
