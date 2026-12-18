-- Recuperação de senha por e-mail.
-- Execute esta migração no banco Supabase antes de utilizar o fluxo.

CREATE TABLE IF NOT EXISTS public.password_reset_tokens (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id INTEGER NOT NULL
        REFERENCES public.usuarios(id) ON DELETE CASCADE,
    token_hash VARCHAR(64) NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL,
    attempts INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    used_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_password_reset_user
    ON public.password_reset_tokens(user_id);

CREATE INDEX IF NOT EXISTS idx_password_reset_created
    ON public.password_reset_tokens(created_at);
