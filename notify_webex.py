
import os
import requests


def send_notification():
    token = os.getenv("WEBEX_TOKEN")
    room_id = os.getenv("WEBEX_ROOM_ID")

    if not token or not room_id:
        raise ValueError("Missing Webex credentials")

    author = os.getenv("GIT_AUTHOR", "Unknown Developer")
    commit = os.getenv("GIT_COMMIT", "Unknown")
    branch = os.getenv("GIT_BRANCH", "main")

    message = (
        "SOCIAL CODING - DEPLOYMENT SUCCESSFUL\n\n"
        f"Developer: {author}\n"
        f"Branch: {branch}\n"
        f"Commit: {commit[:7]}\n"
        "Status: All automated tests passed."
    )

    response = requests.post(
        "https://webexapis.com/v1/messages",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        },
        json={
            "roomId": room_id,
            "text": message
        },
        timeout=15
    )

    response.raise_for_status()
    print("Webex notification sent successfully.")


if __name__ == "__main__":
    send_notification()
