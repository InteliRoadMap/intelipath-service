from database import SessionLocal
from models import RecruitmentPost, Recruitment
from datetime import date
import logging

logger = logging.getLogger(__name__)

def cleanup_expired_posts():
    """Remove overdue recruitment posts and orphaned recruitments daily."""
    logger.info("Running daily cleanup: removing expired recruitment posts...")

    with SessionLocal() as db:
        try:
            today = date.today()

            # Find and delete expired recruitment posts
            expired_posts = db.query(RecruitmentPost).filter(
                RecruitmentPost.expire_at < today
            ).all()

            if not expired_posts:
                logger.info("No expired recruitment posts found.")
                return

            # Collect recruitment IDs before deleting posts
            affected_recruitment_ids = {post.recruitment_id for post in expired_posts}

            deleted_count = db.query(RecruitmentPost).filter(
                RecruitmentPost.expire_at < today
            ).delete(synchronize_session="fetch")
            logger.info(f"Deleted {deleted_count} expired recruitment post(s).")

            # Remove orphaned recruitments (no remaining posts linked)
            orphan_count = 0
            for rec_id in affected_recruitment_ids:
                remaining = db.query(RecruitmentPost).filter(
                    RecruitmentPost.recruitment_id == rec_id
                ).count()
                if remaining == 0:
                    db.query(Recruitment).filter(
                        Recruitment.recruitment_id == rec_id
                    ).delete()
                    orphan_count += 1

            db.commit()
            logger.info(f"Deleted {orphan_count} orphaned recruitment(s). Cleanup complete.")

        except Exception as e:
            logger.error(f"Error during cleanup: {e}")
            db.rollback()
