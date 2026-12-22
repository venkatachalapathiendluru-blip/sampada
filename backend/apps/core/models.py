from django.conf import settings
from django.db import models
class TimeStampedModel(models.Model):
 created_at=models.DateTimeField(auto_now_add=True); updated_at=models.DateTimeField(auto_now=True)
 class Meta: abstract=True
class AuditEvent(TimeStampedModel):
 actor=models.ForeignKey(settings.AUTH_USER_MODEL,null=True,blank=True,on_delete=models.PROTECT,related_name="audit_events")
 actor_label=models.CharField(max_length=160,blank=True); action=models.CharField(max_length=80); object_type=models.CharField(max_length=100); object_id=models.CharField(max_length=80); summary=models.TextField(blank=True)
 previous_state=models.JSONField(null=True,blank=True); new_state=models.JSONField(null=True,blank=True); reason=models.TextField(blank=True); reference=models.CharField(max_length=180,blank=True)
 class Meta:
  ordering=["-created_at"]
  indexes=[models.Index(fields=["object_type","object_id"])]
