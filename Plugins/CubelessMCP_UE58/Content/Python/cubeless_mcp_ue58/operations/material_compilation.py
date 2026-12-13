"""One journal for original Material Compile/Save3, with native phase authority.

Material shader completion and Function Update/selected-save completion use
separate native criteria. SDK-global Function fanout and shader completion are
not inferred from the original legacy True defaults. A real save precedes later failure.
No Python second save, blocking finish, writer polling or automatic resubmit.
"""
import copy
import hashlib
import json
import os
import time
import uuid
import unreal
from cubeless_mcp_ue58.registration.async_interop_toolset import CubelessPythonAsyncOperationResult
from cubeless_mcp_ue58.registration.results import reflected_result

from cubeless_mcp_ue58.compatibility.ue58 import material_compilation as api
from . import state
from .state import OperationError


def _text(value, name, maximum, nonempty=False):
    if type(value) is not str or "\x00" in value or (nonempty and not value) or len(value.encode("utf-16-le")) // 2 > maximum:
        raise OperationError("material_compilation_input_invalid", name + " requires bounded original non-null text")
    return value


def _arguments(material_path, graph_type, save):
    if type(save) is not bool:
        raise OperationError("material_compilation_input_invalid", "save must be the original boolean")
    return {"material_path": _text(material_path, "material_path", 2048, True),
        "graph_type": _text(graph_type, "graph_type", 64), "save": save}


def _context(result, arguments):
    result["data"].update(operation=api.BINDINGS[0], requested_arguments=copy.deepcopy(arguments),
        caller_compile_requested=True, caller_save_requested=arguments.get("save"),
        public_input_representation="original three behavior fields; native shared Material name/package/object resolution",
        Python_explicit_asset_load_calls=0, Python_explicit_compile_calls=0, Python_explicit_save_calls=0,
        native_compile_save_authority="actual native typed flags, phase-scoped compile statuses and ordered save_calls",
        shader_completion_scope="Material current-resource criterion or explicit Function Update/selected-save criterion; no Function shader or whole-fanout proof",
        read_only_pending_observer="existing analyze_material_graph.ue58_compile_observation; do not resubmit this writer to poll",
        original_RecompileMaterial_wait_streaming_equivalent=False, whole_Function_fanout_verified=False,
        library_cdo_before_native_entry_independently_observed=False, all_implicit_Engine_effects_measured=False,
        automatic_action_retry=False, cold_or_packaged_render_verified=False, full_original_material_pipeline_parity=False)


def _function_update_completed(native):
    data=native["data"]
    return (data.get("graph_type")=="function" and native["compiled"] is None
        and data.get("function_completion_criterion")=="function_update_and_selected_save_returned"
        and data.get("function_shader_completion_observed") is False)

def _native_completion_criterion_passed(native):
    data=native["data"]
    if data.get("graph_type")=="function" or "function_completion_criterion" in data or "function_shader_completion_observed" in data:
        return _function_update_completed(native)
    return native["compiled"] is True

def _apply_native(result, arguments, native):
    result["data"].update(copy.deepcopy(native["data"]))
    known = native["change_state_known"]
    result["data"].update(native_result=copy.deepcopy(native), native_raw_result=native.get("_raw_native_json"),
        native_outcome={key: copy.deepcopy(value) for key, value in native.items() if key not in ("data", "_raw_native_json")},
        native_result_returned=True, native_mutation_attempted=native["mutation_attempted"],
        mutation_state_unknown=not known, mutation_performed=native.get("changed") if known else None,
        mutation_observation_scope="typed native bounded selected target state; SDK-global Function fanout and shader completion remain separately unverified")
    _context(result, arguments)
    result["compile"].update(requested=native["compile_requested"], attempted=native["compile_attempted"],
        compiled=native["compiled"], status="native_function_update_and_selected_save_returned_shader_completion_unobserved" if _function_update_completed(native) else "native_returned_current_resource_verified" if native["compiled"] is True else (
            "native_returned_current_resource_failed" if native["compiled"] is False else "native_returned_completion_unverified"))
    result["save"].update(requested=native["save_requested"], attempted=native["save_attempted"], saved=native["saved"],
        status="native_returned_saved" if native["saved"] else (
            "native_returned_attempted_not_saved" if native["save_attempted"] else "native_returned_not_attempted"))
    no_work = known and native["changed"] is False and not native["mutation_attempted"] and not native["compile_attempted"] and not native["save_attempted"]
    result["changes"] = [] if no_work else [{"kind": api.BINDINGS[0],
        "asset_path": native["data"].get("material", arguments["material_path"]),
        "attempted": native["mutation_attempted"], "change_state_known": known,
        "changed": native.get("changed") if known else None, "postcondition_passed": native["postcondition_passed"]}]
    result["validation"].update(status="returned_native_material_compilation",
        native_postcondition_passed=native["postcondition_passed"], disk_reload="not_run",
        whole_original_wait_streaming_contract="not_run", whole_Function_fanout="not_run", render_or_cook="not_run")
    result["stage"] = "returned_material_compilation_operation"


