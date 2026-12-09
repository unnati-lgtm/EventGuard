
import hashlib
import re
import math
from datetime import datetime

import pandas as pd

from db import fetch_existing_reg_ids, save_batch_results


class SimpleBloomFilter:
    """Lightweight Bloom Filter using SHA-256 and MD5."""

    def __init__(self, size: int = 10000):
        if size <= 0:
            raise ValueError("Bloom filter size must be positive")

        self.size = size
        self.bit_array = [0] * size

    def _hashes(self, key: str) -> tuple[int, int]:
        h1 = int(
            hashlib.sha256(key.encode("utf-8")).hexdigest(), 16
        ) % self.size

        h2 = int(
            hashlib.md5(key.encode("utf-8")).hexdigest(), 16
        ) % self.size

        return h1, h2

    def might_contain(self, key: str) -> bool:
        h1, h2 = self._hashes(key)

        return (
            self.bit_array[h1] == 1
            and self.bit_array[h2] == 1
        )

    def add(self, key: str) -> None:
        h1, h2 = self._hashes(key)

        self.bit_array[h1] = 1
        self.bit_array[h2] = 1


def validate_and_clean(row: dict) -> tuple[bool, dict | str]:

    reg_id = str(
        row.get("reg_id")
        if pd.notna(row.get("reg_id"))
        else ""
    ).strip()

    name = str(
        row.get("attendee_name")
        if pd.notna(row.get("attendee_name"))
        else ""
    ).strip()

    email = str(
        row.get("email")
        if pd.notna(row.get("email"))
        else ""
    ).strip().lower()

    ticket_type = str(
        row.get("ticket_type")
        if pd.notna(row.get("ticket_type"))
        else ""
    ).strip() or "General"

    raw_amount = str(
        row.get("amount")
        if pd.notna(row.get("amount"))
        else ""
    ).strip()

    submitted_at = str(
        row.get("submitted_at")
        if pd.notna(row.get("submitted_at"))
        else ""
    ).strip()

    # Registration ID validation
    if not reg_id:
        return False, "MISSING_REG_ID"

    # Name validation
    if not name:
        return False, "MISSING_NAME"

    # Email validation
    if not re.match(
        r"^[^@\s]+@[^@\s]+\.[^@\s]+$",
        email
    ):
        return False, "INVALID_EMAIL"

    # Amount validation
    try:
        amount = float(raw_amount)

    except (ValueError, TypeError):
        return False, "NON_NUMERIC_AMOUNT"

    if not math.isfinite(amount):
        return False, "INVALID_AMOUNT_NON_FINITE"

    if amount <= 0:
        return False, "INVALID_AMOUNT_ZERO_OR_NEGATIVE"

    cleaned = {
        "reg_id": reg_id,
        "attendee_name": name,
        "email": email,
        "ticket_type": ticket_type,
        "amount": amount,
        "submitted_at": submitted_at,
    }

    return True, cleaned


def run_filter(
    df: pd.DataFrame,
    bloom_size: int = 10000,
    persist_to_db: bool = True
) -> dict:

    bloom = SimpleBloomFilter(size=bloom_size)

    seen_ids = set()

    # Load IDs from database
    if persist_to_db:

        existing_ids = fetch_existing_reg_ids()

        for existing_id in existing_ids:

            if existing_id:
                existing_id = str(existing_id).strip()

                bloom.add(existing_id)
                seen_ids.add(existing_id)

    clean_records = []
    quarantine_records = []

    bloom_maybe_hits = 0

    # Process each row
    for _, r in df.iterrows():

        row = r.to_dict()

        reg_id = str(
            row.get("reg_id")
            if pd.notna(row.get("reg_id"))
            else ""
        ).strip()

        # Duplicate detection
        if reg_id and bloom.might_contain(reg_id):

            bloom_maybe_hits += 1

            if reg_id in seen_ids:

                quarantine_records.append({
                    "reg_id": reg_id,
                    "attendee_name": row.get("attendee_name"),
                    "email": row.get("email"),
                    "ticket_type": row.get("ticket_type"),
                    "raw_amount": row.get("amount"),
                    "submitted_at": row.get("submitted_at"),
                    "reject_reason": "DUPLICATE_REGISTRATION_ID",
                    "detected_at": datetime.now().strftime(
                        "%Y-%m-%d %H:%M:%S"
                    ),
                })

                continue

        # Validation and cleaning
        is_valid, outcome = validate_and_clean(row)

        if not is_valid:

            quarantine_records.append({
                "reg_id": reg_id,
                "attendee_name": row.get("attendee_name"),
                "email": row.get("email"),
                "ticket_type": row.get("ticket_type"),
                "raw_amount": row.get("amount"),
                "submitted_at": row.get("submitted_at"),
                "reject_reason": outcome,
                "detected_at": datetime.now().strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),
            })

            continue

        # Add valid registration
        cleaned_id = outcome["reg_id"]

        bloom.add(cleaned_id)
        seen_ids.add(cleaned_id)

        clean_records.append(outcome)

    # Create DataFrames
    df_clean = pd.DataFrame(
        clean_records,
        columns=[
            "reg_id",
            "attendee_name",
            "email",
            "ticket_type",
            "amount",
            "submitted_at",
        ]
    )

    df_quarantine = pd.DataFrame(
        quarantine_records,
        columns=[
            "reg_id",
            "attendee_name",
            "email",
            "ticket_type",
            "raw_amount",
            "submitted_at",
            "reject_reason",
            "detected_at",
        ]
    )

    # Save to SQLite
    if persist_to_db:

        save_batch_results(
            df_clean,
            df_quarantine
        )

    # Summary metrics
    duplicates_count = int(
        (
            df_quarantine["reject_reason"]
            == "DUPLICATE_REGISTRATION_ID"
        ).sum()
    )

    bad_data_count = (
        len(df_quarantine) - duplicates_count
    )

    summary = {
        "total_input": len(df),
        "clean_count": len(df_clean),
        "quarantine_total": len(df_quarantine),
        "duplicates_blocked": duplicates_count,
        "bad_data_quarantined": bad_data_count,
        "bloom_maybe_hits": bloom_maybe_hits,
    }

    return {
        "summary": summary,
        "clean_df": df_clean,
        "quarantine_df": df_quarantine,
    }
