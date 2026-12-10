import re
import uuid

from pydantic import BaseModel, EmailStr, Field, SecretStr, field_validator

from app.models.customer import Customer

PHONE_PATTERN = re.compile(r"^\+[1-9]\d{7,14}$")  # international format, e.g. +971501234567


def split_full_name(full_name: str) -> tuple[str, str | None]:
    """'Aisha Khan' -> ('Aisha', 'Khan'); 'Madonna' -> ('Madonna', None)."""
    first, _, rest = full_name.partition(" ")
    return first, (rest or None)


class RegisterRequest(BaseModel):
    """Request body for POST /auth/register, as defined in the API contract."""

    full_name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    phone: str
    password: SecretStr = Field(min_length=12, max_length=128)

    @field_validator("full_name")
    @classmethod
    def normalise_name(cls, value: str) -> str:
        value = " ".join(value.split())  # trim and collapse repeated spaces
        if not value:
            raise ValueError("Name must not be blank.")
        first, rest = split_full_name(value)
        if len(first) > 80 or (rest is not None and len(rest) > 80):
            raise ValueError("Name parts are too long.")
        return value

    @field_validator("email")
    @classmethod
    def lowercase_email(cls, value: str) -> str:
        return value.strip().lower()

    @field_validator("phone")
    @classmethod
    def check_phone(cls, value: str) -> str:
        value = value.strip()
        if not PHONE_PATTERN.fullmatch(value):
            raise ValueError("Use international format, for example +971501234567.")
        return value

    @property
    def first_name(self) -> str:
        return split_full_name(self.full_name)[0]

    @property
    def last_name(self) -> str | None:
        return split_full_name(self.full_name)[1]


class CustomerPublic(BaseModel):
    """What the API may show about a customer. It has no password fields at all."""

    id: uuid.UUID
    customer_number: str
    full_name: str
    email: str | None
    phone: str | None
    status: str

    @classmethod
    def from_customer(cls, customer: Customer) -> "CustomerPublic":
        parts = (customer.first_name, customer.last_name)
        return cls(
            id=customer.customer_id,
            customer_number=customer.customer_number,
            full_name=" ".join(p for p in parts if p),
            email=customer.email,
            phone=customer.phone,
            status=customer.customer_status.lower(),
        )