"""DAPS adapter contracts. No server, persistent Blender handle, or implicit writes."""
from dataclasses import dataclass
import json
import math
from pathlib import Path
from threading import Lock
from uuid import uuid4

ROUTES = json.loads(Path(__file__).with_name("operations.json").read_text("utf8"))["routes"]


class Pause(ValueError):
    """An observation, identity or ownership check needs attention."""


def require(ok, message):
    if not ok:
        raise Pause(message)


def route(operation, *, research_only=False):
    require(operation in ROUTES, "unknown operation")
    owner, access, interface = ROUTES[operation]
    require(access != "isolated_research" or research_only, "research-only input excluded")
    return dict(operation=operation, owner=owner, access=access, interface=interface)


def relay_session(sessions, path, instance, reply):
    """Same path after reconnect is not enough. Require a live read from the pinned instance."""
    matches = [s for s in sessions if s.get("filepath") == path and s.get("instance_id") == instance]
    require(path and instance and len(matches) == 1, "ambiguous or missing Blender session")
    require(reply.get("instance_id") == instance and reply.get("status") == "complete"
            and not reply.get("error") and reply.get("action") in ("get_scene_info", "inspect")
            and isinstance(reply.get("result"), dict)
            and reply["result"].get("filepath") == path, "wrong, stale or queued reply")
    return reply["result"]


def finite(values, count):
    return isinstance(values, (tuple, list)) and len(values) == count and all(
        type(x) in (float, int) and math.isfinite(x) for x in values)


def project(point, capture):
    """Reproject stored world samples into the *new* camera, then raycast to test visibility."""
    matrix = capture["perspective_matrix"]
    require(capture["coordinate_space"] == "normalized_top_left"
            and len(matrix) == 4 and all(finite(row, 4) for row in matrix)
            and finite(point, 3), "invalid capture")
    v = [sum(x*y for x, y in zip(row, [*point, 1.0])) for row in matrix]
    require(finite(v, 4) and v[3] > 0 and max(map(abs, v[:3])) <= v[3], "point outside capture")
    return ((1+v[0]/v[3])/2, (1-v[1]/v[3])/2)


def match_stroke(samples, capture, hits, mesh, *, tolerance):
    """Only checks candidate hits. Neither raw strokes nor selected neighbors authorize cutting."""
    name = mesh["object"]["name"]
    generation = mesh["scene_generation"]
    require(samples and len(samples) == len(hits) and 0 < tolerance < math.inf, "incomplete stroke")
    require(capture["object_name"] == name and capture["capture_id"] and
            capture["scene_generation"] == capture["capture_scene_generation"] == generation,
            "capture revision changed")
    result = []
    for sample, hit in zip(samples, hits):
        xy = project(sample["world"], capture)
        require(sample["object"] == name and hit["capture_id"] == capture["capture_id"] and
                hit["capture_scene_generation"] == hit["scene_generation"] == generation,
                "sample from another capture")
        position = hit["coordinate"]
        actual = [position["x"], position["y"]]
        require(position["space"] == capture["coordinate_space"] and finite(actual, 2)
                and math.dist(xy, actual) < 1e-6, "pixel does not match capture")
        require(hit["hit"] and hit["hit_target"] and hit["hit_object"]["name"] == name and
                hit["hit_object"]["session_identity"] == mesh["object"]["session_identity"]
                and finite(hit["location"], 3), "occlusion or wrong object")
        distance = math.dist(sample["world"], hit["location"])
        require(distance <= tolerance, "reprojection drift, reselect the surface")
        require(type(hit["face_index"]) is int and 0 <= hit["face_index"] < mesh["counts"]["faces"],
                "no corresponding base face, resolve evaluated topology first")
        result.append(dict(face=hit["face_index"], error=distance))
    return dict(state="candidate_only", mesh_revision=mesh["mesh_revision_id"], hits=result,
                generation=generation, capture=capture["capture_id"],
                object_id=mesh["object"]["session_identity"], mesh_id=mesh["mesh"]["session_identity"])


def check_scope(stroke, mesh, capture, *, reviewed_faces, locked=()):
    """A stroke may point out part of a reviewed region. Never expand that region implicitly."""
    require(stroke["state"] == "candidate_only" and stroke["hits"]
            and stroke["mesh_revision"] == mesh["mesh_revision_id"]
            and stroke["generation"] == mesh["scene_generation"] == capture["scene_generation"]
            and stroke["object_id"] == mesh["object"]["session_identity"]
            and stroke["mesh_id"] == mesh["mesh"]["session_identity"]
            and capture["object_name"] == mesh["object"]["name"] and stroke["capture"] == capture["capture_id"],
            "old or mismatched annotation")
    faces = [h["face"] for h in stroke["hits"]]
    require(reviewed_faces and all(type(f) is int and 0 <= f < mesh["counts"]["faces"]
                                   for f in [*faces, *reviewed_faces, *locked]), "invalid face scope")
    outside = sorted(set(faces)-set(reviewed_faces))
    protected = sorted((set(faces) | set(reviewed_faces)) & set(locked))
    return dict(state="reselect" if outside or protected else "within_scope",
                outside=outside, locked=protected)


