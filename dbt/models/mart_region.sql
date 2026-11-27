select region, sum(n) as lignes, sum(total) as total from {{ ref('stg_bdef_agg') }} group by region
