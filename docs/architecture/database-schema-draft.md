# NEXUS — Draft Skema Database (SQLite 3.45.3 + FTS5)

> Mengacu pada Bagian 8 dokumen spesifikasi. Skema final diimplementasikan melalui SQLAlchemy 2.x + Alembic di Phase 2.

## Konvensi Umum
- Semua tabel inti memiliki `id`, `created_at`, `updated_at`.
- Entitas konten memiliki `slug` (unik), `version` (integer/semver), `status` (`draft`, `in_review`, `verified`, `published`, `deprecated`), `owner_id`, dan soft delete (`archived_at`) bila sudah direferensikan.
- Relasi *many-to-many* eksplisit untuk `objective ↔ lesson`, `objective ↔ question`, `path ↔ course`, dan `content ↔ tag`.
- `exam_attempts` menyimpan **immutable snapshot** JSON pertanyaan, urutan opsi, dan answer key saat ujian dimulai agar riwayat historis tetap konsisten walau soal diedit kemudian.

## Tabel per Domain

### 1. Identity & Security
- `users` (`id`, `username`, `email`, `display_name`, `password_hash`, `is_active`, `created_at`, `updated_at`)
- `roles` (`id`, `name` — `learner` | `editor` | `admin`, `description`)
- `user_roles` (`user_id`, `role_id`)
- `user_sessions` (`id`, `user_id`, `token_hash`, `csrf_token_hash`, `expires_at`, `last_seen_at`, `revoked_at`, `user_agent`, `ip_address`)
- `app_settings` (`key`, `value_json`, `updated_by`, `updated_at`)
- `audit_logs` (`id`, `actor_user_id`, `action`, `resource_type`, `resource_id`, `metadata_json`, `ip_address`, `created_at`)

### 2. Learning & Content
- `learning_paths` (`id`, `slug`, `title`, `description`, `career_track`, `level`, `estimated_hours`, `status`, `version`, `owner_id`)
- `courses` (`id`, `slug`, `title`, `summary`, `domain`, `level`, `estimated_hours`, `status`, `version`, `owner_id`)
- `path_courses` (`path_id`, `course_id`, `sort_order`)
- `modules` (`id`, `course_id`, `slug`, `title`, `summary`, `sort_order`)
- `lessons` (`id`, `module_id`, `slug`, `title`, `summary`, `level`, `estimated_minutes`, `objectives_json`, `body_markdown`, `glossary_json`, `commands_json`, `expected_output`, `troubleshooting_markdown`, `practice_markdown`, `knowledge_check_json`, `status`, `version`, `owner_id`, `reviewed_at`, `archived_at`)
- `lesson_prerequisites` (`lesson_id`, `prerequisite_lesson_id`)
- `content_blocks` (`id`, `lesson_id`, `block_type`, `content_json`, `sort_order`)

### 3. Media, References & Taxonomy
- `media_assets` (`id`, `asset_id`, `title`, `description`, `source_url`, `publisher`, `license`, `attribution`, `date_accessed`, `alt_text`, `local_path`, `sha256_checksum`, `mime_type`, `size_bytes`, `related_content_type`, `related_content_id`, `verification_status`)
- `references` (`id`, `source_key`, `title`, `publisher`, `url`, `category`, `version`, `license`, `last_checked`, `next_review_date`, `status`)
- `tags` (`id`, `name`, `slug`, `category`)
- `content_tags` (`content_type`, `content_id`, `tag_id`)

### 4. Certification
- `certification_blueprints` (`id`, `code`, `vendor`, `title`, `version`, `effective_date`, `source_url`, `verification_status`, `status`)
- `certification_objectives` (`id`, `blueprint_id`, `code`, `domain_name`, `title`, `weight_percent`, `sort_order`)
- `objective_lesson_mappings` (`objective_id`, `lesson_id`)

