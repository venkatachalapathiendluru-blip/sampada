from django.contrib import admin
from django.urls import path, include
from rest_framework import serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema, inline_serializer
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

admin.site.site_header = "EDR GROUPS PVT LTD administration"
admin.site.site_title = "EDR GROUPS PVT LTD admin"
admin.site.index_title = "Property operations"

HealthResponseSerializer = inline_serializer(
    name="HealthResponse",
    fields={
        "status": serializers.CharField(),
        "service": serializers.CharField(),
        "version": serializers.CharField(),
    },
)


@extend_schema(responses=HealthResponseSerializer)
@api_view(["GET"])
@permission_classes([AllowAny])
def health(request):
    return Response({"status": "ok", "service": "edr-groups-properties-api", "version": "2.0.0"})


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/health/", health),
    path("api/v1/", include("apps.projects.urls")),
    path("api/v1/", include("apps.api.urls")),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
]
