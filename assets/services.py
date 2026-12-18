
from django.db import transaction
from django.core.exceptions import ValidationError
from django.utils import timezone

from .models import (
    Purchase,
    Transfer,
    TransferItem,
    StockLedger,
    Assignment,
    Expenditure,
    AuditLog,
)


# -------------------------------
# PURCHASE SERVICE
# -------------------------------

@transaction.atomic
def create_purchase(
    base,
    equipment,
    quantity,
    purchase_date,
    reference_number,
    recorded_by
):
    if quantity <= 0:
        raise ValidationError("Quantity must be greater than zero.")

    if Purchase.objects.filter(reference_number=reference_number).exists():
        raise ValidationError("Purchase reference already exists.")

    purchase = Purchase.objects.create(
        base=base,
        equipment=equipment,
        quantity=quantity,
        purchase_date=purchase_date,
        reference_number=reference_number,
        recorded_by=recorded_by
    )

    StockLedger.objects.create(
        base=base,
        equipment=equipment,
        movement_type="PURCHASE",
        quantity=quantity,
        reference_number=reference_number,
        recorded_by=recorded_by,
        notes="Stock added through purchase."
    )

    AuditLog.objects.create(
        user=recorded_by,
        action="CREATE",
        entity="Purchase",
        entity_id=purchase.id,
        details={
            "reference_number": reference_number,
            "equipment": equipment.name,
            "quantity": quantity,
            "base": base.name
        }
    )

    return purchase


# -------------------------------
# STOCK SUMMARY SERVICE
# -------------------------------

def get_stock_summary(
    base_id=None,
    equipment_id=None,
    start_date=None,
    end_date=None
):
    movements = StockLedger.objects.select_related(
        "base", "equipment"
    ).order_by("movement_date")

    if base_id:
        movements = movements.filter(base_id=base_id)

    if equipment_id:
        movements = movements.filter(equipment_id=equipment_id)

    summary = {}

    movement_signs = {
        "OPENING": 1,
        "PURCHASE": 1,
        "TRANSFER_IN": 1,
        "TRANSFER_OUT": -1,
        "EXPENDITURE": -1,
        "ADJUSTMENT": 1,
    }

    for movement in movements:
        movement_day = movement.movement_date.date()

        if end_date and movement_day > end_date:
            continue

        key = (movement.base_id, movement.equipment_id)

        if key not in summary:
            summary[key] = {
                "base_id": movement.base_id,
                "base_name": movement.base.name,
                "equipment_id": movement.equipment_id,
                "equipment_name": movement.equipment.name,
                "opening_balance": 0,
                "purchases": 0,
                "transfers_in": 0,
                "transfers_out": 0,
                "expenditures": 0,
                "net_movement": 0,
                "closing_balance": 0,
                "assigned": 0,
                "available_stock": 0,
            }

        item = summary[key]
        sign = movement_signs.get(movement.movement_type, 0)
        quantity = movement.quantity

        if start_date and movement_day < start_date:
            item["opening_balance"] += sign * quantity
            continue

        if not start_date and movement.movement_type == "OPENING":
            item["opening_balance"] += quantity
            continue

        item["net_movement"] += sign * quantity

        if movement.movement_type == "PURCHASE":
            item["purchases"] += quantity
        elif movement.movement_type == "TRANSFER_IN":
            item["transfers_in"] += quantity
        elif movement.movement_type == "TRANSFER_OUT":
            item["transfers_out"] += quantity
        elif movement.movement_type == "EXPENDITURE":
            item["expenditures"] += quantity

    assignments = Assignment.objects.filter(
        status__in=["ACTIVE", "PARTIALLY_RETURNED"]
    ).select_related("base", "equipment")

    if base_id:
        assignments = assignments.filter(base_id=base_id)

    if equipment_id:
        assignments = assignments.filter(equipment_id=equipment_id)

    for assignment in assignments:
        key = (assignment.base_id, assignment.equipment_id)

        if key in summary:
            summary[key]["assigned"] += (
                assignment.quantity - assignment.returned_quantity
            )

    for item in summary.values():
        item["closing_balance"] = (
            item["opening_balance"] + item["net_movement"]
        )
        item["available_stock"] = (
            item["closing_balance"] - item["assigned"]
        )

    return list(summary.values())


# -------------------------------
# EXPENDITURE SERVICE
# -------------------------------

