
import json
from datetime import datetime, timezone
from uuid import uuid4

from config import AUTO_APPROVAL_LIMIT
from database.database import get_db_connection


def process_request(request):
    missing_fields = []

    if not request.vendorName:
        missing_fields.append("vendorName")

    if not request.category:
        missing_fields.append("category")

    if not request.description:
        missing_fields.append("description")

    if missing_fields:
        status = "NEEDS_CORRECTION"

    elif request.amount > AUTO_APPROVAL_LIMIT:
        status = "PENDING_APPROVAL"

    else:
        status = "AUTO_PROCESSED"

    summary = (
        f"Purchase request from {request.requester} "
        f"for {request.vendorName or 'an unspecified vendor'}"
    )

    connection = get_db_connection()

    try:
        # Start one atomic database transaction
        connection.execute("BEGIN")

        connection.execute(
            """
            INSERT INTO requests (
                request_id,
                requester,
                department,
                vendor_name,
                amount,
                currency,
                category,
                description,
                submitted_at,
                status,
                missing_fields,
                summary
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                str(request.requestId),
                request.requester,
                request.department,
                request.vendorName,
                request.amount,
                request.currency,
                request.category,
                request.description,
                request.submittedAt.isoformat(),
                status,
                json.dumps(missing_fields),
                summary
            )
        )

        # Record the initial request event
        connection.execute(
            """
            INSERT INTO audit_logs (
                event_id,
                request_id,
                event_type,
                description,
                created_at
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                str(uuid4()),
                str(request.requestId),
                "CREATED",
                f"Request submitted with initial status: {status}",
                datetime.now(timezone.utc).isoformat()
            )
        )

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()

    return {
        "requestId": str(request.requestId),
        "status": status,
        "missingFields": missing_fields,
        "summary": summary
    }
