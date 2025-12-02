from django.urls import path
from .views import (
    ContractNoteHdrListCreateView,
    ContractNoteHdrDetailView,
    ContractNoteUploadView,
)

urlpatterns = [
    path("contract-notes/", ContractNoteHdrListCreateView.as_view(), name="contractnotehdr-list"),
    path("contract-notes/<int:id>/", ContractNoteHdrDetailView.as_view(), name="contractnotehdr-detail"),
    path("contract-notes/upload/", ContractNoteUploadView.as_view(), name="contractnote-upload"),
]
