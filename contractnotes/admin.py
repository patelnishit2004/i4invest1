from django.contrib import admin
from .models import ContractNoteHdr, ContractNote, CNLevies, Levy


# -------------------------
# INLINE FOR TRADE DETAILS
# -------------------------
class ContractNoteInline(admin.TabularInline):
    model = ContractNote
    extra = 0
    # sirf woh fields jo model me sure honge
    readonly_fields = [
        "isin",
        "security_name",
        "quantity_bought",
        "gross_rate_per_security",
    ]
    can_delete = False


# -------------------------
# INLINE FOR LEVIES
# -------------------------
class CNLeviesInline(admin.TabularInline):
    model = CNLevies
    extra = 0
    readonly_fields = ["cn_levy", "cn_levy_amount"]
    can_delete = False


# -------------------------
# CONTRACT NOTE HEADER ADMIN
# -------------------------
@admin.register(ContractNoteHdr)
class ContractNoteHdrAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "client_name",
        "ucc",
        "contract_note_nbr",
        "trade_date",
        "net_amount_receivable_payable",
    )

    search_fields = ("client_name", "ucc", "contract_note_nbr", "pan_of_client")

    list_filter = ("trade_date", "state_code", "settlement_nbr")

    readonly_fields = [
        "client_name",
        "ucc",
        "contract_note_nbr",
        "invoice_no",
        "pan_of_client",
        "gstin",
        "state_code",
        "nse_cm_bp_id",
        "ckcy_number",
        "trade_date",
        "settlement_nbr",
        "settlement_date",
        "payin_payout",
        "taxable_value_of_supply",
        "securities_transaction_tax",
        "cgst",
        "sgst",
        "igst",
        "utt",
        "transaction_charges_nse",
        "transaction_charges_bse",
        "sebi_turnover_fee",
        "stamp_duty",
        "ipf_charges",
        "round_off",
        "net_amount_receivable_payable",
    ]

    inlines = [ContractNoteInline, CNLeviesInline]


# -------------------------
# TRADE RECORD ADMIN
# -------------------------
@admin.register(ContractNote)
class ContractNoteAdmin(admin.ModelAdmin):
    # sirf guaranteed fields yaha rakho
    list_display = (
        "id",
        "cn_hdr",
        "isin",
        "security_name",
        "quantity_bought",
        "gross_rate_per_security",
    )

    search_fields = ("isin", "security_name")

    readonly_fields = [
        "cn_hdr",
        "isin",
        "security_name",
        "quantity_bought",
        "gross_rate_per_security",
    ]


# -------------------------
# LEVY TABLE ADMIN
# -------------------------
@admin.register(CNLevies)
class CNLeviesAdmin(admin.ModelAdmin):
    list_display = ("cn_hdr", "cn_levy", "cn_levy_amount")
    readonly_fields = ("cn_hdr", "cn_levy", "cn_levy_amount")


# -------------------------
# Levy Master Admin
# -------------------------
@admin.register(Levy)
class LevyAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)
