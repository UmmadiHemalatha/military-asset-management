

from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator
from django.core.exceptions import ValidationError


# 1. Military Bases
class Base(models.Model):
    name = models.CharField(max_length=150, unique=True)
    location = models.CharField(max_length=255)

    commander = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="commanded_bases"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


# 2. Equipment Categories
class Equipment(models.Model):

    EQUIPMENT_TYPES = [
        ('VEHICLE', 'Vehicle'),
        ('WEAPON', 'Weapon'),
        ('AMMUNITION', 'Ammunition'),
    ]

    name = models.CharField(max_length=150)

    equipment_type = models.CharField(
        max_length=20,
        choices=EQUIPMENT_TYPES
    )

    description = models.TextField(blank=True)

    def __str__(self):
        return self.name


# 3. User Roles
class UserProfile(models.Model):

    ROLE_CHOICES = [
        ('ADMIN', 'Admin'),
        ('BASE_COMMANDER', 'Base Commander'),
        ('LOGISTICS_OFFICER', 'Logistics Officer'),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='profile'
    )

    role = models.CharField(
        max_length=30,
        choices=ROLE_CHOICES
    )

    base = models.ForeignKey(
        Base,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='users'
    )

    def __str__(self):
        return f"{self.user.username} - {self.role}"


# 4. Equipment Purchases
class Purchase(models.Model):

    base = models.ForeignKey(
        Base,
        on_delete=models.PROTECT,
        related_name='purchases'
    )

    equipment = models.ForeignKey(
        Equipment,
        on_delete=models.PROTECT
    )

    quantity = models.PositiveIntegerField(
        validators=[MinValueValidator(1)]
    )

    purchase_date = models.DateField()

    reference_number = models.CharField(
        max_length=100,
        unique=True
    )

    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.reference_number


# 5. Inter-Base Transfers
class Transfer(models.Model):

    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('DISPATCHED', 'Dispatched'),
        ('RECEIVED', 'Received'),
        ('CANCELLED', 'Cancelled'),
    ]

    source_base = models.ForeignKey(
        Base,
        on_delete=models.PROTECT,
        related_name='outgoing_transfers'
    )

    destination_base = models.ForeignKey(
        Base,
        on_delete=models.PROTECT,
        related_name='incoming_transfers'
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='PENDING'
    )

    reference_number = models.CharField(
        max_length=100,
        unique=True
    )

    transfer_date = models.DateTimeField(auto_now_add=True)

    dispatched_at = models.DateTimeField(
        null=True,
        blank=True
    )

    received_at = models.DateTimeField(
        null=True,
        blank=True
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    def clean(self):
        if self.source_base_id and self.destination_base_id:
            if self.source_base_id == self.destination_base_id:
                raise ValidationError(
                    "Source and destination bases must be different."
                )

    def __str__(self):
        return self.reference_number


# 6. Transfer Equipment Details
class TransferItem(models.Model):

    transfer = models.ForeignKey(
        Transfer,
        on_delete=models.CASCADE,
        related_name='items'
    )

    equipment = models.ForeignKey(
        Equipment,
        on_delete=models.PROTECT
    )

    quantity = models.PositiveIntegerField(
        validators=[MinValueValidator(1)]
    )

    def __str__(self):
        return f"{self.equipment.name} - {self.quantity}"


# 7. Equipment Assignments
class Assignment(models.Model):

    STATUS_CHOICES = [
        ('ACTIVE', 'Active'),
        ('PARTIALLY_RETURNED', 'Partially Returned'),
        ('RETURNED', 'Returned'),
    ]

    base = models.ForeignKey(
        Base,
        on_delete=models.PROTECT,
        related_name='assignments'
    )

    equipment = models.ForeignKey(
        Equipment,
        on_delete=models.PROTECT
    )

    assigned_to = models.CharField(max_length=150)

    quantity = models.PositiveIntegerField(
        validators=[MinValueValidator(1)]
    )

    returned_quantity = models.PositiveIntegerField(default=0)

    assigned_date = models.DateField()

    returned_date = models.DateField(
        null=True,
        blank=True
    )

    status = models.CharField(
        max_length=25,
        choices=STATUS_CHOICES,
        default='ACTIVE'
    )

    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        if self.returned_quantity > self.quantity:
            raise ValidationError(
                "Returned quantity cannot exceed assigned quantity."
            )

    @property
    def outstanding_quantity(self):
        return self.quantity - self.returned_quantity

    def __str__(self):
        return f"{self.equipment.name} - {self.assigned_to}"


# 8. Equipment Expenditures
class Expenditure(models.Model):

    base = models.ForeignKey(
        Base,
        on_delete=models.PROTECT,
        related_name='expenditures'
    )

    equipment = models.ForeignKey(
        Equipment,
        on_delete=models.PROTECT
    )

    quantity = models.PositiveIntegerField(
        validators=[MinValueValidator(1)]
    )

    expenditure_date = models.DateField()

    reason = models.TextField()

    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.equipment.name} - {self.quantity}"


# 9. Stock Movement Ledger
class StockLedger(models.Model):

    MOVEMENT_TYPES = [
        ('OPENING', 'Opening Balance'),
        ('PURCHASE', 'Purchase'),
        ('TRANSFER_IN', 'Transfer In'),
        ('TRANSFER_OUT', 'Transfer Out'),
        ('EXPENDITURE', 'Expenditure'),
        ('ADJUSTMENT', 'Stock Adjustment'),
    ]

    base = models.ForeignKey(
        Base,
        on_delete=models.PROTECT,
        related_name='stock_movements'
    )

    equipment = models.ForeignKey(
        Equipment,
        on_delete=models.PROTECT
    )

    movement_type = models.CharField(
        max_length=20,
        choices=MOVEMENT_TYPES
    )

    # Store a positive quantity.
    # The movement type determines whether stock increases or decreases.
    quantity = models.PositiveIntegerField(
        validators=[MinValueValidator(1)]
    )

    reference_number = models.CharField(
        max_length=100,
        blank=True
    )

    movement_date = models.DateTimeField(auto_now_add=True)

    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    notes = models.TextField(blank=True)

    def __str__(self):
        return f"{self.base.name} - {self.equipment.name} - {self.movement_type}"


# 10. System Audit Logs
class AuditLog(models.Model):

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    action = models.CharField(max_length=100)

    entity = models.CharField(max_length=100)

    entity_id = models.CharField(max_length=100)

    details = models.JSONField(default=dict, blank=True)

    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.action} - {self.entity} - {self.timestamp}"
