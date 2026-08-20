import os
import json
from MailFetcher import MailFetcher  # Import MailFetcher from same folder
from oauth_handler import get_gmail_credentials
def save_threads_to_file(threads, filename="../Persistence/threads.json"):
    """
    Save fetched Gmail threads to a JSON file.
    :param threads: List of Gmail threads to save.
    :param filename: Path to save the JSON file.
    """
    # Ensure the directory exists
    os.makedirs(os.path.dirname(filename), exist_ok=True)
    
    with open(filename, "w", encoding="utf-8") as file:
        json.dump(threads, file, indent=4)
    print(f" Saved {len(threads)} threads to {filename}")

def main():
    """
    Main function to fetch Gmail threads and save them.
    """
    print(" Initializing MailFetcher...")
    fetcher = MailFetcher()

    print(" Fetching Gmail threads...")
    threads = fetcher.fetch_threads(max_results=10)  # Fetch up to 10 threads
    print(f"Fetched {len(threads)} threads.")

    # Print each thread ID
    for thread in threads:
        print(f" Thread ID: {thread['id']}")

    # Save fetched threads to JSON
    save_threads_to_file(threads)

if __name__ == "__main__":
    main()

