---
tipo: paper-tecnico
disciplina: ciencia-de-dados   # ou engenharia
projeto:
audiencia: tecnica
status: rascunho               # rascunho | em-revisao | vigente | superseded
substitui:
autor:
revisores:
data:
adrs_relacionadas: []
---

# [DD.MM.AAAA] {Titulo}

## 1. Problema
O que nao funciona hoje, e por que a solucao existente nao cobre.

## 2. Escopo
### 2.1 Visao geral da solucao
### 2.2 O que esta fora do escopo
Explicito. Um paper que nao delimita o que nao faz sera cobrado por isso.

## 3. Funcao objetivo
Separar modelo (descreve comportamento) de funcao objetivo (toma decisao).
Toda formula acompanhada de leitura em linguagem natural.

## 4. Modelo
### 4.1 Especificacao
### 4.2 Estimacao
### 4.3 Identificacao
O que e causal, o que e correlacional, e por que.

## 5. Dados
Grao, janela temporal, filtros aplicados, volumetria.
Grao canonico da squad, quando houver: `squads/<squad>/regras.md`.

## 6. Validacao
### 6.1 Premissas criticas e como foram testadas
### 6.2 Resultados

## 7. Limitacoes
Especificas, nao genericas. Uma limitacao que serviria a qualquer paper nao serve a este.

## 8. Reproducao
Notebook, branch, commit, parametros.

## 9. Decisoes registradas
Referencia aos ADRs. Nao reexplicar aqui o que ja esta
decidido em decisions/ ou em squads/<squad>/decisions/.

## 10. Referencias
