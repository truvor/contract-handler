"""Contract data sent by the store (quodis-beats) for one purchase.

The `license` block is the terms snapshot the store saves per purchase
(`purchases.license_terms`, see truvor/quodis-beats#50 and #51). Field names
match the `license_tiers` table so the snapshot is passed through as is.
"""

from __future__ import annotations

from datetime import date
from typing import Annotated, Literal
from uuid import UUID

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    NonNegativeInt,
    PositiveInt,
    StringConstraints,
    computed_field,
    field_validator,
    model_validator,
)

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=120)]
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Limit = NonNegativeInt | None  # None = unlimited, 0 = not allowed
Deliverable = Literal["mp3", "wav", "stems"]


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Licensor(_Model):
    """Who grants the license. Quodis Beats is the licensor and the producer."""

    name: Text  # "Quodis Beats"
    legal_name: Name | None = None  # optional; printed next to the name when set
    email: Annotated[str, StringConstraints(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")] | None = None
    governing_law: Text  # "State of New York"
    venue: Text  # a New York county


class LicenseTerms(_Model):
    """Snapshot of a license tier at purchase time."""

    tier_id: UUID
    tier_slug: Annotated[str, StringConstraints(pattern=r"^[a-z0-9-]+$")]
    name: Text
    summary: str | None = None
    sort_order: int | None = None
    active: bool | None = None

    price_cents: NonNegativeInt
    price_paid_cents: NonNegativeInt
    currency: Annotated[str, StringConstraints(pattern=r"^[A-Za-z]{3}$")]
    is_exclusive: bool

    deliverables: Annotated[list[Deliverable], Field(min_length=1)]
    audio_tags: NonNegativeInt = 0

    distribution_copies_limit: Limit
    paid_audio_streams_limit: Limit
    free_downloads_limit: Limit
    music_videos_limit: Limit
    monetized_video_streams_limit: Limit
    radio_stations_limit: Limit
    for_profit_performances_limit: Limit
    sync_allowed: bool

    producer_publishing_pct: Annotated[int, Field(ge=0, le=100)]
    credit_required: bool
    credit_format: Text = "Prod. by {producer_alias}"
    term_months: PositiveInt | None  # None = no expiry
    buyer_content_id_allowed: bool

    contract_template: Literal["non_exclusive", "exclusive"]
    contract_template_version: Annotated[str, StringConstraints(pattern=r"^v\d+$")]

    licensor: Licensor

    @field_validator("deliverables")
    @classmethod
    def _unique_deliverables(cls, value: list[str]) -> list[str]:
        if len(set(value)) != len(value):
            raise ValueError("deliverables must not repeat")
        return value

    @model_validator(mode="after")
    def _consistent(self) -> "LicenseTerms":
        if self.is_exclusive != (self.contract_template == "exclusive"):
            raise ValueError("is_exclusive must match contract_template")
        if self.buyer_content_id_allowed and not self.is_exclusive:
            raise ValueError("only exclusive tiers may allow Content ID")
        return self


class Buyer(_Model):
    legal_name: Name
    email: Annotated[str, StringConstraints(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=254)]
    country: Annotated[str, StringConstraints(pattern=r"^[A-Z]{2}$")] | None = None


class Beat(_Model):
    id: Text
    title: Text


class Acceptance(_Model):
    accepted_at: AwareDatetime
    terms_version: Annotated[str, StringConstraints(pattern=r"^v\d+$")]


class ContractData(_Model):
    schema_version: Literal[1] = 1
    purchase_id: UUID
    order_number: PositiveInt
    purchased_at: AwareDatetime
    stripe_session_id: str | None = None
    buyer: Buyer
    beat: Beat
    license: LicenseTerms
    acceptance: Acceptance

    @computed_field
    @property
    def contract_number(self) -> str:
        return f"QB-{self.purchased_at.year}-{self.order_number:06d}"

    @property
    def contract_date(self) -> date:
        return self.purchased_at.date()


SAMPLE_PURCHASE_ID = UUID("00000000-0000-0000-0000-000000000000")
SAMPLE_PURCHASED_AT = "2026-01-01T12:00:00+00:00"


class ContractPreviewRequest(_Model):
    """A sample contract for one tier. Missing parts are filled with fixed sample values."""

    license: LicenseTerms
    beat: Beat
    buyer: Buyer | None = None
    acceptance: Acceptance | None = None
    order_number: PositiveInt | None = None
    purchased_at: AwareDatetime | None = None

    def to_contract(self) -> ContractData:
        purchased_at = self.purchased_at or SAMPLE_PURCHASED_AT
        return ContractData.model_validate(
            {
                "purchase_id": SAMPLE_PURCHASE_ID,
                "order_number": self.order_number or 1,
                "purchased_at": purchased_at,
                "buyer": self.buyer or {"legal_name": "Sample Buyer", "email": "buyer@example.com"},
                "beat": self.beat,
                "license": self.license,
                "acceptance": self.acceptance
                or {
                    "accepted_at": purchased_at,
                    "terms_version": self.license.contract_template_version,
                },
            }
        )
