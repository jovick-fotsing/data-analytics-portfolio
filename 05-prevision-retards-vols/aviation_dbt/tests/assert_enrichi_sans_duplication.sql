with comptes as (

    select
        (select count(*) from {{ ref('fait_vols') }})         as n_source,
        (select count(*) from {{ ref('fait_vols_enrichi') }}) as n_enrichi

)

select *
from comptes
where n_source != n_enrichi