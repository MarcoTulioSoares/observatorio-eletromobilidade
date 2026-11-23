*==============================================================================
* TCC 2 - Reestimação com o painel gerado pelo sistema de dados (pipeline)
* Autor: Marco Tulio Soares de Deus
*
* Diferença em relação a reestimar_recarga_alinhada.do:
*   aquele arquivo precisa do .dta da versão 2 do artigo e faz merge com um CSV.
*   Este usa só o painel_estado_ano.dta gerado pelo pipeline
*   (observatorio-eletromobilidade/dados/final), que já tem a recarga alinhada
*   por UF e ano. Não precisa de nenhum outro arquivo.
*
* Atenção: o PIB per capita do painel ainda mistura nível (2018-2021) e
*   logaritmo (2022-2024), porque vem da mesma base usada no artigo. Por isso o
*   modelo sem PIB (seção 5.3) é a verificação mais limpa.
*
* Como usar:
*   1. Coloque painel_estado_ano.dta na mesma pasta deste .do.
*   2. Rode este .do inteiro (Ctrl+D) e envie o arquivo reestimacao_pipeline.log.
*==============================================================================

version 16
capture log close
log using "reestimacao_pipeline.log", replace text

foreach p in xtscc xtoverid xttest3 xtserial ivreg2 ranktest {
    capture which `p'
    if _rc ssc install `p', replace
}

use "painel_estado_ano.dta", clear
keep if inrange(ano, 2018, 2024)

* Nomes curtos usados nas tabelas
rename dens_rec_100km2     dens_recarga
rename lag_dens_rec_100km2 lag_dens_recarga
rename lnrazao_custo       lnrazao

*------------------------------------------------------------------------------
* 0. Conferências da base
*------------------------------------------------------------------------------
isid id ano
display as text _n "=== Recarga: anos com valor (deve ser 2021-2024) ==="
tab ano if !missing(dens_recarga)
display as text "Conferência DF: 2021 = 0,64 | 2022 = 2,36 | 2023 = 4,22 | 2024 = 15,07"
list sigla ano dens_recarga lag_dens_recarga if sigla == "DF", noobs
display as text _n "=== PIB per capita: nível até 2021, logaritmo depois (defeito conhecido) ==="
tabstat pib_pc, by(ano) stat(mean min max)

*------------------------------------------------------------------------------
* 1. Modelo principal: efeitos fixos de UF e de ano
*------------------------------------------------------------------------------
xtset id ano

xtreg mktsves dipva lnpib_pc lnrazao dens_recarga i.ano, fe vce(cluster id)
estimates store fe_cluster
generate byte amostra = e(sample)
tab ano if amostra

xtscc mktsves dipva lnpib_pc lnrazao dens_recarga i.ano, fe lag(2)
estimates store fe_dk

*------------------------------------------------------------------------------
* 2. Descritivas na amostra de estimação
*------------------------------------------------------------------------------
xtsum mktsves pib_pc razao_custo dens_recarga if amostra

*------------------------------------------------------------------------------
* 3. Testes de especificação (mesma amostra)
*------------------------------------------------------------------------------
xtreg mktsves dipva lnpib_pc lnrazao dens_recarga i.ano if amostra, fe
estimates store fe_plain
xtreg mktsves dipva lnpib_pc lnrazao dens_recarga i.ano if amostra, re
estimates store re_plain
xttest0
hausman fe_plain re_plain

levelsof ano if amostra, local(anos)
local primeiro : word 1 of `anos'
local dums
foreach a of local anos {
    if `a' != `primeiro' {
        generate byte d_`a' = (ano == `a')
        local dums `dums' d_`a'
    }
}
xtreg mktsves dipva lnpib_pc lnrazao dens_recarga `dums' if amostra, re vce(cluster id)
xtoverid

quietly xtreg mktsves dipva lnpib_pc lnrazao dens_recarga `dums' if amostra, fe
xttest3
xtserial mktsves dipva lnpib_pc lnrazao dens_recarga `dums' if amostra

*------------------------------------------------------------------------------
* 4. Robustez (mesmas colunas da Tabela de robustez do TCC 2)
*------------------------------------------------------------------------------
* 4.1 Sem PIB
xtreg mktsves dipva lnrazao dens_recarga i.ano, fe vce(cluster id)
estimates store fe_sempib

* 4.2 Recarga defasada, sem PIB (2022-2024)
xtreg mktsves dipva lnrazao lag_dens_recarga i.ano, fe vce(cluster id)
estimates store fe_lag

* 4.3 Sem recarga, 2018-2024
xtreg mktsves dipva lnpib_pc lnrazao i.ano, fe vce(cluster id)
estimates store fe_semrec

*------------------------------------------------------------------------------
* 5. Quadro-resumo
*------------------------------------------------------------------------------
estimates table fe_cluster fe_dk fe_sempib fe_lag fe_semrec, ///
    keep(dipva lnpib_pc lnrazao dens_recarga lag_dens_recarga) ///
    b(%9.5f) se(%9.5f) p(%9.3f) stats(N r2_w) title("Modelos de efeitos fixos - painel do pipeline")

log close
