# app/tasks.py - Background tasks (simplified, no Celery)
import threading
from datetime import datetime, timedelta
import pandas as pd
from db_config import DatabaseManager
import logging

logger = logging.getLogger(__name__)
db = DatabaseManager()

def run_in_background(func):
    """Run a function in background thread"""
    thread = threading.Thread(target=func)
    thread.daemon = True
    thread.start()
    return thread

def generate_monthly_report(year: int, month: int):
    """Generate monthly report"""
    try:
        query = f"""
        SELECT * FROM procurement_data
        WHERE YEAR(po_release_date) = {year}
        AND MONTH(po_release_date) = {month}
        """
        df = db.load_dataframe(query)
        
        if len(df) > 0:
            filename = f"reports/monthly_report_{year}_{month}.csv"
            df.to_csv(filename, index=False)
            logger.info(f"Report saved to {filename}")
            return filename
    except Exception as e:
        logger.error(f"Error: {str(e)}")
        return None

def cleanup_old_data(days: int = 365):
    """Clean up old data"""
    try:
        cutoff_date = datetime.now() - timedelta(days=days)
        
        # Export old data to backup
        query = f"""
        SELECT * FROM procurement_data
        WHERE pr_release_date < '{cutoff_date.strftime('%Y-%m-%d')}'
        """
        old_data = db.load_dataframe(query)
        
        if len(old_data) > 0:
            import os
            os.makedirs("data/archive", exist_ok=True)
            backup_file = f"data/archive/backup_{cutoff_date.strftime('%Y%m%d')}.csv"
            old_data.to_csv(backup_file, index=False)
            logger.info(f"Archived {len(old_data)} records")
        
        # Delete old data
        delete_query = f"""
        DELETE FROM procurement_data 
        WHERE pr_release_date < '{cutoff_date.strftime('%Y-%m-%d')}'
        """
        deleted = db.execute_query(delete_query)
        logger.info(f"Deleted {deleted} old records")
        
    except Exception as e:
        logger.error(f"Cleanup error: {str(e)}")