@transaction.atomic
def create_expenditure(
    base,
    equipment,
    quantity,
    expenditure_date,
    reason,
    recorded_by
):
    if quantity <= 0:
        raise ValidationError("Quantity must be greater than zero.")

    StockLedger.objects.select_for_update().filter(
        base=base,
        equipment=equipment
    )

    stock_data = get_stock_summary(
        base_id=base.id,
        equipment_id=equipment.id
    )

    available_stock = (
        stock_data[0]["available_stock"] if stock_data else 0
    )

    if quantity > available_stock:
        raise ValidationError(
            f"Insufficient available stock. "
            f"Available: {available_stock}, Requested: {quantity}."
        )

    expenditure = Expenditure.objects.create(
        base=base,
        equipment=equipment,
        quantity=quantity,
        expenditure_date=expenditure_date,
        reason=reason,
        recorded_by=recorded_by
    )

    reference_number = f"EXP-{expenditure.id}"

    StockLedger.objects.create(
        base=base,
        equipment=equipment,
        movement_type="EXPENDITURE",
        quantity=quantity,
        reference_number=reference_number,
        recorded_by=recorded_by,
        notes=f"Expenditure recorded: {reason}"
    )

    AuditLog.objects.create(
        user=recorded_by,
        action="CREATE",
        entity="Expenditure",
        entity_id=expenditure.id,
        details={
            "equipment": equipment.name,
            "quantity": quantity,
            "base": base.name,
            "reason": reason,
            "reference_number": reference_number
        }
    )

    return expenditure


# -------------------------------
# CREATE TRANSFER
# -------------------------------

@transaction.atomic
def create_transfer(
    source_base,
    destination_base,
    items,
    reference_number,
    created_by
):
    if source_base.id == destination_base.id:
        raise ValidationError(
            "Source and destination bases must be different."
        )

    if Transfer.objects.filter(
        reference_number=reference_number
    ).exists():
        raise ValidationError("Transfer reference already exists.")

    if not items:
        raise ValidationError("At least one transfer item is required.")

    transfer = Transfer.objects.create(
        source_base=source_base,
        destination_base=destination_base,
        reference_number=reference_number,
        created_by=created_by
    )

    for item in items:
        equipment = item["equipment"]
        quantity = item["quantity"]

        if quantity <= 0:
            raise ValidationError(
                "Transfer quantity must be greater than zero."
            )

        TransferItem.objects.create(
            transfer=transfer,
            equipment=equipment,
            quantity=quantity
        )

    AuditLog.objects.create(
        user=created_by,
        action="CREATE",
        entity="Transfer",
        entity_id=transfer.id,
        details={
            "reference_number": reference_number,
            "source_base": source_base.name,
            "destination_base": destination_base.name,
            "status": "PENDING"
        }
    )

    return transfer


# -------------------------------
# DISPATCH TRANSFER
# -------------------------------

@transaction.atomic
def dispatch_transfer(transfer_id, dispatched_by):
    transfer = Transfer.objects.select_for_update().get(
        id=transfer_id
    )

    if transfer.status != "PENDING":
        raise ValidationError(
            "Only pending transfers can be dispatched."
        )

    items = transfer.items.select_related("equipment").all()

    for item in items:
        StockLedger.objects.select_for_update().filter(
            base=transfer.source_base,
            equipment=item.equipment
        )

        stock_data = get_stock_summary(
            base_id=transfer.source_base_id,
            equipment_id=item.equipment_id
        )

        available_stock = (
            stock_data[0]["available_stock"] if stock_data else 0
        )

        if item.quantity > available_stock:
            raise ValidationError(
                f"Insufficient stock for {item.equipment.name}. "
                f"Available: {available_stock}, "
                f"Requested: {item.quantity}."
            )

    for item in items:
        StockLedger.objects.create(
            base=transfer.source_base,
            equipment=item.equipment,
            movement_type="TRANSFER_OUT",
            quantity=item.quantity,
            reference_number=transfer.reference_number,
            recorded_by=dispatched_by,
            notes=(
                f"Dispatched to {transfer.destination_base.name}."
            )
        )

    transfer.status = "DISPATCHED"
    transfer.dispatched_at = timezone.now()
    transfer.save(update_fields=["status", "dispatched_at"])

    AuditLog.objects.create(
        user=dispatched_by,
        action="DISPATCH",
        entity="Transfer",
        entity_id=transfer.id,
        details={
            "reference_number": transfer.reference_number,
            "source_base": transfer.source_base.name,
            "destination_base": transfer.destination_base.name
        }
    )

    return transfer


# -------------------------------
# RECEIVE TRANSFER
# -------------------------------

@transaction.atomic
def receive_transfer(transfer_id, received_by):
    transfer = Transfer.objects.select_for_update().get(
        id=transfer_id
    )

    if transfer.status != "DISPATCHED":
        raise ValidationError(
            "Only dispatched transfers can be received."
        )

    items = transfer.items.select_related("equipment").all()

    for item in items:
        StockLedger.objects.create(
            base=transfer.destination_base,
            equipment=item.equipment,
            movement_type="TRANSFER_IN",
            quantity=item.quantity,
            reference_number=transfer.reference_number,
            recorded_by=received_by,
            notes=(
                f"Received from {transfer.source_base.name}."
            )
        )

    transfer.status = "RECEIVED"
    transfer.received_at = timezone.now()
    transfer.save(update_fields=["status", "received_at"])

    AuditLog.objects.create(
        user=received_by,
        action="RECEIVE",
        entity="Transfer",
        entity_id=transfer.id,
        details={
            "reference_number": transfer.reference_number,
            "source_base": transfer.source_base.name,
            "destination_base": transfer.destination_base.name
        }
    )

    return transfer
