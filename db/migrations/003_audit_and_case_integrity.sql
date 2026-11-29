-- CoverageSignal-only integrity and append-only audit enforcement.
ALTER TABLE coveragesignal.cases ADD CONSTRAINT renewal_status_allowed
    CHECK (renewal_status IN ('Identified','In progress','Awaiting beneficiary','Documents received','In review','Submitted to agency','Outcome recorded'));
ALTER TABLE coveragesignal.cases ADD CONSTRAINT case_data_object CHECK (jsonb_typeof(data) = 'object');
ALTER TABLE coveragesignal.follow_up_tasks ADD CONSTRAINT task_title_nonblank CHECK (length(btrim(title)) > 0);
CREATE INDEX case_events_case_kind_time ON coveragesignal.case_events (case_id, kind, timestamp DESC);
CREATE INDEX assessments_case_time ON coveragesignal.assessments (case_id, evaluated_at DESC);

CREATE FUNCTION coveragesignal.reject_audit_mutation() RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog AS $$
BEGIN
    IF OLD.kind = 'audit' OR (TG_OP = 'UPDATE' AND NEW.kind = 'audit') THEN
        RAISE EXCEPTION 'CoverageSignal audit records are append-only' USING ERRCODE = '23514';
    END IF;
    IF TG_OP = 'DELETE' THEN
        RETURN OLD;
    END IF;
    RETURN NEW;
END;
$$;
CREATE TRIGGER audit_append_only BEFORE UPDATE OR DELETE ON coveragesignal.case_events
FOR EACH ROW EXECUTE FUNCTION coveragesignal.reject_audit_mutation();
