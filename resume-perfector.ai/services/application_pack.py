import io
import zipfile


def build_application_pack(
    prefix, optimized_resume_text, cover_letter_text, prep_notes_text
):
    if not (optimized_resume_text or "").strip():
        raise ValueError("Optimized resume text is required to build an application pack.")
    if not (cover_letter_text or "").strip():
        raise ValueError("Cover letter text is required to build an application pack.")
    if not (prep_notes_text or "").strip():
        raise ValueError("Interview prep notes are required to build an application pack.")

    safe_prefix = (prefix or "application").strip() or "application"
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(
        zip_buffer, mode="w", compression=zipfile.ZIP_DEFLATED
    ) as archive:
        archive.writestr(f"{safe_prefix}_optimized_resume.txt", optimized_resume_text)
        archive.writestr(f"{safe_prefix}_cover_letter.txt", cover_letter_text)
        archive.writestr(f"{safe_prefix}_interview_prep_notes.md", prep_notes_text)

    zip_buffer.seek(0)
    return zip_buffer.getvalue(), f"{safe_prefix}_application_pack.zip"
