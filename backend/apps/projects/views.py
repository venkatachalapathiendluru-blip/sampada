from rest_framework import viewsets
from rest_framework.permissions import AllowAny
from .models import Project
from .serializers import ProjectSerializer
class ProjectViewSet(viewsets.ReadOnlyModelViewSet):
 serializer_class=ProjectSerializer; lookup_field="slug"; permission_classes=[AllowAny]
 def get_queryset(self): return Project.objects.filter(publication_status=Project.Publication.PUBLISHED).order_by("name")
