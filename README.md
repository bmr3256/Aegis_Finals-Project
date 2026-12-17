# Aegis -- Social Coding Collaboration Application

A collaborative web-based application designed to help software
development teams manage developers, organize feature requests, monitor
project activity, and track automated software testing.

Developed as the final project for **IT26210 -- DEVASC (Development,
Automation, and Security)** at the University of Santo Tomas.

------------------------------------------------------------------------

## Project Overview

Aegis combines Python, Flask, SQLite, GitHub, Jenkins, and the Webex
Teams API to provide a centralized platform for managing development
activities and monitoring automated build results.

## Features

-   **User Authentication** -- Login and logout functionality.
-   **Developer Management** -- Manage team developer information.
-   **Feature Backlog** -- Add, update, and delete development tasks.
-   **System Status Monitoring** -- Monitor application status.
-   **Activity Logs** -- Track important application activities.
-   **GitHub Integration** -- Version control and collaborative
    development.
-   **Jenkins CI/CD Integration** -- Install dependencies, run automated
    tests, and validate the main branch.
-   **Build History** -- Display Jenkins build results within Aegis.
-   **Webex Notifications** -- Send build notifications to a designated
    Webex room.

## Technologies Used

  Technology              Purpose
  ----------------------- -------------------------------------------
  Python                  Backend programming
  Flask                   Web application framework
  SQLite                  Database management
  HTML, CSS, JavaScript   Frontend development
  Bootstrap 5             User interface styling
  Git and GitHub          Version control and collaboration
  pytest                  Automated testing
  Jenkins                 CI/CD automation
  REST API                Communication between integrated services
  Webex Teams API         Build notifications

## System Workflow

1.  Developers contribute code to the GitHub repository.
2.  Jenkins retrieves the latest source code.
3.  Jenkins installs the required dependencies.
4.  Jenkins runs the main application and REST API test suites.
5.  Jenkins validates that the build is running on the main branch.
6.  Jenkins sends the build result to Aegis through a secured webhook.
7.  Aegis records and displays the build information.
8.  Successful builds trigger a Webex notification.

## Project Structure

``` text
Aegis/
├── REST-API/
│   ├── README.md
│   ├── api.py
│   └── test_api.py
├── static/
├── templates/
├── tests/
├── .gitignore
├── Jenkinsfile
├── app.py
├── generate_cert.py
├── notify_aegis.py
├── notify_webex.py
├── requirements.txt
└── README.md
```

## Installation and Setup

### Prerequisites

-   Python 3
-   Git
-   Visual Studio Code or another code editor
-   Jenkins (for CI/CD functionality)

### 1. Clone the Repository

``` bash
git clone https://github.com/bmr3256/Aegis_Finals-Project.git
```

### 2. Open the Project Folder

``` bash
cd Aegis_Finals-Project
```

### 3. Create a Virtual Environment

``` bash
python -m venv venv
```

### 4. Activate the Virtual Environment

**Windows PowerShell:**

``` powershell
.\venv\Scripts\Activate.ps1
```

### 5. Install Dependencies

``` bash
python -m pip install -r requirements.txt
```

### 6. Configure Environment Variables

Configure the required environment variables before running the
application.

Example for Windows PowerShell:

``` powershell
$env:JENKINS_WEBHOOK_SECRET="your-webhook-secret"
```

The webhook secret must match the secret configured in Jenkins
Credentials. Do not commit actual credentials, API tokens, or passwords
to GitHub.

### 7. Run the Application

``` bash
python app.py
```

Open the local address displayed in the terminal to access the
application.

## Automated Testing

Aegis uses pytest to test the main application and its REST API
component.

Run the main application tests:

``` bash
python -m pytest -v
```

Run the REST API tests:

``` bash
cd REST-API
python -m pytest -v
```

### Current Test Coverage

  Component             Tests
  ------------------ --------
  Main Application         18
  REST API                  8
  **Total**            **26**

## Jenkins CI/CD Pipeline

The Jenkins pipeline consists of these stages:

1.  Install Dependencies
2.  Run Social Coding Application Tests
3.  Run REST API Tests
4.  Validate Main Branch

After the pipeline finishes, Jenkins reports the build result to Aegis
through a secured webhook. Successful builds also trigger Webex
notifications.

## Security Considerations

-   Webhook authentication uses a shared secret.
-   Jenkins credentials store integration secrets.
-   Environment variables are used for sensitive configuration.
-   `.gitignore` helps prevent generated files and local credentials
    from being committed.

Never publish actual API tokens, passwords, or webhook secrets in the
repository.

## Team Members

  Member                  Role
  ----------------------- ----------------------------
  Ron                     Team Leader / Scrum Leader
  Bryan Miguel D. Ramos   Backend / API Developer
  Paolo                   Frontend / UI Developer
  Nigel                   Testing and Documentation

## Scope and Limitations

Aegis is a collaborative software development prototype intended for an
academic development environment.

Current limitations include:

-   Designed primarily for a locally hosted development environment.
-   Jenkins integration depends on the configured Jenkins instance.
-   Webex notifications require valid API credentials and network
    connectivity.
-   The application has not been optimized for large-scale enterprise
    deployment.
-   Additional security hardening and scalability improvements are
    needed for production use.

## Future Improvements

-   More detailed developer contribution analytics.
-   Enhanced user authentication and access control.
-   Improved deployment and hosting support.
-   Additional integrations with project management platforms.
-   Expanded automated testing and monitoring capabilities.

## Repository

**GitHub:** https://github.com/bmr3256/Aegis_Finals-Project

------------------------------------------------------------------------

*Developed by Group Aegis for IT26210 -- DEVASC.*
