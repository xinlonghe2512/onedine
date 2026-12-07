pipeline {
    agent any

    environment {
        DEPLOY_USER = 'student5'
        DEPLOY_HOST = '3.21.227.189'
        DEPLOY_PATH = '/home/student5/project/SSD_Team12'
        SSH_KEY_FILE = '/var/jenkins_home/.ssh/id_rsa' // Path to the SSH key in the container
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Prepare') {
            steps {
                // Ensure the .ssh directory exists and has correct permission
                sh '''
                    mkdir -p ~/.ssh
                    chmod 700 ~/.ssh
                '''

                // Add the host key to known_hosts
                sh '''
                    ssh-keyscan -H $DEPLOY_HOST >> ~/.ssh/known_hosts
                '''
            }
        }

        stage('OWASP Dependency-Check Vulnerabilities') {
            environment {
                NVD_API_KEY = credentials('nvd-api-key')
            }

            steps {
                dependencyCheck additionalArguments: ''' 
                            -o './'
                            -s './'
                            -f 'ALL' 
                            --prettyPrint
                            --noupdate
                            --nvdApiKey $NVD_API_KEY''', odcInstallation: 'OWASP Dependency-Check Vulnerabilities'
                
                dependencyCheckPublisher pattern: 'dependency-check-report.xml'
            }
        }

        stage('Update') {
            environment {
                REPO_URL = 'github.com/xinlong69/SSD_Team12.git'
                BRANCH_NAME = 'main'
            }
    
            steps {
                echo "Pulling the code..."

                withCredentials([usernamePassword(credentialsId: 'ssd-project-pat', usernameVariable: 'USERNAME', passwordVariable: 'PASSWORD')]) {
                    sh '''
                        ssh -i $SSH_KEY_FILE -o StrictHostKeyChecking=no $DEPLOY_USER@$DEPLOY_HOST "cd /home/student5/project/SSD_Team12 && 
                        git fetch https://$USERNAME:$PASSWORD@$REPO_URL && 
                        git reset --hard FETCH_HEAD && 
                        git pull https://$USERNAME:$PASSWORD@$REPO_URL $BRANCH_NAME"
                    '''
                }
            }
        }

        stage("Build and test") {
            steps {
                echo "Running unit and ui testings..."

                script {
                    def sshCommand = '''
                    ssh -i $SSH_KEY_FILE $DEPLOY_USER@$DEPLOY_HOST "cd /home/student5/project/SSD_Team12 && 
                    docker compose -f 'docker-compose-test.yml' up --build --abort-on-container-exit chrome web"
                    '''
                    
                    def exitCode = sh(script: sshCommand, returnStatus: true)
                    if (exitCode == 0) {
                        echo "Unit and ui testings completed successfully."
                    } else {
                        error "Unit and ui testings failed with exit code ${exitCode}."
                    }
                }
            }
        }

        stage("Clean up test") {
            steps {
                echo "Wiping unit and ui testings..."

                sh '''
                ssh -i $SSH_KEY_FILE $DEPLOY_USER@$DEPLOY_HOST "cd /home/student5/project/SSD_Team12 && 
                docker compose -f 'docker-compose-test.yml' down chrome web"
                '''

                sh '''
                ssh -i $SSH_KEY_FILE $DEPLOY_USER@$DEPLOY_HOST "docker rmi ssd_team12-chrome"
                '''
                
                sh '''
                ssh -i $SSH_KEY_FILE $DEPLOY_USER@$DEPLOY_HOST "cd /home/student5/project/SSD_Team12 && 
                sh 'scripts/cleanup.sh'"
                '''
            }
        }

        stage("Deploy") {
            steps {
                echo "Deploying containers..."

                sh '''
                ssh -i $SSH_KEY_FILE $DEPLOY_USER@$DEPLOY_HOST "cd /home/student5/project/SSD_Team12 && 
                docker compose -f 'docker-compose-prod.yml' up web -d --remove-orphans"
                '''
            }
        }
    }

    post {
        always {
			archiveArtifacts artifacts: 'dependency-check-report.*', allowEmptyArchive: true
            cleanWs()
        }
        success {
            echo 'Published and Deployed Successfully!'
        }
        failure {
            echo 'Publish and Deploy Failed'
        }
    }
}
