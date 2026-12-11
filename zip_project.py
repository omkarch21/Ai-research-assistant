import os
import shutil
import zipfile
from pathlib import Path

def create_project_zip():
    project_dir = Path(r"C:\Users\DELL\.gemini\antigravity\scratch\ai-research-assistant")
    target_zip_1 = Path(r"C:\Users\DELL\.gemini\antigravity\scratch\ai-research-assistant_project.zip")
    target_zip_2 = Path(r"C:\Users\DELL\.gemini\antigravity\brain\7061568d-ac2e-4bf2-8171-4be0d167c1fa\ai_research_assistant_project.zip")

    exclude_dirs = {"node_modules", "__pycache__", ".git", ".vite", "dist", "build", ".idea", ".vscode"}
    exclude_exts = {".pyc", ".pyo", ".log", ".tmp"}

    print(f"Starting zip compression of project at: {project_dir}")

    count = 0
    with zipfile.ZipFile(target_zip_1, "w", compression=zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk(project_dir):
            dirs[:] = [d for d in dirs if d not in exclude_dirs]
            for file in files:
                if any(file.endswith(ext) for ext in exclude_exts):
                    continue
                file_path = Path(root) / file
                arcname = file_path.relative_to(project_dir)
                zipf.write(file_path, arcname)
                count += 1

    size_mb = target_zip_1.stat().st_size / (1024 * 1024)
    print(f"Successfully packaged {count} files into ZIP archive!")
    print(f"ZIP Path 1: {target_zip_1} ({size_mb:.2f} MB)")

    # Copy to artifacts directory
    shutil.copy(target_zip_1, target_zip_2)
    print(f"ZIP Path 2: {target_zip_2}")

if __name__ == "__main__":
    create_project_zip()
