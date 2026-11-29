-- Stage 3 metadata stays within the existing six application tables.
ALTER TABLE coveragesignal.policy_documents ADD COLUMN details jsonb NOT NULL DEFAULT '{}'::jsonb;
