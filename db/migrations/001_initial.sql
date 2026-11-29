-- CoverageSignal only. Apply with python -m scripts.migrate_database.
CREATE TABLE coveragesignal.case_events (
	id VARCHAR(100) NOT NULL, 
	case_id VARCHAR(100), 
	kind VARCHAR(40) NOT NULL, 
	actor VARCHAR(40) NOT NULL, 
	timestamp TIMESTAMP WITH TIME ZONE NOT NULL, 
	payload JSONB NOT NULL, 
	PRIMARY KEY (id)
);

CREATE INDEX ix_coveragesignal_case_events_case_id ON coveragesignal.case_events (case_id);

CREATE INDEX ix_coveragesignal_case_events_kind ON coveragesignal.case_events (kind);

CREATE INDEX ix_coveragesignal_case_events_timestamp ON coveragesignal.case_events (timestamp);

CREATE TABLE coveragesignal.cases (
	id VARCHAR(100) NOT NULL, 
	beneficiary_id VARCHAR(100) NOT NULL, 
	beneficiary_name VARCHAR(200) NOT NULL, 
	renewal_due_date DATE NOT NULL, 
	renewal_status VARCHAR(50) NOT NULL, 
	assigned_caseworker VARCHAR(120) NOT NULL, 
	reference_date DATE NOT NULL, 
	seed_version VARCHAR(40) NOT NULL, 
	data JSONB NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT synthetic_case_id CHECK (id ~ '^CASE-[0-9]{3}$'), 
	UNIQUE (beneficiary_id)
);

CREATE INDEX ix_coveragesignal_cases_assigned_caseworker ON coveragesignal.cases (assigned_caseworker);

CREATE INDEX ix_coveragesignal_cases_renewal_due_date ON coveragesignal.cases (renewal_due_date);

CREATE INDEX ix_coveragesignal_cases_renewal_status ON coveragesignal.cases (renewal_status);

CREATE TABLE coveragesignal.policy_documents (
	id VARCHAR(100) NOT NULL, 
	title VARCHAR(300) NOT NULL, 
	pages JSONB NOT NULL, 
	content BYTEA, 
	fictional BOOLEAN NOT NULL, 
	PRIMARY KEY (id)
);

CREATE TABLE coveragesignal.rule_versions (
	rule_id VARCHAR(100) NOT NULL, 
	version INTEGER NOT NULL, 
	status VARCHAR(30) NOT NULL, 
	effective_date DATE NOT NULL, 
	data JSONB NOT NULL, 
	PRIMARY KEY (rule_id, version), 
	CONSTRAINT positive_rule_version CHECK (version > 0), 
	CONSTRAINT rule_status CHECK (status IN ('draft','needs_review','approved','rejected','superseded'))
);

CREATE UNIQUE INDEX one_approved_rule_version ON coveragesignal.rule_versions (rule_id) WHERE status = 'approved';

CREATE TABLE coveragesignal.assessments (
	id VARCHAR(100) NOT NULL, 
	case_id VARCHAR(100) NOT NULL, 
	evaluated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	data JSONB NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(case_id) REFERENCES coveragesignal.cases (id) ON DELETE CASCADE
);

CREATE INDEX ix_coveragesignal_assessments_case_id ON coveragesignal.assessments (case_id);

CREATE INDEX ix_coveragesignal_assessments_evaluated_at ON coveragesignal.assessments (evaluated_at);

CREATE TABLE coveragesignal.follow_up_tasks (
	id VARCHAR(100) NOT NULL, 
	case_id VARCHAR(100) NOT NULL, 
	title VARCHAR(2000) NOT NULL, 
	due_date DATE NOT NULL, 
	status VARCHAR(20) NOT NULL, 
	note TEXT, 
	completed_at TIMESTAMP WITH TIME ZONE, 
	PRIMARY KEY (id), 
	CONSTRAINT task_status CHECK (status IN ('Pending','Completed')), 
	FOREIGN KEY(case_id) REFERENCES coveragesignal.cases (id) ON DELETE CASCADE
);

CREATE INDEX ix_coveragesignal_follow_up_tasks_case_id ON coveragesignal.follow_up_tasks (case_id);

CREATE INDEX ix_coveragesignal_follow_up_tasks_due_date ON coveragesignal.follow_up_tasks (due_date);

CREATE INDEX ix_coveragesignal_follow_up_tasks_status ON coveragesignal.follow_up_tasks (status);
