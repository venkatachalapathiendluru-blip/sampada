from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q
from apps.core.models import TimeStampedModel
from apps.accounts.models import User
from apps.inventory.models import Plot
class Booking(TimeStampedModel):
 class Status(models.TextChoices):
  REQUESTED="REQUESTED","Requested"; UNDER_REVIEW="UNDER_REVIEW","Under review"; APPROVED="APPROVED","Approved"; CANCELLED="CANCELLED","Cancelled"; REGISTERED="REGISTERED","Registered"
 customer=models.ForeignKey(User,on_delete=models.PROTECT,related_name="property_bookings"); plot=models.ForeignKey(Plot,on_delete=models.PROTECT,related_name="bookings"); status=models.CharField(max_length=20,choices=Status.choices,default=Status.REQUESTED); notes=models.TextField(blank=True); created_by=models.ForeignKey(User,on_delete=models.PROTECT,related_name="created_bookings")
class PaymentRecord(TimeStampedModel):
 class Status(models.TextChoices):
  RECORDED="RECORDED","Recorded"; PENDING_VERIFICATION="PENDING_VERIFICATION","Pending verification (legacy)"; VERIFIED="VERIFIED","Verified"; REJECTED="REJECTED","Rejected"; REVERSAL_REQUESTED="REVERSAL_REQUESTED","Reversal requested"; REVERSED="REVERSED","Reversed"
 booking=models.ForeignKey(Booking,on_delete=models.PROTECT,related_name="payments"); amount=models.DecimalField(max_digits=14,decimal_places=2); currency=models.CharField(max_length=3,default="INR"); payment_mode=models.CharField(max_length=30,blank=True); reference=models.CharField(max_length=120,blank=True); status=models.CharField(max_length=30,choices=Status.choices,default=Status.RECORDED); created_by=models.ForeignKey(User,on_delete=models.PROTECT,related_name="payment_records_created"); verified_by=models.ForeignKey(User,null=True,blank=True,on_delete=models.PROTECT,related_name="payment_records_verified"); verified_at=models.DateTimeField(null=True,blank=True); reversal_of=models.ForeignKey("self",null=True,blank=True,on_delete=models.PROTECT,related_name="reversals"); reversal_reason=models.TextField(blank=True); reversal_requested_at=models.DateTimeField(null=True,blank=True); reversed_at=models.DateTimeField(null=True,blank=True); reversal_approved_by=models.ForeignKey(User,null=True,blank=True,on_delete=models.PROTECT,related_name="payment_records_reversals_approved")
 class Meta:
  ordering=["-created_at"]
  constraints=[
   models.CheckConstraint(condition=~Q(verified_by=F("created_by")),name="payment_creator_not_verifier"),
   models.CheckConstraint(condition=Q(reversal_of__isnull=True)|Q(amount__lte=0),name="reversal_amount_nonpositive"),
  ]
 def clean(self):
  super().clean()
  if self.verified_by_id and self.created_by_id and self.verified_by_id==self.created_by_id:
   raise ValidationError({"verified_by":"A payment record cannot be verified by its creator."})
  if self.reversal_of_id is not None and self.amount > 0:
   raise ValidationError({"amount":"A reversal record must have a non-positive amount."})
