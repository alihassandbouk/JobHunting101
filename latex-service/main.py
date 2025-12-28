from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
import subprocess
import uuid
import os
import shutil

app = FastAPI()

WORKDIR = "/tmp/latex"

class LatexRequest(BaseModel):
    latex: str

@app.post("/compile")
def compile_latex(payload: LatexRequest):
    job_id = str(uuid.uuid4())
    job_dir = os.path.join(WORKDIR, job_id)
    os.makedirs(job_dir, exist_ok=True)

    tex_file = os.path.join(job_dir, "slide.tex")
    pdf_file = os.path.join(job_dir, "slide.pdf")

    with open(tex_file, "w") as f:
        f.write(payload.latex)

    try:
        result = subprocess.run(
            ["pdflatex", "-interaction=nonstopmode", "slide.tex"],
            cwd=job_dir,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=60
        )
    except subprocess.TimeoutExpired:
        shutil.rmtree(job_dir)
        raise HTTPException(status_code=500, detail="LaTeX compilation timeout")

    if result.returncode != 0 or not os.path.exists(pdf_file):
        log_tail = (result.stdout or "").splitlines()[-20:]
        shutil.rmtree(job_dir)
        raise HTTPException(
            status_code=400,
            detail="LaTeX compilation failed: " + " | ".join(log_tail)
        )

    return FileResponse(
        pdf_file,
        media_type="application/pdf",
        filename="slide.pdf"
    )
