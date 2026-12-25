from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional, Set


class WorkflowStatus(Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class IneligibleApproverError(Exception):
    pass


class AlreadyApprovedError(Exception):
    pass


class WorkflowFinishedError(Exception):
    pass


@dataclass
class ApprovalStage:
    name: str
    eligible_approvers: Set[str]
    required_approvals: int

    def __post_init__(self):
        if self.required_approvals < 1:
            raise ValueError("required_approvals deve ser pelo menos 1")
        if self.required_approvals > len(self.eligible_approvers):
            raise ValueError("required_approvals nao pode exceder o numero de aprovadores elegiveis")


@dataclass
class _StageState:
    approvals: Set[str] = field(default_factory=set)


class ApprovalWorkflow:
    """Motor de fluxo de aprovacao em multiplos estagios sequenciais,
    cada um exigindo um quorum de aprovacoes de um conjunto especifico
    de aprovadores elegiveis -- o tipo de fluxo usado para aprovar
    despesas, mudancas de infraestrutura sensiveis ou releases de
    producao, onde diferentes niveis de revisao (ex: gerente direto,
    depois financeiro, depois diretoria) precisam concordar em sequencia,
    e qualquer rejeicao em qualquer estagio interrompe o fluxo inteiro
    imediatamente.

    Um estagio so avanca para o proximo quando o numero de aprovacoes
    DISTINTAS de aprovadores elegiveis para aquele estagio atinge
    `required_approvals` -- um mesmo aprovador aprovando duas vezes nao
    conta em dobro. Uma rejeicao em qualquer estagio, de qualquer
    aprovador elegivel para aquele estagio, encerra o workflow inteiro
    como `REJECTED`, independente de quantas aprovacoes ja houvesse
    acumulado.
    """

    def __init__(self, stages: List[ApprovalStage]):
        if not stages:
            raise ValueError("e necessario pelo menos um estagio")
        self._stages = stages
        self._stage_states = [_StageState() for _ in stages]
        self._current_stage_index = 0
        self._status = WorkflowStatus.PENDING
        self._rejection_reason: Optional[str] = None

    def status(self) -> WorkflowStatus:
        return self._status

    def current_stage_name(self) -> Optional[str]:
        if self._status != WorkflowStatus.PENDING:
            return None
        return self._stages[self._current_stage_index].name

    def _ensure_pending(self) -> None:
        if self._status != WorkflowStatus.PENDING:
            raise WorkflowFinishedError(f"o workflow ja foi finalizado com status '{self._status.value}'")

    def _current_stage(self) -> ApprovalStage:
        return self._stages[self._current_stage_index]

    def _ensure_eligible(self, approver_id: str) -> None:
        stage = self._current_stage()
        if approver_id not in stage.eligible_approvers:
            raise IneligibleApproverError(
                f"'{approver_id}' nao e um aprovador elegivel para o estagio '{stage.name}'"
            )

    def approve(self, approver_id: str) -> None:
        self._ensure_pending()
        self._ensure_eligible(approver_id)

        stage_state = self._stage_states[self._current_stage_index]
        if approver_id in stage_state.approvals:
            raise AlreadyApprovedError(f"'{approver_id}' ja aprovou este estagio")

        stage_state.approvals.add(approver_id)

        if len(stage_state.approvals) >= self._current_stage().required_approvals:
            self._advance_stage()

    def _advance_stage(self) -> None:
        is_last_stage = self._current_stage_index == len(self._stages) - 1
        if is_last_stage:
            self._status = WorkflowStatus.APPROVED
        else:
            self._current_stage_index += 1

    def reject(self, approver_id: str, reason: str = "") -> None:
        self._ensure_pending()
        self._ensure_eligible(approver_id)
        self._status = WorkflowStatus.REJECTED
        self._rejection_reason = reason

    def rejection_reason(self) -> Optional[str]:
        return self._rejection_reason

    def approvals_for_stage(self, stage_name: str) -> Set[str]:
        for stage, state in zip(self._stages, self._stage_states):
            if stage.name == stage_name:
                return set(state.approvals)
        raise ValueError(f"estagio desconhecido: '{stage_name}'")

    def is_approved(self) -> bool:
        return self._status == WorkflowStatus.APPROVED

    def is_rejected(self) -> bool:
        return self._status == WorkflowStatus.REJECTED
