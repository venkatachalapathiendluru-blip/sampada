from django.test import TestCase
from rest_framework.test import APIClient
from .models import Project
class PublicProjectsApiTests(TestCase):
 def test_only_published_projects_are_public(self):
  Project.objects.create(name="Draft",slug="draft",location="Demo",publication_status="DRAFT")
  Project.objects.create(name="Published",slug="published",location="Demo",publication_status="PUBLISHED")
  response=APIClient().get("/api/v1/projects/")
  self.assertEqual(response.status_code,200)
  self.assertEqual(len(response.data["results"]),1)
  self.assertEqual(response.data["results"][0]["slug"],"published")
