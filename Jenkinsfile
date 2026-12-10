
pipeline {
    agent any

    triggers {
        pollSCM('H/2 * * * *')
    }

    stages {
        stage('Install Dependencies') {
            steps {
                bat 'python -m pip install -r requirements.txt'
            }
        }

        stage('Run Unit Tests') {
            steps {
                bat 'python -m pytest -v'
            }
        }

        stage('Validate Main Branch') {
            steps {
                echo 'All tests passed. Main branch is validated.'
            }
        }
    }

    post {
        success {
            withCredentials([
                string(
                    credentialsId: 'webex-token',
                    variable: 'WEBEX_TOKEN'
                ),
                string(
                    credentialsId: 'webex-room-id',
                    variable: 'WEBEX_ROOM_ID'
                )
            ]) {
                bat 'python notify_webex.py'
            }
        }

        failure {
            echo 'Build failed. Check the test results.'
        }
    }
}