def _run_action(result, arguments, checkpoint_callback=None):
    _context(result, arguments)
    callback = checkpoint_callback or state.checkpoint
    result["data"].update(native_dispatched=False, native_result_returned=False, native_mutation_attempted=False,
        mutation_performed=False, mutation_state_unknown=False)
    result["compile"].update(requested=True, attempted=False, compiled=None, status="intent_prepared_not_dispatched")
    result["save"].update(requested=arguments["save"], attempted=False, saved=False, status="intent_prepared_not_dispatched")
    result["stage"] = "before_mutation_checkpoint"
    result["data"]["pending_mutation"] = {"operation": api.BINDINGS[0], **arguments,
        "dispatch_state_at_checkpoint": "not_yet_dispatched", "interrupted_outcome": "unknown_inspect_material_status_and_journal"}
    callback(result)
    result["stage"] = "native_material_compilation"
    result["data"].update(native_dispatched=True, native_mutation_attempted=None, mutation_performed=None, mutation_state_unknown=True)
    result["compile"].update(attempted=None, compiled=None, status="native_dispatch_outcome_unverified")
    result["save"].update(attempted=None, saved=None, status="native_dispatch_outcome_unverified")
    result["changes"] = [{"kind": api.BINDINGS[0], "asset_path": arguments["material_path"],
        "attempted": None, "change_state_known": False, "changed": None}]
    try:
        native = api.compile_and_save_material(**arguments)
    except Exception as error:
        if getattr(error, "native_call_returned", False):
            result["data"].update(native_result_returned=True, native_raw_result=getattr(error, "native_raw_result", None))
            result["compile"]["status"] = "native_returned_unparsed"
            result["save"]["status"] = "native_returned_unparsed"
            result["stage"] = "returned_material_compilation_operation"
            callback(result)
        if getattr(error, "code", "") == "material_compilation_native_api_unavailable":
            result["data"].update(native_dispatched=False, native_mutation_attempted=False, mutation_performed=False, mutation_state_unknown=False)
            result["compile"].update(attempted=False, compiled=None, status="native_unavailable_not_dispatched")
            result["save"].update(attempted=False, saved=False, status="native_unavailable_not_dispatched")
            result["changes"] = []
        raise
    _apply_native(result, arguments, native)
    callback(result)
    if not native["success"]:
        raise OperationError(native.get("error_code") or "native_material_compilation_failed",
            native.get("error") or "Native Material compilation failed; actual partial compile/save prefix retained, no resubmit")
    if not native["change_state_known"] or not native["postcondition_passed"] or not _native_completion_criterion_passed(native):
        raise OperationError("material_compilation_unverified", "Native success lacks its known Material resource or exact Function Update/selected-save criterion; no save or compile retry")
    result.update(success=True, stage="complete")
    result["retry"]["duplicate_risk"] = "material_compile_save_would_repeat_inspect_status_and_journal" if native["mutation_attempted"] else "none_observed"


def compile_and_save_material(material_path, graph_type="auto", save=True):
    try:
        arguments = _arguments(material_path, graph_type, save)
    except Exception as error:
        result = state.fail(state.new_result(), error)
        _context(result, {"save": save} if type(save) is bool else {})
        result["data"].update(admission_rejected=True, native_dispatched=False, native_result_returned=False,
            native_mutation_attempted=False, mutation_performed=False, mutation_state_unknown=False,
            save_request_admitted=False)
        return result
    return state.mutate(api.BINDINGS[0], arguments, None, lambda result: _run_action(result, arguments))


def compile_and_save_material_action(result, material_path, graph_type="auto", save=True, checkpoint_callback=None):
    _run_action(result, _arguments(material_path, graph_type, save), checkpoint_callback)

IDENTITY=api.BINDINGS[0]

# HX: concrete Named continuation only; existing Direct/action paths stay synchronous.
ASYNC_METHODS=[IDENTITY]
# A game-thread, idle maintenance reload must retain all callback and job owners.
# Import does not register callbacks or reconcile any retained operation.
_ACTIVE=globals().get('_ACTIVE',False)
_TICKER_HANDLE=globals().get('_TICKER_HANDLE',None)
_SHUTDOWN_HANDLE=globals().get('_SHUTDOWN_HANDLE',None)
_PENDING=globals().get('_PENDING',{})
_QUARANTINED=globals().get('_QUARANTINED',{})
_LAST_TERMINAL=globals().get('_LAST_TERMINAL',{})
_LIFECYCLE_ERRORS=globals().get('_LIFECYCLE_ERRORS',[])
_ACKNOWLEDGED_DELIVERIES=globals().get('_ACKNOWLEDGED_DELIVERIES',{})

def _async_arguments(method,public):
    if method not in ASYNC_METHODS:raise OperationError("material_compilation_async_method_invalid","Only the original Material postprocess Named job is admitted")
    args=_arguments(**public)
    return dict(arguments=copy.deepcopy(public),args=args)

