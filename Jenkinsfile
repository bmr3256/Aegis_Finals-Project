
pipeline {
    agent any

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

        stage('Deploy') {
            when {
                branch 'main'
            }

            steps {
                echo 'All tests passed!'
                echo 'Feature successfully deployed to main branch.'
            }
        }
    }

    post {
        success {
            script {
                if (env.BRANCH_NAME == 'main') {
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
                        withEnv([
                            "GIT_AUTHOR=${env.CHANGE_AUTHOR ?: env.GIT_COMMITTER_NAME ?: 'Unknown Developer'}",
                            "GIT_COMMIT=${env.GIT_COMMIT ?: 'Unknown'}",
                            "GIT_BRANCH=${env.BRANCH_NAME}"
                        ]) {
                            bat 'python notify_webex.py'
                        }
                    }
                }
            }
        }
    }
}
