
from datetime import date

from django.core.exceptions import ValidationError as DjangoValidationError
from django.shortcuts import get_object_or_404

from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated, SAFE_METHODS
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import (
    Base,
    Equipment,
    UserProfile,
    Purchase,
    Transfer,
    Assignment,
    Expenditure,
    StockLedger,
    AuditLog,
)

from .serializers import (
    BaseSerializer,
    EquipmentSerializer,
    UserProfileSerializer,
    PurchaseSerializer,
    TransferSerializer,
    AssignmentSerializer,
    ExpenditureSerializer,
    StockLedgerSerializer,
    AuditLogSerializer,
)

from .permissions import (
    get_user_role,
    get_user_base,
    IsPurchaseAllowed,
    RoleAccessPermission,
    PublicReadOnlyRolePermission,
)

from .services import (
    create_purchase,
    get_stock_summary,
    create_expenditure,
    create_transfer,
    dispatch_transfer,
    receive_transfer,
)


class BaseViewSet(viewsets.ModelViewSet):
    queryset = Base.objects.all()
    serializer_class = BaseSerializer
    permission_classes = [IsAuthenticated, RoleAccessPermission]
    allowed_roles = ["ADMIN", "BASE_COMMANDER"]

    def get_queryset(self):
        queryset = super().get_queryset()

        if get_user_role(self.request.user) != "ADMIN":
            base = get_user_base(self.request.user)

            if base is None:
                return queryset.none()

            queryset = queryset.filter(id=base.id)

        return queryset

    def update(self, request, *args, **kwargs):
        if get_user_role(request.user) != "ADMIN":
            return Response(
                {"error": "Only Admin can modify base details."},
                status=status.HTTP_403_FORBIDDEN,
            )
        return super().update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        if get_user_role(request.user) != "ADMIN":
            return Response(
                {"error": "Only Admin can delete bases."},
                status=status.HTTP_403_FORBIDDEN,
            )
        return super().destroy(request, *args, **kwargs)


class EquipmentViewSet(viewsets.ModelViewSet):
    queryset = Equipment.objects.all()
    serializer_class = EquipmentSerializer
    permission_classes = [IsAuthenticated, RoleAccessPermission]

    allowed_roles = [
        "ADMIN",
        "BASE_COMMANDER",
        "LOGISTICS_OFFICER",
    ]

    def create(self, request, *args, **kwargs):
        if get_user_role(request.user) != "ADMIN":
            return Response(
                {"error": "Only Admin can add equipment."},
                status=status.HTTP_403_FORBIDDEN,
            )
        return super().create(request, *args, **kwargs)

    def update(self, request, *args, **kwargs):
        if get_user_role(request.user) != "ADMIN":
            return Response(
                {"error": "Only Admin can update equipment."},
                status=status.HTTP_403_FORBIDDEN,
            )
        return super().update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        if get_user_role(request.user) != "ADMIN":
            return Response(
                {"error": "Only Admin can delete equipment."},
                status=status.HTTP_403_FORBIDDEN,
            )
        return super().destroy(request, *args, **kwargs)


class UserProfileViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = UserProfile.objects.select_related(
        "user", "base"
    ).all()

    serializer_class = UserProfileSerializer
    permission_classes = [IsAuthenticated, RoleAccessPermission]
    allowed_roles = ["ADMIN"]