def _async_context(result,method,public):
    _context(result,public["args"])
    result["data"].update(async_native_job=True,async_entry="Named_official_MCP_only",direct_Python_dict_contract_preserved=True,Raw_Batch_async_continuation_implemented=False,mandatory_wait_not_bypassed=True,
        no_Python_asset_mutation_compile_or_save=True,global_compiler_cancel_attempted=False,actual_official_async_wire_verified=False,
        shader_completion_scope="Material finite current-resource Editor criterion or exact Function Update/selected-save criterion; neither strict render-map nor Function shader proof",
        public_timeout_parameter_added=False,Python_success_deadline_added=False,Native_completion_criterion_authoritative=True)

class _MaterialCompilationJournal:
    def __init__(self, method, public, run_id):
        self.result = state.new_result(run_id)
        _async_context(self.result, method, public)
        self.result["stage"] = "before_native_material_compilation_async_start"
        self.result["data"].update(native_start_dispatched=False, native_start_returned=False,
            native_snapshot_returned=False, mutation_performed=False, mutation_state_unknown=False,
            pending_native_intent={"method": method, "arguments": copy.deepcopy(public),
                "scope": "future native phases unverified until returned snapshots"})
        self.path = state._journal_path(run_id)
        self.started = time.perf_counter()
        self.owned = False
        if self.path.exists():
            raise state.OperationError("operation_incomplete", "Material compilation IDs are not replayed; inspect the journal")
        if state._active_operation is not None:
            raise state.OperationError("mutation_busy", "Another operation owns the project slot")
        fingerprint = hashlib.sha256(json.dumps({"name": method, "arguments": public},
            sort_keys=True, allow_nan=False).encode("utf-8")).hexdigest()
        record = {"schema_version": 1, "operation_id": run_id, "operation": method,
            "arguments": copy.deepcopy(public), "fingerprint": fingerprint, "state": "started",
            "result": self.result, "engine_version": unreal.SystemLibrary.get_engine_version(), "process_id": os.getpid()}
        encoded = json.dumps(record, ensure_ascii=False, sort_keys=True, allow_nan=False)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("x", encoding="utf-8") as stream:
            stream.write(encoded); stream.flush(); os.fsync(stream.fileno())
        state._active_operation = run_id
        self.owned = True

    def checkpoint(self):
        if not self.owned or state._active_operation != self.result["operation_id"]:
            raise state.OperationError("journal_checkpoint_not_owned", "Material compilation ownership changed; no replay")
        state.checkpoint(self.result)

    def finish(self, recovery):
        if not self.owned or state._active_operation != self.result["operation_id"]:
            raise state.OperationError("journal_finalize_not_owned", "Material compilation ownership changed before finalization")
        with self.path.open("r", encoding="utf-8") as stream:
            record = json.load(stream)
        if (record.get("operation_id") != self.result["operation_id"] or record.get("state") != "started"
                or record.get("process_id") != os.getpid()):
            raise state.OperationError("journal_finalize_not_owned", "Material compilation started journal ownership differs")
        record["result"] = copy.deepcopy(self.result)
        record["state"] = "started" if recovery else "complete"
        state._write_record(self.path, record)
        if not recovery:
            state._active_operation = None
            self.owned = False


def _async_adopt(entry,native):
    result=entry['journal'].result;was_saved=result['save'].get('saved') is True
    job_id=native['data'].get('native_job_id');prior_id=entry.get('native_job_id')
    if prior_id is not None and job_id!=prior_id:raise state.OperationError('material_compilation_job_identity_changed','Snapshot belongs to another job; do not repeat start')
    entry['native_job_id']=job_id
    _apply_native(result,entry['public']['args'],native)
    result['save']['saved']=was_saved or native['saved']
    _async_context(result,entry['method'],entry['public'])
    result['data'].update(native_snapshot_returned=True,native_terminal_observed=native['data']['native_job_terminal'],adapter_snapshot_calls=entry['snapshot_calls'],adapter_tick_callbacks=entry['tick_callbacks'],command_may_still_be_in_flight=not native['data']['native_job_terminal'],native_job_id=job_id)
    result['data']['deferred_terminal_wait_completion_unverified']=not (native['data']['native_job_terminal'] and native['success'] and native['postcondition_passed'])
    result['stage']=native['stage']
    result['validation'].update(native_terminal_observed=native['data']['native_job_terminal'],material_compilation_save_wait_proof_native_authoritative=True)
    result['retry'].update(automatic_retry=False,duplicate_risk='held_material_compilation_job_and_journal_no_replay')
    entry['last_native']=copy.deepcopy(native)

def _checkpoint_native(entry, native, force=False):
    revision = native["data"].get("native_checkpoint_revision")
    if type(revision) not in (int,float) or revision<0 or revision!=int(revision):
        raise state.OperationError("material_compilation_async_revision_invalid", "Native meaningful snapshot revision required")
    previous = entry.get("last_checkpoint_revision")
    if previous is not None and revision < previous:
        raise state.OperationError("material_compilation_async_revision_regressed", "Native snapshot revision regressed; no replay")
    if force or previous != revision:
        entry["native_checkpoint_attempts"] = entry.get("native_checkpoint_attempts", 0) + 1
        entry["journal"].result["data"]["adapter_native_checkpoint_attempts"] = entry["native_checkpoint_attempts"]
        entry["journal"].checkpoint()
        entry["last_checkpoint_revision"] = revision


