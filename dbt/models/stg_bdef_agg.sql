select region, lot_date, n, total from {{ source('raw', 'bdef_agg') }}
