import io
import zipfile


def build_application_pack(
    prefix, optimized_resume_text, cover_letter_text, prep_notes_text
):
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(
        zip_buffer, mode="w", compression=zipfile.ZIP_DEFLATED
    ) as archive:
        archive.writestr(f"{prefix}_optimized_resume.txt", optimized_resume_text)
        archive.writestr(f"{prefix}_cover_letter.txt", cover_letter_text)
        archive.writestr(f"{prefix}_interview_prep_notes.md", prep_notes_text)

    zip_buffer.seek(0)
    return zip_buffer.getvalue(), f"{prefix}_application_pack.zip"