def _delivery_error(entry, message):
    return (str(message)[:700] + "; operation_id=" + entry["run_id"]
        + "; stage=" + str(entry["journal"].result["stage"])
        + "; journal=" + str(entry["journal"].path))


def _cancel_once(entry, reason):
    if entry.get("finalization_attempted"):
        return None
    result = entry["journal"].result
    if not entry.get("job_reference_verified"):
        result["data"]["owned_cancel_not_attempted_unverified_job_reference"] = True
        return None
    if not entry.get("cancel_attempted"):
        entry["cancel_attempted"] = True
        result["data"]["adapter_owned_cancel_attempt_count"] = 1
        try:
            acknowledgement = entry["job"].cancel_job(str(reason)[:1024])
            result["data"].update(cancel_call_returned=True,
                cancel_acknowledgement=acknowledgement if type(acknowledgement) is bool else None,
                cancel_acknowledgement_is_not_shared_compiler_stop=True)
        except Exception as error:
            result["data"]["owned_cancel_error"] = str(error)[:700]
    # One best-effort read remains safe even if cancellation acknowledgement failed.
    entry["snapshot_calls"] += 1
    try:
        native = api.snapshot(entry["job"],entry["method"])
        _async_adopt(entry, native)
        return native
    except Exception as error:
        if getattr(error, "native_snapshot_returned", False):
            result["data"]["cancel_snapshot_undecoded_raw_result"] = getattr(error, "native_raw_result", None)
        _preserve_snapshot_error(entry,error)
        result["data"]["cancel_snapshot_error"] = str(error)[:700]
        return None


def _seal(entry, recovery):
    """Prepare all result data before the one durable finalization attempt."""
    if entry.get("finalization_attempted"):
        raise state.OperationError("material_compilation_async_finalize_already_attempted", "Finalization is not replayed")
    result = entry["journal"].result
    result["data"]["elapsed_seconds"] = round(time.perf_counter() - entry["journal"].started, 6)
    entry["sealed_result"] = copy.deepcopy(result)
    entry["finalization_attempted"] = True
    entry["journal"].finish(recovery)
    entry["journal_finalized"] = True


def _delivery_failed(entry, error):
    # A finalization/write may already have committed. Do not mutate the sealed
    # result/journal or observe/cancel/restart the Job after this boundary.
    entry["delivery_error"] = str(error)[:1024]
    entry["observation_only_quarantine"] = False
    _QUARANTINED[entry["run_id"]] = entry
    _PENDING.pop(entry["run_id"], None)
    if (not entry.get("cu_completed") and not entry.get("cu_error_attempted")
            and not entry.get("cu_completion_call_entered")):
        entry["cu_error_attempted"] = True
        try:
            entry["result_object"].set_error(_delivery_error(entry, "Final receipt/durable delivery is uncertain; no replay: " + str(error)))
        except Exception as delivery_error:
            entry["delivery_error"] = str(delivery_error)[:1024]


def _deliver(entry):
    if entry.get("cu_delivery_attempted"):
        raise state.OperationError("material_compilation_async_delivery_already_attempted", "CU delivery already attempted; no second final")
    if not entry.get("journal_finalized") or type(entry.get("sealed_result")) is not dict:
        raise state.OperationError("material_compilation_async_final_not_sealed", "Durable final result is required before typed final delivery")
    entry["cu_delivery_attempted"] = True
    from .material_delivery import project_for_delivery
    delivery = project_for_delivery(entry["sealed_result"], entry["journal"].path)
    entry["result_object"].set_editor_property("value", reflected_result(delivery))
    # CompleteValue may itself call SetError and return False. Once entered,
    # no fallback completion is safe, even when its return/publication is uncertain.
    entry["cu_completion_call_entered"] = True
    if entry["result_object"].complete_value() is not True:
        raise state.OperationError("material_compilation_async_delivery_failed", "CU completion refused; no retry or result mutation")
    entry["cu_completed"] = True


def _terminal(entry, native):
    global _LAST_TERMINAL
    if entry.get("finalization_attempted"):
        return
    result = entry["journal"].result
    _async_adopt(entry, native)
    _checkpoint_native(entry, native, force=True)
    result.update(success=native["success"], error_code=native.get("error_code", ""), error=native.get("error", ""))
    if native["success"] and (not native["change_state_known"] or not native["postcondition_passed"] or not native["data"]["operation_complete"] or not _native_completion_criterion_passed(native)):
        state.fail(result, state.OperationError("material_compilation_async_result_unverified", "Native success lacks its completed known Material postprocess criterion"))
    recovery = not native["change_state_known"]
    result["data"].update(native_terminal_observed=True, workflow_recovery_required=recovery,
        cancel_acknowledgement_is_not_shared_compiler_stop=True,
        final_receipt_sealed_before_delivery=True)
    try:
        _seal(entry, recovery)
        if recovery:
            _QUARANTINED[entry["run_id"]] = entry
        _deliver(entry)
    except Exception as error:
        _delivery_failed(entry, error)
    _LAST_TERMINAL = {"operation_id": entry["run_id"], "success": result["success"],
        "native_terminal_observed": True, "recovery_required": recovery,
        "delivery_error": entry.get("delivery_error", "")}
    _PENDING.pop(entry["run_id"], None)


