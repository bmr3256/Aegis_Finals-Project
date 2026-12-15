
import os
import requests


def send_build_to_aegis():
    webhook_url = os.getenv(
        "AEGIS_WEBHOOK_URL",
        "http://localhost:5000/api/jenkins/webhook"
    )

    secret = os.getenv("JENKINS_WEBHOOK_SECRET")

    if not secret:
        raise ValueError("Missing Aegis webhook secret.")

    data = {
        "job_name": os.getenv("JOB_NAME", "Social Coding Pipeline"),
        "build_number": int(os.getenv("BUILD_NUMBER", "0")),
        "result": os.getenv("BUILD_RESULT", "UNKNOWN"),
        "branch": os.getenv("GIT_BRANCH", "main"),
        "commit_sha": os.getenv("GIT_COMMIT", "Unknown"),
        "author": os.getenv("GIT_COMMITTER_NAME", "Unknown Developer"),
        "build_url": os.getenv("BUILD_URL", ""),
    }

    response = requests.post(
        webhook_url,
        headers={
            "X-Aegis-Webhook-Secret": secret
        },
        json=data,
        timeout=15
    )

    response.raise_for_status()
    print("Build successfully sent to Aegis.")


if __name__ == "__main__":
    send_build_to_aegis()
