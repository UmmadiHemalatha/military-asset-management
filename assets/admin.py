
from django.contrib import admin
from .models import (
    Base,
    Equipment,
    UserProfile,
    Purchase,
    Transfer,
    TransferItem,
    Assignment,
    Expenditure,
    StockLedger,
    AuditLog,
)

admin.site.register([
    Base,
    Equipment,
    UserProfile,
    Purchase,
    Transfer,
    TransferItem,
    Assignment,
    Expenditure,
    StockLedger,
    AuditLog,
])
