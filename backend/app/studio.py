import csv
import io
import os
import sqlite3
from contextlib import contextmanager, closing
from pathlib import Path
from uuid import uuid4
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import Field, ValidationError
from .models import Network, Model
from .algorithms.engine import compare

router = APIRouter(prefix="/api/v1")
DSN = os.getenv("SMARTNETWORK_DATABASE_URL")


@contextmanager
def database():
    if DSN:
        import psycopg
        conn = psycopg.connect(DSN, connect_timeout=4)
    else:
        conn = sqlite3.connect(os.getenv("SMARTNETWORK_DB", str(Path(__file__).resolve().parents[2] / "data/projects.sqlite")))
    with closing(conn), conn:
        conn.execute("CREATE TABLE IF NOT EXISTS smartnetwork_projects (id TEXT PRIMARY KEY, name TEXT NOT NULL, payload TEXT NOT NULL)")
        conn.execute("CREATE TABLE IF NOT EXISTS smartnetwork_scenarios (id TEXT PRIMARY KEY, name TEXT NOT NULL, payload TEXT NOT NULL)")
        def query(sql, args=()):
            return conn.execute(sql.replace("?", "%s") if DSN else sql, args)
        yield query


@router.get("/projects")
def projects():
    with database() as q:
        return dict(storage="PostgreSQL" if DSN else "SQLite local",
                    items=[dict(id=i, name=n) for i,n in q("SELECT id,name FROM smartnetwork_projects ORDER BY name")])


def check(found):
    if not found:
        raise HTTPException(404, "Projet introuvable.")


@router.get("/projects/{pid}")
def read(pid: str) -> Network:
    with database() as q:
        row = q("SELECT payload FROM smartnetwork_projects WHERE id=?", (pid,)).fetchone()
        check(row)
        return Network.model_validate_json(row[0])


@router.post("/projects")
def create(n: Network):
    pid = uuid4().hex
    with database() as q:
        q("INSERT INTO smartnetwork_projects VALUES (?,?,?)", (pid,n.name,n.model_dump_json()))
    return {"id": pid}


@router.put("/projects/{pid}")
def update(pid: str, n: Network):
    with database() as q:
        check(q("UPDATE smartnetwork_projects SET name=?,payload=? WHERE id=?", (n.name,n.model_dump_json(),pid)).rowcount)
    return {"id": pid}


@router.delete("/projects/{pid}")
def delete(pid: str):
    with database() as q:
        check(q("DELETE FROM smartnetwork_projects WHERE id=?", (pid,)).rowcount)
    return {"deleted": True}


class File(Model):
    text: str = Field(max_length=1048576)


fields = "type name resilience_budget_dh capacity_budget_dh id latitude longitude source target cost_dh latency_ms capacity_mbps price_dh extra_mbps".split()


@router.post("/export")
def export_csv(n: Network):
    out = io.StringIO(newline="")
    w = csv.DictWriter(out, fields)
    w.writeheader()
    data = n.model_dump()
    for group in ("sites","links","offers"):
        for row in data.pop(group):
            w.writerow(dict(type=group, **row))
    w.writerow(dict(type="network", **data))
    return out.getvalue()


@router.post("/import")
def import_csv(file: File) -> Network:
    data = dict(sites=[],links=[],offers=[])
    try:
        reader = csv.DictReader(io.StringIO(file.text.lstrip("\ufeff"),newline=""),strict=True)
        if reader.fieldnames != fields:
            raise ValueError("Utilisez l’en-tête du CSV exporté.")
        for row in reader:
            group = row.pop("type")
            if None in row or None in row.values():
                raise ValueError("Nombre de colonnes incorrect.")
            clean = {}
            for k,v in row.items():
                if v:
                    clean[k] = (float(v) if k in ("latitude","longitude","latency_ms") else
                                v if k in ("name","id","source","target") else int(v))
            if group == "network" and "name" not in data:
                data.update(clean)
            elif group in ("sites","links","offers"):
                data[group].append(clean)
            else:
                raise ValueError("Type de ligne incorrect.")
        return Network.model_validate(data)
    except (ValueError,csv.Error,ValidationError) as exc:
        raise HTTPException(422, "CSV invalide. "+str(exc)[:220]) from exc


class Scenario(Model):
    network: Network
    built: list[str] = Field(default_factory=list, max_length=400)
    mode: Literal["kruskal","dijkstra","flow"]
    source: str = ""
    target: str = ""
    index: int = -1
    change: Literal["failure","delay"] = "failure"
    delay: float = Field(default=5,gt=0,le=1e9)
    threshold: float = Field(default=.4,ge=0,le=1)


def active_scenario(s: Scenario) -> Scenario:
    ids = {v.id for v in s.network.sites}
    if s.mode != "kruskal" and (s.source not in ids or s.target not in ids or s.source == s.target):
        raise HTTPException(422,"Choisissez deux sites distincts.")
    if s.mode == "dijkstra" and not 0 <= s.index < len(s.network.links):
        raise HTTPException(422,"Choisissez la liaison à modifier.")
    if not s.built or s.mode == "kruskal":
        return s
    selected = set(s.built)
    links = [e for e in s.network.links if ":".join(e.key) in selected]
    if len(links) != len(s.built):
        raise HTTPException(422, "Plan de construction invalide.")
    index = -1
    if s.mode == "dijkstra":
        changed = s.network.links[s.index]
        if changed not in links:
            raise HTTPException(422, "Cette liaison ne fait pas partie du plan.")
        index = links.index(changed)
    offers = [o for o in s.network.offers if ":".join(o.key) in selected]
    network = s.network.model_copy(update=dict(links=links, offers=offers))
    return s.model_copy(update=dict(network=network, index=index))


@router.get("/scenarios")
def scenarios():
    with database() as q:
        return [dict(id=i, name=n) for i,n in q("SELECT id,name FROM smartnetwork_scenarios ORDER BY name,id")]


@router.post("/scenarios")
def save_scenario(s: Scenario):
    active_scenario(s)
    sid = uuid4().hex
    label = f"{s.network.name} / {s.mode}"
    if s.mode != "kruskal":
        label += f" {s.source} - {s.target}"
    if s.mode == "dijkstra":
        label += " / " + "-".join(s.network.links[s.index].key)
        label += " panne" if s.change == "failure" else f" {s.delay:g} ms"
    else:
        budget = s.network.capacity_budget_dh if s.mode == "flow" else s.network.resilience_budget_dh
        label += f" / {budget} DH"
    with database() as q:
        q("INSERT INTO smartnetwork_scenarios VALUES (?,?,?)", (sid,label,s.model_dump_json()))
    return {"id": sid}


@router.get("/scenarios/{sid}")
def read_scenario(sid: str) -> Scenario:
    with database() as q:
        item = q("SELECT payload FROM smartnetwork_scenarios WHERE id=?", (sid,)).fetchone()
        check(item)
        return Scenario.model_validate_json(item[0])


@router.delete("/scenarios/{sid}")
def delete_scenario(sid: str):
    with database() as q:
        check(q("DELETE FROM smartnetwork_scenarios WHERE id=?", (sid,)).rowcount)
    return {"deleted": True}


@router.post("/simulate")
def simulate(s: Scenario):
    s = active_scenario(s)
    try:
        result = compare(s)
        if s.mode != "kruskal":
            scope = "Plan validé" if s.built else "Toutes les liaisons"
            result["notes"].insert(0, f"{scope} · {len(s.network.links)} liaisons avant incident.")
        return result
    except ValueError as exc:
        raise HTTPException(422,str(exc)) from exc

from .report import make_pdf
router.post('/report')(make_pdf)
