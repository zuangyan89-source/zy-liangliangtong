# 数据库设计初稿（PostgreSQL）

> 本文为逻辑模型草案，不是已执行的数据库迁移。字段、索引、删除策略和隐私保留期限需在实现前评审。

## 1. 核心实体

### users
- id：UUID 主键
- username：唯一登录标识
- email / phone：可选联系方式，按登录方案决定
- password_hash：密码哈希；第三方登录时可为空
- status：active / disabled
- created_at、updated_at

### roles、user_roles
- roles：id、code、name
- user_roles：user_id、role_id
- 初始角色建议 learner、content_editor、admin；权限需在服务端执行。

### vehicle_modules
- id：UUID
- code：唯一编码，如 LCR200J3、25G
- name、description、status、sort_order
- created_at、updated_at

### materials
- id：UUID
- module_id：所属车型模块
- title、category、file_name、mime_type、file_size
- storage_key：对象存储键，不保存公开永久链接
- current_version_id：当前发布版本（可空）
- status：draft / review / published / archived
- uploaded_by、created_at、updated_at

### material_versions
- id：UUID
- material_id、version_no
- storage_key、checksum_sha256
- extracted_text_status、uploaded_by、created_at
- 同一资料的版本号唯一；历史版本用于来源追溯。

### chapters
- id：UUID
- module_id、material_version_id
- parent_id：可空，用于目录树
- title、content、page_start、page_end、sort_order、status

### questions
- id：UUID
- module_id、chapter_id、material_version_id
- question_type：single_choice / multiple_choice / true_false
- stem、explanation、difficulty、status
- source_page、created_by、reviewed_by、created_at、updated_at
- 发布题目必须有可核验的正式资料来源定位。

### question_options
- id：UUID
- question_id、option_key、content、sort_order

### question_answers
- question_id、option_id（选择题选项关系）
- 判断题答案可使用独立标准化字段；实现时确保答案不可被普通学员接口泄露。
- 多选题答案支持多个选项。

### courses、course_chapters
- courses：id、module_id、title、description、status
- course_chapters：course_id、chapter_id、sort_order

### enrollments、learning_progress
- enrollments：user_id、course_id、enrolled_at、status
- learning_progress：user_id、chapter_id、progress_percent、last_position、completed_at、updated_at

### exams、exam_questions、exam_attempts、answer_records
- exams：id、module_id、title、duration_seconds、pass_score、status
- exam_questions：exam_id、question_id、score、sort_order
- exam_attempts：id、exam_id、user_id、started_at、submitted_at、score、status
- answer_records：attempt_id、question_id、answer_payload、is_correct、score_awarded
- 提交时保存题目快照或版本引用，保证历史考试结果可解释。

### wrong_questions
- id、user_id、question_id、last_wrong_at、wrong_count、mastered_at

### audit_logs
- id、actor_user_id、action、target_type、target_id、metadata_json、created_at
- 避免在日志中记录密码、Token、敏感资料正文等内容。

## 2. 关系与隔离

- 一个车型模块拥有多份资料、课程、题目和考试。
- 章节必须关联车型模块及资料版本，关联模块必须一致。
- 题目必须关联同一模块的章节和资料版本。
- 学员记录必须关联具体用户及课程/章节/考试。
- API 查询应按权限和 module_id 过滤；不可只靠前端筛选实现隔离。

## 3. 关键约束建议

- 所有主键使用 UUID。
- username 唯一；资料版本号在 material_id 内唯一。
- question_options 的 (question_id, option_key) 唯一。
- 重要时间字段使用带时区时间戳（timestamptz）。
- 对 module_id、material_id、question_id、user_id 和时间范围建立适当索引。
- 删除前必须由业务服务校验二次确认令牌/确认流程与关联数据规则，并写审计记录。
- 题库答案仅向有权限的管理接口返回；学员接口按练习/考试状态控制解析和答案披露。

## 4. 待技术评审

- 微信登录所需的开放平台/公众号能力及账号主体。
- 多选答案存储结构（关联表或 JSONB）。
- 资料删除时章节、题目、历史考试记录的保留/删除规则。
- 数据备份、恢复演练和保留期限。
- 是否需要多单位/多租户。
