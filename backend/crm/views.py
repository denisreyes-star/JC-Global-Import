from django.db.models import Q
from rest_framework import generics
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenObtainPairView

from .models import Lead
from .serializers import CustomTokenObtainPairSerializer, LeadSerializer


class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer


@api_view(["GET"])
@permission_classes([AllowAny])
def health_check(request):
    return Response({"status": "ok"})


class LeadListCreateView(generics.ListCreateAPIView):
    serializer_class = LeadSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = Lead.objects.all()
        estado = self.request.query_params.get("estado")
        fuente = self.request.query_params.get("fuente")
        q = self.request.query_params.get("q")

        if estado:
            queryset = queryset.filter(estado=estado)
        if fuente:
            queryset = queryset.filter(fuente=fuente)
        if q:
            queryset = queryset.filter(
                Q(nombre__icontains=q)
                | Q(correo__icontains=q)
                | Q(interes__icontains=q)
            )
        return queryset

    def perform_create(self, serializer):
        if not serializer.validated_data.get("asignado_a"):
            serializer.save(asignado_a=self.request.user)
        else:
            serializer.save()


class LeadRetrieveUpdateView(generics.RetrieveUpdateAPIView):
    queryset = Lead.objects.all()
    serializer_class = LeadSerializer
    permission_classes = [IsAuthenticated]
