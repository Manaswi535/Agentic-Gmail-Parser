import sqlite3
from TopicFilter import TopicFilter

def classify_threads(topic):
    conn = sqlite3.connect("../Persistence/emails.db")
    cursor = conn.cursor()
    cursor.execute("SELECT thread_id, snippet FROM emails")
    threads = cursor.fetchall()

    for thread_id, snippet in threads:
        print(f"\nClassifying Thread ID: {thread_id}")

        system_prompt = (
            f"You are an email triage classifier.\n"
            f"Return STRICT JSON ONLY: {{'relevant': true}} or {{'relevant': false}}.\n"
            f"A thread is relevant if its subject or snippet clearly relates to the topic: {topic}.\n"
            f"Thread snippet: {snippet}"
        )

        response = TopicFilter.run(system_prompt)
        print(f"Response: {response}")

    conn.close()

if __name__ == "__main__":
    user_topic = input("Enter topic to filter: ")
    classify_threads(user_topic)
