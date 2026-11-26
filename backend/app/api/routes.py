from fastapi import APIRouter, HTTPException, Request

from app.models.meeting import ReconciledMeeting


router = APIRouter(prefix="/api")


@router.get("/health", tags=["Health"])
def health_check() -> dict[str, str]:
    """Check whether the backend service is running."""

    return {"status": "healthy"}


@router.get(
    "/meetings",
    response_model=list[ReconciledMeeting],
    tags=["Meetings"],
)
def list_meetings(
    request: Request,
) -> list[ReconciledMeeting]:
    """Return all reconciled meetings."""

    return request.app.state.meetings


@router.get(
    "/meetings/{meeting_id}",
    response_model=ReconciledMeeting,
    tags=["Meetings"],
)
def get_meeting(
    meeting_id: str,
    request: Request,
) -> ReconciledMeeting:
    """Return a meeting with its provenance and conflicts."""

    for meeting in request.app.state.meetings:

        if meeting.meeting_id == meeting_id:
            return meeting

    raise HTTPException(
        status_code=404,
        detail=f"Meeting not found: {meeting_id}",
    )


@router.get("/summary", tags=["Summary"])
def get_summary(
    request: Request,
) -> dict[str, int]:
    """Return reconciliation statistics."""

    meetings = request.app.state.meetings

    return {
        "total_source_records": sum(
            len(m.source_records) for m in meetings
        ),
        "total_meetings": len(meetings),
        "merged_meetings": sum(
            len(m.sources) == 2 for m in meetings
        ),
        "crm_only": sum(
            m.sources == ["crm"] for m in meetings
        ),
        "calendar_only": sum(
            m.sources == ["calendar"] for m in meetings
        ),
        "meetings_with_conflicts": sum(
            bool(m.conflict_fields) for m in meetings
        ),
        "likely_duplicates": sum(
            len(m.duplicate_candidates) for m in meetings
        ),
        "meetings_with_warnings": sum(
            bool(m.validation_warnings) for m in meetings
        ),
    }