def _preserve_snapshot_error(entry,error):
    result=entry['journal'].result
    if getattr(error,'native_snapshot_returned',False):result['data'].update(native_snapshot_returned=True,undecoded_native_raw_result=getattr(error,'native_raw_result',None))
    if getattr(error,'native_unsafe_publication_quarantined',False):
        entry['native_publication_quarantined']=True
        result['data'].update(unsafe_job_publication_quarantined=True,native_writers_stopped=True)
    native=getattr(error,'native_decoded_result',None)
    if type(native) is not dict or native.get('operation')!=entry['method'] or type(native.get('data')) is not dict:return
    job_id=native['data'].get('native_job_id');prior=entry.get('native_job_id')
    if (not entry.get('job_reference_verified') or type(job_id) is not str or not job_id or prior is not None and prior!=job_id):return
    # Even the first typed same-UObject receipt can prove a save before safe
    # terminal publication fails. Adopt its actual prefix, never its finality.
    entry['native_job_id']=job_id
    result['data']['same_job_snapshot_at_adapter_failure']=copy.deepcopy(native)
    result['save']['saved']=result['save'].get('saved') is True or native.get('saved') is True
    result['data'].update(native_mutation_attempted=native['mutation_attempted'],execution_mutation_attempted=native['mutation_attempted'])
    result['compile'].update(requested=native['compile_requested'],attempted=native['compile_attempted'],compiled=native['compiled'])
    result['save'].update(requested=native['save_requested'],attempted=native['save_attempted'])


def _uncertain(entry, error):
    if entry.get("finalization_attempted"):
        _delivery_failed(entry, error)
        return
    result = entry["journal"].result
    failure_stage = result["stage"]
    _preserve_snapshot_error(entry,error)
    if getattr(error, "native_snapshot_returned", False):
        result["data"].update(native_snapshot_returned=True, undecoded_native_raw_result=getattr(error, "native_raw_result", None))
    last = entry.get("last_native")
    terminal = last is not None and last["data"]["native_job_terminal"]
    if not terminal and entry.get("job_reference_verified") and not entry.get("native_publication_quarantined"):
        native = _cancel_once(entry, "Stop owned next writers after observer/journal failure: " + str(error))
        if native is not None:
            last = native
            terminal = native["data"]["native_job_terminal"]
    state.fail(result, error)  # Preserve the triggering failure; never promote late success.
    no_dispatch = not entry.get("native_start_call_entered")
    recovery = not no_dispatch and (not terminal or not last["change_state_known"] or entry.get("lifecycle_interrupted") and entry.get("cu_delivery_attempted"))
    result["data"].update(adapter_failure_stage_before_cancel=failure_stage,
        native_terminal_observed=terminal, workflow_recovery_required=recovery,
        last_returned_native_prefix_retained=True)
    if no_dispatch:
        result["data"].update(native_start_dispatched=False, mutation_state_unknown=False, mutation_performed=False)
        result["compile"].update(requested=False, attempted=False, compiled=None)
        result["save"].update(requested=False, attempted=False, saved=False)
    elif not terminal:
        result["data"].update(mutation_state_unknown=True, mutation_performed=None)
        for change in result["changes"]:
            change.update(change_state_known=False, changed=None)
    try:
        entry["journal"].checkpoint()
        if no_dispatch or terminal:
            _seal(entry, recovery)
    except Exception as checkpoint_error:
        if entry.get("finalization_attempted"):
            _delivery_failed(entry, checkpoint_error)
            return
        result["data"].update(checkpoint_error=str(checkpoint_error)[:700], workflow_recovery_required=True)
        recovery = True
    if recovery:
        entry["observation_only_quarantine"] = bool(entry.get("job_reference_verified") and not terminal and not entry.get("native_publication_quarantined"))
        _QUARANTINED[entry["run_id"]] = entry
    _PENDING.pop(entry["run_id"], None)
    if entry.get("cu_delivery_attempted"):
        entry["late_native_observation_after_delivery_attempt_retained"] = True
        return
    try:
        if no_dispatch or terminal:_deliver(entry)
        else:
            entry["cu_delivery_attempted"]=True
            entry["cu_error_attempted"]=True
            entry["result_object"].set_error(_delivery_error(entry,"Native terminal is unverified; started journal and ownership retained, no retry"))
    except Exception as delivery_error:
        _delivery_failed(entry, delivery_error)


