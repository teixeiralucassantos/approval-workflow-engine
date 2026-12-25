import pytest

from approval_workflow.workflow import (
    ApprovalWorkflow,
    ApprovalStage,
    WorkflowStatus,
    IneligibleApproverError,
    AlreadyApprovedError,
    WorkflowFinishedError,
)


def make_single_stage_workflow():
    return ApprovalWorkflow(
        stages=[ApprovalStage(name="gerente", eligible_approvers={"ana", "bruno"}, required_approvals=1)]
    )


def make_two_stage_workflow():
    return ApprovalWorkflow(
        stages=[
            ApprovalStage(name="gerente", eligible_approvers={"ana", "bruno"}, required_approvals=1),
            ApprovalStage(name="financeiro", eligible_approvers={"carla", "daniel"}, required_approvals=2),
        ]
    )


def test_single_approval_meeting_quorum_approves_single_stage_workflow():
    workflow = make_single_stage_workflow()
    workflow.approve("ana")
    assert workflow.is_approved()
    assert workflow.status() == WorkflowStatus.APPROVED


def test_workflow_starts_pending_at_first_stage():
    workflow = make_two_stage_workflow()
    assert workflow.status() == WorkflowStatus.PENDING
    assert workflow.current_stage_name() == "gerente"


def test_approving_first_stage_advances_to_second_stage():
    workflow = make_two_stage_workflow()
    workflow.approve("ana")
    assert workflow.current_stage_name() == "financeiro"
    assert workflow.status() == WorkflowStatus.PENDING


def test_workflow_approved_only_after_all_stages_meet_quorum():
    workflow = make_two_stage_workflow()
    workflow.approve("ana")  # gerente, 1 de 1
    workflow.approve("carla")  # financeiro, 1 de 2
    assert workflow.status() == WorkflowStatus.PENDING

    workflow.approve("daniel")  # financeiro, 2 de 2
    assert workflow.is_approved()


def test_rejection_at_any_stage_halts_workflow_immediately():
    workflow = make_two_stage_workflow()
    workflow.approve("ana")
    workflow.reject("carla", reason="orcamento insuficiente")

    assert workflow.is_rejected()
    assert workflow.rejection_reason() == "orcamento insuficiente"


def test_ineligible_approver_cannot_approve():
    workflow = make_single_stage_workflow()
    with pytest.raises(IneligibleApproverError):
        workflow.approve("usuario-nao-elegivel")


def test_ineligible_approver_cannot_reject():
    workflow = make_single_stage_workflow()
    with pytest.raises(IneligibleApproverError):
        workflow.reject("usuario-nao-elegivel")


def test_duplicate_approval_from_same_approver_raises():
    workflow = ApprovalWorkflow(
        stages=[ApprovalStage(name="financeiro", eligible_approvers={"carla", "daniel"}, required_approvals=2)]
    )
    workflow.approve("carla")
    with pytest.raises(AlreadyApprovedError):
        workflow.approve("carla")


def test_acting_on_finished_workflow_raises():
    workflow = make_single_stage_workflow()
    workflow.approve("ana")
    with pytest.raises(WorkflowFinishedError):
        workflow.approve("bruno")
    with pytest.raises(WorkflowFinishedError):
        workflow.reject("bruno")


def test_approvals_for_stage_tracks_who_approved():
    workflow = make_two_stage_workflow()
    workflow.approve("ana")
    workflow.approve("carla")
    assert workflow.approvals_for_stage("financeiro") == {"carla"}


def test_invalid_required_approvals_raises():
    with pytest.raises(ValueError):
        ApprovalStage(name="x", eligible_approvers={"a"}, required_approvals=0)


def test_required_approvals_exceeding_eligible_count_raises():
    with pytest.raises(ValueError):
        ApprovalStage(name="x", eligible_approvers={"a", "b"}, required_approvals=3)


def test_empty_stages_list_raises():
    with pytest.raises(ValueError):
        ApprovalWorkflow(stages=[])
