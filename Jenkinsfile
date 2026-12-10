
pipeline {
    agent any

    stages {
        stage('Install Dependencies') {
            steps {
                bat '"C:\\Users\\Lis\\AppData\\Local\\Programs\\Python\\Python314\\python.exe" -m pip install -r requirements.txt'
            }
        }

        stage('Run Unit Tests') {
            steps {
                bat '"C:\\Users\\Lis\\AppData\\Local\\Programs\\Python\\Python314\\python.exe" -m pytest -v'
            }
        }

        stage('Validate Main Branch') {
            steps {
                script {
                    if (env.BRANCH_NAME == null && env.GIT_BRANCH != 'origin/main') {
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
        }
        failure {
            echo 'Build failed. Check the test results.'
        }
    }
}
