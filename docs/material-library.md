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

This endpoint does not accept file bytes, create a material version, extract PDF text, or publish a record. Those steps remain unavailable until private object storage, upload validation, PDF processing, source-page indexing and review/publish operations are implemented and tested. Do not treat draft creation as completed document upload.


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
