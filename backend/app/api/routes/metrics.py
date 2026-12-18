"""
Metrics endpoint — tenant-scoped aggregates for the Metrics dashboard.

The frontend previously derived counts from a single page of the documents
list, which produced inconsistent totals whenever the tenant had more
documents than one page. These queries aggregate over the whole tenant.
"""
from datetime import datetime, timezone

from fastapi import APIRouter
from sqlalchemy import func, select

from app.api.deps import CurrentUser, DB
from app.models.document import Document, DocumentStatus
from app.models.validation import ValidationResult

router = APIRouter()


@router.get("")
async def tenant_metrics(
    current_user: CurrentUser,
    db: DB,
) -> dict:
    tenant_id = current_user.tenant_id
    now = datetime.now(timezone.utc)

    # Total documents for this tenant
    total = (await db.execute(
        select(func.count(Document.id)).where(Document.tenant_id == tenant_id)
    )).scalar_one()

    def _val(x: object) -> str:
        v = getattr(x, "value", x)
        return str(v).replace("DocumentType.", "")

    # Count by status
    status_rows = (await db.execute(
        select(Document.status, func.count(Document.id))
        .where(Document.tenant_id == tenant_id)
        .group_by(Document.status)
    )).all()
    by_status = {_val(s): int(c) for s, c in status_rows}

    # Count by doc type (processed = classified, doc_type != unknown)
    type_rows = (await db.execute(
        select(Document.doc_type, func.count(Document.id))
        .where(Document.tenant_id == tenant_id, Document.doc_type != "unknown")
        .group_by(Document.doc_type)
    )).all()
    by_type = {_val(t): int(c) for t, c in type_rows}

    # Validation summary across all tenant documents
    check_rows = (await db.execute(
        select(ValidationResult.status, func.count(ValidationResult.id))
        .where(ValidationResult.tenant_id == tenant_id)
        .group_by(ValidationResult.status)
    )).all()
    checks = {_val(s): int(c) for s, c in check_rows}

    # Documents carrying at least one failed check
    docs_with_errors = (await db.execute(
        select(func.count(func.distinct(ValidationResult.document_id)))
        .where(
            ValidationResult.tenant_id == tenant_id,
            ValidationResult.status == "fail",
            ValidationResult.severity == "error",
        )
    )).scalar_one()

    return {
        "generated_at": now.isoformat(),
        "total_documents": int(total),
        "by_status": by_status,
        "by_doc_type": by_type,
        "processed_documents": int(sum(by_type.values())),
        "validation": {
            "failed_checks": checks.get("fail", 0),
            "passed_checks": checks.get("pass", 0),
            "documents_with_errors": int(docs_with_errors),
        },
    }
