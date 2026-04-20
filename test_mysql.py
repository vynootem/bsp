# test_setup.py - Test your setup
import pymysql
import streamlit as st
import pandas as pd

def test_mysql():
    print("\n" + "=" * 50)
    print("Testing MySQL Connection")
    print("=" * 50)
    
    try:
        # Try to connect
        conn = pymysql.connect(
            host='localhost',
            user='root',
            password='',  # Change to your password
            database='procurement_db',
            charset='utf8mb4'
        )
        print("✅ MySQL connection successful!")
        
        with conn.cursor() as cursor:
            cursor.execute("SELECT VERSION()")
            version = cursor.fetchone()
            print(f"   MySQL Version: {version[0]}")
            
            # Check tables
            cursor.execute("SHOW TABLES")
            tables = cursor.fetchall()
            print(f"   Tables found: {[t[0] for t in tables]}")
        
        conn.close()
        return True
        
    except pymysql.err.OperationalError as e:
        print(f"❌ Connection failed: {e}")
        print("\nPlease ensure:")
        print("1. MySQL is running")
        print("2. Database 'procurement_db' exists")
        print("3. Username/password is correct")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_imports():
    print("\n" + "=" * 50)
    print("Testing Python Imports")
    print("=" * 50)
    
    packages = ['streamlit', 'pandas', 'plotly', 'pymysql', 'sqlalchemy', 'bcrypt', 'jwt']
    all_ok = True
    
    for pkg in packages:
        try:
            __import__(pkg)
            print(f"✅ {pkg}")
        except ImportError:
            print(f"❌ {pkg} - NOT INSTALLED")
            all_ok = False
    
    return all_ok

if __name__ == "__main__":
    print("\n🏭 Testing Procurement Analytics Setup")
    
    test_imports()
    test_mysql()
    
    print("\n" + "=" * 50)
    print("To run the application:")
    print("python run.py")
    print("=" * 50)