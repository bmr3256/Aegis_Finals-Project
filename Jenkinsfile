
pipeline {
    agent any

    stages {
        stage('Install Dependencies') {
            steps {
                bat '"C:\\Users\\Lis\\AppData\\Local\\Programs\\Python\\Python314\\python.exe" -m pip install -r requirements.txt'
            }
        }

        stage('Run Social Coding App Tests') {
            steps {
                bat '"C:\\Users\\Lis\\AppData\\Local\\Programs\\Python\\Python314\\python.exe" -m pytest -v'
            }
        }

        stage('Run REST API Tests') {
            steps {
                dir('REST-API') {
                    bat '"C:\\Users\\Lis\\AppData\\Local\\Programs\\Python\\Python314\\python.exe" -m pytest -v'
                }
            }
        }

        stage('Validate Main Branch') {
            steps {
                script {
                    if (env.GIT_BRANCH != 'origin/main' && env.GIT_BRANCH != 'main') {
                        error('Not running on main branch')
                    }

                    echo 'Main branch validation completed.'
                }
            }
        }
    }

    post {
        success {
            echo 'Build successful! All tests passed.'

            withCredentials([
                string(credentialsId: 'webex-token', variable: 'WEBEX_TOKEN'),
                string(credentialsId: 'webex-room-id', variable: 'WEBEX_ROOM_ID')
            ]) {
                withEnv([
                    "GIT_BRANCH=${env.GIT_BRANCH}",
                    "GIT_COMMIT=${env.GIT_COMMIT}",
                    "GIT_AUTHOR=${env.GIT_COMMITTER_NAME ?: 'Unknown Developer'}"
                ]) {
                    bat '"C:\\Users\\Lis\\AppData\\Local\\Programs\\Python\\Python314\\python.exe" notify_webex.py'
                }
            }
        }

        failure {
            echo 'Build failed. Check the test results.'
        }
    }
}