def _observe_quarantined(entry):
    # If the one owned cancellation could not certify terminal, retain only read
    # observation. No second cancel, writers, saves or second CU delivery occurs.
    try:
        entry["snapshot_calls"] += 1
        native = api.snapshot(entry["job"],entry["method"])
        failure = {k: entry["journal"].result[k] for k in ("success", "error_code", "error")}
        _async_adopt(entry, native)
        entry["journal"].result.update(failure)
        entry["journal"].result["data"].update(workflow_recovery_required=True,
            quarantine_later_native_terminal=native["data"]["native_job_terminal"])
        revision = native["data"].get("native_checkpoint_revision")
        if ("quarantine_checkpoint_attempt_revision" not in entry
                or entry["quarantine_checkpoint_attempt_revision"] != revision):
            # A failed durable write is not retried each frame for the same
            # observed revision. A later actual phase/terminal prefix may be recorded.
            entry["quarantine_checkpoint_attempt_revision"] = revision
            _checkpoint_native(entry, native)
        if native["data"]["native_job_terminal"]:
            entry["observation_only_quarantine"] = False
    except Exception as error:
        _preserve_snapshot_error(entry,error)
        entry["last_quarantine_observation_error"] = str(error)[:700]


def _tick_all(delta_seconds):
    if not _ACTIVE:
        return False
    for entry in tuple(_PENDING.values()):
        if entry.get("finalization_attempted"):
            continue
        try:
            entry["tick_callbacks"] += 1
            entry["snapshot_calls"] += 1
            native = api.snapshot(entry["job"],entry["method"])
            if native["data"]["native_job_terminal"]:
                _terminal(entry, native)
            else:
                _async_adopt(entry, native)
                _checkpoint_native(entry, native)
        except Exception as error:
            _uncertain(entry, error)
    for entry in tuple(_QUARANTINED.values()):
        if entry.get("observation_only_quarantine"):
            _observe_quarantined(entry)
    return True


def _shutdown():
    # Native module owns teardown. No late asset/job/save/cleanup method here.
    global _ACTIVE
    _ACTIVE = False
    for entry in tuple(_PENDING.values()):
        if entry.get("finalization_attempted"):
            continue
        entry["lifecycle_interrupted"] = True
        result = entry["journal"].result
        state.fail(result, state.OperationError("material_compilation_async_shutdown_unknown", "Shutdown before verified Native terminal; no late work attempted"))
        result["data"].update(mutation_state_unknown=True, mutation_performed=None,
            native_terminal_observed=False, workflow_recovery_required=True)
        try:
            entry["journal"].checkpoint()
        except Exception:
            pass  # Started journal remains; no repeated write or Engine work.
        _QUARANTINED[entry["run_id"]] = entry
        _PENDING.pop(entry["run_id"], None)


def binding_status():
    return {"active": _ACTIVE, "pending_count": len(_PENDING), "quarantined_count": len(_QUARANTINED),
        "ticker_handle_present": _TICKER_HANDLE is not None, "shutdown_handle_present": _SHUTDOWN_HANDLE is not None,
        "last_terminal": copy.deepcopy(_LAST_TERMINAL), "lifecycle_errors": list(_LIFECYCLE_ERRORS),
        "quarantined_operation_ids": sorted(_QUARANTINED),
        "quarantined_journal_paths": {run_id: str(entry["journal"].path) for run_id, entry in _QUARANTINED.items()},
        "observation_only_quarantine_count": sum(bool(entry.get("observation_only_quarantine")) for entry in _QUARANTINED.values()),
        "native_handle_membership_verified": False, "ordinary_async_Batch_integration_verified": False, "Native_bindings": api.async_binding_status()}


