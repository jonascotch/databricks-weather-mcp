CREATE TABLE IF NOT EXISTS public.weather_interactions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    question TEXT NOT NULL CHECK (btrim(question) <> ''),
    location_name TEXT,
    capabilities TEXT[] NOT NULL DEFAULT ARRAY[]::TEXT[],
    outcome TEXT NOT NULL CHECK (outcome IN ('success', 'failure')),
    answer TEXT,
    expires_at TIMESTAMPTZ NOT NULL
);

CREATE OR REPLACE FUNCTION public.set_weather_interaction_expiry()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    NEW.expires_at :=
        ((NEW.created_at AT TIME ZONE 'UTC') + INTERVAL '30 days') AT TIME ZONE 'UTC';
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS weather_interactions_set_expiry
    ON public.weather_interactions;

CREATE TRIGGER weather_interactions_set_expiry
BEFORE INSERT OR UPDATE ON public.weather_interactions
FOR EACH ROW
EXECUTE FUNCTION public.set_weather_interaction_expiry();

CREATE INDEX IF NOT EXISTS weather_interactions_created_at_idx
    ON public.weather_interactions (created_at DESC, id DESC);
