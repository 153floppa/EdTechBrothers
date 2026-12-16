"""SR-07, SR-08: одно списание на занятие, отчёт только своего начавшегося занятия."""

import threading

import psycopg
import pytest

from tests.conftest import future, past


def create_lesson(client, school, starts_at, tutor="tutor_a", student="student_a", duration=60):
    r = client.post(
        "/lessons",
        headers=school[tutor],
        json={"student_id": school[student], "starts_at": starts_at, "duration_min": duration},
    )
    assert r.status_code == 201, r.text
    return r.json()["id"]


def balance(client, school) -> int:
    return client.get(f"/students/{school['student_a']}", headers=school["parent_a"]).json()["balance"]


def test_report_charges_once_and_parent_sees_it(client, school):
    lesson = create_lesson(client, school, past(), duration=90)
    r = client.post(f"/lessons/{lesson}/report", headers=school["tutor_a"], json={"status": "done"})
    assert r.status_code == 200 and r.json()["lesson"]["status"] == "done"
    assert balance(client, school) == 2000

    again = client.post(f"/lessons/{lesson}/report", headers=school["tutor_a"], json={"status": "done"})
    assert again.status_code == 409
    assert balance(client, school) == 2000

    ledger = client.get(f"/students/{school['student_a']}/ledger", headers=school["parent_a"]).json()
    assert [(e["kind"], e["amount"]) for e in ledger["entries"]] == [("payment", 5000), ("lesson_charge", -3000)]


def test_excused_absence_is_not_charged(client, school):
    lesson = create_lesson(client, school, past())
    r = client.post(f"/lessons/{lesson}/report", headers=school["tutor_a"], json={"status": "no_show_excused"})
    assert r.status_code == 200 and r.json()["lesson"]["status"] == "no_show_excused"
    assert balance(client, school) == 5000


def test_parallel_reports_charge_once(client, school, db):
    lesson = create_lesson(client, school, past())
    barrier = threading.Barrier(5)
    codes = []

    def send():
        barrier.wait()
        codes.append(
            client.post(f"/lessons/{lesson}/report", headers=school["tutor_a"], json={"status": "done"}).status_code
        )

    threads = [threading.Thread(target=send) for _ in range(5)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sorted(codes) == [200, 409, 409, 409, 409]
    with psycopg.connect(db) as conn:
        n = conn.execute("select count(*) from ledger_entries where lesson_id = %s", (lesson,)).fetchone()[0]
    assert n == 1
    assert balance(client, school) == 3000


def test_cannot_report_future_lesson(client, school):
    lesson = create_lesson(client, school, future())
    r = client.post(f"/lessons/{lesson}/report", headers=school["tutor_a"], json={"status": "done"})
    assert r.status_code == 422
    assert balance(client, school) == 5000


def test_foreign_tutor_cannot_report_or_create(client, school):
    lesson = create_lesson(client, school, past())
    r = client.post(f"/lessons/{lesson}/report", headers=school["tutor_b"], json={"status": "done"})
    assert r.status_code == 404
    r = client.post(
        "/lessons",
        headers=school["tutor_b"],
        json={"student_id": school["student_a"], "starts_at": past(), "duration_min": 60},
    )
    assert r.status_code == 404


@pytest.mark.parametrize("role", ["admin", "parent_a"])
def test_only_tutor_reports(client, school, role):
    lesson = create_lesson(client, school, past())
    r = client.post(f"/lessons/{lesson}/report", headers=school[role], json={"status": "done"})
    assert r.status_code == 403


@pytest.mark.parametrize("statement", ["update ledger_entries set amount = 1000000", "delete from ledger_entries"])
def test_ledger_is_append_only_in_db(client, school, db, statement):
    with psycopg.connect(db) as conn:
        with pytest.raises(psycopg.errors.RaiseException):
            conn.execute(statement)


def test_tutor_lesson_contract_and_parent_ledger(client, school, db):
    """SR-06: весь цикл занятия, включая вложенный объект в отчёте."""
    tutor = school["tutor_a"]
    sid = school["student_a"]
    created = client.post("/lessons", headers=tutor, json={
        "student_id": sid, "starts_at": past(), "duration_min": 60,
    })
    assert created.status_code == 201
    lid = created.json()["id"]
    report = client.post(f"/lessons/{lid}/report", headers=tutor, json={"status": "done"})
    assert report.status_code == 200
    listing = client.get("/lessons", headers=tutor, params={"student_id": sid})
    assert listing.status_code == 200 and len(listing.json()) == 1
    ledger = client.get(f"/students/{sid}/ledger", headers=school["parent_a"])
    assert ledger.status_code == 200
    assert [e["amount"] for e in ledger.json()["entries"]] == [5000, -2000]
    assert balance(client, school) == 3000
    with psycopg.connect(db) as conn:
        row = conn.execute(
            "select reported_by, reported_at, price_snapshot from lessons where id = %s", (lid,)
        ).fetchone()
    assert str(row[0]) == school["ids"]["tutor_a"] and row[1] is not None and row[2] == 2000
    fields = {"id", "student_id", "tutor_id", "starts_at", "duration_min", "status", "reported_at"}
    for item in [created.json(), report.json()["lesson"], listing.json()[0]]:
        assert item["id"] == lid
    assert {
        "create": set(created.json()), "report": set(report.json()),
        "nested": set(report.json()["lesson"]), "list": set(listing.json()[0]),
    } == {"create": fields, "report": {"lesson"}, "nested": fields, "list": fields}