def acknowledge_finalized_material_delivery_failure(operation_id, journal_sha256):
    """Explicit idle maintenance acknowledgement, never a compile/save/delivery retry.

    Only a known successful, once-saved native terminal result whose completed
    official future rejected the oversized JSON envelope is admitted. The full
    original journal and future remain untouched; an exclusive sidecar records
    acknowledgement before the retained entry moves to completed ownership.
    """
    import re
    diagnostics = json.loads(unreal.CubelessNativeToolset.get_editor_diagnostics())
    def require(value, message):
        if not value:
            raise OperationError('material_delivery_acknowledgement_rejected', message)
    require(diagnostics.get('game_thread') is True and not diagnostics.get('pie_or_sie_active'), 'Idle Editor game thread required')
    require(type(operation_id) is str and state._ID_PATTERN.fullmatch(operation_id), 'Exact operation identity required')
    require(type(journal_sha256) is str and re.fullmatch('[0-9a-f]{64}', journal_sha256), 'Exact lowercase SHA256 required')
    require(not _PENDING and state._active_operation is None, 'No active operation may be acknowledged')
    require(not any(e.get('observation_only_quarantine') for e in _QUARANTINED.values()), 'Pending observation ownership must be reconciled separately')
    entry = _QUARANTINED.get(operation_id)
    require(entry is not None and operation_id not in _ACKNOWLEDGED_DELIVERIES, 'Retained, unacknowledged operation required')
    require(entry.get('run_id') == operation_id and entry.get('journal_finalized') is True and entry.get('finalization_attempted') is True, 'Finalized matching journal required')
    require(entry.get('cu_delivery_attempted') is True and entry.get('cu_completion_call_entered') is True and entry.get('cu_completed') is not True, 'Exact failed delivery boundary required')
    require(entry.get('lifecycle_interrupted') is not True and entry.get('native_publication_quarantined') is not True, 'Interrupted or unsafe native ownership is not admitted')
    require(entry['result_object'].get_editor_property('is_complete') is True, 'Official future must already be complete')
    require(entry['result_object'].get_editor_property('error') == 'async_result_value_serialization_incomplete_or_oversized', 'Only the known oversized-envelope refusal is admitted')
    path = state._journal_path(operation_id)
    require(path.resolve() == entry['journal'].path.resolve(), 'Journal path identity mismatch')
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == journal_sha256, 'Journal content changed')
    record = json.loads(raw)
    sealed = entry['sealed_result']
    require(record.get('state') == 'complete' and record.get('operation_id') == operation_id and record.get('process_id') == os.getpid(), 'Current-process completed journal required')
    require(record.get('operation') == entry['method'] == IDENTITY and record.get('result') == sealed and sealed.get('operation_id') == operation_id, 'Sealed result identity mismatch')
    data = sealed['data']; native = data['native_result']; native_data = native['data']
    require(sealed['success'] is True and sealed['compile'].get('compiled') is True and sealed['save'].get('saved') is True, 'Successful compile and save required')
    require(all(native.get(k) is True for k in ('success', 'compiled', 'saved', 'postcondition_passed', 'change_state_known')), 'Known native terminal success required')
    require(native.get('operation') == IDENTITY and native.get('outcome_unknown') is False and native.get('stage') == 'complete', 'Exact known native operation required')
    require(all(native.get(k) is True for k in ('compile_requested', 'compile_attempted', 'save_requested', 'save_attempted')), 'Explicit native compile/save attempts required')
    require(all(sealed[k].get(flag) is True for k in ('compile', 'save') for flag in ('requested', 'attempted')), 'Typed compile/save attempt evidence required')
    require(data.get('mutation_state_unknown') is False and data.get('workflow_recovery_required') is False and data.get('command_may_still_be_in_flight') is False, 'No uncertain or recovery state is admitted')
    require(native_data.get('operation_complete') is True and native_data.get('native_job_terminal') is True and native_data.get('save_attempt_count') == 1, 'One completed native save required')
    calls = native_data.get('save_calls', [])
    require(len(calls) == 1 and calls[0].get('saved') is True and calls[0].get('route') == 'UEditorAssetLibrary::SaveLoadedAsset' and calls[0].get('asset_path') == native_data.get('material') == data.get('material'), 'Saved material identity mismatch')
    require(entry.get('last_native') == native and entry.get('native_job_id') == data.get('native_job_id') == native_data.get('native_job_id'), 'Cached native job identity mismatch')
    acknowledgement = {'operation_id': operation_id, 'journal': str(path), 'journal_sha256': journal_sha256,
        'compile': copy.deepcopy(sealed['compile']), 'save': copy.deepcopy(sealed['save']),
        'acknowledged': True, 'original_future_and_journal_unchanged': True, 'engine_work_replayed': False}
    sidecar = path.with_name(operation_id + '.delivery-ack.json')
    with sidecar.open('x', encoding='utf-8') as stream:
        json.dump(acknowledgement, stream, ensure_ascii=False, sort_keys=True)
        stream.flush(); os.fsync(stream.fileno())
    # Retain the completed UObject/job references; never cancel or complete them again.
    require(_QUARANTINED.get(operation_id) is entry and operation_id not in _ACKNOWLEDGED_DELIVERIES, 'Retained ownership changed after acknowledgement write; no automatic retry')
    _ACKNOWLEDGED_DELIVERIES[operation_id] = entry
    del _QUARANTINED[operation_id]
    return dict(acknowledgement, acknowledgement_path=str(sidecar))


def activate():
    global _ACTIVE, _TICKER_HANDLE, _SHUTDOWN_HANDLE
    status=api.async_binding_status()
    if not all(value is True for value in status.values()):raise state.OperationError("material_compilation_async_native_jobs_unavailable","Exact dedicated Native start/Job bindings are required")
    if not _ACTIVE:
        if _PENDING or _QUARANTINED or _TICKER_HANDLE is not None or _SHUTDOWN_HANDLE is not None:
            raise state.OperationError("material_compilation_async_ownership_retained", "Prior retained ownership requires Root reconciliation")
        _SHUTDOWN_HANDLE = unreal.register_python_shutdown_callback(_shutdown)
        try:
            _TICKER_HANDLE = unreal.register_ticker_callback(_tick_all, delay=0.0)
        except Exception:
            unreal.unregister_python_shutdown_callback(_SHUTDOWN_HANDLE)
            _SHUTDOWN_HANDLE = None
            raise
        _ACTIVE = True
    return binding_status()


