-- Review/apply separately after migrations. Not part of automatic migrations.
-- First create a dedicated LOGIN role named coveragesignal_runtime using your
-- database administration tool; set its password privately, never in this file.
-- Only CoverageSignal schema privileges are granted. No public/risk tables touched.
GRANT USAGE ON SCHEMA coveragesignal TO coveragesignal_runtime;
GRANT SELECT, UPDATE ON coveragesignal.cases TO coveragesignal_runtime;
GRANT SELECT, INSERT, UPDATE ON coveragesignal.follow_up_tasks TO coveragesignal_runtime;
GRANT SELECT, INSERT ON coveragesignal.case_events TO coveragesignal_runtime;
GRANT SELECT, INSERT ON coveragesignal.policy_documents TO coveragesignal_runtime;
GRANT SELECT, INSERT, UPDATE ON coveragesignal.rule_versions TO coveragesignal_runtime;
GRANT SELECT, INSERT ON coveragesignal.assessments TO coveragesignal_runtime;
GRANT SELECT ON coveragesignal._migrations TO coveragesignal_runtime;
-- This role intentionally cannot migrate, reset data, rewrite events/audits,
-- alter policy sources, or delete assessment history. Render reset is disabled.
-- Use separate migration-owner credentials for explicit migrations and seeding.
