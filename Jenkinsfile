// Jenkins pipeline: checkout -> install -> test -> Docker image -> optional deploy to EC2.
// Jenkins must have Python 3, Git and Docker available on the agent.
pipeline {
    agent any

    environment {
        IMAGE_NAME = 'skillpath'
        IMAGE_TAG  = "${env.BUILD_NUMBER}"
        VENV       = '.venv'
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
                sh 'python3 --version'
            }
        }

        stage('Install dependencies') {
            steps {
                sh """
                    python3 -m venv ${VENV}
                    . ${VENV}/bin/activate
                    pip install --upgrade pip
                    pip install -r requirements.txt
                """
            }
        }

        stage('Test') {
            steps {
                sh """
                    . ${VENV}/bin/activate
                    python manage.py check
                    python manage.py test --verbosity 2
                """
            }
        }

        stage('Docker build') {
            steps {
                sh 'docker build -t ${IMAGE_NAME}:${IMAGE_TAG} -t ${IMAGE_NAME}:latest .'
            }
        }

        stage('Deploy to EC2') {
            // Enable by setting DEPLOY=true in the Jenkins job, adding EC2_HOST as a
            // build parameter (the instance's public IP) and storing the Django secret
            // as a Jenkins "Secret text" credential bound to DJANGO_SECRET_KEY below.
            when { expression { return env.DEPLOY == 'true' } }
            steps {
                withCredentials([string(credentialsId: 'skillpath-django-secret', variable: 'DJANGO_SECRET_KEY')]) {
                    sshagent(['skillpath-ec2']) {
                        sh 'bash scripts/deploy-ec2.sh'
                    }
                }
            }
        }
    }

    post {
        always {
            sh 'docker image prune -f || true'
            cleanWs()
        }
        success {
            echo "Build ${env.BUILD_NUMBER} finished. Docker image: ${env.IMAGE_NAME}:${env.IMAGE_TAG}"
        }
    }
}
