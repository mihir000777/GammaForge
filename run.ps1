# Windows PowerShell runner — avoids make dependency
param(
    [string]$Command = "run"
)

switch ($Command) {
    "setup" {
        Write-Host "Installing dependencies..."
        pip install -r requirements.txt
    }
    "run" {
        Write-Host "Starting Streamlit UI..."
        streamlit run app.py
    }
    "test" {
        Write-Host "Running tests..."
        pytest tests/ -v
    }
    "demo" {
        Write-Host "Running pipeline demo (workflow_dsl, mock backend, 50 samples)..."
        python -m grammaforge.cli --dsl examples/workflow_dsl --n 50 --backend mock
    }
    "demo-query" {
        Write-Host "Running pipeline demo (query_dsl, mock backend, 50 samples)..."
        python -m grammaforge.cli --dsl examples/query_dsl --n 50 --backend mock
    }
    "web" {
        Write-Host "Starting GrammaForge website + live pipeline API on http://127.0.0.1:8765 ..."
        python -m grammaforge.web --port 8765
    }
    default {
        Write-Host "Usage: .\run.ps1 [setup|run|test|demo|demo-query|web]"
    }
}
