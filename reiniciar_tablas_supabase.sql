-- ============================================================
-- Flormia Gift · reinicio de las tablas de Django en Supabase
-- Borra SOLO tablas de Django y de la app (auth_*, django_*, catalogo_*)
-- del esquema public. No toca otros esquemas ni tablas de Supabase.
-- ============================================================
DO $$
DECLARE
  r record;
BEGIN
  FOR r IN
    SELECT tablename
    FROM pg_tables
    WHERE schemaname = 'public'
      AND (tablename LIKE 'auth\_%' OR tablename LIKE 'django\_%' OR tablename LIKE 'catalogo\_%')
  LOOP
    EXECUTE format('DROP TABLE IF EXISTS public.%I CASCADE', r.tablename);
    RAISE NOTICE 'Tabla eliminada: %', r.tablename;
  END LOOP;
END $$;