def deactivate(reason="Material compilation toolset deactivated"):
    global _ACTIVE, _TICKER_HANDLE, _SHUTDOWN_HANDLE
    _ACTIVE = False
    for name, handle, remover in (("ticker", _TICKER_HANDLE, unreal.unregister_ticker_callback),
            ("shutdown", _SHUTDOWN_HANDLE, unreal.unregister_python_shutdown_callback)):
        if handle is not None:
            try:
                remover(handle)
                if name == "ticker":
                    _TICKER_HANDLE = None
                else:
                    _SHUTDOWN_HANDLE = None
            except Exception as error:
                _LIFECYCLE_ERRORS.append({"handle": name, "error": str(error)[:700]})
    for entry in tuple(_PENDING.values()):
        if entry.get("finalization_attempted"):
            continue
        entry["lifecycle_interrupted"] = True
        native = _cancel_once(entry, reason)
        if native is not None and native["data"]["native_job_terminal"]:
            try:
                _terminal(entry, native)
            except Exception as error:
                _uncertain(entry, error)
        else:
            _uncertain(entry, state.OperationError("material_compilation_async_cancel_terminal_unverified", "Owned cancellation not terminal verified; no repeat"))
    return binding_status()


def _begin(method,public):
    result_object = CubelessPythonAsyncOperationResult()
    run_id = uuid.uuid4().hex
    journal = None
    entry = None
    try:
        arguments = _async_arguments(method, public)
        if not _ACTIVE:
            raise state.OperationError("material_compilation_async_domain_inactive", "Root registration has not activated the Material compilation domain")
        if _QUARANTINED:
            raise state.OperationError("material_compilation_async_workflow_quarantined", "Retained prior Material compilation outcome requires Root reconciliation")
        journal = _MaterialCompilationJournal(method, arguments, run_id)
        entry = {"run_id": run_id, "method": method, "public": arguments, "journal": journal,
            "result_object": result_object, "job": None, "tick_callbacks": 0, "snapshot_calls": 0,
            "native_start_call_entered": False, "job_reference_verified": False,
            "cancel_attempted": False, "last_checkpoint_revision": None}
        _PENDING[run_id] = entry
        journal.result["data"].update(native_start_dispatched=True, native_mutation_attempted=None,
            mutation_performed=None, mutation_state_unknown=True)
        journal.result["compile"].update(requested=None, attempted=None, compiled=None, status="native_start_outcome_unverified")
        journal.result["save"].update(requested=None, attempted=None, saved=None, status="native_start_outcome_unverified")
        journal.checkpoint()  # Covers all future Native phases BEFORE start.
        entry["native_start_call_entered"] = True
        entry["job"] = api.start_job(method,arguments["args"])
        entry["job_reference_verified"] = True
        journal.result["data"].update(native_start_returned=True)
        if not _ACTIVE or entry.get("lifecycle_interrupted") or _PENDING.get(run_id) is not entry:
            raise state.OperationError("material_compilation_async_start_interrupted","Native start returned after lifecycle interruption; stop only this returned Job and retain started ownership")
        entry["snapshot_calls"] += 1
        native = api.snapshot(entry["job"],entry["method"])
        if native["data"]["native_job_terminal"]:
            _terminal(entry, native)
        else:
            _async_adopt(entry, native)
            _checkpoint_native(entry, native)
    except Exception as error:
        if entry is not None:
            if getattr(error, "native_start_returned", False):
                entry["job"] = getattr(error, "native_returned_job", None)
                journal.result["data"]["native_start_returned"] = True
            if getattr(error, "native_start_dispatched", None) is False:
                entry["native_start_call_entered"] = False
                journal.result["data"].update(native_start_dispatched=False, mutation_state_unknown=False, mutation_performed=False)
                journal.result["compile"].update(requested=False, attempted=False, compiled=None)
                journal.result["save"].update(requested=False, attempted=False, saved=False)
                state.fail(journal.result, error)
                try:
                    _seal(entry, False)
                    _deliver(entry)
                except Exception as delivery_error:
                    _uncertain(entry, delivery_error)
                _PENDING.pop(run_id, None)
            else:
                _uncertain(entry, error)
        else:
            record = _rejected(method,error);record["operation_id"]=run_id
            record["data"].update(operation=method, admission_rejected=True, native_start_dispatched=False,
                native_mutation_attempted=False, mutation_performed=False, mutation_state_unknown=False)
            result_object.set_editor_property("value", reflected_result(record))
            result_object.complete_value()  # Official CU Reject may already SetError; never complete twice.
    return result_object


def completed_result(record):
    """Typed async final for pre-dispatch admission rejection only; no journal or Native job."""
    value=CubelessPythonAsyncOperationResult();value.set_editor_property('value',reflected_result(record))
    value.complete_value()  # Reject already ends the official future; no second SetError.
    return value


def _rejected(method,error):
    result=state.fail(state.new_result(),error)
    result['data'].update(operation=method,admission_rejected=True,native_dispatched=False,
        native_mutation_attempted=False,mutation_state_unknown=False,mutation_performed=False,journal_created=False)
    return result

def _named_mcp(arguments):
    return _begin(IDENTITY,arguments)
