from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import generics, status
from rest_framework.parsers import MultiPartParser, FormParser

from .models import ContractNoteHdr
from .serializers import ContractNoteHdrSerializer
from .services.pdf_parser import parse_contract_note_file


# List + create (manual create, usually not used for PDF)
class ContractNoteHdrListCreateView(generics.ListCreateAPIView):
    queryset = ContractNoteHdr.objects.all().order_by("-trade_date", "-id")
    serializer_class = ContractNoteHdrSerializer


class ContractNoteHdrDetailView(generics.RetrieveAPIView):
    queryset = ContractNoteHdr.objects.all()
    serializer_class = ContractNoteHdrSerializer
    lookup_field = "id"


# --------- PDF Upload API ----------
class ContractNoteUploadView(APIView):
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, format=None):
        upload = request.FILES.get("file")
        pdf_password = request.data.get("password", None)

        if not upload:
            return Response({"detail": "PDF file missing"}, status=400)

        try:
            hdr = parse_contract_note_file(upload, pdf_password, request=request)
        except Exception as e:
            import traceback
            print("❌ Parse Error:", e)
            traceback.print_exc()
            return Response({"detail": f"Parsing failed: {e}"}, status=500)

        return Response(ContractNoteHdrSerializer(hdr).data, status=201)
