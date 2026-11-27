
import json
from datetime import datetime, timezone
from uuid import uuid4
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from models import PurchaseRequest
from services.procurement_service import process_request
from database.database import initialize_database, get_db_connection


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_database()
    yield


app = FastAPI(
    title="ProcureFlow AI",
    description="Intelligent Procurement Operations System",
    version="1.0.0",
    lifespan=lifespan
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5500",
        "http://127.0.0.1:5500"
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"]
)


@app.get("/")
def home():
    return {
        "message": "Welcome to ProcureFlow AI!",
        "status": "Backend is running"
    }


@app.get("/api/health")
def health_check():
    return {
        "success": True,
        "message": "ProcureFlow API is healthy"
    }


@app.post("/api/requests")
def submit_request(request: PurchaseRequest):
    result = process_request(request)

    return {
        "success": True,
        **result
    }


def decide_request(request_id: str, decision: str):
    connection = get_db_connection()

    try:
        connection.execute("BEGIN")

        decided_at = datetime.now(timezone.utc).isoformat()

        cursor = connection.execute(
            """
            UPDATE requests
            SET status = ?,
                decided_by = ?,
                decided_at = ?
            WHERE request_id = ?
              AND status = 'PENDING_APPROVAL'
            """,
            (
                decision,
                "Not recorded",
                decided_at,
                request_id
            )
        )

        if cursor.rowcount == 0:
            exists = connection.execute(
                """
                SELECT status
                FROM requests
                WHERE request_id = ?
                """,
                (request_id,)
            ).fetchone()

            connection.rollback()

            if exists is None:
                raise HTTPException(
                    status_code=404,
                    detail="Request not found"
                )

            raise HTTPException(
                status_code=409,
                detail=(
                    f"Request is already {exists['status']} "
                    "and cannot be decided again"
                )
            )

        # Save the corresponding audit event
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
                request_id,
                decision,
                f"Request {decision.lower()}",
                decided_at
            )
        )

        # Save both operations together
        connection.commit()

        return {
            "success": True,
            "requestId": request_id,
            "status": decision,
            "decidedBy": "Not recorded",
            "decidedAt": decided_at
        }

    except HTTPException:
        raise

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


@app.post("/api/requests/{request_id}/approve")
def approve_request(request_id: str):
    return decide_request(request_id, "APPROVED")


@app.post("/api/requests/{request_id}/reject")
def reject_request(request_id: str):
    return decide_request(request_id, "REJECTED")


@app.get("/api/requests/{request_id}/history")
def get_request_history(request_id: str):
    connection = get_db_connection()

    try:
        # Check whether the request exists
        request = connection.execute(
            """
            SELECT request_id, status, decided_by, decided_at
            FROM requests
            WHERE request_id = ?
            """,
            (request_id,)
        ).fetchone()

        if request is None:
            raise HTTPException(
                status_code=404,
                detail="Request not found"
            )

        rows = connection.execute(
            """
            SELECT *
            FROM audit_logs
            WHERE request_id = ?
            ORDER BY created_at ASC, event_id ASC
            """,
            (request_id,)
        ).fetchall()

        events = [
            {
                "eventId": row["event_id"],
                "requestId": row["request_id"],
                "eventType": row["event_type"],
                "description": row["description"],
                "createdAt": row["created_at"]
            }
            for row in rows
        ]

        return {
            "success": True,
            "requestId": request_id,
            "currentStatus": request["status"],
            "decidedBy": request["decided_by"],
            "decidedAt": request["decided_at"],
            "events": events
        }

    finally:
        connection.close()


@app.get("/api/requests")
def get_requests():
    connection = get_db_connection()

    try:
        rows = connection.execute(
            """
            SELECT *
            FROM requests
            ORDER BY submitted_at DESC
            """
        ).fetchall()

        requests = []

        for row in rows:
            requests.append({
                "requestId": row["request_id"],
                "requester": row["requester"],
                "department": row["department"],
                "vendorName": row["vendor_name"],
                "amount": row["amount"],
                "currency": row["currency"],
                "category": row["category"],
                "description": row["description"],
                "submittedAt": row["submitted_at"],
                "status": row["status"],
                "missingFields": json.loads(row["missing_fields"]),
                "summary": row["summary"],
                "decidedBy": row["decided_by"],
                "decidedAt": row["decided_at"]
            })

        return {
            "success": True,
            "requests": requests
        }

    finally:
        connection.close()

@app.get("/api/requests/search")
def search_requests(q: str = Query(..., min_length=1, max_length=100)):
    search_term = q.strip().lower()

    if not search_term:
        raise HTTPException(
            status_code=400,
            detail="Search term cannot be empty"
        )

    connection = get_db_connection()

    try:
        pattern = f"%{search_term}%"

        rows = connection.execute(
            """
            SELECT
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
            FROM requests
            WHERE
                LOWER(request_id) LIKE ?
                OR LOWER(requester) LIKE ?
                OR LOWER(department) LIKE ?
                OR LOWER(COALESCE(vendor_name, '')) LIKE ?
                OR LOWER(COALESCE(category, '')) LIKE ?
                OR LOWER(COALESCE(description, '')) LIKE ?
                OR LOWER(status) LIKE ?
                OR CAST(amount AS TEXT) LIKE ?
            ORDER BY submitted_at DESC
            """,
            (pattern,) * 8
        ).fetchall()

        results = []

        for row in rows:
            results.append({
                "requestId": row["request_id"],
                "requester": row["requester"],
                "department": row["department"],
                "vendorName": row["vendor_name"],
                "amount": row["amount"],
                "currency": row["currency"],
                "category": row["category"],
                "description": row["description"],
                "submittedAt": row["submitted_at"],
                "status": row["status"],
                "missingFields": json.loads(row["missing_fields"]),
                "summary": row["summary"]
            })

        return {
            "success": True,
            "count": len(results),
            "requests": results
        }

    finally:
        connection.close()