def edge_candidates(stroke, selected, edges):
    """Validate the selection lineage. ANY means a neighborhood, not an ordered seam."""
    for selection in (selected, edges):
        require(selection["object_identity"] == stroke["object_id"]
                and selection["mesh_identity"] == stroke["mesh_id"]
                and selection["mesh_revision_id"] == stroke["mesh_revision"]
                and selection["scene_generation"] == stroke["generation"], "new selection required")
    faces = {h["face"] for h in stroke["hits"]}
    require(stroke["state"] == "candidate_only" and selected["domain"] == "FACE"
            and selected["source_query"]["type"] == "indices"
            and set(selected["source_query"]["indices"]) == faces
            and selected["component_count"] == len(faces), "stroke faces changed")
    require(edges["domain"] == "EDGE" and edges["source_query"] == dict(
        type="convert", selection_id=selected["selection_id"], domain="EDGE", mode="ANY"),
        "different edge query")
    ids = [e["index"] for e in edges["items"]]
    require(ids and all(type(i) is int and i >= 0 for i in ids)
            and len(set(ids)) == len(ids) == edges["component_count"], "incomplete edge list")
    return dict(state="neighborhood_only", edge_ids=ids, selection_hash=edges["content_sha256"],
                mesh_revision=stroke["mesh_revision"], capture=stroke["capture"])


def workbench_sample(camera, sample, *, revision, name):
    require(revision and camera["revision"] == sample["revision"] == revision, "stale surface map")
    require(camera["objects"] == {"1": name} and sample["object"] == name,
            "isolate and identify one mesh before mapping")
    x, y = sample["pixel"]
    w, h = camera["size"]
    require(type(x) is type(y) is int and 0 <= x < w and 0 <= y < h and
            finite(sample["world"], 3) and finite(sample["normal"], 3) and
            0 < sample["depth"] < math.inf and .99 < math.hypot(*sample["normal"]) < 1.01
            and type(sample["face"]) is int and sample["face"] >= 0,
            "invalid surface hit")
    return dict(state="first_hit_only", face=sample["face"], world=sample["world"], revision=revision)


def research_facts(mesh, uv):
    for key in ("mesh_fingerprint", "mesh_revision_id", "scene_generation"):
        require(mesh[key] == uv[key], "stale UV evidence")
    for key in ("object", "mesh"):
        require(mesh[key]["session_identity"] == uv[key]["session_identity"] and
                mesh[key]["name"] == uv[key]["name"], "UV object mismatch")
    return (mesh["object"]["session_identity"], mesh["mesh"]["session_identity"],
            mesh["topology_fingerprint"], mesh["mesh_fingerprint"], mesh["mesh_revision_id"],
            mesh["shape_key_state_fingerprint"], uv["uv_fingerprint"], uv["layer"]["name"],
            uv["layer"]["session_identity"])


