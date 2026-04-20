# app/auth.py - Debug version with hardcoded test
import streamlit as st
import hashlib
import jwt
import datetime
import pandas as pd
from db_config import DatabaseManager

class AuthManager:
    def __init__(self):
        self.db = DatabaseManager()
        self.secret_key = "test-secret-key"
    
    def hash_password(self, password: str) -> str:
        """Simple hash for testing"""
        import hashlib
        return hashlib.sha256(password.encode()).hexdigest()
    
    def verify_password(self, password: str, hashed: str) -> bool:
        """Simple verification for testing"""
        computed = hashlib.sha256(password.encode()).hexdigest()
        return computed == hashed
    
    def create_default_admin(self):
        """Create default admin directly using SQL"""
        try:
            # First check if admin exists
            check_query = "SELECT COUNT(*) as count FROM users WHERE username = 'admin'"
            result = self.db.load_dataframe(check_query)
            
            if result is not None and len(result) > 0 and result.iloc[0]['count'] > 0:
                print("Admin user already exists")
                return True
            
            # Direct SQL insert
            insert_query = """
            INSERT INTO users (username, email, password_hash, role, department) 
            VALUES ('admin', 'admin@bhilaisteel.com', '8c6976e5b5410415bde908bd4dee15dfb167a9c873fc4bb8a81f6f2ab448a918', 'admin', 'Procurement')
            """
            # This hash is for "admin123"
            
            self.db.execute_query(insert_query)
            print("✅ Admin user created successfully!")
            print("   Username: admin")
            print("   Password: admin123")
            return True
            
        except Exception as e:
            print(f"Error creating admin: {str(e)}")
            return False
    
    def authenticate_user(self, username: str, password: str) -> tuple:
        """Authenticate a user"""
        try:
            query = "SELECT * FROM users WHERE username = %s"
            user = self.db.load_dataframe(query, (username,))
            
            if user is None or len(user) == 0:
                return None, "User not found"
            
            user = user.iloc[0]
            
            # Debug prints
            print(f"Username entered: {username}")
            print(f"Password entered: {password}")
            print(f"Stored hash: {user['password_hash']}")
            print(f"Computed hash: {hashlib.sha256(password.encode()).hexdigest()}")
            
            if self.verify_password(password, user['password_hash']):
                # Update last login
                update_query = "UPDATE users SET last_login = NOW() WHERE user_id = %s"
                self.db.execute_query(update_query, (user['user_id'],))
                
                # Generate token
                token = self.generate_token(user['user_id'], user['username'], user['role'])
                return token, "Authentication successful"
            else:
                return None, "Invalid password"
                
        except Exception as e:
            return None, f"Authentication error: {str(e)}"
    
    def generate_token(self, user_id: int, username: str, role: str) -> str:
        """Generate JWT token"""
        payload = {
            'user_id': int(user_id),
            'username': username,
            'role': role,
            'exp': datetime.datetime.utcnow() + datetime.timedelta(days=7)
        }
        return jwt.encode(payload, self.secret_key, algorithm='HS256')
    
    def verify_token(self, token: str) -> tuple:
        """Verify JWT token"""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=['HS256'])
            return True, payload
        except:
            return False, "Invalid token"
    
    def login_ui(self):
        """Display login UI"""
        st.sidebar.markdown("## 🔐 Login")
        
        with st.sidebar.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submit = st.form_submit_button("Login")
            
            if submit:
                if not username or not password:
                    st.error("Please enter both username and password")
                else:
                    with st.spinner("Checking credentials..."):
                        token, message = self.authenticate_user(username, password)
                        if token:
                            st.session_state['authenticated'] = True
                            st.session_state['token'] = token
                            st.session_state['username'] = username
                            st.success(message)
                            st.rerun()
                        else:
                            st.error(message)
    
    def logout(self):
        """Logout user"""
        st.session_state['authenticated'] = False
        st.session_state.pop('token', None)
        st.session_state.pop('username', None)
        st.success("Logged out successfully")
        st.rerun()
    
    def require_auth(self) -> bool:
        """Check if user is authenticated"""
        if 'authenticated' not in st.session_state or not st.session_state['authenticated']:
            self.login_ui()
            return False
        return True