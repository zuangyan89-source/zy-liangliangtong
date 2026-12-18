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
