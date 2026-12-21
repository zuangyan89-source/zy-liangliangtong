# Material library and publication rules

## Scope

The material catalog is separated by vehicle module: `LCR200J3` and `25G`. Each material has a category, lifecycle status, creator and immutable file-version records.

Initial categories can include:
- 作业指导书
- 规章制度
- 专业知识资料
- 题库文件
- 其他正式学习资料

## Publication workflow

1. An administrator uploads a file into private object storage.
2. The server validates file type, size, checksum and module/category metadata.
3. A draft material and its first version are recorded in PostgreSQL.
4. The administrator reviews title, category, source and version details.
5. Only an explicitly published material appears in the learner catalog.
6. Replacing a file creates a new immutable version; it must not silently overwrite the earlier version or silently rewrite published chapters/questions.

The learner endpoint `GET /api/v1/materials` returns published metadata only and never exposes internal object-storage keys. The admin endpoint `GET /api/v1/admin/materials` requires an administrator JWT and can inspect draft and published records.

## File storage

The database stores metadata and a private `storage_key`; it does not store PDF bytes. A private S3-compatible object store and short-lived signed download URLs are the intended integration, but no storage provider or credentials have been selected yet. Do not upload railway internal documents to this public Git repository.

## Deletion and audit

The intended administrator deletion flow is permanent deletion, not an in-app recycle bin. Before confirmation, the interface must display vehicle module, material title and category and require a second confirmation. The user maintains their own local backup. The server must enforce admin authorization and record an audit event. Implement deletion only after the audit-log and object-storage cleanup path is ready; do not silently delete a file from only one side.

## Current admin API scope

The administrator can create a metadata-only draft with `POST /api/v1/admin/materials`. The request contains `board_code`, optional `module_code`, `title` and `category`; the endpoint verifies that the selected board and vehicle module are active and always creates the record with `status=draft`. The endpoint requires an administrator bearer token.

The administrator can upload a PDF version to a draft directory with
`POST /api/v1/admin/materials/{material_id}/versions` using multipart field
`file`. The endpoint requires an administrator bearer token and a configured
private S3-compatible bucket. It fails closed with HTTP 503 when storage
credentials are absent. Configure `S3_BUCKET`, `S3_ACCESS_KEY_ID`,
`S3_SECRET_ACCESS_KEY`, and optionally `S3_ENDPOINT_URL` and `S3_REGION`
only in the hosting platform's secret/environment settings.

The upload path validates the .pdf extension, application/pdf MIME type,
PDF signature, file size (20 MiB maximum), encryption state and page count
(500 maximum). It computes SHA-256, generates a non-guessable object key,
stores the original file without a public ACL, and persists extracted text
against 1-based source page numbers in `material_pages`. The material remains
a draft. On a database commit failure the API attempts to remove the just
uploaded object; cleanup failures are logged for operator follow-up.

This is not yet a complete reader or publication workflow: there is no
learner-facing inline PDF viewer, authenticated preview endpoint, download
policy enforcement, OCR, content review screen or publish endpoint. Do not
share storage keys or public bucket URLs. Scanned PDFs may contain empty
extracted text and require a separately reviewed OCR path.


## PDF extraction foundation

The backend now has a bounded, page-aware PDF text extraction utility at
`backend/app/pdf_processing.py`. It enforces a configurable byte limit
(default 20 MiB), a page-count limit (default 500), checks the PDF signature,
rejects encrypted files, and returns extracted text separately for each
1-based source page. The utility is covered by automated tests for page
numbering, invalid input, size limits, page limits and encrypted documents.

This is a processing foundation only: there is not yet an administrator upload
endpoint, object-storage adapter, malware scanning, OCR, persisted per-page
index, or publication workflow. Scanned PDFs may yield empty page text and
will need a separately reviewed OCR path. Never treat extracted text as
authoritative technical content without checking the original page and source
version. Do not commit real railway documents or test fixtures containing
internal information to this public repository.
