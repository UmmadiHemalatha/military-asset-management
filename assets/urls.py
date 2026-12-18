
from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import (
    BaseViewSet,
    EquipmentViewSet,
    UserProfileViewSet,
    PurchaseViewSet,
    TransferViewSet,
    AssignmentViewSet,
    ExpenditureViewSet,
    StockLedgerViewSet,
    AuditLogViewSet,
    StockSummaryView,
)

router = DefaultRouter()

router.register('bases', BaseViewSet, basename='bases')
router.register('equipment', EquipmentViewSet, basename='equipment')
router.register('users', UserProfileViewSet, basename='users')
router.register('purchases', PurchaseViewSet, basename='purchases')
router.register('transfers', TransferViewSet, basename='transfers')
router.register('assignments', AssignmentViewSet, basename='assignments')
router.register('expenditures', ExpenditureViewSet, basename='expenditures')
router.register('stock-ledger', StockLedgerViewSet, basename='stock-ledger')
router.register('audit-logs', AuditLogViewSet, basename='audit-logs')

urlpatterns = [
    path('', include(router.urls)),
    path('stock-summary/', StockSummaryView.as_view(), name='stock-summary'),
]
