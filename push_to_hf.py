#!/usr/bin/env python3
import os
import tempfile
from pathlib import Path
from huggingface_hub import HfApi, CommitOperationAdd

api = HfApi()
token = os.getenv("HF_TOKEN")
repo_id = 'navin544/alm-guard-backend'

# Read files to upload
app_path = r'C:\Users\Navinkumar\Downloads\ALM\hf_space\app.py'
req_path = r'C:\Users\Navinkumar\Downloads\ALM\hf_space\requirements.txt'
readme_path = r'C:\Users\Navinkumar\Downloads\ALM\hf_space\README.md'

# Create Dockerfile for FastAPI
dockerfile_content = """FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY app.py .
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "7860"]
"""

# Create operations list
operations = []

# Add Python files directly
operations.append(CommitOperationAdd(path_in_repo='app.py', path_or_fileobj=app_path))
operations.append(CommitOperationAdd(path_in_repo='requirements.txt', path_or_fileobj=req_path))
operations.append(CommitOperationAdd(path_in_repo='README.md', path_or_fileobj=readme_path))

# Add Dockerfile as temporary file
with tempfile.NamedTemporaryFile(mode='w', suffix='.dockerfile', delete=False) as f:
    f.write(dockerfile_content)
    dockerfile_temp = f.name

try:
    operations.append(CommitOperationAdd(path_in_repo='Dockerfile', path_or_fileobj=dockerfile_temp))
    
    commit_url = api.create_commit(
        repo_id=repo_id,
        repo_type='space',
        operations=operations,
        commit_message='Add FastAPI backend with app, requirements, README, and Dockerfile',
        token=token
    )
    print(f'✓ Commit successful: {commit_url}')
except Exception as e:
    print(f'✗ Error: {e}')
    import traceback
    traceback.print_exc()
finally:
    if os.path.exists(dockerfile_temp):
        os.unlink(dockerfile_temp)