class PurchaseViewSet(
    viewsets.GenericViewSet,
    viewsets.mixins.ListModelMixin,
    viewsets.mixins.RetrieveModelMixin,
    viewsets.mixins.CreateModelMixin,
):
    queryset = Purchase.objects.select_related(
        "base", "equipment", "recorded_by"
    ).all()

    serializer_class = PurchaseSerializer
    permission_classes = [IsAuthenticated, IsPurchaseAllowed]

    def get_queryset(self):
        queryset = super().get_queryset()

        if get_user_role(self.request.user) != "ADMIN":
            base = get_user_base(self.request.user)

            if base is None:
                return queryset.none()

            queryset = queryset.filter(base=base)

        return queryset

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        role = get_user_role(request.user)
        base = serializer.validated_data["base"]

        if role != "ADMIN":
            user_base = get_user_base(request.user)

            if user_base is None or base.id != user_base.id:
                return Response(
                    {"error": "You can only create purchases for your assigned base."},
                    status=status.HTTP_403_FORBIDDEN,
                )

        try:
            purchase = create_purchase(
                base=base,
                equipment=serializer.validated_data["equipment"],
                quantity=serializer.validated_data["quantity"],
                purchase_date=serializer.validated_data["purchase_date"],
                reference_number=serializer.validated_data["reference_number"],
                recorded_by=request.user,
            )
        except (DjangoValidationError, ValueError) as exc:
            return Response(
                {"error": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            self.get_serializer(purchase).data,
            status=status.HTTP_201_CREATED,
        )


class TransferViewSet(
    viewsets.GenericViewSet,
    viewsets.mixins.ListModelMixin,
    viewsets.mixins.RetrieveModelMixin,
    viewsets.mixins.CreateModelMixin,
):
    queryset = Transfer.objects.select_related(
        "source_base", "destination_base", "created_by"
    ).prefetch_related("items", "items__equipment").all()

    serializer_class = TransferSerializer
    permission_classes = [IsAuthenticated, RoleAccessPermission]

    allowed_roles = [
        "ADMIN",
        "BASE_COMMANDER",
        "LOGISTICS_OFFICER",
    ]

    def get_queryset(self):
        queryset = super().get_queryset()

        if get_user_role(self.request.user) != "ADMIN":
            base = get_user_base(self.request.user)

            if base is None:
                return queryset.none()

            queryset = queryset.filter(
                source_base=base
            ) | queryset.filter(
                destination_base=base
            )

        return queryset.distinct()

    def create(self, request, *args, **kwargs):
        source_base = get_object_or_404(
            Base, pk=request.data.get("source_base")
        )

        destination_base = get_object_or_404(
            Base, pk=request.data.get("destination_base")
        )

        role = get_user_role(request.user)

        if role != "ADMIN":
            user_base = get_user_base(request.user)

            if user_base is None or source_base.id != user_base.id:
                return Response(
                    {"error": "Transfers must originate from your assigned base."},
                    status=status.HTTP_403_FORBIDDEN,
                )

        reference_number = request.data.get("reference_number")
        items_data = request.data.get("items", [])

        try:
            items = []

            for item in items_data:
                equipment = get_object_or_404(
                    Equipment, pk=item.get("equipment")
                )

                items.append({
                    "equipment": equipment,
                    "quantity": int(item.get("quantity")),
                })

            transfer = create_transfer(
                source_base=source_base,
                destination_base=destination_base,
                reference_number=reference_number,
                items=items,
                created_by=request.user,
            )

        except (DjangoValidationError, ValueError, TypeError) as exc:
            return Response(
                {"error": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            self.get_serializer(transfer).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["post"], url_path="dispatch")
    def dispatch_action(self, request, pk=None):
        transfer = get_object_or_404(self.get_queryset(), pk=pk)

        role = get_user_role(request.user)
        user_base = get_user_base(request.user)

        if role != "ADMIN":
            if user_base is None or transfer.source_base_id != user_base.id:
                return Response(
                    {"error": "Only the source base can dispatch this transfer."},
                    status=status.HTTP_403_FORBIDDEN,
                )

        try:
            updated_transfer = dispatch_transfer(
                transfer_id=transfer.id,
                dispatched_by=request.user,
            )
        except (DjangoValidationError, ValueError) as exc:
            return Response(
                {"error": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            self.get_serializer(updated_transfer).data,
            status=status.HTTP_200_OK,
        )

    @action(detail=True, methods=["post"], url_path="receive")
    def receive_action(self, request, pk=None):
        transfer = get_object_or_404(self.get_queryset(), pk=pk)

        role = get_user_role(request.user)
        user_base = get_user_base(request.user)

        if role != "ADMIN":
            if user_base is None or transfer.destination_base_id != user_base.id:
                return Response(
                    {"error": "Only the destination base can receive this transfer."},
                    status=status.HTTP_403_FORBIDDEN,
                )

        try:
            updated_transfer = receive_transfer(
                transfer_id=transfer.id,
                received_by=request.user,
            )
        except (DjangoValidationError, ValueError) as exc:
            return Response(
                {"error": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            self.get_serializer(updated_transfer).data,
            status=status.HTTP_200_OK,
        )


class AssignmentViewSet(viewsets.ModelViewSet):
    queryset = Assignment.objects.select_related(
        "base", "equipment", "assigned_by"
    ).all()

    serializer_class = AssignmentSerializer
    permission_classes = [IsAuthenticated, RoleAccessPermission]
    allowed_roles = ["ADMIN", "BASE_COMMANDER"]

    def get_queryset(self):
        queryset = super().get_queryset()

        if get_user_role(self.request.user) != "ADMIN":
            base = get_user_base(self.request.user)

            if base is None:
                return queryset.none()

            queryset = queryset.filter(base=base)

        return queryset

    def perform_create(self, serializer):
        role = get_user_role(self.request.user)
        base = serializer.validated_data["base"]

        if role != "ADMIN":
            user_base = get_user_base(self.request.user)

            if user_base is None or base.id != user_base.id:
                from rest_framework.exceptions import PermissionDenied
                raise PermissionDenied(
                    "You can only create assignments for your assigned base."
                )

        serializer.save(assigned_by=self.request.user)


class ExpenditureViewSet(
    viewsets.GenericViewSet,
    viewsets.mixins.ListModelMixin,
    viewsets.mixins.RetrieveModelMixin,
    viewsets.mixins.CreateModelMixin,
):
    queryset = Expenditure.objects.select_related(
        "base", "equipment", "recorded_by"
    ).all()

    serializer_class = ExpenditureSerializer
    permission_classes = [IsAuthenticated, RoleAccessPermission]

    allowed_roles = ["ADMIN", "BASE_COMMANDER"]

    def get_queryset(self):
        queryset = super().get_queryset()

        if get_user_role(self.request.user) != "ADMIN":
            base = get_user_base(self.request.user)

            if base is None:
                return queryset.none()

            queryset = queryset.filter(base=base)

        return queryset

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        role = get_user_role(request.user)
        base = serializer.validated_data["base"]

        if role != "ADMIN":
            user_base = get_user_base(request.user)

            if user_base is None or base.id != user_base.id:
                return Response(
                    {"error": "You can only record expenditures for your assigned base."},
                    status=status.HTTP_403_FORBIDDEN,
                )

        try:
            expenditure = create_expenditure(
                base=base,
                equipment=serializer.validated_data["equipment"],
                quantity=serializer.validated_data["quantity"],
                expenditure_date=serializer.validated_data["expenditure_date"],
                reason=serializer.validated_data["reason"],
                recorded_by=request.user,
            )
        except (DjangoValidationError, ValueError) as exc:
            return Response(
                {"error": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            self.get_serializer(expenditure).data,
            status=status.HTTP_201_CREATED,
        )


class StockLedgerViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = StockLedger.objects.select_related(
        "base", "equipment", "recorded_by"
    ).all()

    serializer_class = StockLedgerSerializer
    permission_classes = [IsAuthenticated, RoleAccessPermission]

    allowed_roles = [
        "ADMIN",
        "BASE_COMMANDER",
        "LOGISTICS_OFFICER",
    ]

    def get_queryset(self):
        queryset = super().get_queryset()

        if get_user_role(self.request.user) != "ADMIN":
            base = get_user_base(self.request.user)

            if base is None:
                return queryset.none()

            queryset = queryset.filter(base=base)

        return queryset


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = AuditLog.objects.select_related("user").all()
    serializer_class = AuditLogSerializer
    permission_classes = [IsAuthenticated, RoleAccessPermission]
    allowed_roles = ["ADMIN"]


class StockSummaryAPIView(APIView):
    permission_classes = [IsAuthenticated, RoleAccessPermission]

    allowed_roles = [
        "ADMIN",
        "BASE_COMMANDER",
        "LOGISTICS_OFFICER",
    ]

    def get(self, request):
        start_date = request.query_params.get("start_date")
        end_date = request.query_params.get("end_date")
        base_id = request.query_params.get("base")
        equipment_type = request.query_params.get("equipment_type")

        try:
            if start_date:
                start_date = date.fromisoformat(start_date)

            if end_date:
                end_date = date.fromisoformat(end_date)

            if start_date and end_date and start_date > end_date:
                return Response(
                    {"error": "Start date cannot be after end date."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            summary = get_stock_summary(
                start_date=start_date,
                end_date=end_date,
            )

            role = get_user_role(request.user)

            if role != "ADMIN":
                base = get_user_base(request.user)

                if base is None:
                    return Response(
                        {"error": "No base assigned to this user."},
                        status=status.HTTP_403_FORBIDDEN,
                    )

                summary = [
                    row for row in summary
                    if row["base_id"] == base.id
                ]

            if base_id:
                summary = [
                    row for row in summary
                    if str(row["base_id"]) == str(base_id)
                ]

            if equipment_type:
                equipment_ids = set(
                    Equipment.objects.filter(
                        equipment_type=equipment_type
                    ).values_list("id", flat=True)
                )

                summary = [
                    row for row in summary
                    if row["equipment_id"] in equipment_ids
                ]

            return Response(summary, status=status.HTTP_200_OK)

        except ValueError:
            return Response(
                {"error": "Invalid date. Use YYYY-MM-DD."},
                status=status.HTTP_400_BAD_REQUEST,
            )


StockSummaryView = StockSummaryAPIView