@dataclass(frozen=True)
class Preview:
    """A single-use plan for a reviewed FACE selection, never inferred directly from a line."""
    scene: str
    generation: int
    user_revision: int
    baseline: tuple
    faces: tuple
    selection_hash: str
    name: str
    capture_id: str
    capture_hash: str
    locked: tuple

    @classmethod
    def prepare(cls, scene, user_revision, mesh, uv, selection, *, capture, image_sha256,
                reviewed_faces, locked=(), stroke=None):
        state = research_facts(mesh, uv)
        require(scene and type(user_revision) is int and user_revision >= 0, "missing session or save barrier")
        require(capture["capture_id"] and capture["sha256"] == image_sha256 and image_sha256
                and capture["object_name"] == mesh["object"]["name"]
                and capture["user_intent_revision"] == user_revision
                and capture["scene_generation"] == capture["capture_scene_generation"] == mesh["scene_generation"],
                "capture has changed, review the selection on this version")
        if stroke is not None:
            findings = check_scope(stroke, mesh, capture, reviewed_faces=reviewed_faces, locked=locked)
            require(findings["state"] == "within_scope", f"annotation requires reselect: {findings}")
        require(mesh["writable_domains"]["uv"] and mesh["mesh"]["users"] == 1 and
                mesh["user_objects"] == [dict(object_name=mesh["object"]["name"], session_identity=state[0])],
                "use an isolated writable target")
        require(selection["domain"] == "FACE" and selection["object_identity"] == state[0]
                and selection["mesh_identity"] == state[1] and selection["mesh_revision_id"] == state[4]
                and selection["scene_generation"] == mesh["scene_generation"]
                and selection["object_name"] == mesh["object"]["name"]
                and selection["source_query"]["type"] == "indices", "reselect on current revision")
        ids = selection["source_query"]["indices"]
        require(all(type(i) is int and 0 <= i < mesh["counts"]["faces"]
                    for i in [*ids, *reviewed_faces, *locked]), "face out of range")
        require(ids and len(set(ids)) == len(ids) == selection["component_count"]
                and sorted(ids) == sorted(reviewed_faces) and not set(ids).intersection(locked),
                "ambiguous, changed or locked faces")
        require(all(state) and selection["content_sha256"] and uv["layer"]["finite"], "missing evidence")
        return cls(scene, mesh["scene_generation"], user_revision, state, tuple(sorted(ids)),
                   selection["content_sha256"], mesh["object"]["name"],
                   capture["capture_id"], image_sha256, tuple(sorted(set(locked))))

    def _batch(self, begin, key):
        require(begin["status"] == "active" and begin["transaction_id"] and begin["delta_count"] == 0
                and begin["started_generation"] == begin["scene_generation"] == self.generation,
                "wrong transaction")
        obj, mesh, _, fp, _, _, _, layer, layer_id = self.baseline
        target = dict(alias="target", object_name=self.name, expected_object_identity=obj,
                      expected_mesh_identity=mesh, expected_mesh_users=1, expected_mesh_fingerprint=fp,
                      expected_mesh_user_objects=[dict(object_name=self.name, expected_object_identity=obj)])
        query = dict(type="selection_query", target_alias="target", output_alias="faces",
                     domain="FACE", query=dict(type="indices", indices=list(self.faces)))
        unwrap = dict(type="uv_edit", target_alias="target", data_scope="OBJECT",
                      operation=dict(type="unwrap", layer=dict(layer_name=layer, expected_layer_identity=layer_id),
                                     selection_alias="faces", method="ANGLE_BASED", pin_policy="RESPECT"))
        return dict(transaction_id=begin["transaction_id"], targets=[target], inputs=[],
                    steps=[query, unwrap], expected_scene_generation=begin["scene_generation"],
                    idempotency_key=key, on_error="ROLLBACK_TRANSACTION")

    def verify_batch(self, begin, batch, during):
        require(begin["transaction_id"] == batch["transaction_id"] and batch["changed"] is True
                and batch["status"] == "active" and batch["delta_count"] == 1
                and batch["scene_generation"] == during["scene_generation"] > self.generation
                and len(batch["step_reports"]) == 2, "unconfirmed batch")
        query, edit = batch["step_reports"]
        require((query["type"], edit["type"]) == ("selection_query", "uv_edit") and
                query["status"] == edit["status"] == "succeeded", "partial batch")
        selected, change = query["result"], edit["result"]
        require(selected["content_sha256"] == self.selection_hash and
                selected["mesh_revision_id"] == self.baseline[4] and
                selected["object_identity"] == self.baseline[0] and selected["domain"] == "FACE"
                and selected["mesh_identity"] == self.baseline[1]
                and tuple(sorted(selected["source_query"]["indices"])) == self.faces,
                "selection changed inside transaction")
        require(change["transaction_id"] == batch["transaction_id"] and change["operation"] == "unwrap"
                and change["changed"] and change["data_scope"] == "OBJECT" and change["delta"]["recorded"]
                and change["object"]["session_identity"] == during["object"]["session_identity"] == self.baseline[0]
                and change["mesh"]["session_identity"] == during["mesh"]["session_identity"] == self.baseline[1]
                and change["before_mesh_revision_id"] == self.baseline[4]
                and change["after_mesh_revision_id"] == during["mesh_revision_id"]
                and change["evidence"]["affected_faces"] == len(self.faces)
                and change["before_mesh_fingerprint"] == self.baseline[3]
                and change["before_uv_fingerprint"] == self.baseline[6]
                and change["after_uv_fingerprint"] == during["uv_fingerprint"] != self.baseline[6]
                and change["after_mesh_fingerprint"] == during["mesh_fingerprint"]
                and during["layer"]["name"] == self.baseline[7] and during["layer"]["finite"]
                and during["layer"]["session_identity"] == self.baseline[8], "UV result mismatch")

    def verify_rollback(self, begin, rollback, mesh, uv):
        require(rollback["transaction_id"] == begin["transaction_id"]
                and rollback["status"] == "rolled_back" and rollback["context_restored"] is True
                and rollback["user_ui_preserved"] is True, "rollback not acknowledged")
        require(mesh["scene_generation"] == rollback.get("scene_generation", mesh["scene_generation"])
                and mesh["scene_generation"] > self.generation and research_facts(mesh, uv) == self.baseline,
                "rollback mismatch, stop writing")
        return "restored"


