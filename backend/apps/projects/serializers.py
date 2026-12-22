from rest_framework import serializers
from .models import Project
class ProjectSerializer(serializers.ModelSerializer):
 class Meta:
  model=Project
  fields=["id","name","slug","location","description","short_description","property_type","relationship_type","legal_owner_name","seller_name","edr_role","developer_name","survey_numbers","land_area_sqyd","land_area_sqft","layout_approval_status","layout_approval_reference","rera_status","rera_number","hero_image_url","publication_status","verified_title_status","approval_reference","documents_status","is_demo"]
  read_only_fields=["id","publication_status","is_demo"]
