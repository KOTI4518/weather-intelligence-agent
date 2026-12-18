pipeline {
  agent any

  options {
    timestamps()
    disableConcurrentBuilds()
  }

  environment {
    DATABASE_URL = 'sqlite+pysqlite:///./test-results/ci.db'
    OPENAI_API_KEY = ''
    LANGFUSE_PUBLIC_KEY = ''
    LANGFUSE_SECRET_KEY = ''
    LANGWATCH_API_KEY = ''
  }

  stages {
    stage('Backend tests') {
      steps {
        dir('backend') {
          sh 'python -m pip install --upgrade pip'
          sh 'python -m pip install -r requirements-dev.txt'
          sh 'python -m pytest'
        }
      }
    }

    stage('Offline LLM evaluation') {
      steps {
        dir('backend') {
          sh 'python -m app.evaluation.run_eval'
        }
      }
    }

    stage('Frontend build') {
      steps {
        dir('frontend') {
          sh 'npm install'
          sh 'npm run build'
        }
      }
    }

    stage('Docker images') {
      steps {
        sh 'docker compose build'
      }
    }
  }

  post {
    always {
      junit allowEmptyResults: true, testResults: 'backend/test-results/junit.xml'
    }
  }
}
