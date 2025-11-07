"""Notifications API routes"""
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from backend.database.database import get_db_session
from backend.database.repository import NotificationRepository
from backend.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter()


@router.get("/")
async def get_notifications(
    unread_only: bool = False,
    limit: int = 50,
    db: Session = Depends(get_db_session)
):
    """Get notifications"""
    try:
        if unread_only:
            notifications = NotificationRepository.get_unread(db, limit=limit)
        else:
            notifications = NotificationRepository.get_recent(db, limit=limit)

        return {
            "notifications": [
                {
                    "id": n.id,
                    "event_type": n.event_type,
                    "title": n.title,
                    "message": n.message,
                    "severity": n.severity,
                    "ticker": n.ticker,
                    "read": n.read,
                    "created_at": n.created_at.isoformat()
                }
                for n in notifications
            ]
        }
    except Exception as e:
        logger.error(f"Error getting notifications: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{notification_id}/read")
async def mark_notification_read(
    notification_id: int,
    db: Session = Depends(get_db_session)
):
    """Mark notification as read"""
    try:
        notification = NotificationRepository.mark_as_read(db, notification_id)

        if notification is None:
            raise HTTPException(status_code=404, detail=f"Notification {notification_id} not found")

        return {"success": True, "message": "Notification marked as read"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error marking notification as read: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/read-all")
async def mark_all_notifications_read(db: Session = Depends(get_db_session)):
    """Mark all notifications as read"""
    try:
        count = NotificationRepository.mark_all_as_read(db)

        return {
            "success": True,
            "message": f"Marked {count} notifications as read"
        }
    except Exception as e:
        logger.error(f"Error marking all notifications as read: {e}")
        raise HTTPException(status_code=500, detail=str(e))
