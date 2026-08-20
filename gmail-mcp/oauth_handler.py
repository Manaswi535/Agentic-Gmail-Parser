import os
import json
import base64
from pathlib import Path
from cryptography.fernet import Fernet
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from typing import Optional

class OAuthHandler:
    """
    OAuth 2.0 handler for Gmail API access
    Implements FR-1: OAuth login with AES-256 token encryption
    """
    
    def __init__(self, credentials_file: str = "./gmail-mcp/client_secret.json", 
                 token_file: str = "./gmail-mcp/encrypted_token.json",
                 key_file: str = "./Secrets/aes.key"):
        self.credentials_file = credentials_file
        self.token_file = token_file
        self.key_file = key_file
        self.scopes = ['https://www.googleapis.com/auth/gmail.readonly']
        
        # Ensure directories exist
        Path(self.key_file).parent.mkdir(parents=True, exist_ok=True)
        
        # Load or generate encryption key
        self.cipher = self._load_or_create_cipher()
    
    def _load_or_create_cipher(self) -> Fernet:
        """Load existing AES key or create new one"""
        try:
            if Path(self.key_file).exists():
                with open(self.key_file, 'rb') as f:
                    key = f.read()
                print("🔐 Loaded existing AES key")
            else:
                key = Fernet.generate_key()
                with open(self.key_file, 'wb') as f:
                    f.write(key)
                print("🔐 Generated new AES key")
                
            return Fernet(key)
        except Exception as e:
            print(f"❌ AES key error: {e}")
            raise
    
    def _encrypt_token(self, token_data: dict) -> str:
        """Encrypt token data with AES-256"""
        try:
            json_data = json.dumps(token_data)
            encrypted = self.cipher.encrypt(json_data.encode())
            return base64.b64encode(encrypted).decode()
        except Exception as e:
            print(f"❌ Token encryption error: {e}")
            raise
    
    def _decrypt_token(self, encrypted_data: str) -> dict:
        """Decrypt token data"""
        try:
            encrypted_bytes = base64.b64decode(encrypted_data.encode())
            decrypted = self.cipher.decrypt(encrypted_bytes)
            return json.loads(decrypted.decode())
        except Exception as e:
            print(f"❌ Token decryption error: {e}")
            return {}
    
    def get_credentials(self) -> Optional[Credentials]:
        """
        Get valid OAuth credentials, handling refresh automatically
        """
        creds = None
        
        # Load existing encrypted token
        if Path(self.token_file).exists():
            try:
                with open(self.token_file, 'r') as f:
                    encrypted_data = f.read().strip()
                
                token_data = self._decrypt_token(encrypted_data)
                
                if token_data:
                    creds = Credentials.from_authorized_user_info(token_data, self.scopes)
                    print("🔑 Loaded existing credentials")
            except Exception as e:
                print(f"⚠️ Failed to load existing token: {e}")
        
        # Refresh if expired
        if creds and creds.expired and creds.refresh_token:
            try:
                print("🔄 Refreshing expired token...")
                creds.refresh(Request())
                self._save_credentials(creds)
                print("✅ Token refreshed successfully")
            except Exception as e:
                print(f"❌ Token refresh failed: {e}")
                creds = None
        
        # Start new OAuth flow if no valid credentials
        if not creds or not creds.valid:
            creds = self._start_oauth_flow()
        
        return creds
    
    def _start_oauth_flow(self) -> Optional[Credentials]:
        """
        Start OAuth 2.0 flow for new credentials
        """
        try:
            if not Path(self.credentials_file).exists():
                print(f"❌ Credentials file not found: {self.credentials_file}")
                print("Please download client_secret.json from Google Cloud Console")
                return None
            
            print("🚀 Starting OAuth 2.0 flow...")
            
            flow = InstalledAppFlow.from_client_secrets_file(
                self.credentials_file, self.scopes)
            
            # Use local server flow (desktop application)
            creds = flow.run_local_server(port=0)
            
            # Save encrypted credentials
            self._save_credentials(creds)
            
            print("✅ OAuth flow completed successfully")
            return creds
            
        except Exception as e:
            print(f"❌ OAuth flow failed: {e}")
            return None
    
    def _save_credentials(self, creds: Credentials):
        """Save credentials with AES-256 encryption"""
        try:
            # Convert credentials to dict
            token_data = {
                'token': creds.token,
                'refresh_token': creds.refresh_token,
                'token_uri': creds.token_uri,
                'client_id': creds.client_id,
                'client_secret': creds.client_secret,
                'scopes': creds.scopes
            }
            
            # Encrypt and save
            encrypted_data = self._encrypt_token(token_data)
            
            with open(self.token_file, 'w') as f:
                f.write(encrypted_data)
            
            print(f"🔐 Credentials saved (encrypted) to {self.token_file}")
            
        except Exception as e:
            print(f"❌ Failed to save credentials: {e}")
    
    def revoke_credentials(self) -> bool:
        """
        Revoke current credentials and remove token file
        """
        try:
            creds = self.get_credentials()
            if creds and creds.valid:
                # Revoke the token
                import requests
                revoke_url = 'https://oauth2.googleapis.com/revoke'
                requests.post(revoke_url, params={'token': creds.token})
                print("🗑️ Credentials revoked")
            
            # Remove token file
            if Path(self.token_file).exists():
                Path(self.token_file).unlink()
                print("🗑️ Token file removed")
            
            return True
            
        except Exception as e:
            print(f"❌ Revocation failed: {e}")
            return False
    
    def test_credentials(self) -> bool:
        """
        Test if current credentials work
        """
        try:
            creds = self.get_credentials()
            if not creds or not creds.valid:
                return False
            
            # Test with a simple Gmail API call
            from googleapiclient.discovery import build
            
            service = build('gmail', 'v1', credentials=creds)
            profile = service.users().getProfile(userId='me').execute()
            
            print(f"✅ Credentials valid for: {profile.get('emailAddress')}")
            return True
            
        except Exception as e:
            print(f"❌ Credential test failed: {e}")
            return False
    
    def get_token_info(self) -> dict:
        """
        Get information about current token
        """
        try:
            creds = self.get_credentials()
            if not creds:
                return {"status": "no_credentials"}
            
            return {
                "status": "valid" if creds.valid else "invalid",
                "expired": creds.expired if hasattr(creds, 'expired') else False,
                "has_refresh_token": bool(creds.refresh_token) if hasattr(creds, 'refresh_token') else False,
                "scopes": list(creds.scopes) if hasattr(creds, 'scopes') else []
            }
            
        except Exception as e:
            return {"status": "error", "error": str(e)}

# Utility function for easy integration
def get_gmail_credentials() -> Optional[Credentials]:
    """
    Convenience function to get Gmail credentials
    """
    handler = OAuthHandler()
    return handler.get_credentials()

if __name__ == "__main__":
    # Test the OAuth handler
    print("🧪 Testing OAuth Handler")
    print("=" * 30)
    
    handler = OAuthHandler()
    
    # Show token info
    info = handler.get_token_info()
    print(f"Token Status: {info}")
    
    # Test credentials
    if handler.test_credentials():
        print("✅ OAuth setup is working correctly")
    else:
        print("❌ OAuth setup needs attention")
        print("\nTo fix:")
        print("1. Ensure client_secret.json is in gmail-mcp folder")
        print("2. Run this script to complete OAuth flow")
        print("3. Follow browser prompts to authorize application")