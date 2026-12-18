# 数据库设计（四大板块版）

> 逻辑模型与当前 MVP 模型说明。实际数据库迁移以 `backend/alembic/versions` 为准；尚未配置生产数据库。

## 1. 一级板块与车型子分类

### learning_boards
固定四条一级板块记录：
- `ground_staff`：地勤组
- `train_crew`：乘务组
- `safety_management`：安全管理
- `fault_levels`：故障等级

字段：code、name、description、sort_order、status。

### vehicle_modules
车型子分类，当前包括：
- `LCR200J3`：LCR200J3 型动力集中动车组
- `25G`：25G 型普速客车

这两个车型属于地勤组内的二级分类，不是首页一级板块。

## 2. 核心实体

### users
id、email、password_hash、display_name、role、is_active、created_at。

### materials
- id
- board_code：必填，关联 learning_boards
- module_code：可空；仅适用车型的资料填写 LCR200J3 或 25G
- title、category、status
- created_by、created_at、updated_at

### material_versions
id、material_id、version_number、original_filename、mime_type、byte_size、sha256、storage_key、uploaded_by、created_at。资料版本号在同一 material_id 下唯一；storage_key 不对学员接口公开。

### chapters
后续实现：必须关联 board_code、material_version_id；地勤车型章节另关联 module_code；记录目录父子关系、页码范围、内容、排序和审核状态。

### questions、question_options、question_answers
后续实现：每题必须关联一级板块、资料版本及章节/页码；车型题目可关联 module_code。题库分类至少区分地勤专业题库与乘务专业题库。答案字段不得通过普通学员接口提前泄露。

### fault_level_entries
后续实现：独立归属 `fault_levels`，字段包括故障名称、现象、关键词、适用车型/系统、故障等级、判断依据、来源资料版本、页码/条款、审核状态。

### exams、exam_questions、exam_attempts、answer_records、wrong_questions
后续实现：考试按板块/题库配置；保留题目版本或快照，保证历史成绩可解释；错题与用户、题目和板块关联。

### audit_logs
id、actor_user_id、action、target_type、target_id、metadata_json、created_at。不得记录密码、Token 或资料正文。

## 3. 数据隔离约束

- 所有资料必须有 board_code。
- 只有适用车型的记录填写 module_code；非车型板块不强制挂靠车辆。
- 地勤组的 LCR200J3、25G 内容按 module_code 区分。
- 乘务组作业指导书与题库不能混入地勤组。
- 安全管理和故障等级记录不应被车型筛选错误排除。
- 所有板块筛选必须由 API/数据库执行，不能只依赖前端隐藏或筛选。
- 题目、章节、故障条目必须可追溯到正式来源资料。

## 4. 约束与安全

- 主键使用 UUID 或稳定业务编码。
- 资料版本号在单份资料范围内唯一。
- 学员只可读取 published 状态的资料。
- 管理接口必须在服务端校验管理员权限。
- 删除操作需展示板块、车型（如适用）、资料名称和类别，二次确认后直接删除并写审计日志；不设站内回收站。
- 文件本体放私有对象存储；数据库只保存元数据和 storage_key。


## 5. PDF 正文搜索索引

`material_versions.extracted_text` 用于保存从对应资料版本提取并审核的文本内容。搜索时只匹配已发布资料，并同时匹配资料标题、类别和已提取正文。后续 PDF 导入流程应保存提取状态、页码分段及解析质量；不得把 OCR 低置信度内容直接当作正式限度依据。
