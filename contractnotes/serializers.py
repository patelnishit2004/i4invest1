from rest_framework import serializers
from .models import ContractNoteHdr, ContractNote, CNLevies, Levy


class ContractNoteSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContractNote
        fields = "__all__"


class CNLeviesSerializer(serializers.ModelSerializer):
    cn_levy_name = serializers.CharField(source="cn_levy.name", read_only=True)

    class Meta:
        model = CNLevies
        fields = "__all__"


class ContractNoteHdrSerializer(serializers.ModelSerializer):
    # yaha manually nested data laa rahe hain
    lines = serializers.SerializerMethodField()
    levies = serializers.SerializerMethodField()

    class Meta:
        model = ContractNoteHdr
        # "__all__" likhne se custom fields (lines, levies) nahi aate,
        # isliye saare fields + lines + levies ko manually list kiya:
        fields = [
            "id",
            "created_at",
            "updated_at",
            "client_name",
            "client_address",
            "ucc",
            "contract_note_nbr",
            "invoice_no",
            "trade_date",
            "settlement_nbr",
            "settlement_date",
            "back_office_code",
            "pan_of_client",
            "gstin",
            "state_code",
            "nse_cm_bp_id",
            "ckcy_number",
            "broker",
            "fin_year",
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
            "other_charges",
            "commodity_charges",
            "round_off",
            "net_amount_receivable_payable",
            "verified",
            "member",
            # nested
            "lines",
            "levies",
        ]

    def get_lines(self, obj):
        qs = ContractNote.objects.filter(cn_hdr=obj)
        return ContractNoteSerializer(qs, many=True).data

    def get_levies(self, obj):
        qs = CNLevies.objects.filter(cn_hdr=obj)
        return CNLeviesSerializer(qs, many=True).data


class LevySerializer(serializers.ModelSerializer):
    class Meta:
        model = Levy
        fields = "__all__"
