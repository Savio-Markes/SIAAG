SELECT
    table_name,
    column_name,
    data_type
FROM information_schema.columns
WHERE table_schema = 'public'
  AND (
      (table_name IN ('usuarios', 'animais', 'produtos')
       AND column_name IN ('ativo', 'controla_lote_validade'))
  )
ORDER BY table_name, column_name;