@dataclass(frozen=True)
class Lease:
    scene: str
    operation: str
    generation: int
    user_revision: int
    nonce: str


class WriterGate:
    """Shared by DAPS clients in one process. Host transactions remain authoritative."""
    def __init__(self):
        self._lock = Lock()
        self._owners = {}
        self._plans = {}
        self._begins = {}

    def acquire(self, instance, operation, status, *, expected_generation, user_revision):
        policy = route(operation)
        require(policy["access"] in ("transaction", "save_barrier"), "not a live writer")
        with self._lock:
            require(instance and type(user_revision) is int and user_revision >= 0
                    and type(expected_generation) is int and expected_generation >= 0
                    and instance not in self._owners and status["active_transaction"] is None
                    and status["scene_generation"] == expected_generation, "busy or stale scene")
            lease = Lease(instance, operation, expected_generation, user_revision, str(uuid4()))
            self._owners[instance] = lease
            return lease

    def _check(self, lease, current_revision):
        require(self._owners.get(lease.scene) == lease, "writer changed")
        require(current_revision == lease.user_revision, "native save or handover, reread before proceeding")

    def check(self, lease, current_revision):
        with self._lock:
            self._check(lease, current_revision)

    def plan_begin(self, lease, preview, *, current_revision):
        with self._lock:
            self._check(lease, current_revision)
            require(lease.operation == "uv_preview" and preview.scene == lease.scene
                    and preview.generation == lease.generation and preview.user_revision == current_revision,
                    "another scene, generation or operation")
            previous, key = self._begins.get(lease, (preview, str(uuid4())))
            require(preview == previous and lease not in self._plans, "preview changed or already in progress")
            self._begins[lease] = (preview, key)
            return dict(label="DAPS UV preview "+preview.name, expected_scene_generation=lease.generation,
                        idempotency_key=key)

    def plan_uv(self, lease, preview, begin, *, current_revision):
        """Generate one request per lease. A retry gets the same idempotency key."""
        with self._lock:
            self._check(lease, current_revision)
            require(lease in self._begins and self._begins[lease][0] == preview
                    and begin["label"] == "DAPS UV preview "+preview.name, "wrong begin response")
            identity = (preview, begin["transaction_id"])
            previous, key = self._plans.get(lease, (identity, str(uuid4())))
            require(identity == previous, "lease already bound to another preview")
            payload = preview._batch(begin, key)
            self._plans[lease] = (identity, key)
            return payload

    def plan_rollback(self, lease, status, *, current_revision, expected_generation):
        with self._lock:
            self._check(lease, current_revision)
            require(lease in self._plans, "no known UV transaction")
            (_, transaction_id), _ = self._plans[lease]
            active = status["active_transaction"]
            require(active and active["transaction_id"] == transaction_id and active["status"] == "active"
                    and active["started_generation"] == lease.generation
                    and active["delta_count"] == 1 and active["delta_kinds"] == ["mesh_edit"]
                    and status["scene_generation"] == expected_generation == lease.generation+1,
                    "transaction already closed, adopted or changed")
            return dict(transaction_id=transaction_id, expected_scene_generation=expected_generation,
                        idempotency_key=lease.nonce)

    def release(self, lease, *, active_transaction, current_revision, verified):
        with self._lock:
            self._check(lease, current_revision)
            require(active_transaction is None and verified is True, "reconciliation required")
            self._begins.pop(lease, None)
            self._plans.pop(lease, None)
            del self._owners[lease.scene]

    def reconcile(self, lease, *, refreshed_status, refreshed_revision, reviewed):
        """Discard a stale plan after explicit reinspection. Never auto-rollback an adopted edit."""
        with self._lock:
            require(self._owners.get(lease.scene) == lease and refreshed_status["active_transaction"] is None
                    and type(refreshed_revision) is int and refreshed_revision > lease.user_revision
                    and refreshed_status["scene_generation"] >= lease.generation and reviewed is True,
                    "need a fresh read and a decision after takeover")
            self._begins.pop(lease, None)
            self._plans.pop(lease, None)
            del self._owners[lease.scene]
