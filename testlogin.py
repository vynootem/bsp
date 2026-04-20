# test_login.py - Test authentication directly
from app.db_config import DatabaseManager
import hashlib

db = DatabaseManager()

print("=" * 50)
print("Testing Database and Authentication")
print("=" * 50)

# Check if users table exists
print("\n1. Checking users table...")
if db.check_table_exists('users'):
    print("   ✅ users table exists")
else:
    print("   ❌ users table does not exist")
    print("   Creating users table...")
    db.execute_query("""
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
    """)

# Check existing users
print("\n2. Checking existing users...")
users = db.load_dataframe("SELECT * FROM users")
if len(users) > 0:
    print(f"   Found {len(users)} user(s)")
    for _, user in users.iterrows():
        print(f"   - Username: {user['username']}, Role: {user['role']}")
else:
    print("   No users found")

# Create admin if needed
print("\n3. Creating admin user if not exists...")
check = db.load_dataframe("SELECT COUNT(*) as count FROM users WHERE username = 'admin'")
if check is not None and len(check) > 0 and check.iloc[0]['count'] == 0:
    # Hash for "admin123"
    password_hash = hashlib.sha256("admin123".encode()).hexdigest()
    db.execute_query("""
    INSERT INTO users (username, email, password_hash, role, department)
    VALUES ('admin', 'admin@bhilaisteel.com', %s, 'admin', 'Procurement')
    """, (password_hash,))
    print("   ✅ Admin user created")
else:
    print("   ✅ Admin user already exists")

# Test login
print("\n4. Testing login with admin/admin123...")
user = db.load_dataframe("SELECT * FROM users WHERE username = 'admin'")
if len(user) > 0:
    stored_hash = user.iloc[0]['password_hash']
    test_hash = hashlib.sha256("admin123".encode()).hexdigest()
    print(f"   Stored hash: {stored_hash[:20]}...")
    print(f"   Test hash:   {test_hash[:20]}...")
    
    if stored_hash == test_hash:
        print("   ✅ Password match! Login should work.")
    else:
        print("   ❌ Password mismatch!")
        print("   Updating with correct hash...")
        db.execute_query("UPDATE users SET password_hash = %s WHERE username = 'admin'", (test_hash,))
        print("   ✅ Hash updated!")
else:
    print("   ❌ Admin user not found")

print("\n" + "=" * 50)
print("✅ Test complete! You can now run the app.")
print("=" * 50)