# authenticate.py
import os
from google_auth_oauthlib.flow import InstalledAppFlow
from oauth_handler import get_gmail_credentials
# Set the required Gmail API scope
SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']

# File paths
CREDENTIALS_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "../Secrets/client_secret.json"))
TOKEN_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "../Secrets/token.json"))

def main():
    flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_PATH, SCOPES)
    creds = flow.run_local_server(port=0)

    # Save the token as a JSON file
    with open(TOKEN_PATH, 'w') as token_file:
        token_file.write(creds.to_json())

    print(f"✅ token.json saved to: {TOKEN_PATH}")

if __name__ == '__main__':
    main()

