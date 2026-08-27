import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Optional

from config import Config
from logger import sys_logger


class ResumePDFConverter:
    """Converts a generated Word resume to a validated PDF without changing the DOCX."""

    @staticmethod
    def _is_valid_pdf(path: str) -> bool:
        try:
            if not path or not os.path.isfile(path) or os.path.getsize(path) < 100:
                return False
            with open(path, "rb") as stream:
                return stream.read(5) == b"%PDF-"
        except OSError:
            return False

    @classmethod
    def _convert_with_libreoffice(cls, docx_path: str, output_dir: str) -> Optional[str]:
        configured = str(getattr(Config, "SOFFICE_PATH", "") or "").strip()
        executable = configured or shutil.which("soffice") or shutil.which("libreoffice")
        if not executable:
            return None

        os.makedirs(output_dir, exist_ok=True)
        profile_dir = tempfile.mkdtemp(prefix="resume_pdf_profile_")
        try:
            command = [
                executable,
                "--headless",
                f"-env:UserInstallation={Path(profile_dir).resolve().as_uri()}",
                "--convert-to",
                "pdf:writer_pdf_Export",
                "--outdir",
                os.path.abspath(output_dir),
                os.path.abspath(docx_path),
            ]
            result = subprocess.run(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=90,
                check=False,
            )
            expected = os.path.join(
                output_dir,
                f"{os.path.splitext(os.path.basename(docx_path))[0]}.pdf",
            )
            if result.returncode == 0 and cls._is_valid_pdf(expected):
                return expected
            sys_logger.warning(
                f"LibreOffice PDF conversion failed: {(result.stderr or result.stdout)[:240]}"
            )
            return None
        except Exception as exc:
            sys_logger.warning(f"LibreOffice PDF conversion failed: {exc}")
            return None
        finally:
            shutil.rmtree(profile_dir, ignore_errors=True)

    @classmethod
    def _convert_with_docx2pdf(cls, docx_path: str, output_path: str) -> Optional[str]:
        try:
            from docx2pdf import convert

            convert(os.path.abspath(docx_path), os.path.abspath(output_path))
            return output_path if cls._is_valid_pdf(output_path) else None
        except Exception as exc:
            sys_logger.debug(f"docx2pdf fallback unavailable: {exc}")
            return None

    @classmethod
    def convert(cls, input_path: str, output_dir: str = None) -> str:
        if not input_path or not os.path.isfile(input_path):
            raise FileNotFoundError(f"Resume file not found: {input_path}")

        source = os.path.abspath(input_path)
        extension = os.path.splitext(source)[1].lower()
        if extension == ".pdf":
            if not cls._is_valid_pdf(source):
                raise ValueError(f"Invalid PDF resume: {input_path}")
            return source
        if extension != ".docx":
            raise ValueError("Resume attachment must be a DOCX or PDF file.")

        target_dir = os.path.abspath(output_dir or os.path.dirname(source) or "scratch")
        os.makedirs(target_dir, exist_ok=True)
        target_path = os.path.join(
            target_dir,
            f"{os.path.splitext(os.path.basename(source))[0]}.pdf",
        )

        if cls._is_valid_pdf(target_path) and os.path.getmtime(target_path) >= os.path.getmtime(source):
            return target_path

        converted = cls._convert_with_libreoffice(source, target_dir)
        if not converted:
            converted = cls._convert_with_docx2pdf(source, target_path)
        if not converted or not cls._is_valid_pdf(converted):
            raise RuntimeError(
                "Could not convert the customized Word resume to PDF. Install LibreOffice "
                "or set SOFFICE_PATH, then retry. The email was not sent."
            )

        sys_logger.info(f"[RESUME PDF] Converted and validated: {converted}")
        return os.path.abspath(converted)
