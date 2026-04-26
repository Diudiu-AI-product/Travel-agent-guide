from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from decimal import Decimal

from app.domain.travel.models import EmployeeGrade, TravelClass


@dataclass
class BookingOption:
    option_id: str
    transport: str
    cabin_class: TravelClass
    vendor: str
    origin_city: str
    destination_city: str
    departure_local: datetime
    arrival_local: datetime
    estimated_total_cny: Decimal


def _slug(value: str) -> str:
    return value.upper().replace(" ", "-")


def _duration_hours(origin_city: str, destination_city: str) -> int:
    if origin_city == destination_city:
        return 1
    if {origin_city.lower(), destination_city.lower()} & {"lhasa", "tibet", "xizang"}:
        return 5
    return 3


def _base_price(grade: EmployeeGrade, destination_city: str) -> Decimal:
    base = Decimal("1180")
    if destination_city.lower() in {"lhasa", "tibet", "xizang"}:
        base += Decimal("520")
    if grade in {EmployeeGrade.DIRECTOR, EmployeeGrade.EXECUTIVE}:
        base += Decimal("300")
    return base


def search_ticket_options(
    *,
    employee_id: str,
    grade: EmployeeGrade,
    origin_city: str,
    destination_city: str,
    departure_date: date,
    preferred_class: TravelClass | None = None,
) -> list[BookingOption]:
    del employee_id
    cabin = preferred_class or TravelClass.ECONOMY
    depart_times = [time(8, 10), time(11, 40), time(16, 20)]
    duration = timedelta(hours=_duration_hours(origin_city, destination_city))
    base = _base_price(grade, destination_city)
    options: list[BookingOption] = []
    for idx, depart_at in enumerate(depart_times, start=1):
        depart_local = datetime.combine(departure_date, depart_at)
        price = (base + Decimal(idx * 140)).quantize(Decimal("0.01"))
        vendor = ["Diudiu Air", "SkyBridge", "TravelHub"][idx - 1]
        options.append(
            BookingOption(
                option_id=(
                    f"BOOK-{_slug(origin_city)}-{_slug(destination_city)}-"
                    f"{departure_date.isoformat()}-{idx}"
                ),
                transport="flight",
                cabin_class=cabin,
                vendor=vendor,
                origin_city=origin_city,
                destination_city=destination_city,
                departure_local=depart_local,
                arrival_local=depart_local + duration,
                estimated_total_cny=price,
            )
        )
    return options


def summarize_booking_options(options: list[BookingOption], *, employee_id: str) -> str:
    if not options:
        return f"No booking options found for {employee_id}."
    lines = [f"Booking candidates for {employee_id}:"]
    for option in options:
        lines.append(
            " - "
            f"{option.option_id} | {option.transport} | {option.cabin_class.value} | "
            f"{option.origin_city}->{option.destination_city} | "
            f"{option.departure_local.isoformat()} -> {option.arrival_local.isoformat()} | "
            f"{option.vendor} | {option.estimated_total_cny} CNY"
        )
    return "\n".join(lines)


def reserve_ticket_draft(
    *,
    employee_id: str,
    option_id: str,
    traveler_name: str,
    estimated_total_cny: Decimal,
) -> str:
    hold_reference = f"HOLD-{option_id.split('BOOK-', 1)[-1]}"
    return (
        "Reservation draft created\n"
        f"status: HELD\n"
        f"employee_id: {employee_id}\n"
        f"traveler: {traveler_name}\n"
        f"option_id: {option_id}\n"
        f"hold_reference: {hold_reference}\n"
        f"estimated_total_cny: {estimated_total_cny}\n"
        "next_step: confirm approval and payment channel before ticketing"
    )
