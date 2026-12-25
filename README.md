# Approval Workflow Engine

Motor de fluxo de aprovacao em multiplos estagios sequenciais, cada um
exigindo um quorum de aprovacoes de um conjunto especifico de
aprovadores elegiveis — o tipo de fluxo usado para aprovar despesas,
mudancas de infraestrutura sensiveis ou releases de producao.

## Funcionalidades

- `ApprovalStage(nome, aprovadores_elegiveis, aprovacoes_necessarias)`:
  define um estagio do fluxo.
- `approve(aprovador_id)`: registra uma aprovacao no estagio atual;
  avanca automaticamente para o proximo estagio (ou conclui o workflow
  como `APPROVED`) quando o quorum do estagio e atingido.
- `reject(aprovador_id, motivo)`: rejeita o workflow inteiro
  imediatamente, de qualquer estagio.
- `current_stage_name()`, `status()`, `approvals_for_stage(nome)`:
  introspeccao do estado do fluxo.
- Levanta `IneligibleApproverError` (aprovador nao autorizado para o
  estagio atual), `AlreadyApprovedError` (mesmo aprovador aprovando duas
  vezes) e `WorkflowFinishedError` (acao apos o workflow ja ter sido
  concluido).

## Problema resolvido

Decisoes sensiveis (aprovar uma despesa grande, uma mudanca de
infraestrutura critica, um release de producao) frequentemente exigem
multiplos niveis de revisao em sequencia — por exemplo, o gerente
direto primeiro, depois o financeiro, depois a diretoria — e cada nivel
pode exigir mais de uma pessoa concordando (quorum), nao apenas uma.
Implementar essa logica manualmente em cada fluxo de negocio e repetitivo
e propenso a erros (ex: esquecer de verificar se o aprovador e
realmente elegivel para aquele estagio especifico, ou permitir que a
mesma pessoa conte duas vezes no quorum). Este motor centraliza essa
logica: cada estagio tem seu proprio conjunto de aprovadores elegiveis e
quorum, o avanco entre estagios e automatico, e uma rejeicao em
QUALQUER estagio interrompe o fluxo inteiro imediatamente, sem exigir
que os estagios restantes sejam avaliados.

## Arquitetura

- `src/approval_workflow/workflow.py` — `ApprovalWorkflow`: mantem o
  indice do estagio atual e, para cada estagio, um `_StageState` com o
  conjunto de aprovadores que ja aprovaram; `approve()` so avanca o
  estagio quando `len(approvals) >= required_approvals`.

## Instalacao

```powershell
pip install -r requirements.txt
```

## Uso

```python
from approval_workflow.workflow import ApprovalWorkflow, ApprovalStage

workflow = ApprovalWorkflow(stages=[
    ApprovalStage(name="gerente", eligible_approvers={"ana", "bruno"}, required_approvals=1),
    ApprovalStage(name="financeiro", eligible_approvers={"carla", "daniel"}, required_approvals=2),
])

workflow.approve("ana")      # estagio "gerente" completo, avanca para "financeiro"
workflow.approve("carla")    # 1 de 2 no financeiro
workflow.approve("daniel")   # 2 de 2, workflow aprovado

if workflow.is_approved():
    executar_acao_aprovada()
```

## Testes

```powershell
pytest -v
```

13 testes cobrindo aprovacao de estagio unico, avanco entre estagios,
conclusao apenas apos todos os estagios atingirem quorum, rejeicao
interrompendo o fluxo imediatamente, aprovador inelegivel (para aprovar
e para rejeitar), aprovacao duplicada do mesmo aprovador, acao apos
workflow finalizado e validacao dos parametros de construcao.

## Limitacoes conhecidas

- Nao implementa delegacao de aprovacao (um aprovador designar outra
  pessoa para aprovar em seu lugar) nem prazos de expiracao por estagio.
- Estado mantido em memoria de processo unico; um sistema de aprovacoes
  real precisaria persistir o estado do workflow entre reinicios do
  processo.

## Licenca

MIT
