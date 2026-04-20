# app/db_config.py - Complete MySQL Database Manager
import pymysql
import pandas as pd
from sqlalchemy import create_engine
import streamlit as st
from contextlib import contextmanager
import logging
from typing import Optional, Union, Tuple, List, Any
from datetime import datetime

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DatabaseManager:
    def __init__(self):
        """Initialize MySQL database connection parameters"""
        try:
            # Try to get from Streamlit secrets
            self.connection_params = {
                'host': st.secrets.get("DB_HOST", "localhost"),
                'port': int(st.secrets.get("DB_PORT", 3306)),
                'database': st.secrets.get("DB_NAME", "procurement_db"),
                'user': st.secrets.get("DB_USER", "root"),
                'password': st.secrets.get("DB_PASSWORD", ""),
                'charset': 'utf8mb4',
                'autocommit': False
            }
        except:
            # Fallback for testing
            self.connection_params = {
                'host': 'localhost',
                'port': 3306,
                'database': 'procurement_db',
                'user': 'root',
                'password': '',
                'charset': 'utf8mb4',
                'autocommit': False
            }
        self.engine = None
    
    @contextmanager
    def get_connection(self):
        """Get MySQL connection using context manager"""
        conn = None
        try:
            conn = pymysql.connect(**self.connection_params)
            yield conn
        except Exception as e:
            logger.error(f"Database connection error: {str(e)}")
            raise
        finally:
            if conn:
                conn.close()
    
    def get_engine(self):
        """Get SQLAlchemy engine for pandas operations"""
        if self.engine is None:
            conn_str = f"mysql+pymysql://{self.connection_params['user']}:{self.connection_params['password']}@{self.connection_params['host']}:{self.connection_params['port']}/{self.connection_params['database']}?charset=utf8mb4"
            self.engine = create_engine(conn_str, pool_pre_ping=True)
        return self.engine
    
    def save_dataframe(self, df: pd.DataFrame, table_name: str, if_exists: str = 'replace', index: bool = False) -> bool:
        """Save dataframe to MySQL table"""
        try:
            engine = self.get_engine()
            df.to_sql(table_name, engine, if_exists=if_exists, index=index, chunksize=1000, method='multi')
            logger.info(f"Saved {len(df)} rows to {table_name}")
            return True
        except Exception as e:
            logger.error(f"Error saving dataframe: {str(e)}")
            return False
    
    def load_dataframe(self, query: str, params: Optional[Union[Tuple, List, Any]] = None) -> pd.DataFrame:
        """Load data from MySQL into dataframe with parameters"""
        try:
            with self.get_connection() as conn:
                if params is not None:
                    if not isinstance(params, (tuple, list)):
                        params = (params,)
                    return pd.read_sql(query, conn, params=params)
                else:
                    return pd.read_sql(query, conn)
        except Exception as e:
            logger.error(f"Error loading dataframe: {str(e)}")
            return pd.DataFrame()
    
    def execute_query(self, query: str, params: Optional[Union[Tuple, List, Any]] = None) -> int:
        """Execute a query (INSERT, UPDATE, DELETE) with parameters"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    if params is not None:
                        if not isinstance(params, (tuple, list)):
                            params = (params,)
                        cursor.execute(query, params)
                    else:
                        cursor.execute(query)
                    conn.commit()
                    return cursor.rowcount
        except Exception as e:
            logger.error(f"Error executing query: {str(e)}")
            return -1
    
    def execute_many(self, query: str, params_list: List[Tuple]) -> int:
        """Execute batch insert/update"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.executemany(query, params_list)
                    conn.commit()
                    return cursor.rowcount
        except Exception as e:
            logger.error(f"Error in batch execution: {str(e)}")
            return -1
    
    def get_vendor_performance(self, vendor_code: Optional[str] = None) -> pd.DataFrame:
        """Get vendor performance metrics"""
        query = """
        SELECT 
            vendor_code,
            vendor_name,
            COUNT(pr_number) as total_orders,
            SUM(po_value) as total_value,
            AVG(po_value) as avg_order_value,
            AVG(processing_days) as avg_processing_days,
            SUM(savings) as total_savings
        FROM procurement_data
        WHERE po_value > 0
        """
        if vendor_code:
            query += f" AND vendor_code = '{vendor_code}'"
        query += " GROUP BY vendor_code, vendor_name ORDER BY total_value DESC LIMIT 100"
        return self.load_dataframe(query)
    
    def get_monthly_trends(self, year: Optional[int] = None) -> pd.DataFrame:
        """Get monthly procurement trends"""
        query = """
        SELECT 
            YEAR(po_release_date) as year,
            MONTH(po_release_date) as month,
            DATE_FORMAT(po_release_date, '%Y-%m') as period,
            COUNT(*) as order_count,
            SUM(po_value) as total_value,
            AVG(processing_days) as avg_processing_days
        FROM procurement_data
        WHERE po_release_date IS NOT NULL
        """
        if year:
            query += f" AND YEAR(po_release_date) = {year}"
        query += " GROUP BY YEAR(po_release_date), MONTH(po_release_date), DATE_FORMAT(po_release_date, '%Y-%m') ORDER BY period DESC"
        return self.load_dataframe(query)
    
    def get_category_summary(self) -> pd.DataFrame:
        """Get category-wise spending summary"""
        query = """
        SELECT 
            category,
            COUNT(*) as pr_count,
            SUM(po_value) as total_spent,
            AVG(po_value) as avg_value,
            SUM(savings) as total_savings
        FROM procurement_data
        WHERE po_value > 0 AND category IS NOT NULL
        GROUP BY category
        ORDER BY total_spent DESC
        """
        return self.load_dataframe(query)
    
    def search_procurement(self, search_term: str) -> pd.DataFrame:
        """Search procurement records"""
        query = """
        SELECT pr_number, po_number, pr_desc, vendor_name, po_value, pr_release_date, category
        FROM procurement_data
        WHERE pr_desc LIKE %s
        LIMIT 100
        """
        return self.load_dataframe(query, (f'%{search_term}%',))
    
    def check_table_exists(self, table_name: str) -> bool:
        """Check if a table exists in database"""
        query = f"""
        SELECT COUNT(*) as count 
        FROM information_schema.tables 
        WHERE table_schema = DATABASE()
        AND table_name = '{table_name}'
        """
        result = self.load_dataframe(query)
        return result.iloc[0]['count'] > 0 if len(result) > 0 else False
    
    def get_db_stats(self) -> pd.DataFrame:
        """Get database statistics"""
        query = """
        SELECT 
            (SELECT COUNT(*) FROM procurement_data) as total_prs,
            (SELECT COUNT(DISTINCT vendor_code) FROM procurement_data) as total_vendors,
            (SELECT COALESCE(SUM(po_value), 0) FROM procurement_data) as total_value,
            (SELECT COALESCE(SUM(savings), 0) FROM procurement_data) as total_savings
        """
        return self.load_dataframe(query)
    
    def test_connection(self) -> bool:
        """Test database connection"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("SELECT 1")
                    return True
        except Exception as e:
            logger.error(f"Connection test failed: {str(e)}")
            return False
    
    def create_tables_if_not_exist(self):
        """Create required tables if they don't exist"""
        queries = [
            """
            CREATE TABLE IF NOT EXISTS procurement_data (
                pr_number VARCHAR(50) PRIMARY KEY,
                po_number VARCHAR(50),
                pr_desc TEXT,
                pr_value DECIMAL(15,2),
                po_value DECIMAL(15,2),
                po_release_date DATE,
                pr_release_date DATE,
                vendor_code VARCHAR(50),
                vendor_name VARCHAR(200),
                category VARCHAR(50),
                tender_type VARCHAR(50),
                dealing_officer VARCHAR(100),
                savings DECIMAL(15,2),
                processing_days INT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id INT AUTO_INCREMENT PRIMARY KEY,
                username VARCHAR(50) UNIQUE NOT NULL,
                email VARCHAR(100) UNIQUE NOT NULL,
                password_hash VARCHAR(255) NOT NULL,
                role VARCHAR(20) DEFAULT 'viewer',
                department VARCHAR(100),
                last_login TIMESTAMP NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        ]
        for query in queries:
            self.execute_query(query)