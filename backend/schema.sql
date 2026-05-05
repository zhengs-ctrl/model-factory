-- ModelFactory 数据库初始化脚本
-- 执行: docker exec mf-postgres psql -U postgres -d model_factory -f schema.sql

-- 创建 users 表
CREATE TABLE IF NOT EXISTS users (
    id BIGSERIAL PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    email VARCHAR(100) NOT NULL UNIQUE,
    hashed_password VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'project_manager',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    last_login_at TIMESTAMP
);

CREATE INDEX IF IF NOT EXISTS idx_users_username ON users(username);
CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);

-- 创建 projects projects 表
CREATE TABLE IF NOT EXISTS projects (
    id BIGSERIAL PRIMARY KEY,
    name VARCHAR(200) NOT NULL UNIQUE,
    description TEXT,
    task_type VARCHAR(50) NOT NULL DEFAULT 'Detection',
    categories JSONB NOT NULL DEFAULT '[]',
    status VARCHAR(20) NOT NULL DEFAULT 'active',
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_projects_status ON projects(status);
CREATE INDEX IF NOT EXISTS idx_projects_created ON projects(created_at DESC);

-- 创建 datasets 表
CREATE TABLE IF NOT EXISTS datasets (
    id BIGSERIAL PRIMARY KEY,
    project_id BIGINT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    current_version_id BIGINT,
    total_images INT NOT NULL DEFAULT 0,
    train_images INT NOT NULL DEFAULT 0,
    val_images INT NOT NULL DEFAULT 0,
    total_annotations INT NOT NULL DEFAULT 0,
    img_min_w INT DEFAULT 0,
    img_max_w INT DEFAULT 0,
    img_avg_w INT DEFAULT 0,
    img_min_h INT DEFAULT 0,
    img_max_h INT DEFAULT 0,
    img_avg_h INT DEFAULT 0,
    class_distribution JSONB DEFAULT '{}',
    bbox_size_distribution JSONB DEFAULT '{}',
    quality_report JSONB DEFAULT '{}',
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_datasets_project ON datasets(project_id);
CREATE INDEX IF NOT EXISTS idx_datasets_created ON datasets(created_at DESC);

-- 创建 dataset_versions 表
CREATE TABLE IF NOT EXISTS dataset_versions (
    id BIGSERIAL PRIMARY KEY,
    dataset_id BIGINT NOT NULL REFERENCES datasets(id) ON DELETE CASCADE,
    version VARCHAR(20) NOT NULL,
    path VARCHAR(500) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'valid',
    data_yaml_path VARCHAR(500),
    images_train_path VARCHAR(500),
    images_val_path VARCHAR(500),
    labels_train_path VARCHAR(500),
    labels_val_path VARCHAR(500),
    size_bytes BIGINT DEFAULT 0,
    file_count INT DEFAULT 0,
    checksum VARCHAR(64),
    upload_started_at TIMESTAMP,
    upload_finished_at TIMESTAMP,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_dataset_version UNIQUE (dataset_id, version)
);

CREATE INDEX IF NOT EXISTS idx_dataset_versions_dataset ON dataset_versions(dataset_id);
CREATE INDEX IF NOT EXISTS idx_dataset_versions_created ON dataset_versions(created_at DESC);

-- 创建 experiments 表
CREATE TABLE IF NOT EXISTS experiments (
    id BIGSERIAL PRIMARY KEY,
    project_id BIGINT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    dataset_version_id BIGINT NOT NULL REFERENCES dataset_versions(id) ON DELETE CASCADE,
    exp_no VARCHAR(20) NOT NULL,
    phase INT NOT NULL DEFAULT 1,
    phase_name VARCHAR(50) NOT NULL DEFAULT 'Phase 1: Baseline',
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    kept BOOLEAN NOT NULL DEFAULT FALSE,
    map50 FLOAT,
    map50_95 FLOAT,
    precision FLOAT,
    recall FLOAT,
    f1 FLOAT,
    per_class_ap JSONB DEFAULT '{}',
    base_model VARCHAR(50),
    epochs INT,
    imgsz INT,
    batch INT,
    lr0 FLOAT,
    optimizer VARCHAR(20),
    mosaic FLOAT,
    mixup FLOAT,
    train_duration_sec INT,
    gpu_mem_peak_mb INT,
    gpu_util_avg FLOAT,
    train_py TEXT,
    code_diff TEXT,
    change_description TEXT,
    seed INT NOT NULL DEFAULT 42,
    log_path VARCHAR(500),
    error_message TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    started_at TIMESTAMP,
    finished_at TIMESTAMP,
    CONSTRAINT uq_project_exp UNIQUE (project_id, exp_no)
);

CREATE INDEX IF NOT EXISTS idx_experiments_project ON experiments(project_id);
CREATE INDEX IF NOT EXISTS idx_experiments_dataset ON experiments(dataset_version_id);
CREATE INDEX IF NOT EXISTS idx_experiments_phase ON experiments(project_id, phase);
CREATE INDEX IF NOT EXISTS idx_experiments_kept ON experiments(project_id, kept);
CREATE INDEX IF NOT EXISTS idx_experiments_map50 ON experiments(project_id, map50 DESC);
CREATE INDEX IF NOT EXISTS idx_experiments_created ON experiments(created_at DESC);

-- 创建 models 表
CREATE TABLE IF NOT EXISTS models (
    id BIGSERIAL PRIMARY KEY,
    project_id BIGINT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    experiment_id BIGINT NOT NULL REFERENCES experiments(id) ON DELETE CASCADE,
    version VARCHAR(50) NOT NULL,
    base_model VARCHAR(50) NOT NULL,
    map50 FLOAT NOT NULL,
    map50_95 FLOAT,
    path_pt VARCHAR(500) NOT NULL,
    path_onnx VARCHAR(500),
    size_bytes BIGINT NOT NULL DEFAULT 0,
    tags JSONB DEFAULT '[]',
    status VARCHAR(20) NOT NULL DEFAULT 'testing',
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_models_project ON models(project_id);
CREATE INDEX IF NOT EXISTS idx_models_experiment ON models(experiment_id);
CREATE INDEX IF NOT EXISTS idx_models_map50 ON models(project_id, map50 DESC);
CREATE INDEX IF NOT EXISTS idx_models_created ON models(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_models_tags ON models USING GIN(tags);

-- 创建 train_jobs 表
CREATE TABLE IF NOT EXISTS train_jobs (
    id BIGSERIAL PRIMARY KEY,
    experiment_id BIGINT NOT NULL REFERENCES experiments(id) ON DELETE CASCADE,
    status VARCHAR(20) NOT NULL DEFAULT 'queued',
    worker_id VARCHAR(100),
    gpu_id INT,
    pid INT,
    celery_task_id VARCHAR(100),
    retry_count INT NOT NULL DEFAULT 0,
    max_retries INT NOT NULL DEFAULT 3,
    started_at TIMESTAMP,
    finished_at TIMESTAMP,
    heartbeat_at TIMESTAMP,
    log_path VARCHAR(500),
    error_message TEXT
);

CREATE INDEX IF NOT EXISTS idx_train_jobs_exp ON train_jobs(experiment_id);
CREATE INDEX IF NOT EXISTS idx_train_jobs_status ON train_jobs(status);
CREATE INDEX IF NOT EXISTS idx_train_jobs_gpu ON train_jobs(gpu_id);
CREATE INDEX IF NOT EXISTS idx_train_jobs_heartbeat ON train_jobs(heartbeat_at);

-- 创建 agent_runs 表
CREATE TABLE IF NOT EXISTS agent_runs (
    id BIGSERIAL PRIMARY KEY,
    project_id BIGINT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    status VARCHAR(20) NOT NULL DEFAULT 'running',
    current_phase INT NOT NULL DEFAULT 1,
    total_iterations INT NOT NULL DEFAULT 100,
    completed_iterations INT NOT NULL DEFAULT 0,
    best_map50 FLOAT NOT NULL DEFAULT 0,
    llm_tokens_used BIGINT NOT NULL DEFAULT 0,
    llm_cost DECIMAL(10, 4) NOT NULL DEFAULT 0,
    started_at TIMESTAMP NOT NULL DEFAULT NOW(),
    finished_at TIMESTAMP,
    config JSONB NOT NULL DEFAULT '{}',
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_agent_runs_project ON agent_runs(project_id);
CREATE INDEX IF NOT EXISTS idx_agent_runs_status ON agent_runs(status);
CREATE INDEX IF NOT EXISTS idx_agent_runs_created ON agent_runs(created_at DESC);

-- 创建 program_md 表
CREATE TABLE IF NOT EXISTS program_md (
    id BIGSERIAL PRIMARY KEY,
    project_id BIGINT NOT NULL UNIQUE REFERENCES projects(id) ON DELETE CASCADE,
    content TEXT NOT NULL,
    version INT NOT NULL DEFAULT 1,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);

-- 创建 audit_logs 表
CREATE TABLE IF NOT EXISTS audit_logs (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT REFERENCES users(id) ON DELETE SET NULL,
    action VARCHAR(50) NOT NULL,
    resource_type VARCHAR(50) NOT NULL,
    resource_id BIGINT,
    details JSONB DEFAULT '{}',
    ip_address INET,
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_audit_logs_user ON audit_logs(user_id);
CREATE INDEX IF NOT EXISTS idx_audit_logs_resource ON audit_logs(resource_type, resource_id);
CREATE INDEX IF NOT EXISTS idx_audit_logs_created ON audit_logs(created_at DESC);

-- 创建 results_tsv 表
CREATE TABLE IF NOT EXISTS results_tsv (
    id BIGSERIAL PRIMARY KEY,
    project_id BIGINT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    exp_no VARCHAR(20) NOT NULL,
    phase INT NOT NULL,
    kept BOOLEAN NOT NULL DEFAULT FALSE,
    map50 FLOAT NOT NULL,
    config JSONB NOT NULL DEFAULT '{}',
    metrics JSONB NOT NULL DEFAULT '{}',
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_project_exp_tsv UNIQUE (project_id, exp_no)
);

CREATE INDEX IF NOT EXISTS idx_results_tsv_project ON results_tsv(project_id, created_at ASC);
CREATE INDEX IF NOT EXISTS idx_results_tsv_kept ON results_tsv(project_id, kept, map50 DESC);

SELECT 'All tables created successfully' AS status;
