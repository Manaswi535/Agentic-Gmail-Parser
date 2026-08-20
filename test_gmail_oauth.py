import os
import pickle
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow

# Define the scope for Gmail API
SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']

TOKEN_PATH = os.path.join('Secrets', 'token.pickle')
CREDENTIALS_PATH = os.path.join('Secrets', 'client_secret.json')

def main():
    creds = None

    # Load existing token if available
    if os.path.exists(TOKEN_PATH):
        with open(TOKEN_PATH, 'rb') as token_file:
            creds = pickle.load(token_file)

    # If no valid creds, do OAuth flow
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())  # Refresh the token
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                CREDENTIALS_PATH, SCOPES
            )
            creds = flow.run_local_server(port=0)

        # Save the credentials for future use
        with open(TOKEN_PATH, 'wb') as token_file:
            pickle.dump(creds, token_file)

    # Print credentials info
    print("Access Token:", creds.token)
    print("Refresh Token:", creds.refresh_token)
    print("Token Expiry:", creds.expiry)

if __name__ == "__main__":
    main()