### 5. Assessment & Exam Engine
- `question_banks` (`id`, `slug`, `title`, `domain`, `certification_code`, `status`, `owner_id`)
- `questions` (`id`, `bank_id`, `question_type`, `prompt`, `language`, `difficulty`, `explanation_correct`, `explanation_distractors_json`, `reference_note`, `status`, `version`, `owner_id`, `archived_at`)
- `question_options` (`id`, `question_id`, `label`, `text`, `is_correct`, `distractor_reason`, `sort_order`)
- `question_objective_mappings` (`question_id`, `objective_id`)
- `exams` (`id`, `slug`, `title`, `blueprint_id`, `duration_minutes`, `pass_score_percent`, `question_count`, `shuffle_questions`, `shuffle_options`, `status`, `owner_id`)
- `exam_questions` (`exam_id`, `question_id`, `sort_order`, `points`)
- `exam_attempts` (`id`, `exam_id`, `user_id`, `status`, `started_at`, `expires_at`, `submitted_at`, `score_percent`, `passed`, `snapshot_json`)
- `exam_answers` (`id`, `attempt_id`, `question_id`, `selected_json`, `is_flagged`, `is_correct`, `points_awarded`, `answered_at`)

### 6. Virtual Lab Center & Cybersecurity
- `labs` (`id`, `lab_code`, `slug`, `title`, `domain`, `category`, `level`, `estimated_minutes`, `prerequisites_json`, `software_requirements_json`, `topology_json`, `ip_table_json`, `trust_boundary`, `safety_note`, `expected_state`, `troubleshooting_markdown`, `reset_steps_markdown`, `checklist_json`, `rubric_json`, `mitre_techniques_json`, `is_isolated_security_lab`, `status`, `version`, `owner_id`)
- `lab_steps` (`id`, `lab_id`, `sort_order`, `title`, `instruction_markdown`, `commands_text`, `expected_output`)
- `lab_files` (`id`, `lab_id`, `filename`, `storage_path`, `description`, `sha256_checksum`, `mime_type`, `size_bytes`)
- `lab_attempts` (`id`, `lab_id`, `user_id`, `status`, `checklist_state_json`, `rubric_scores_json`, `self_notes`, `started_at`, `completed_at`, `safety_acknowledged`)
- `lab_evidence` (`id`, `attempt_id`, `user_id`, `original_filename`, `stored_filename`, `mime_type`, `size_bytes`, `sha256_checksum`, `caption`, `uploaded_at`)

### 7. Personal Learning, Career & Skills
- `notes` (`id`, `user_id`, `target_type`, `target_id`, `content_markdown`, `updated_at`)
- `bookmarks` (`id`, `user_id`, `target_type`, `target_id`, `created_at`)
- `progress_records` (`id`, `user_id`, `lesson_id`, `status`, `percent_complete`, `last_viewed_at`, `completed_at`)
- `career_scenarios` (`id`, `slug`, `role_track`, `title`, `summary`, `difficulty`, `estimated_minutes`, `status`, `owner_id`)
- `scenario_tickets` (`id`, `scenario_id`, `ticket_code`, `title`, `priority`, `sla_minutes`, `incident_context`, `logs_sample`, `tasks_json`, `rubric_json`, `reference_solution_markdown`)
- `scenario_attempts` (`id`, `ticket_id`, `user_id`, `status`, `report_markdown`, `checklist_json`, `rubric_scores_json`, `total_score`, `started_at`, `submitted_at`)
- `skill_domains` (`id`, `slug`, `name`, `description`)
- `skills` (`id`, `domain_id`, `slug`, `name`, `target_role`, `description`)
- `skill_assessments` (`id`, `skill_id`, `user_id`, `source_type`, `source_id`, `score_percent`, `evidence_note`, `assessed_at`)
- `user_skill_scores` (`user_id`, `skill_id`, `computed_score`, `level_label`, `evidence_count`, `updated_at`)

### 8. Operations & Governance
- `content_versions` (`id`, `entity_type`, `entity_id`, `version`, `snapshot_json`, `change_summary`, `author_id`, `created_at`)
- `review_records` (`id`, `entity_type`, `entity_id`, `from_status`, `to_status`, `reviewer_id`, `comment`, `created_at`)
- `backups` (`id`, `filename`, `storage_path`, `size_bytes`, `sha256_checksum`, `includes_assets`, `app_version`, `verified_at`, `created_by`, `created_at`)
- `imported_artifacts` (`id`, `user_id`, `artifact_type` — `pcap_meta` | `nmap_xml`, `original_filename`, `parsed_summary_json`, `sha256_checksum`, `created_at`)

### 9. FTS5 Virtual Tables
- `search_index` (`USING fts5(entity_type, entity_id UNINDEXED, title, summary, body, tags, tokenize='unicode61')`) untuk pencarian cepat lintas lesson, glosarium, lab, soal, dan resource.
